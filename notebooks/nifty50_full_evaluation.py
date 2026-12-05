"""
NIFTY 50 Verified Corpus Summary & Evaluation Entrypoint.

Replaces the earlier np.random prototype with live-verified NSE + Screener.in
data (`data/processed/nifty50_verified.json`) and real ChromaDB/LLM execution
via `notebooks.run_nifty100_eval`.
"""

import argparse
import json
import os
import pandas as pd

from notebooks.run_nifty100_eval import load_verified_equities, run_live_evaluation, verify_vector_retrieval


def summarize_nifty50_corpus(json_path: str = "data/processed/nifty50_verified.json") -> None:
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Missing {json_path}. Run `python -m src.fetch_nifty100` first.")

    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    companies = payload["companies"]
    df = pd.DataFrame(
        [
            {
                "Symbol": c["symbol"],
                "Industry": c.get("industry"),
                "Scope": c.get("statement_scope"),
                "TTM_Rev_Cr": c["summary"].get("ttm_revenue_cr"),
                "TTM_PAT_Cr": c["summary"].get("ttm_net_profit_cr"),
                "D/E": c["summary"].get("debt_to_equity"),
                "Promoter_%": c["summary"].get("promoter_holding_pct"),
            }
            for c in companies
        ]
    )

    print("=" * 85)
    print(f"NIFTY 50 VERIFIED CORPUS SUMMARY (Fetched: {payload['metadata'].get('fetched_at_utc')})")
    print("=" * 85)
    print(df.groupby("Industry")[["TTM_Rev_Cr", "TTM_PAT_Cr"]].agg(["count", "mean"]).round(1).to_string())
    print("\nTotal verified NIFTY 50 companies:", len(df))


def main() -> None:
    parser = argparse.ArgumentParser(description="NIFTY 50 Verified Benchmark Runner")
    parser.add_argument("--live", action="store_true", help="Run live LLM comparison (requires OPENAI_API_KEY)")
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--base-url", default=None)
    args = parser.parse_args()

    summarize_nifty50_corpus()
    companies = load_verified_equities("nifty50")
    verify_vector_retrieval(companies, funds=[])
    if args.live:
        run_live_evaluation(companies, funds=[], model=args.model, base_url=args.base_url, output_path="data/processed/nifty50_llm_eval.json")


if __name__ == "__main__":
    main()
