"""
Top-5 Indian Blue-Chip Ground-Truth Inspection & Live Dual-System Runner.
Reads live-verified financials for TCS, RELIANCE, INFY, TATASTEEL, and HINDUNILVR
directly from `data/processed/nifty100_verified.json` (zero hardcoded financial figures).
"""

import argparse
import json
import os
from typing import Dict, Any, List
import pandas as pd

from src.evaluation import score_summary
from src.rag_system import DualSystemGenerator, FinancialVectorIndex, format_company_document


TOP5_SYMBOLS = ["TCS", "RELIANCE", "INFY", "TATASTEEL", "HINDUNILVR"]


def load_top5(json_path: str = "data/processed/nifty100_verified.json") -> List[Dict[str, Any]]:
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Missing {json_path}. Run `python -m src.fetch_nifty100` first.")
    with open(json_path, "r", encoding="utf-8") as f:
        companies = json.load(f)["companies"]
    by_sym = {c["symbol"]: c for c in companies}
    return [by_sym[s] for s in TOP5_SYMBOLS if s in by_sym]


def main() -> None:
    parser = argparse.ArgumentParser(description="Top 5 Indian Blue-Chip Verified Financials & Live Evaluation")
    parser.add_argument("--live", action="store_true", help="Run live LLM comparison (requires OPENAI_API_KEY)")
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--base-url", default=None)
    args = parser.parse_args()

    top5 = load_top5()
    rows = []
    for c in top5:
        s = c["summary"]
        rows.append(
            {
                "Symbol": c["symbol"],
                "Scope": c["statement_scope"],
                "TTM_Revenue_Cr": s["ttm_revenue_cr"],
                "TTM_PAT_Cr": s["ttm_net_profit_cr"],
                "D/E": s["debt_to_equity"],
                "Promoter_%": s["promoter_holding_pct"],
                "Stock_PE": c["top_ratios"]["stock_pe"],
            }
        )

    print("=" * 85)
    print("TOP 5 NIFTY COMPANIES — LIVE VERIFIED SCREENER.IN GROUND TRUTH")
    print("=" * 85)
    print(pd.DataFrame(rows).to_string(index=False))

    if not args.live:
        print("\n[INFO] Ground-truth retrieval context preview (TCS):")
        print(format_company_document(top5[0]))
        print("\nTo run live Prompt-Only vs RAG LLM evaluation, set OPENAI_API_KEY and pass `--live`.")
        return

    index = FinancialVectorIndex(persist_dir="data/processed/chroma_db", collection_name="nifty100_verified")
    index.index_companies(top5)
    generator = DualSystemGenerator(vector_index=index, model=args.model, base_url=args.base_url)

    for comp in top5:
        s = comp["summary"]
        gt = {
            "ttm_revenue_cr": s["ttm_revenue_cr"],
            "ttm_net_profit_cr": s["ttm_net_profit_cr"],
            "debt_to_equity": s["debt_to_equity"],
            "promoter_holding_pct": s["promoter_holding_pct"],
        }
        gen = generator.generate_pair(comp)
        ev_a = score_summary(gt, gen["system_a_prompt"])
        ev_b = score_summary(gt, gen["system_b_rag"])
        print(f"\n[{comp['symbol']}] Sys A FFS={ev_a['ffs']:.1%} (err={ev_a['mean_error_pct']}%) | Sys B FFS={ev_b['ffs']:.1%} (err={ev_b['mean_error_pct']}%)")


if __name__ == "__main__":
    main()
