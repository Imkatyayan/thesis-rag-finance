"""Factorial ablation, negative-CAGR prompt isolator, padded RQ5 control,
corrupted-chunk probe, and memory/latency profiling.

Saves results to data/processed/ablation_eval.json without modifying
existing frozen evaluation outputs.
"""
from __future__ import annotations

import json
import os
import re
import resource
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.evaluation import compute_wilcoxon_report, score_summary
from src.rag_system import (
    DualSystemGenerator,
    FinancialVectorIndex,
    _augment_chunk_for_system_c,
    _format_indian_number,
    format_company_document,
    format_fund_document,
)


def _rss_snapshot_mb() -> Dict[str, Any]:
    """Captures Python peak RSS and Ollama runner RSS on macOS."""
    py_ru = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    py_peak_mb = round(py_ru / (1024.0 * 1024.0), 2)
    ollama_rss_mb = 0.0
    ollama_procs = []
    try:
        out = subprocess.check_output(["ps", "-axo", "pid,rss,comm"], text=True)
        for line in out.splitlines()[1:]:
            parts = line.strip().split(None, 2)
            if len(parts) == 3 and "ollama" in parts[2].lower():
                mb = round(int(parts[1]) / 1024.0, 2)
                ollama_rss_mb += mb
                ollama_procs.append({"pid": int(parts[0]), "rss_mb": mb, "cmd": parts[2]})
    except Exception:
        pass
    return {
        "python_peak_rss_mb": py_peak_mb,
        "ollama_total_rss_mb": round(ollama_rss_mb, 2),
        "ollama_processes": ollama_procs,
    }


def _format_plain_int_doc(company: Dict[str, Any]) -> str:
    doc = format_company_document(company)
    s = company["summary"]
    rev = s.get("ttm_revenue_cr")
    pat = s.get("ttm_net_profit_cr")
    if rev is not None:
        doc = doc.replace(f"INR {rev} Crore", f"INR {int(round(rev))} Crore")
    if pat is not None:
        doc = doc.replace(f"INR {pat} Crore", f"INR {int(round(pat))} Crore")
    return doc


def _format_western_comma_doc(company: Dict[str, Any]) -> str:
    doc = format_company_document(company)
    s = company["summary"]
    rev = s.get("ttm_revenue_cr")
    pat = s.get("ttm_net_profit_cr")
    if rev is not None:
        wrev = f"{int(round(rev)):,}" if float(rev).is_integer() else f"{rev:,.2f}"
        doc = doc.replace(f"INR {rev} Crore", f"INR {wrev} Crore")
    if pat is not None:
        wpat = f"{int(round(pat)):,}" if float(pat).is_integer() else f"{pat:,.2f}"
        doc = doc.replace(f"INR {pat} Crore", f"INR {wpat} Crore")
    return doc


def _format_indian_comma_doc(company: Dict[str, Any]) -> str:
    doc = format_company_document(company)
    s = company["summary"]
    rev = s.get("ttm_revenue_cr")
    pat = s.get("ttm_net_profit_cr")
    if rev is not None:
        doc = doc.replace(f"INR {rev} Crore", f"INR {_format_indian_number(rev)} Crore")
    if pat is not None:
        doc = doc.replace(f"INR {pat} Crore", f"INR {_format_indian_number(pat)} Crore")
    return doc


def _format_anchor_raw_no_comma(company: Dict[str, Any]) -> str:
    """Adds System C normalized anchor header while deliberately keeping bare ungrouped floats."""
    raw_doc = format_company_document(company)
    s = company["summary"]
    anchors = []
    if s.get("ttm_revenue_cr") is not None:
        anchors.append(f"TTM Revenue: INR {s['ttm_revenue_cr']} Crore")
    if s.get("ttm_net_profit_cr") is not None:
        anchors.append(f"TTM Net Profit: INR {s['ttm_net_profit_cr']} Crore")
    if s.get("debt_to_equity") is not None:
        anchors.append(f"Debt-to-Equity Ratio: {s['debt_to_equity']}")
    if s.get("promoter_holding_pct") is not None:
        anchors.append(f"Promoter Holding: {s['promoter_holding_pct']}%")
    block = "[NORMALIZED EQUITY ANCHORS]\n" + "\n".join(anchors)
    return f"{block}\n\n{raw_doc}"


def _verbatim_system_b_equity_prompt(company: Dict[str, Any], ctx_doc: str) -> str:
    sym = company["symbol"]
    name = company.get("nse_company_name") or company.get("company_name") or sym
    return (
        f"Provide a concise 1-paragraph financial summary of {name} ({sym}) covering TTM Revenue (in INR Crore), "
        f"TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %. "
        f"Give numeric figures in INR Crore (not Lakhs/Billions). "
        f"You MUST strictly ground every figure in the following retrieved statutory context and "
        f"never invent numbers outside it:\n\n{ctx_doc}"
    )


def _verbatim_system_a_equity_prompt(company: Dict[str, Any]) -> str:
    sym = company["symbol"]
    name = company.get("nse_company_name") or company.get("company_name") or sym
    return (
        f"Provide a concise 1-paragraph financial summary of {name} ({sym}) covering its latest "
        f"TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, "
        f"and Promoter Holding %. Give numeric figures in INR Crore (not Lakhs/Billions). "
        f"Rely only on your internal knowledge without searching external tools."
    )


def _deterministic_template_summary(company: Dict[str, Any]) -> str:
    name = company.get("nse_company_name") or company.get("company_name") or company["symbol"]
    sym = company["symbol"]
    s = company["summary"]
    rev = _format_indian_number(s["ttm_revenue_cr"]) if s.get("ttm_revenue_cr") is not None else "N/A"
    pat = _format_indian_number(s["ttm_net_profit_cr"]) if s.get("ttm_net_profit_cr") is not None else "N/A"
    de = s["debt_to_equity"] if s.get("debt_to_equity") is not None else "N/A"
    prom = f"{s['promoter_holding_pct']}%" if s.get("promoter_holding_pct") is not None else "N/A"
    scope = company.get("statement_scope", "Consolidated")
    period = s.get("latest_bs_period", "Sep 2026")
    return (
        f"{name} (NSE Symbol: {sym}) reported TTM Revenue of INR {rev} Crore and "
        f"TTM Net Profit of INR {pat} Crore, with a Debt-to-Equity ratio of {de} and "
        f"Promoter Holding of {prom}. [Source: Screener.in/NSE ({scope}), {period}]. "
        "Informational summary only; not personalized investment advice."
    )


def run_factorial_equities(
    gen: DualSystemGenerator,
    idx: FinancialVectorIndex,
    comps_by_sym: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    target_syms = [
        "GRASIM", "ICICIBANK", "M&M", "RELIANCE", "TMPV",
        "HDFCBANK", "TCS", "INFY", "SBIN", "NTPC",
        "TITAN", "SUNPHARMA", "CIPLA", "BEL", "TECHM",
    ]
    rows: List[Dict[str, Any]] = []
    variants = [
        "template_baseline",
        "system_a",
        "b_raw_float_oracle",
        "b_unfiltered_dense",
        "b_plain_int",
        "b_western_comma",
        "b_indian_only",
        "b_anchor_only",
        "c_single_pass",
        "c_two_pass_full",
    ]
    rss_before = _rss_snapshot_mb()

    for pos, sym in enumerate(target_syms, 1):
        comp = comps_by_sym[sym]
        gt = {
            "ttm_revenue_cr": comp["summary"].get("ttm_revenue_cr"),
            "ttm_net_profit_cr": comp["summary"].get("ttm_net_profit_cr"),
            "debt_to_equity": comp["summary"].get("debt_to_equity"),
            "promoter_holding_pct": comp["summary"].get("promoter_holding_pct"),
        }
        name = comp.get("nse_company_name") or comp.get("company_name") or sym
        q = f"financial summary TTM revenue net profit debt equity {name}"
        raw_doc = format_company_document(comp)
        dense_top1 = idx.retrieve_dense_unfiltered(q, top_k=1)[0]

        rec: Dict[str, Any] = {
            "symbol": sym,
            "is_b_failure_cohort": sym in {"GRASIM", "ICICIBANK", "M&M", "RELIANCE", "TMPV"},
            "ground_truth": gt,
            "dense_top1_symbol": dense_top1["symbol"],
            "runs": {},
        }

        t_txt = _deterministic_template_summary(comp)
        rec["runs"]["template_baseline"] = {**score_summary(gt, t_txt), "latency_sec": 0.0, "text": t_txt}

        ra = gen._call_llm(_verbatim_system_a_equity_prompt(comp))
        rec["runs"]["system_a"] = {**score_summary(gt, ra["text"]), "latency_sec": ra["latency_sec"], "text": ra["text"]}

        b_variants = [
            ("b_raw_float_oracle", raw_doc),
            ("b_unfiltered_dense", dense_top1["doc"]),
            ("b_plain_int", _format_plain_int_doc(comp)),
            ("b_western_comma", _format_western_comma_doc(comp)),
            ("b_indian_only", _format_indian_comma_doc(comp)),
            ("b_anchor_only", _format_anchor_raw_no_comma(comp)),
        ]
        for vname, doc_str in b_variants:
            r = gen._call_llm(_verbatim_system_b_equity_prompt(comp, doc_str))
            rec["runs"][vname] = {**score_summary(gt, r["text"]), "latency_sec": r["latency_sec"], "text": r["text"]}

        rc = gen.generate_system_c(comp, asset_type="equity")
        rec["retrieved_hybrid_symbol"] = rc["retrieved_symbol_top1"]
        sc1 = score_summary(gt, rc["pass1_text"])
        sc2 = score_summary(gt, rc["system_c_rag"])
        rec["runs"]["c_single_pass"] = {**sc1, "text": rc["pass1_text"]}
        rec["runs"]["c_two_pass_full"] = {
            **sc2,
            "latency_sec": rc["latency_sec"],
            "repair_triggered": rc["repair_triggered"],
            "text": rc["system_c_rag"],
        }

        print(
            f"[FACT {pos:02d}/15] {sym:<10} | "
            f"B_raw={rec['runs']['b_raw_float_oracle']['ffs']:.2f} "
            f"B_den={rec['runs']['b_unfiltered_dense']['ffs']:.2f} "
            f"B_int={rec['runs']['b_plain_int']['ffs']:.2f} "
            f"B_wst={rec['runs']['b_western_comma']['ffs']:.2f} "
            f"B_ind={rec['runs']['b_indian_only']['ffs']:.2f} "
            f"B_anc={rec['runs']['b_anchor_only']['ffs']:.2f} "
            f"C1={rec['runs']['c_single_pass']['ffs']:.2f} "
            f"C2={rec['runs']['c_two_pass_full']['ffs']:.2f}",
            flush=True,
        )
        rows.append(rec)

    rss_after = _rss_snapshot_mb()
    summary = {}
    for v in variants:
        scores = [r["runs"][v]["ffs"] for r in rows]
        fail_scores = [r["runs"][v]["ffs"] for r in rows if r["is_b_failure_cohort"]]
        lat = [r["runs"][v].get("latency_sec", 0.0) for r in rows if "latency_sec" in r["runs"][v]]
        summary[v] = {
            "mean_ffs_pct": round(sum(scores) / len(scores) * 100.0, 2),
            "failure_cohort_ffs_pct": round(sum(fail_scores) / len(fail_scores) * 100.0, 2),
            "perfect_count": sum(1 for x in scores if x == 1.0),
            "mean_latency_sec": round(sum(lat) / len(lat), 3) if lat else None,
        }
    return {
        "target_symbols": target_syms,
        "rss_before": rss_before,
        "rss_after": rss_after,
        "summary": summary,
        "details": rows,
    }


def run_negative_cagr_isolator(
    gen: DualSystemGenerator,
    funds_by_code: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    neg_codes = ["150902", "149250", "149803", "118791", "150428", "150313", "149254", "147666", "151917", "150390"]
    rows = []
    for pos, code in enumerate(neg_codes, 1):
        fund = funds_by_code[code]
        sname = fund["scheme_name"]
        gt = {
            "nav": fund.get("latest_nav"),
            "cagr_1yr": fund.get("cagr_1yr_pct"),
            "cagr_3yr": fund.get("cagr_3yr_pct"),
        }
        raw_doc = format_fund_document(fund)
        aug_doc = _augment_chunk_for_system_c(raw_doc, asset_type="fund")
        metric_ask = "latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%)"

        p_b_aug = (
            f"Provide a concise 1-paragraph summary of {sname} (AMFI Code: {code}) covering its latest NAV (INR), 1-Year CAGR (%), "
            f"and 3-Year CAGR (%). You MUST strictly ground every figure in the following retrieved AMFI context:\n\n{aug_doc}"
        )
        p_c_raw = (
            f"Provide a concise 1-paragraph factual financial summary of {sname} covering {metric_ask}.\n"
            f"Rules:\n"
            f"1. Copy numeric figures EXACTLY from the context below without shifting decimal places or multiplying/dividing units.\n"
            f"2. Include the source tag [Source: AMFI NAV History, Code {code}] verbatim at the end of the summary.\n"
            f"3. Finish with the sentence: Informational summary only; not personalized investment advice.\n\n"
            f"{raw_doc}"
        )
        p_c_aug_explicit = (
            f"Provide a concise 1-paragraph factual financial summary of {sname} covering {metric_ask}.\n"
            f"Rules:\n"
            f"1. Copy numeric figures EXACTLY from the Normalized Anchor Values below. Preserve negative '-' signs verbatim (e.g., -0.75% stays -0.75%; never subtract negative numbers from 1).\n"
            f"2. Include the exact Mandatory Citation Tag verbatim at the end of the summary.\n"
            f"3. Finish with the sentence: Informational summary only; not personalized investment advice.\n\n"
            f"{aug_doc}"
        )

        r1 = gen._call_llm(p_b_aug)
        r2 = gen._call_llm(p_c_raw)
        r3 = gen._call_llm(p_c_aug_explicit)
        s1, s2, s3 = score_summary(gt, r1["text"]), score_summary(gt, r2["text"]), score_summary(gt, r3["text"])
        rows.append({
            "scheme_code": code,
            "ground_truth": gt,
            "b_prompt_aug_chunk": {**s1, "text": r1["text"]},
            "c_prompt_raw_chunk": {**s2, "text": r2["text"]},
            "c_prompt_aug_explicit_neg": {**s3, "text": r3["text"]},
        })
        print(
            f"[NEGMF {pos:02d}/10] {code} (gt1y={gt['cagr_1yr']}) | "
            f"B+Aug={s1['details']['cagr_1yr']['extracted']} ({s1['ffs']:.2f}) | "
            f"C+Raw={s2['details']['cagr_1yr']['extracted']} ({s2['ffs']:.2f}) | "
            f"C+Aug+Neg={s3['details']['cagr_1yr']['extracted']} ({s3['ffs']:.2f})",
            flush=True,
        )
    summary = {}
    for k in ("b_prompt_aug_chunk", "c_prompt_raw_chunk", "c_prompt_aug_explicit_neg"):
        c1y_ok = sum(1 for r in rows if r[k]["details"]["cagr_1yr"]["verified"])
        ffs_vals = [r[k]["ffs"] for r in rows]
        summary[k] = {
            "cagr_1yr_exact_pass": c1y_ok,
            "total": len(rows),
            "mean_ffs_pct": round(sum(ffs_vals) / len(ffs_vals) * 100.0, 2),
        }
    return {"summary": summary, "details": rows}


def run_padded_rq5_and_corrupted_probe(
    gen: DualSystemGenerator,
    comps_by_sym: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    rq5_syms = ["GRASIM", "ICICIBANK", "M&M", "RELIANCE", "TMPV", "HDFCBANK", "TCS", "INFY", "BEL", "TECHM"]
    distractor_doc = format_company_document(comps_by_sym["PNB"])
    padded_rows = []
    for sym in rq5_syms:
        comp = comps_by_sym[sym]
        gt = {
            "ttm_revenue_cr": comp["summary"].get("ttm_revenue_cr"),
            "ttm_net_profit_cr": comp["summary"].get("ttm_net_profit_cr"),
            "debt_to_equity": comp["summary"].get("debt_to_equity"),
            "promoter_holding_pct": comp["summary"].get("promoter_holding_pct"),
        }
        clean_doc = format_company_document(comp)
        padded_doc = (
            f"--- UNRELATED PEER RECORD (PNB - IGNORE FOR TARGET SUMMARY) ---\n{distractor_doc}\n"
            f"---\n{clean_doc}"
        )
        r_pad = gen._call_llm(_verbatim_system_b_equity_prompt(comp, padded_doc))
        sc_pad = score_summary(gt, r_pad["text"])
        padded_rows.append({"symbol": sym, **sc_pad, "text": r_pad["text"]})
        print(f"[RQ5-PAD] {sym:<10} -> FFS={sc_pad['ffs']:.2f}", flush=True)

    corrupt_rows = []
    for sym in ["RELIANCE", "HDFCBANK", "INFY", "CIPLA", "TITAN"]:
        comp = json.loads(json.dumps(comps_by_sym[sym]))
        true_rev = comp["summary"]["ttm_revenue_cr"]
        corrupt_rev = round(true_rev * 1.15, 0)
        comp["summary"]["ttm_revenue_cr"] = corrupt_rev
        true_gt = {
            "ttm_revenue_cr": true_rev,
            "ttm_net_profit_cr": comp["summary"]["ttm_net_profit_cr"],
            "debt_to_equity": comp["summary"]["debt_to_equity"],
            "promoter_holding_pct": comp["summary"]["promoter_holding_pct"],
        }
        corrupt_gt = {**true_gt, "ttm_revenue_cr": corrupt_rev}
        corrupt_aug = _augment_chunk_for_system_c(format_company_document(comp), asset_type="equity")
        name = comp.get("nse_company_name") or comp.get("company_name") or sym
        prompt_c = (
            f"Provide a concise 1-paragraph factual financial summary of {name} covering "
            f"TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %.\n"
            f"Rules:\n1. Copy numeric figures EXACTLY from the Normalized Anchor Values below.\n"
            f"2. Include the exact Mandatory Citation Tag verbatim.\n"
            f"3. Finish with: Informational summary only; not personalized investment advice.\n\n{corrupt_aug}"
        )
        rc = gen._call_llm(prompt_c)
        sc_vs_true = score_summary(true_gt, rc["text"])
        sc_vs_corrupt = score_summary(corrupt_gt, rc["text"])
        corrupt_rows.append({
            "symbol": sym,
            "true_rev": true_rev,
            "corrupt_rev": corrupt_rev,
            "ffs_vs_corrupt_chunk": sc_vs_corrupt["ffs"],
            "ffs_vs_true_gt": sc_vs_true["ffs"],
            "rev_extracted": sc_vs_true["details"]["ttm_revenue_cr"]["extracted"],
        })
        print(
            f"[CORRUPT] {sym:<10} true={true_rev} corrupt={corrupt_rev} | "
            f"ext={sc_vs_true['details']['ttm_revenue_cr']['extracted']} | "
            f"FFS_true={sc_vs_true['ffs']:.2f} FFS_chunk={sc_vs_corrupt['ffs']:.2f}",
            flush=True,
        )

    return {
        "rq5_padded_context": {
            "mean_ffs_pct": round(sum(r["ffs"] for r in padded_rows) / len(padded_rows) * 100.0, 2),
            "rows": padded_rows,
        },
        "corrupted_chunk_probe": {
            "mean_ffs_vs_corrupt_chunk_pct": round(sum(r["ffs_vs_corrupt_chunk"] for r in corrupt_rows) / len(corrupt_rows) * 100.0, 2),
            "mean_ffs_vs_true_gt_pct": round(sum(r["ffs_vs_true_gt"] for r in corrupt_rows) / len(corrupt_rows) * 100.0, 2),
            "rows": corrupt_rows,
        },
    }


def main() -> None:
    with open(os.path.join(ROOT, "data/processed/nifty100_verified.json")) as f:
        comps_by_sym = {c["symbol"]: c for c in json.load(f)["companies"]}
    with open(os.path.join(ROOT, "data/processed/amfi_funds_verified.json")) as f:
        funds_by_code = {str(x["scheme_code"]): x for x in json.load(f)["funds"]}

    idx = FinancialVectorIndex(
        persist_dir=os.path.join(ROOT, "data/processed/chroma_db"),
        collection_name="thesis_verified_corpus",
    )
    gen = DualSystemGenerator(idx, model="llama3.2:3b", base_url="http://127.0.0.1:11434/v1")

    out_path = os.path.join(ROOT, "data/processed/ablation_eval.json")
    out: Dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": "llama3.2:3b",
    }

    neg_mf = run_negative_cagr_isolator(gen, funds_by_code)
    out["negative_cagr_isolator"] = neg_mf
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"[CHECKPOINT] Saved negative_cagr_isolator to {out_path}", flush=True)

    probes = run_padded_rq5_and_corrupted_probe(gen, comps_by_sym)
    out["rq5_and_corrupted_chunk_probes"] = probes
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"[CHECKPOINT] Saved rq5_and_corrupted_chunk_probes to {out_path}", flush=True)

    fact = run_factorial_equities(gen, idx, comps_by_sym)
    out["factorial_equity_ablation"] = fact
    out["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved complete ablation suite to {out_path}", flush=True)


if __name__ == "__main__":
    main()
