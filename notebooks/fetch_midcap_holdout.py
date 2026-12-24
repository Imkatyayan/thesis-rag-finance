"""Fetches a strictly out-of-sample holdout cohort:
- 25 NIFTY Midcap 150 equities (disjoint from NIFTY 100) via ScreenerParser
- 10 Direct Plan - Growth mutual funds (disjoint from amfi_funds_verified.json)
Saves to data/processed/midcap_holdout_verified.json without modifying baseline datasets.
"""
from __future__ import annotations

import csv
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.data_pipeline import ScreenerParser
from src.fetch_amfi_funds import compute_cagr, find_nav_on_or_before, parse_mf_date


def fetch_midcap_25(existing_syms: set[str]) -> List[Dict[str, Any]]:
    csv_path = os.path.join(ROOT, "data/raw/indices/ind_niftymidcap150list.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    if not os.path.exists(csv_path):
        url = "https://www.niftyindices.com/IndexConstituent/ind_niftymidcap150list.csv"
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        resp.raise_for_status()
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write(resp.text)

    with open(csv_path, "r", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["Symbol"].strip() not in existing_syms]

    rng = random.Random(2026)
    rng.shuffle(rows)

    sess = requests.Session()
    collected: List[Dict[str, Any]] = []
    cache_dir = os.path.join(ROOT, "data/raw/holdout_screener")
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for row in rows:
        if len(collected) >= 25:
            break
        sym = row["Symbol"].strip()
        try:
            parsed = ScreenerParser.fetch_and_parse(
                symbol=sym,
                cache_dir=cache_dir,
                delay_sec=1.2,
                session=sess,
            )
            s = parsed["summary"]
            if s["ttm_revenue_cr"] is None or s["ttm_net_profit_cr"] is None:
                continue
            parsed["nse_company_name"] = row["Company Name"].strip()
            parsed["industry"] = row["Industry"].strip()
            parsed["isin"] = row["ISIN Code"].strip()
            parsed["index_bucket"] = "NIFTY Midcap 150 (Holdout)"
            parsed["fetched_at_utc"] = fetched_at
            collected.append(parsed)
            print(
                f"[EQ {len(collected):02d}/25] {sym:<14} | Rev={s['ttm_revenue_cr']} | "
                f"PAT={s['ttm_net_profit_cr']} | D/E={s['debt_to_equity']} | Prom={s['promoter_holding_pct']}%"
            )
        except Exception as exc:
            print(f"[SKIP {sym}] {exc}")
    return collected


def _parse_mf_payload(code: str, raw: Dict[str, Any]) -> Dict[str, Any] | None:
    meta = raw.get("meta", {})
    sname = meta.get("scheme_name", "")
    sl = sname.lower()
    if "direct" not in sl or "growth" not in sl:
        return None
    if any(bad in sl for bad in ("idcw", "dividend", "segregated", "bonus", "payout")):
        return None
    parsed_rows = []
    for entry in raw.get("data", []):
        try:
            parsed_rows.append((parse_mf_date(entry["date"]), float(entry["nav"])))
        except Exception:
            continue
    if len(parsed_rows) < 250:
        return None
    parsed_rows.sort(key=lambda x: x[0], reverse=True)
    ldt, lnav = parsed_rows[0]
    if ldt.year < 2026:
        return None
    p1 = find_nav_on_or_before(parsed_rows, ldt - timedelta(days=365))
    p3 = find_nav_on_or_before(parsed_rows, ldt - timedelta(days=365 * 3))
    if not p1 or not p3:
        return None
    c1 = compute_cagr(ldt, lnav, p1[0], p1[1])
    c3 = compute_cagr(ldt, lnav, p3[0], p3[1])
    if c1 is None or c3 is None:
        return None
    return {
        "scheme_code": str(code),
        "scheme_name": sname,
        "fund_house": meta.get("fund_house", ""),
        "scheme_category": meta.get("scheme_category", ""),
        "strategy_bucket": "Passive Index" if "index" in sname.lower() else "Active Equity",
        "isin_growth": meta.get("isin_growth"),
        "latest_nav": round(lnav, 4),
        "latest_nav_date": ldt.strftime("%Y-%m-%d"),
        "cagr_1yr_pct": round(c1, 2),
        "cagr_3yr_pct": round(c3, 2),
        "expense_ratio_pct": None,
        "exit_load": None,
        "source_url": f"https://api.mfapi.in/mf/{code}",
    }


def fetch_holdout_funds_10(existing_codes: set[str]) -> List[Dict[str, Any]]:
    collected: List[Dict[str, Any]] = []
    seen = set(existing_codes)

    # 1. Start with unused cached eligible files in data/raw/funds
    raw_dir = os.path.join(ROOT, "data/raw/funds")
    if os.path.isdir(raw_dir):
        for fn in sorted(os.listdir(raw_dir)):
            if not fn.endswith(".json"):
                continue
            code = fn.replace("mfapi_", "").replace(".json", "")
            if code in seen:
                continue
            try:
                raw = json.load(open(os.path.join(raw_dir, fn)))
                item = _parse_mf_payload(code, raw)
                if item:
                    collected.append(item)
                    seen.add(code)
                    print(f"[MF {len(collected):02d}/10 cached] {code} | {item['scheme_name'][:55]} | 1Y={item['summary']['cagr_1yr_pct']}%")
            except Exception:
                continue

    # 2. Fetch remaining from api.mfapi.in into data/raw/holdout_funds
    holdout_cache = os.path.join(ROOT, "data/raw/holdout_funds")
    os.makedirs(holdout_cache, exist_ok=True)
    sess = requests.Session()
    for q in ["Midcap Direct Growth", "Flexi Cap Direct Growth", "ELSS Direct Growth", "Large Midcap Direct Growth"]:
        if len(collected) >= 10:
            break
        resp = sess.get("https://api.mfapi.in/mf/search", params={"q": q}, timeout=15)
        if resp.status_code != 200:
            continue
        for row in resp.json():
            if len(collected) >= 10:
                break
            code = str(row.get("schemeCode", ""))
            sname = row.get("schemeName", "").lower()
            if not code or code in seen or "direct" not in sname or "growth" not in sname:
                continue
            cache_p = os.path.join(holdout_cache, f"mfapi_{code}.json")
            if os.path.exists(cache_p):
                raw = json.load(open(cache_p))
            else:
                r2 = sess.get(f"https://api.mfapi.in/mf/{code}", timeout=15)
                if r2.status_code != 200:
                    continue
                raw = r2.json()
                with open(cache_p, "w", encoding="utf-8") as f:
                    json.dump(raw, f)
            item = _parse_mf_payload(code, raw)
            if item:
                collected.append(item)
                seen.add(code)
                print(f"[MF {len(collected):02d}/10 live  ] {code} | {item['scheme_name'][:55]} | 1Y={item['summary']['cagr_1yr_pct']}%")
    return collected[:10]


def main() -> None:
    with open(os.path.join(ROOT, "data/processed/nifty100_verified.json")) as f:
        n100_syms = {c["symbol"] for c in json.load(f)["companies"]}
    with open(os.path.join(ROOT, "data/processed/amfi_funds_verified.json")) as f:
        amfi_codes = {str(x["scheme_code"]) for x in json.load(f)["funds"]}

    companies = fetch_midcap_25(n100_syms)
    funds = fetch_holdout_funds_10(amfi_codes)

    out_path = os.path.join(ROOT, "data/processed/midcap_holdout_verified.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "metadata": {
                    "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "equity_universe": "NIFTY Midcap 150 (strictly disjoint from NIFTY 100)",
                    "total_equities": len(companies),
                    "total_funds": len(funds),
                },
                "companies": companies,
                "funds": funds,
            },
            f,
            indent=2,
        )
    print(f"Saved {len(companies)} equities + {len(funds)} funds to {out_path}")


if __name__ == "__main__":
    main()
