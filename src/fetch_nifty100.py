"""Fetches and verifies live financial statements for all NIFTY 100 constituents."""

import csv
import json
import os
from datetime import datetime, timezone
from typing import Set
import requests

from src.data_pipeline import ScreenerParser


def load_index_csv(path: str) -> list:
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> None:
    nifty50_path = "data/raw/indices/ind_nifty50list.csv"
    nifty100_path = "data/raw/indices/ind_nifty100list.csv"

    nifty50_rows = load_index_csv(nifty50_path)
    nifty100_rows = load_index_csv(nifty100_path)
    nifty50_symbols: Set[str] = {r["Symbol"].strip() for r in nifty50_rows}

    os.makedirs("data/processed", exist_ok=True)
    session = requests.Session()

    verified_100 = []
    failures = []
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    print(f"Fetching verified Screener.in financials for {len(nifty100_rows)} NIFTY 100 companies...")
    for idx, row in enumerate(nifty100_rows, start=1):
        sym = row["Symbol"].strip()
        try:
            parsed = ScreenerParser.fetch_and_parse(
                symbol=sym,
                cache_dir="data/raw/screener",
                delay_sec=1.8,
                session=session,
            )
            parsed["nse_company_name"] = row["Company Name"].strip()
            parsed["industry"] = row["Industry"].strip()
            parsed["isin"] = row["ISIN Code"].strip()
            parsed["is_nifty50"] = sym in nifty50_symbols
            parsed["index_bucket"] = "NIFTY 50" if sym in nifty50_symbols else "NIFTY Next 50"
            parsed["fetched_at_utc"] = fetched_at
            verified_100.append(parsed)
            s = parsed["summary"]
            print(
                f"[{idx:03d}/{len(nifty100_rows)}] {sym:<12} ({parsed['statement_scope']:<12}) | "
                f"Rev={s['ttm_revenue_cr']} | PAT={s['ttm_net_profit_cr']} | "
                f"D/E={s['debt_to_equity']} | Prom={s['promoter_holding_pct']}%"
            )
        except Exception as exc:
            failures.append({"symbol": sym, "error": str(exc)})
            print(f"[{idx:03d}/{len(nifty100_rows)}] FAILED {sym}: {exc}")

    nifty50_verified = [c for c in verified_100 if c["is_nifty50"]]

    with open("data/processed/nifty100_verified.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "metadata": {
                    "fetched_at_utc": fetched_at,
                    "source_indices": [nifty50_path, nifty100_path],
                    "financial_source": "https://www.screener.in/",
                    "total_nifty100": len(verified_100),
                    "total_nifty50": len(nifty50_verified),
                    "failures": failures,
                },
                "companies": verified_100,
            },
            f,
            indent=2,
        )

    with open("data/processed/nifty50_verified.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "metadata": {
                    "fetched_at_utc": fetched_at,
                    "source_index": nifty50_path,
                    "financial_source": "https://www.screener.in/",
                    "total_companies": len(nifty50_verified),
                },
                "companies": nifty50_verified,
            },
            f,
            indent=2,
        )

    print("\n" + "=" * 75)
    print(f"NIFTY 100 Fetch Complete: {len(verified_100)}/{len(nifty100_rows)} verified; Failures: {len(failures)}")
    if failures:
        print("Failed symbols:", failures)
    print("Saved: data/processed/nifty100_verified.json")
    print("Saved: data/processed/nifty50_verified.json")
    print("=" * 75)


if __name__ == "__main__":
    main()
