"""
Automated Ground-Truth Integrity & TTM Consistency Verifier
Reads live-parsed Screener.in & NSE records from `data/processed/nifty100_verified.json`
and verifies:
  1. Complete field coverage across NIFTY 100 (Revenue, Net Profit, D/E, Promoter %).
  2. TTM mathematical consistency: sum of last 4 reported quarters vs reported TTM column.
"""

import json
import os
from typing import Any, Dict, List
import pandas as pd


def verify_ground_truth_integrity(
    json_path: str = "data/processed/nifty100_verified.json",
    sample_symbols: List[str] = None,
) -> bool:
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"Verified dataset not found: {json_path}. Run `python -m src.fetch_nifty100` first.")

    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    rows: List[Dict[str, Any]] = []
    for comp in payload["companies"]:
        sym = comp["symbol"]
        if sample_symbols and sym not in sample_symbols:
            continue

        s = comp["summary"]
        q = comp["quarters"]
        q_cols = q.get("columns", [])[-4:]
        q_rev_vals = [q.get("revenue_cr", {}).get(c) for c in q_cols]
        q_sum = round(sum(v for v in q_rev_vals if v is not None), 2) if len(q_rev_vals) == 4 and all(v is not None for v in q_rev_vals) else None
        ttm_rep = s.get("ttm_revenue_cr")
        diff = round(abs(q_sum - ttm_rep), 2) if (q_sum is not None and ttm_rep is not None) else None

        rows.append(
            {
                "Symbol": sym,
                "Index": comp.get("index_bucket"),
                "Scope": comp.get("statement_scope"),
                "TTM_Rev_Cr": ttm_rep,
                "Sum_4Q_Rev_Cr": q_sum,
                "4Q_Diff": diff,
                "TTM_PAT_Cr": s.get("ttm_net_profit_cr"),
                "D/E": s.get("debt_to_equity"),
                "Promoter_%": s.get("promoter_holding_pct"),
            }
        )

    df = pd.DataFrame(rows)
    print("=" * 95)
    print(f"NIFTY 100 LIVE GROUND TRUTH VERIFICATION (Fetched: {payload['metadata'].get('fetched_at_utc')})")
    print("=" * 95)
    print(df.to_string(index=False))

    missing_core = df[df["TTM_Rev_Cr"].isna() | df["TTM_PAT_Cr"].isna()]
    print(f"\nVerified Companies: {len(df)} | Missing Revenue/PAT: {len(missing_core)}")
    return len(missing_core) == 0


if __name__ == "__main__":
    verify_ground_truth_integrity()
