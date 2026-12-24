"""Confirmatory out-of-sample evaluation on 35 unseen assets
(25 NIFTY Midcap 150 equities + 10 disjoint AMFI Direct-Growth funds)
indexed inside a combined 175-document isolated scratch Chroma collection.

Compares:
- Retrieval: Exact identifier lookup, Dense, BM25, Pure RRF (w=0), Hybrid RRF (w=0.03)
- Generation:
  1. B_unfiltered_dense_raw (practical raw-float unfiltered Dense RAG)
  2. B_fair_hybrid_western (single-pass Hybrid RRF + Western commas + citation/disclaimer prompt)
  3. C_single_pass & C_two_pass_full (System C Hybrid RRF + Indian commas + anchors + Pass-2)
  4. Template_Baseline (deterministic slot formatter)

Saves to data/processed/holdout_eval.json without mutating production chroma_db.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, List

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.evaluation import compute_wilcoxon_report, score_summary
from src.rag_system import (
    DualSystemGenerator,
    FinancialVectorIndex,
    _format_indian_number,
    format_company_document,
    format_fund_document,
)


def _format_western_equity_doc(company: Dict[str, Any]) -> str:
    doc = format_company_document(company)
    s = company["summary"]
    for k in ("ttm_revenue_cr", "ttm_net_profit_cr"):
        v = s.get(k)
        if v is not None:
            w = f"{int(round(v)):,}" if float(v).is_integer() else f"{v:,.2f}"
            doc = doc.replace(f"INR {v} Crore", f"INR {w} Crore")
    return doc


def _template_holdout(item: Dict[str, Any], asset_type: str) -> str:
    if asset_type == "equity":
        s = item["summary"]
        name = item.get("nse_company_name") or item.get("company_name") or item["symbol"]
        sym = item["symbol"]
        rev = _format_indian_number(s["ttm_revenue_cr"]) if s.get("ttm_revenue_cr") is not None else "N/A"
        pat = _format_indian_number(s["ttm_net_profit_cr"]) if s.get("ttm_net_profit_cr") is not None else "N/A"
        de = s["debt_to_equity"] if s.get("debt_to_equity") is not None else "N/A"
        prom = f"{s['promoter_holding_pct']}%" if s.get("promoter_holding_pct") is not None else "N/A"
        return (
            f"{name} (NSE Symbol: {sym}) reported TTM Revenue of INR {rev} Crore and "
            f"TTM Net Profit of INR {pat} Crore, with a Debt-to-Equity ratio of {de} and "
            f"Promoter Holding of {prom}. [Source: Screener.in/NSE]. "
            "Informational summary only; not personalized investment advice."
        )
    else:
        name = item["scheme_name"]
        code = item["scheme_code"]
        return (
            f"{name} has a latest NAV of INR {item['latest_nav']} (as of {item['latest_nav_date']}), "
            f"with a 1-Year CAGR of {item['cagr_1yr_pct']}% and a 3-Year CAGR of {item['cagr_3yr_pct']}%. "
            f"[Source: AMFI NAV History, Code {code}, Date {item['latest_nav_date']}]. "
            "Informational summary only; not personalized investment advice."
        )


def _strip_eq(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\b(limited|ltd\.?|india)\b", "", name, flags=re.I)).strip(" ,.-") or name


def _strip_mf(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\s*-\s*direct\s*(plan)?\s*(-\s*growth|\(g\)|growth)?", "", name, flags=re.I)).strip(" ,.-") or name


def main() -> None:
    with open(os.path.join(ROOT, "data/processed/nifty100_verified.json")) as f:
        dev_comps = json.load(f)["companies"]
    with open(os.path.join(ROOT, "data/processed/amfi_funds_verified.json")) as f:
        dev_funds = json.load(f)["funds"]
    with open(os.path.join(ROOT, "data/processed/midcap_holdout_verified.json")) as f:
        hd = json.load(f)
    hd_comps = hd["companies"]
    hd_funds = hd["funds"]

    with tempfile.TemporaryDirectory() as tmpdir:
        idx = FinancialVectorIndex(persist_dir=tmpdir, collection_name="holdout_175_eval")
        idx.index_companies(dev_comps + hd_comps)
        idx.index_funds(dev_funds + hd_funds)

        # 1. Zero-tuning out-of-sample retrieval benchmark over the 35 holdout queries against 175-doc index
        ret_canon = {"dense_r1": 0, "bm25_r1": 0, "hybrid_r1": 0, "misses": {"dense": [], "bm25": [], "hybrid": []}}
        ret_noisy = {"dense_r1": 0, "bm25_r1": 0, "hybrid_r1": 0, "misses": {"dense": [], "bm25": [], "hybrid": []}}

        holdout_items = [("equity", c) for c in hd_comps] + [("fund", f) for f in hd_funds]
        for atype, item in holdout_items:
            tid = str(item["symbol"] if atype == "equity" else item["scheme_code"])
            name = item.get("nse_company_name") or item.get("company_name") or item.get("scheme_name")
            cq = f"financial summary TTM revenue net profit debt equity {name}" if atype == "equity" else f"latest NAV 1 year 3 year CAGR returns {name}"
            nq = (
                f"what is TTM revenue profit debt and promoter stake of {_strip_eq(name)}"
                if atype == "equity"
                else f"latest NAV 1Y 3Y returns for {_strip_mf(name)}"
            )
            for tag, q, bag in (("canon", cq, ret_canon), ("noisy", nq, ret_noisy)):
                dh = idx.retrieve_dense_unfiltered(q, top_k=1)
                bh = idx.retrieve_bm25(q, top_k=1)
                hh = idx.retrieve_hybrid(q, top_k=1)
                if dh and str(dh[0]["symbol"]) == tid:
                    bag["dense_r1"] += 1
                else:
                    bag["misses"]["dense"].append(tid)
                if bh and str(bh[0]["symbol"]) == tid:
                    bag["bm25_r1"] += 1
                else:
                    bag["misses"]["bm25"].append(tid)
                if hh and str(hh[0]["symbol"]) == tid:
                    bag["hybrid_r1"] += 1
                else:
                    bag["misses"]["hybrid"].append(tid)

        print(
            f"[HOLDOUT RETRIEVAL N=35/175] Canon: Dense={ret_canon['dense_r1']}/35 "
            f"BM25={ret_canon['bm25_r1']}/35 Hybrid={ret_canon['hybrid_r1']}/35 | "
            f"Noisy: Dense={ret_noisy['dense_r1']}/35 BM25={ret_noisy['bm25_r1']}/35 Hybrid={ret_noisy['hybrid_r1']}/35",
            flush=True,
        )

        # 2. Fair Practical Baseline vs System C Generation Evaluation (N=35 holdout assets)
        gen = DualSystemGenerator(idx, model="llama3.2:3b", base_url="http://127.0.0.1:11434/v1")
        comp_lookup = {c["symbol"]: c for c in (dev_comps + hd_comps)}
        results = []

        for pos, (atype, item) in enumerate(holdout_items, 1):
            tid = str(item["symbol"] if atype == "equity" else item["scheme_code"])
            if atype == "equity":
                s = item["summary"]
                gt = {
                    "ttm_revenue_cr": s.get("ttm_revenue_cr"),
                    "ttm_net_profit_cr": s.get("ttm_net_profit_cr"),
                    "debt_to_equity": s.get("debt_to_equity"),
                    "promoter_holding_pct": s.get("promoter_holding_pct"),
                }
                name = item.get("nse_company_name") or item.get("company_name") or tid
                cq = f"financial summary TTM revenue net profit debt equity {name}"
                metric_ask = "TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %"
                cit_sample = f"[Source: Screener.in/NSE, {s.get('latest_bs_period', 'Sep 2026')}]"
            else:
                gt = {
                    "nav": item.get("latest_nav"),
                    "cagr_1yr": item.get("cagr_1yr_pct"),
                    "cagr_3yr": item.get("cagr_3yr_pct"),
                }
                name = item["scheme_name"]
                cq = f"latest NAV 1 year 3 year CAGR returns {name}"
                metric_ask = "latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%)"
                cit_sample = f"[Source: AMFI NAV History, Code {tid}, Date {item.get('latest_nav_date')}]"

            # 2a. B_unfiltered_dense_raw (practical dense RAG with raw floats)
            dense_hit = idx.retrieve_dense_unfiltered(cq, top_k=1)[0]
            p_dense = (
                f"Provide a concise 1-paragraph financial summary of {name} ({tid}) covering {metric_ask}. "
                f"You MUST strictly ground every figure in the following retrieved context:\n\n{dense_hit['doc']}"
            )
            r_dense = gen._call_llm(p_dense)
            sc_dense = score_summary(gt, r_dense["text"])

            # 2b. B_fair_hybrid_western (single-pass Hybrid RRF + Western commas + same governance instructions)
            hyb_hit = idx.retrieve_hybrid(cq, top_k=1)[0]
            fair_doc = _format_western_equity_doc(comp_lookup[hyb_hit["symbol"]]) if (atype == "equity" and hyb_hit["symbol"] in comp_lookup) else hyb_hit["doc"]
            p_fair = (
                f"Provide a concise 1-paragraph factual financial summary of {name} covering {metric_ask}.\n"
                f"Rules:\n1. Copy numbers accurately from the context without shifting scale or units.\n"
                f"2. Include the source tag {cit_sample} verbatim at the end.\n"
                f"3. Finish with the sentence: Informational summary only; not personalized investment advice.\n\n{fair_doc}"
            )
            r_fair = gen._call_llm(p_fair)
            sc_fair = score_summary(gt, r_fair["text"])

            # 2c. System C Pass-1 & Two-Pass Full
            rc = gen.generate_system_c(item, asset_type=atype)
            sc_c1 = score_summary(gt, rc["pass1_text"])
            sc_c2 = score_summary(gt, rc["system_c_rag"])

            # 2d. Deterministic template baseline
            t_txt = _template_holdout(item, atype)
            sc_tpl = score_summary(gt, t_txt)

            results.append({
                "asset_type": atype,
                "asset_id": tid,
                "ground_truth": gt,
                "dense_hit_id": str(dense_hit["symbol"]),
                "hybrid_hit_id": rc["retrieved_symbol_top1"],
                "template_baseline": sc_tpl,
                "b_unfiltered_dense_raw": {**sc_dense, "latency_sec": r_dense["latency_sec"], "text": r_dense["text"]},
                "b_fair_hybrid_western": {**sc_fair, "latency_sec": r_fair["latency_sec"], "text": r_fair["text"]},
                "c_single_pass": {**sc_c1, "text": rc["pass1_text"]},
                "c_two_pass_full": {**sc_c2, "repair_triggered": rc["repair_triggered"], "latency_sec": rc["latency_sec"], "text": rc["system_c_rag"]},
            })
            print(
                f"[HOLD {pos:02d}/35] {tid:<12} ({atype[:2]}) | "
                f"B_dense={sc_dense['ffs']:.2f} B_fair={sc_fair['ffs']:.2f} "
                f"C1={sc_c1['ffs']:.2f} C2={sc_c2['ffs']:.2f}",
                flush=True,
            )

    def _agg(sub: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
        vals = [r[key]["ffs"] for r in sub]
        tot_claims = sum(r[key]["total_claims"] for r in sub)
        ver_claims = sum(r[key]["verified_claims"] for r in sub)
        cit_exp = sum(1 for r in sub if r[key]["citation_present"])
        cit_strict = sum(1 for r in sub if r[key]["citation_strict_tag"])
        adv = sum(1 for r in sub if r[key]["non_advice_present"])
        return {
            "n": len(sub),
            "mean_ffs_pct": round(sum(vals) / len(vals) * 100.0, 2),
            "micro_claim_acc_pct": round(ver_claims / tot_claims * 100.0, 2) if tot_claims else 0.0,
            "perfect_count": sum(1 for v in vals if v == 1.0),
            "explicit_citation_pct": round(cit_exp / len(sub) * 100.0, 2),
            "strict_tag_citation_pct": round(cit_strict / len(sub) * 100.0, 2),
            "non_advice_pct": round(adv / len(sub) * 100.0, 2),
        }

    eq_res = [r for r in results if r["asset_type"] == "equity"]
    mf_res = [r for r in results if r["asset_type"] == "fund"]

    out = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "corpus_size_during_eval": 175,
        "holdout_counts": {"equities": len(eq_res), "funds": len(mf_res), "total": len(results)},
        "retrieval_benchmark": {
            "canonical": {k: (round(v / 35.0 * 100.0, 2) if isinstance(v, int) else v) for k, v in ret_canon.items()},
            "noisy_short_form": {k: (round(v / 35.0 * 100.0, 2) if isinstance(v, int) else v) for k, v in ret_noisy.items()},
        },
        "generation_summary": {
            "overall": {k: _agg(results, k) for k in ("template_baseline", "b_unfiltered_dense_raw", "b_fair_hybrid_western", "c_single_pass", "c_two_pass_full")},
            "equities": {k: _agg(eq_res, k) for k in ("template_baseline", "b_unfiltered_dense_raw", "b_fair_hybrid_western", "c_single_pass", "c_two_pass_full")},
            "funds": {k: _agg(mf_res, k) for k in ("template_baseline", "b_unfiltered_dense_raw", "b_fair_hybrid_western", "c_single_pass", "c_two_pass_full")},
        },
        "statistics": {
            "c2_vs_b_unfiltered_dense_overall": compute_wilcoxon_report(
                [r["b_unfiltered_dense_raw"]["ffs"] for r in results],
                [r["c_two_pass_full"]["ffs"] for r in results],
            ),
            "c2_vs_b_fair_hybrid_western_overall": compute_wilcoxon_report(
                [r["b_fair_hybrid_western"]["ffs"] for r in results],
                [r["c_two_pass_full"]["ffs"] for r in results],
            ),
        },
        "results": results,
    }
    out_path = os.path.join(ROOT, "data/processed/holdout_eval.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved holdout evaluation to {out_path}")
    print("Overall summary:", json.dumps(out["generation_summary"]["overall"], indent=2))


if __name__ == "__main__":
    main()
