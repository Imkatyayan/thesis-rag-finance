"""
Unified Corpus Indexing & Dual-System LLM Evaluation Runner (NIFTY 100 Equities + AMFI Mutual Funds).

Usage:
  1. Index & retrieval verification (offline, no API key required):
     python -m notebooks.run_nifty100_eval --verify-index --scope all
  2. Live LLM evaluation (requires OPENAI_API_KEY or Ollama --base-url):
     python -m notebooks.run_nifty100_eval --live --scope all --model gpt-4o-mini
"""

import argparse
import json
import os
from typing import Any, Dict, List

from src.evaluation import compute_wilcoxon_report, score_summary
from src.rag_system import DualSystemGenerator, FinancialVectorIndex, benchmark_retrieval


def load_verified_equities(scope: str) -> List[Dict[str, Any]]:
    path = "data/processed/nifty50_verified.json" if scope == "nifty50" else "data/processed/nifty100_verified.json"
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing verified equity dataset at {path}. Run `python -m src.fetch_nifty100` first.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["companies"]


def load_verified_funds(path: str = "data/processed/amfi_funds_verified.json") -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing verified AMFI dataset at {path}. Run `python -m src.fetch_amfi_funds` first.")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["funds"]


def verify_vector_retrieval(companies: List[Dict[str, Any]], funds: List[Dict[str, Any]]) -> None:
    """Indexes all verified equities and mutual funds into ChromaDB and checks retrieval coverage."""
    index = FinancialVectorIndex(persist_dir="data/processed/chroma_db", collection_name="thesis_verified_corpus")
    eq_count = index.index_companies(companies)
    mf_count = index.index_funds(funds)

    eq_hits = 0
    for comp in companies:
        sym = comp["symbol"]
        chunks = index.retrieve(f"{comp.get('nse_company_name')} {sym} revenue profit", symbol=sym, top_k=1)
        if chunks and sym in chunks[0]:
            eq_hits += 1

    mf_hits = 0
    for fund in funds:
        code = str(fund["scheme_code"])
        chunks = index.retrieve(f"{fund.get('scheme_name')} {code} NAV CAGR", symbol=code, top_k=1)
        if chunks and code in chunks[0]:
            mf_hits += 1

    print(f"Indexed {eq_count} equities and {mf_count} mutual funds into ChromaDB (`data/processed/chroma_db`).")
    if companies:
        print(f"Equity Retrieval Sanity Check: {eq_hits}/{len(companies)} companies returned grounded context.")
    if funds:
        print(f"Mutual Fund Retrieval Sanity Check: {mf_hits}/{len(funds)} schemes returned grounded context.")


def _aggregate_system_stats(rows: List[Dict[str, Any]], sys_key: str) -> Dict[str, Any]:
    available = [r[sys_key] for r in rows if r.get(sys_key)]
    if not available:
        return {}
    tot = sum(x.get("total_claims", 0) for x in available)
    ver = sum(x.get("verified_claims", 0) for x in available)
    abst = sum(x.get("abstained_claims", 0) for x in available)
    scale = sum(x.get("error_breakdown", {}).get("scale_shift_drift", 0) for x in available)
    val_h = sum(x.get("error_breakdown", {}).get("value_hallucination", 0) for x in available)
    cit = sum(1 for x in available if x.get("citation_present"))
    adv = sum(1 for x in available if x.get("non_advice_present"))
    lat = [x["latency_sec"] for x in available if x.get("latency_sec") is not None]
    toks = [
        (x.get("prompt_tokens", 0) or 0) + (x.get("completion_tokens", 0) or 0)
        for x in available
        if x.get("prompt_tokens") is not None
    ]
    repairs = sum(1 for x in available if x.get("repair_triggered"))
    r1_hits = sum(1 for x in available if x.get("retrieval_hit_top1"))
    return {
        "n_assets": len(available),
        "total_claims": tot,
        "verified_claims": ver,
        "abstained_claims": abst,
        "scale_shift_drift_claims": scale,
        "value_hallucination_claims": val_h,
        "mean_ffs_pct": round(sum(x["ffs"] for x in available) / len(available) * 100.0, 2),
        "mean_completeness_pct": round(((tot - abst) / tot) * 100.0, 2) if tot else 0.0,
        "citation_rate_pct": round(cit / len(available) * 100.0, 2),
        "non_advice_rate_pct": round(adv / len(available) * 100.0, 2),
        "avg_latency_sec": round(sum(lat) / len(lat), 2) if lat else None,
        "avg_total_tokens": round(sum(toks) / len(toks), 1) if toks else None,
        "repair_triggered_count": repairs if sys_key == "system_c" else None,
        "open_retrieval_top1_hits": r1_hits if sys_key == "system_c" else None,
    }


def _save_eval_payload(
    output_path: str,
    model: str,
    evaluated_eq: List[Dict[str, Any]],
    evaluated_mf: List[Dict[str, Any]],
) -> Dict[str, Any]:
    scores_a_eq = [x["system_a"]["ffs"] for x in evaluated_eq]
    scores_b_eq = [x["system_b"]["ffs"] for x in evaluated_eq]
    scores_a_mf = [x["system_a"]["ffs"] for x in evaluated_mf]
    scores_b_mf = [x["system_b"]["ffs"] for x in evaluated_mf]
    all_a = scores_a_eq + scores_a_mf
    all_b = scores_b_eq + scores_b_mf

    all_rows = evaluated_eq + evaluated_mf
    c_rows = [x for x in all_rows if x.get("system_c")]
    c_eq = [x for x in evaluated_eq if x.get("system_c")]
    c_mf = [x for x in evaluated_mf if x.get("system_c")]

    payload: Dict[str, Any] = {
        "model": model,
        "wilcoxon": compute_wilcoxon_report(all_a, all_b) if all_a else None,
        "wilcoxon_equities": compute_wilcoxon_report(scores_a_eq, scores_b_eq) if scores_a_eq else None,
        "wilcoxon_funds": compute_wilcoxon_report(scores_a_mf, scores_b_mf) if scores_a_mf else None,
        "wilcoxon_c_vs_a": compute_wilcoxon_report([x["system_a"]["ffs"] for x in c_rows], [x["system_c"]["ffs"] for x in c_rows]) if c_rows else None,
        "wilcoxon_c_vs_b": compute_wilcoxon_report([x["system_b"]["ffs"] for x in c_rows], [x["system_c"]["ffs"] for x in c_rows]) if c_rows else None,
        "wilcoxon_c_vs_b_equities": compute_wilcoxon_report([x["system_b"]["ffs"] for x in c_eq], [x["system_c"]["ffs"] for x in c_eq]) if c_eq else None,
        "wilcoxon_c_vs_a_funds": compute_wilcoxon_report([x["system_a"]["ffs"] for x in c_mf], [x["system_c"]["ffs"] for x in c_mf]) if c_mf else None,
        "system_stats": {
            "system_a": _aggregate_system_stats(all_rows, "system_a"),
            "system_b": _aggregate_system_stats(all_rows, "system_b"),
            "system_c": _aggregate_system_stats(all_rows, "system_c") if c_rows else None,
        },
        "results": evaluated_eq,
        "fund_results": evaluated_mf,
    }
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


def run_live_evaluation(
    companies: List[Dict[str, Any]],
    funds: List[Dict[str, Any]],
    model: str,
    base_url: str = None,
    limit: int = None,
    resume: bool = False,
    output_path: str = "data/processed/nifty100_llm_eval.json",
) -> None:
    """Executes System A (Prompt-Only) vs System B (RAG-Grounded) across verified equities and funds."""
    index = FinancialVectorIndex(persist_dir="data/processed/chroma_db", collection_name="thesis_verified_corpus")
    if companies and (not resume or not index.retrieve("revenue", symbol=companies[0]["symbol"], top_k=1)):
        index.index_companies(companies)
    if funds and (not resume or not index.retrieve("NAV", symbol=str(funds[0]["scheme_code"]), top_k=1)):
        index.index_funds(funds)
    generator = DualSystemGenerator(vector_index=index, model=model, base_url=base_url)

    eq_subset = companies[:limit] if (limit and companies) else companies
    mf_subset = funds[:limit] if (limit and funds) else funds

    evaluated_eq: List[Dict[str, Any]] = []
    evaluated_mf: List[Dict[str, Any]] = []
    if resume and os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8") as f:
            prev = json.load(f)
        evaluated_eq = prev.get("results", [])
        evaluated_mf = prev.get("fund_results", [])
    done_eq = {x["symbol"] for x in evaluated_eq}
    done_mf = {str(x["scheme_code"]) for x in evaluated_mf}

    for i, comp in enumerate(eq_subset, start=1):
        sym = comp["symbol"]
        if sym in done_eq:
            continue
        s = comp["summary"]
        gt = {
            "ttm_revenue_cr": s.get("ttm_revenue_cr"),
            "ttm_net_profit_cr": s.get("ttm_net_profit_cr"),
            "debt_to_equity": s.get("debt_to_equity"),
            "promoter_holding_pct": s.get("promoter_holding_pct"),
        }
        gen = generator.generate_pair(comp)
        ev_a = score_summary(gt, gen["system_a_prompt"])
        ev_b = score_summary(gt, gen["system_b_rag"])
        evaluated_eq.append(
            {
                "symbol": sym,
                "index_bucket": comp.get("index_bucket"),
                "industry": comp.get("industry"),
                "ground_truth": gt,
                "system_a": {**ev_a, "text": gen["system_a_prompt"]},
                "system_b": {**ev_b, "text": gen["system_b_rag"]},
            }
        )
        print(f"[EQ {i:03d}/{len(eq_subset)}] {sym:<12} | Sys A FFS={ev_a['ffs']:.0%} | Sys B FFS={ev_b['ffs']:.0%}", flush=True)
        if i % 5 == 0:
            _save_eval_payload(output_path, model, evaluated_eq, evaluated_mf)

    for i, fund in enumerate(mf_subset, start=1):
        code = str(fund["scheme_code"])
        if code in done_mf:
            continue
        gt = {
            "nav": fund.get("latest_nav"),
            "cagr_1yr": fund.get("cagr_1yr_pct"),
            "cagr_3yr": fund.get("cagr_3yr_pct"),
        }
        gen = generator.generate_fund_pair(fund)
        ev_a = score_summary(gt, gen["system_a_prompt"])
        ev_b = score_summary(gt, gen["system_b_rag"])
        evaluated_mf.append(
            {
                "scheme_code": code,
                "scheme_name": fund.get("scheme_name"),
                "strategy_bucket": fund.get("strategy_bucket"),
                "ground_truth": gt,
                "system_a": {**ev_a, "text": gen["system_a_prompt"]},
                "system_b": {**ev_b, "text": gen["system_b_rag"]},
            }
        )
        print(f"[MF {i:03d}/{len(mf_subset)}] {code:<8} | Sys A FFS={ev_a['ffs']:.0%} | Sys B FFS={ev_b['ffs']:.0%}", flush=True)
        if i % 5 == 0:
            _save_eval_payload(output_path, model, evaluated_eq, evaluated_mf)

    payload = _save_eval_payload(output_path, model, evaluated_eq, evaluated_mf)
    print("\nSaved live evaluation results to:", output_path)
    if payload["wilcoxon"]:
        w = payload["wilcoxon"]
        print(f"Overall ({w['n_samples']} assets): Sys A FFS={w['mean_ffs_a_pct']}% | Sys B FFS={w['mean_ffs_b_pct']}% | Wilcoxon p={w['p_value']:.4e}")


def run_system_c_upgrade(
    companies: List[Dict[str, Any]],
    funds: List[Dict[str, Any]],
    model: str,
    base_url: str = None,
    limit: int = None,
    output_path: str = "data/processed/nifty100_llm_eval.json",
) -> None:
    """Preserves saved System A/B results while running System C (Hybrid + Citation + CRAG Repair)."""
    if not os.path.exists(output_path):
        raise FileNotFoundError(f"Missing baseline evaluation file at {output_path}. Run --live first.")
    with open(output_path, "r", encoding="utf-8") as f:
        prev = json.load(f)

    evaluated_eq = prev.get("results", [])
    evaluated_mf = prev.get("fund_results", [])
    comp_map = {c["symbol"]: c for c in companies}
    fund_map = {str(fn["scheme_code"]): fn for fn in funds}

    # Refresh System A/B metadata cleanly using latest score_summary without touching their texts
    for item in evaluated_eq + evaluated_mf:
        for sk in ("system_a", "system_b"):
            txt = item[sk]["text"]
            item[sk] = {**score_summary(item["ground_truth"], txt), "text": txt}

    index = FinancialVectorIndex(persist_dir="data/processed/chroma_db", collection_name="thesis_verified_corpus")
    if index.collection.count() < len(companies) + len(funds):
        if companies:
            index.index_companies(companies)
        if funds:
            index.index_funds(funds)
    generator = DualSystemGenerator(vector_index=index, model=model, base_url=base_url)

    eq_targets = evaluated_eq[:limit] if limit else evaluated_eq
    for i, rec in enumerate(eq_targets, start=1):
        if rec.get("system_c"):
            continue
        comp = comp_map.get(rec["symbol"])
        if not comp:
            continue
        gen_c = generator.generate_system_c(comp, asset_type="equity")
        ev_c = score_summary(rec["ground_truth"], gen_c["system_c_rag"])
        rec["system_c"] = {
            **ev_c,
            "text": gen_c["system_c_rag"],
            "pass1_text": gen_c["pass1_text"],
            "pass1_ffs_vs_chunk": gen_c["pass1_ffs_vs_chunk"],
            "repair_triggered": gen_c["repair_triggered"],
            "retrieval_hit_top1": gen_c["retrieval_hit_top1"],
            "retrieved_symbol_top1": gen_c["retrieved_symbol_top1"],
            "latency_sec": gen_c["latency_sec"],
            "prompt_tokens": gen_c["prompt_tokens"],
            "completion_tokens": gen_c["completion_tokens"],
        }
        print(
            f"[SYS-C EQ {i:03d}/{len(eq_targets)}] {rec['symbol']:<12} | "
            f"B={rec['system_b']['ffs']:.0%} -> C={ev_c['ffs']:.0%} | "
            f"repair={gen_c['repair_triggered']} | r1={gen_c['retrieval_hit_top1']} | {gen_c['latency_sec']}s",
            flush=True,
        )
        if i % 5 == 0:
            _save_eval_payload(output_path, model, evaluated_eq, evaluated_mf)

    mf_targets = evaluated_mf[:limit] if limit else evaluated_mf
    for i, rec in enumerate(mf_targets, start=1):
        if rec.get("system_c"):
            continue
        fn = fund_map.get(str(rec["scheme_code"]))
        if not fn:
            continue
        gen_c = generator.generate_system_c(fn, asset_type="fund")
        ev_c = score_summary(rec["ground_truth"], gen_c["system_c_rag"])
        rec["system_c"] = {
            **ev_c,
            "text": gen_c["system_c_rag"],
            "pass1_text": gen_c["pass1_text"],
            "pass1_ffs_vs_chunk": gen_c["pass1_ffs_vs_chunk"],
            "repair_triggered": gen_c["repair_triggered"],
            "retrieval_hit_top1": gen_c["retrieval_hit_top1"],
            "retrieved_symbol_top1": gen_c["retrieved_symbol_top1"],
            "latency_sec": gen_c["latency_sec"],
            "prompt_tokens": gen_c["prompt_tokens"],
            "completion_tokens": gen_c["completion_tokens"],
        }
        print(
            f"[SYS-C MF {i:03d}/{len(mf_targets)}] {rec['scheme_code']:<8} | "
            f"B={rec['system_b']['ffs']:.0%} -> C={ev_c['ffs']:.0%} | "
            f"repair={gen_c['repair_triggered']} | r1={gen_c['retrieval_hit_top1']} | {gen_c['latency_sec']}s",
            flush=True,
        )
        if i % 5 == 0:
            _save_eval_payload(output_path, model, evaluated_eq, evaluated_mf)

    payload = _save_eval_payload(output_path, model, evaluated_eq, evaluated_mf)
    print("\nUpdated evaluation results with System C:", output_path)
    if payload.get("wilcoxon_c_vs_b"):
        wb = payload["wilcoxon_c_vs_b"]
        wa = payload["wilcoxon_c_vs_a"]
        print(f"C vs A ({wa['n_samples']}): Sys A={wa['mean_ffs_a_pct']}% | Sys C={wa['mean_ffs_b_pct']}% | p={wa['p_value']:.4e}")
        print(f"C vs B ({wb['n_samples']}): Sys B={wb['mean_ffs_a_pct']}% | Sys C={wb['mean_ffs_b_pct']}% | p={wb['p_value']:.4e}")


def run_context_control_ablation(
    companies: List[Dict[str, Any]],
    model: str,
    base_url: str = None,
    eval_path: str = "data/processed/nifty100_llm_eval.json",
    out_path: str = "data/processed/context_control_eval.json",
) -> None:
    """Objective 4 context-length control: matches RAG token length with unrelated company chunks."""
    target_syms = ["ABB", "ADANIENT", "GRASIM", "HDFCBANK", "ICICIBANK", "INFY", "M&M", "RELIANCE", "TCS", "TMPV"]
    comp_map = {c["symbol"]: c for c in companies}
    baseline_map: Dict[str, Any] = {}
    if os.path.exists(eval_path):
        with open(eval_path, "r", encoding="utf-8") as f:
            baseline_map = {r["symbol"]: r for r in json.load(f).get("results", [])}

    index = FinancialVectorIndex(persist_dir="data/processed/chroma_db", collection_name="thesis_verified_corpus")
    generator = DualSystemGenerator(vector_index=index, model=model, base_url=base_url)

    rows = []
    for idx_i, sym in enumerate(target_syms):
        comp = comp_map[sym]
        distractor = comp_map[target_syms[(idx_i + 5) % len(target_syms)]]
        s = comp["summary"]
        gt = {k: s.get(k) for k in ("ttm_revenue_cr", "ttm_net_profit_cr", "debt_to_equity", "promoter_holding_pct")}
        ctrl = generator.generate_distractor_control(comp, distractor)
        ev_ctrl = score_summary(gt, ctrl["text"])
        base = baseline_map.get(sym, {})
        rows.append(
            {
                "symbol": sym,
                "distractor_symbol": distractor["symbol"],
                "short_prompt_a_ffs": base.get("system_a", {}).get("ffs"),
                "matched_length_distractor_ffs": ev_ctrl["ffs"],
                "system_b_rag_ffs": base.get("system_b", {}).get("ffs"),
                "system_c_rag_ffs": base.get("system_c", {}).get("ffs"),
                "distractor_prompt_tokens": ctrl["prompt_tokens"],
                "distractor_latency_sec": ctrl["latency_sec"],
                "distractor_text": ctrl["text"],
                "distractor_details": ev_ctrl["details"],
            }
        )
        print(
            f"[CTRL {idx_i+1:02d}/10] {sym:<10} (noise={distractor['symbol']}) | "
            f"Short-A={rows[-1]['short_prompt_a_ffs']} | Distractor-Len-A={ev_ctrl['ffs']:.0%} | "
            f"B={rows[-1]['system_b_rag_ffs']} | C={rows[-1]['system_c_rag_ffs']}",
            flush=True,
        )

    mean_ctrl = round(sum(r["matched_length_distractor_ffs"] for r in rows) / len(rows) * 100.0, 2)
    mean_short_a = round(sum(r["short_prompt_a_ffs"] or 0.0 for r in rows) / len(rows) * 100.0, 2)
    mean_b = round(sum(r["system_b_rag_ffs"] or 0.0 for r in rows) / len(rows) * 100.0, 2)
    mean_c = round(sum(r["system_c_rag_ffs"] or 0.0 for r in rows) / len(rows) * 100.0, 2)
    summary = {
        "n_samples": len(rows),
        "mean_short_prompt_a_pct": mean_short_a,
        "mean_distractor_matched_len_pct": mean_ctrl,
        "mean_system_b_rag_pct": mean_b,
        "mean_system_c_crag_pct": mean_c,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"model": model, "summary": summary, "results": rows}, f, indent=2)
    print("\nSaved Objective 4 context-length control results:", summary)


def main() -> None:
    parser = argparse.ArgumentParser(description="NIFTY 100 + AMFI Mutual Funds RAG Evaluation")
    parser.add_argument("--scope", choices=["nifty50", "nifty100", "funds", "all"], default="all")
    parser.add_argument("--verify-index", action="store_true", help="Build and verify ChromaDB vector retrieval offline")
    parser.add_argument("--retrieval-benchmark", action="store_true", help="Run unfiltered Dense vs BM25 vs Hybrid retrieval benchmark")
    parser.add_argument("--live", action="store_true", help="Run live System A vs B comparison")
    parser.add_argument("--system-c-only", action="store_true", help="Add live System C (Citation + CRAG Repair) onto saved eval JSON")
    parser.add_argument("--context-control", action="store_true", help="Run 10-company Objective 4 matched-length distractor control")
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true", help="Resume from existing output JSON checkpoint")
    args = parser.parse_args()

    companies = load_verified_equities(args.scope if args.scope in ("nifty50", "nifty100") else "nifty100") if args.scope in ("nifty50", "nifty100", "all") else []
    funds = load_verified_funds() if args.scope in ("funds", "all") else []

    if args.verify_index or (not args.live and not args.system_c_only and not args.context_control and not args.retrieval_benchmark):
        verify_vector_retrieval(companies, funds)
    if args.retrieval_benchmark:
        idx = FinancialVectorIndex(persist_dir="data/processed/chroma_db", collection_name="thesis_verified_corpus")
        bench = benchmark_retrieval(idx, companies, funds)
        with open("data/processed/retrieval_benchmark.json", "w", encoding="utf-8") as f:
            json.dump(bench, f, indent=2)
        print("Saved unfiltered retrieval benchmark to data/processed/retrieval_benchmark.json")
    if args.live:
        run_live_evaluation(companies, funds, model=args.model, base_url=args.base_url, limit=args.limit, resume=args.resume)
    if args.system_c_only:
        run_system_c_upgrade(companies, funds, model=args.model, base_url=args.base_url, limit=args.limit)
    if args.context_control:
        run_context_control_ablation(companies, model=args.model, base_url=args.base_url)


if __name__ == "__main__":
    main()
