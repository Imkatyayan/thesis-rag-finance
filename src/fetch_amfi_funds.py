"""
Fetches live Indian Mutual Fund NAVs and computes exact 1-Year and 3-Year CAGRs
from official AMFI-sourced historical time series via api.mfapi.in.
"""

import json
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
import requests


SEARCH_QUERIES = [
    "Nifty 50 Index Direct Growth",
    "Nifty Next 50 Index Direct Growth",
    "Sensex Index Direct Growth",
    "Nifty Midcap 150 Index Direct Growth",
    "Nifty Smallcap 250 Index Direct Growth",
    "Nifty 100 Index Direct Growth",
    "Large Cap Direct Plan Growth",
    "Flexi Cap Direct Growth",
    "Bluechip Direct Growth",
    "Nifty 50 Direct Growth",
]

EXCLUDED_GLOBAL_KEYWORDS = ("us ", "s&p 500", "nasdaq", "world", "global", "overseas", "taiwan", "china", "europe", "brazil", "japan")


def parse_mf_date(date_str: str) -> datetime:
    return datetime.strptime(date_str, "%d-%m-%Y")


def find_nav_on_or_before(
    nav_rows: List[Tuple[datetime, float]],
    target_date: datetime,
    max_gap_days: int = 15,
) -> Optional[Tuple[datetime, float]]:
    """Finds the closest historical NAV entry on or before target_date."""
    best = None
    for dt, val in nav_rows:
        if dt <= target_date:
            best = (dt, val)
            break
    if best and (target_date - best[0]).days <= max_gap_days:
        return best
    return None


def compute_cagr(
    latest_dt: datetime,
    latest_nav: float,
    past_dt: datetime,
    past_nav: float,
) -> Optional[float]:
    days = (latest_dt - past_dt).days
    if days <= 0 or past_nav <= 0 or latest_nav <= 0:
        return None
    years = days / 365.25
    return round(((latest_nav / past_nav) ** (1.0 / years) - 1.0) * 100.0, 2)


def main(target_count: int = 45) -> None:
    os.makedirs("data/raw/funds", exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    candidates: Dict[int, str] = {}
    for q in SEARCH_QUERIES:
        resp = session.get("https://api.mfapi.in/mf/search", params={"q": q}, timeout=15)
        if resp.status_code != 200:
            continue
        for item in resp.json():
            name = item.get("schemeName", "")
            code = int(item["schemeCode"])
            low = name.lower()
            # Keep Indian Direct Growth open-ended schemes (strictly exclude global/dividend/IDCW)
            is_global = any(tok in low for tok in EXCLUDED_GLOBAL_KEYWORDS)
            if not is_global and "direct" in low and "growth" in low and "idcw" not in low and "dividend" not in low and "segregated" not in low:
                candidates[code] = name
        time.sleep(0.3)

    print(f"Found {len(candidates)} candidate Direct Growth schemes; fetching NAV histories...")
    verified_funds: List[Dict[str, Any]] = []
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for code, _ in candidates.items():
        if len(verified_funds) >= target_count:
            break
        cache_path = os.path.join("data/raw/funds", f"mfapi_{code}.json")
        raw_json = None
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                raw_json = json.load(f)
        else:
            time.sleep(0.35)
            resp = session.get(f"https://api.mfapi.in/mf/{code}", timeout=20)
            if resp.status_code == 200:
                raw_json = resp.json()
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(raw_json, f)

        if not raw_json or not raw_json.get("data"):
            continue

        meta = raw_json.get("meta", {})
        parsed_rows: List[Tuple[datetime, float]] = []
        for entry in raw_json["data"]:
            try:
                parsed_rows.append((parse_mf_date(entry["date"]), float(entry["nav"])))
            except (KeyError, ValueError):
                continue

        if len(parsed_rows) < 250:
            continue

        parsed_rows.sort(key=lambda x: x[0], reverse=True)
        latest_dt, latest_nav = parsed_rows[0]
        # Require active schemes updated within 2026
        if latest_dt.year < 2026:
            continue

        pt_1y = find_nav_on_or_before(parsed_rows, latest_dt - timedelta(days=365))
        pt_3y = find_nav_on_or_before(parsed_rows, latest_dt - timedelta(days=365 * 3))
        if not pt_1y or not pt_3y:
            continue

        cagr_1y = compute_cagr(latest_dt, latest_nav, pt_1y[0], pt_1y[1])
        cagr_3y = compute_cagr(latest_dt, latest_nav, pt_3y[0], pt_3y[1])
        if cagr_1y is None or cagr_3y is None:
            continue

        scheme_name = meta.get("scheme_name", "")
        is_passive = "index" in scheme_name.lower() or "index" in (meta.get("scheme_category") or "").lower()
        record = {
            "scheme_code": str(code),
            "scheme_name": scheme_name,
            "fund_house": meta.get("fund_house"),
            "scheme_category": meta.get("scheme_category"),
            "strategy_bucket": "Passive Index Fund" if is_passive else "Active Equity Fund",
            "isin_growth": meta.get("isin_growth"),
            "latest_nav": round(latest_nav, 4),
            "latest_nav_date": latest_dt.strftime("%Y-%m-%d"),
            "cagr_1yr_pct": cagr_1y,
            "cagr_3yr_pct": cagr_3y,
            "expense_ratio_pct": None,  # Populated when AMC PDF factsheet is parsed via AMFIParser
            "exit_load": None,          # Populated when AMC PDF factsheet is parsed via AMFIParser
            "fetched_at_utc": fetched_at,
        }
        verified_funds.append(record)
        print(
            f"[{len(verified_funds):02d}/{target_count}] {code} | {record['strategy_bucket']:<18} | "
            f"NAV={record['latest_nav']} ({record['latest_nav_date']}) | "
            f"1Y={cagr_1y}% | 3Y={cagr_3y}% | {scheme_name[:45]}"
        )

    out_path = "data/processed/amfi_funds_verified.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "metadata": {
                    "fetched_at_utc": fetched_at,
                    "source": "https://api.mfapi.in/ (AMFI-sourced NAV history)",
                    "total_funds": len(verified_funds),
                    "passive_count": sum(1 for x in verified_funds if x["strategy_bucket"] == "Passive Index Fund"),
                    "active_count": sum(1 for x in verified_funds if x["strategy_bucket"] == "Active Equity Fund"),
                },
                "funds": verified_funds,
            },
            f,
            indent=2,
        )

    print("\n" + "=" * 75)
    print(f"AMFI Mutual Fund Fetch Complete: {len(verified_funds)} schemes verified.")
    print(f"Saved: {out_path}")
    print("=" * 75)


if __name__ == "__main__":
    main()
