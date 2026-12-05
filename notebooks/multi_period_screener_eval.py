"""
Multi-Period Screener.in Verification Viewer (Annual P&L, TTM, and Last 4-5 Quarters)
Reads directly from `data/processed/nifty100_verified.json` so all tables stay 100% live-synced.
"""

import argparse
import json
import os
import pandas as pd


def display_multi_period_summary(
    symbols: list = None,
    json_path: str = "data/processed/nifty100_verified.json",
) -> None:
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Missing {json_path}. Run `python -m src.fetch_nifty100` first.")

    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    targets = set(symbols) if symbols else {"TCS", "RELIANCE", "INFY", "TATASTEEL", "HINDUNILVR"}
    print("=" * 92)
    print(f"MULTI-PERIOD SCREENER.IN MATRIX (Fetched: {payload['metadata'].get('fetched_at_utc')})")
    print("=" * 92)

    for comp in payload["companies"]:
        if comp["symbol"] not in targets:
            continue

        print(f"\n[{comp['symbol']}] {comp.get('nse_company_name')} ({comp.get('statement_scope')} | {comp.get('index_bucket')})")
        ann = comp.get("annual_pl", {})
        if ann.get("columns"):
            ann_df = pd.DataFrame(
                {
                    "Revenue (Cr)": ann.get("revenue_cr", {}),
                    "Operating Profit (Cr)": ann.get("operating_profit_cr", {}),
                    "Net Profit (Cr)": ann.get("net_profit_cr", {}),
                    "EPS (INR)": ann.get("eps_inr", {}),
                }
            )
            print("  [Annual P&L & TTM]")
            print("  " + ann_df.to_string().replace("\n", "\n  "))

        q = comp.get("quarters", {})
        if q.get("columns"):
            q_df = pd.DataFrame(
                {
                    "Revenue (Cr)": q.get("revenue_cr", {}),
                    "Operating Profit (Cr)": q.get("operating_profit_cr", {}),
                    "Net Profit (Cr)": q.get("net_profit_cr", {}),
                    "EPS (INR)": q.get("eps_inr", {}),
                }
            )
            print("\n  [Recent Quarters]")
            print("  " + q_df.to_string().replace("\n", "\n  "))
        print("-" * 92)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Display multi-period Screener.in tables")
    parser.add_argument("--symbols", nargs="*", help="Optional NSE tickers (defaults to top 5)")
    args = parser.parse_args()
    display_multi_period_summary(symbols=args.symbols)
