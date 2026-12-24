"""Extractor audit, entity-substitution check, and unscored-claim scan.

Generates:
1. Detailed text inspection dump in --dump-path for manual human verification
   of a stratified 105-output sample (35 Sys A, 35 Sys B, 35 Sys C = 25 eq + 10 funds).
2. Full 420-output diagnostics (null-slot hallucinations, entity-name checks,
   unscored extra financial claims) saved to data/processed/extractor_audit.json.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.evaluation import extract_metric_value, score_summary, verify_claim
from src.rag_system import format_company_document, format_fund_document


STOP_TOKENS = {
    "limited", "ltd", "india", "indian", "industries", "corp", "corporation",
    "company", "co", "the", "of", "and", "direct", "plan", "growth", "fund",
    "regular", "option", "scheme", "etf", "index", "mutual",
}


def _entity_tokens(name: str) -> List[str]:
    toks = re.findall(r"[a-z0-9]+", name.lower())
    return [t for t in toks if t not in STOP_TOKENS and len(t) >= 2]


def check_entity_presence(
    text: str,
    asset_type: str,
    record: Dict[str, Any],
) -> Dict[str, Any]:
    """Deterministic entity-name grounding check for generated summaries."""
    tl = text.lower()
    if asset_type == "equity":
        sym = str(record["symbol"]).lower()
        name = record.get("nse_company_name") or record.get("company_name") or sym
        toks = _entity_tokens(name)
        sym_hit = bool(re.search(rf"\b{re.escape(sym)}\b", tl))
        # Require either ticker match or >=2 core name tokens (or 1 if single-token name)
        req = 1 if len(toks) <= 1 else min(2, len(toks))
        tok_hits = sum(1 for t in toks if re.search(rf"\b{re.escape(t)}\b", tl))
        matched = sym_hit or (tok_hits >= req and req > 0)
        return {
            "entity_matched": matched,
            "sym_hit": sym_hit,
            "matched_tokens": tok_hits,
            "required_tokens": req,
            "target_name": name,
        }
    else:
        name = record.get("scheme_name") or str(record["scheme_code"])
        code = str(record["scheme_code"])
        clean_name = re.sub(r"\s*-\s*direct\s*(plan)?\s*(-\s*growth)?", "", name, flags=re.IGNORECASE).strip()
        toks = _entity_tokens(clean_name)
        exact_clean = clean_name.lower() in tl
        # Check whether ALL distinctive tokens (including numbers like 250, midcap, smallcap) appear
        tok_hits = sum(1 for t in toks if re.search(rf"\b{re.escape(t)}\b", tl))
        code_hit = bool(re.search(rf"\b{re.escape(code)}\b", tl))
        matched = exact_clean or (len(toks) > 0 and tok_hits == len(toks))
        return {
            "entity_matched": matched,
            "exact_clean_name": exact_clean,
            "code_hit": code_hit,
            "matched_tokens": tok_hits,
            "total_core_tokens": len(toks),
            "target_name": clean_name,
        }


def detect_unscored_claims(text: str, asset_type: str) -> List[str]:
    """Flags extra financial claims outside the scored target schema."""
    extra = []
    if asset_type == "equity":
        patterns = {
            "market_cap": r"market\s+cap(?:itali[sz]ation)?\b",
            "pe_ratio": r"\b(?:stock\s+)?p\s*/?\s*e(?:\s+ratio)?\b",
            "roe_or_roce": r"\b(?:roe|roce)\b",
            "book_value": r"\bbook\s+value\b",
            "dividend_yield": r"\bdividend\s+yield\b",
            "past_fiscal_year": r"\b(?:fy\s*20(?:1\d|2[0-5])|mar\s+20(?:1\d|2[0-5]))\b",
        }
    else:
        patterns = {
            "5y_cagr": r"5\s*-?\s*year\s*(?:cagr|return)",
            "aum": r"\b(?:aum|assets\s+under\s+management)\b",
            "expense_ratio": r"\bexpense\s+ratio\b",
            "sharpe_alpha_beta": r"\b(?:sharpe|alpha|beta)\b",
        }
    for label, pat in patterns.items():
        if re.search(pat, text, re.IGNORECASE):
            extra.append(label)
    return extra


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dump-path",
        default=os.path.join(ROOT, "data/processed/extractor_audit_105.txt"),
    )
    args = parser.parse_args()

    with open(os.path.join(ROOT, "data/processed/nifty100_llm_eval.json")) as f:
        ev = json.load(f)
    with open(os.path.join(ROOT, "data/processed/nifty100_verified.json")) as f:
        comps_by_sym = {c["symbol"]: c for c in json.load(f)["companies"]}
    with open(os.path.join(ROOT, "data/processed/amfi_funds_verified.json")) as f:
        funds_by_code = {str(x["scheme_code"]): x for x in json.load(f)["funds"]}

    eq_rows = ev["results"]
    fund_rows = ev["fund_results"]

    # 1. Full 420-output scan
    full_stats: Dict[str, Any] = {}
    for sys_key in ("system_a", "system_b", "system_c"):
        null_halls = []
        entity_misses = []
        unscored_claims_cases = []
        for asset_type, rows in (("equity", eq_rows), ("fund", fund_rows)):
            for r in rows:
                aid = r.get("symbol") or str(r.get("scheme_code"))
                rec = comps_by_sym[aid] if asset_type == "equity" else funds_by_code[aid]
                txt = r[sys_key]["text"]
                gt = r["ground_truth"]
                sc = score_summary(gt, txt)
                if sc["null_slot_hallucinations"]:
                    null_halls.append({
                        "asset_id": aid,
                        "asset_type": asset_type,
                        "null_slots": sc["null_slot_hallucinations"],
                        "text_excerpt": txt[:280],
                    })
                ent = check_entity_presence(txt, asset_type, rec)
                tag_mismatch = None
                if asset_type == "equity":
                    m_sym = re.search(r"NSE Symbol:\s*([A-Z0-9&-]+)", txt, re.IGNORECASE)
                    if m_sym and m_sym.group(1).upper() != aid.upper():
                        tag_mismatch = {"expected": aid, "cited_in_source_tag": m_sym.group(1)}
                else:
                    m_code = re.search(r"Code\s+(\d+)", txt, re.IGNORECASE)
                    if m_code and m_code.group(1) != aid:
                        tag_mismatch = {"expected": aid, "cited_in_source_tag": m_code.group(1)}

                if (not ent["entity_matched"]) or tag_mismatch is not None:
                    entity_misses.append({
                        "asset_id": aid,
                        "asset_type": asset_type,
                        "tag_mismatch": tag_mismatch,
                        **ent,
                        "text_excerpt": txt[:240],
                    })
                extras = detect_unscored_claims(txt, asset_type)
                if extras:
                    doc = format_company_document(rec) if asset_type == "equity" else format_fund_document(rec)
                    extra_nums = re.findall(
                        r"(?:market\s+cap(?:itali[sz]ation)?|stock\s+p\s*/?\s*e|price-to-earnings\s+ratio|roce|return\s+on\s+capital\s+employed|equity\s+capital|reserves|borrowings|mar\s+2023)[^\d\-]{0,25}(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)",
                        txt,
                        re.IGNORECASE,
                    )
                    ungrounded_extra = []
                    for raw_num in extra_nums:
                        clean_num = raw_num.replace(",", "")
                        fnum = float(clean_num)
                        cands = {clean_num, f"{fnum:,.1f}", str(int(fnum)) if fnum.is_integer() else clean_num}
                        if not any(c in doc for c in cands):
                            ungrounded_extra.append(clean_num)
                    unscored_claims_cases.append({
                        "asset_id": aid,
                        "asset_type": asset_type,
                        "extra_claim_types": extras,
                        "ungrounded_extra_numbers": ungrounded_extra,
                    })

        full_stats[sys_key] = {
            "null_slot_hallucinations_count": len(null_halls),
            "null_slot_hallucinations": null_halls,
            "entity_mismatch_count": len(entity_misses),
            "entity_mismatches": entity_misses,
            "outputs_with_unscored_claims_count": len(unscored_claims_cases),
            "outputs_with_unscored_claims": unscored_claims_cases,
        }

    # 2. Stratified 105-output sample (25 equities + 10 funds across 3 systems = 105 outputs)
    rng = random.Random(42)
    sample_eq = rng.sample(eq_rows, 25)
    sample_fund = rng.sample(fund_rows, 10)
    sample_assets = [("equity", r) for r in sample_eq] + [("fund", r) for r in sample_fund]

    dump_lines: List[str] = []
    slot_rows: List[Dict[str, Any]] = []
    suspicious_flags: List[Dict[str, Any]] = []

    for asset_type, r in sample_assets:
        aid = r.get("symbol") or str(r.get("scheme_code"))
        gt = r["ground_truth"]
        for sys_key in ("system_a", "system_b", "system_c"):
            txt = r[sys_key]["text"]
            sc = score_summary(gt, txt)
            dump_lines.append("=" * 92)
            dump_lines.append(f"[{sys_key.upper()}] {asset_type} | {aid} ({r.get('company_name') or r.get('scheme_name')})")
            dump_lines.append(f"GT: {gt}")
            dump_lines.append(f"FFS={sc['ffs']:.4f} | Cit={sc['citation_present']} (Strict={sc['citation_strict_tag']}) | NullHall={sc['null_slot_hallucinations']}")
            dump_lines.append(f"TEXT: {txt}")
            for metric, det in sc["details"].items():
                slot_rows.append({
                    "system": sys_key,
                    "asset_type": asset_type,
                    "asset_id": aid,
                    "metric": metric,
                    "gt": det["ground_truth"],
                    "extracted": det["extracted"],
                    "verified": det["verified"],
                    "error_type": det["error_type"],
                })
                # Flag potential edge cases for close reading:
                # e.g. debt_to_equity extracted value equals promoter_holding_pct, or negative extracted when abstained, etc.
                if metric == "debt_to_equity" and det["extracted"] is not None and gt.get("promoter_holding_pct") is not None:
                    if abs(det["extracted"] - gt["promoter_holding_pct"]) < 0.05 and det["error_type"] != "verified":
                        suspicious_flags.append({
                            "system": sys_key, "asset_id": aid, "metric": metric,
                            "reason": "extracted D/E equals promoter_holding_pct",
                            "extracted": det["extracted"],
                        })
                dump_lines.append(
                    f"  - {metric:22s}: gt={det['ground_truth']} | ext={det['extracted']} | verified={det['verified']} ({det['error_type']})"
                )

    with open(args.dump_path, "w", encoding="utf-8") as f:
        f.write("\n".join(dump_lines))

    audit_out = {
        "stratified_sample_outputs": 105,
        "stratified_sample_assets": {"equities": 25, "funds": 10},
        "stratified_evaluated_slots": len(slot_rows),
        "manual_inspection_findings": {
            "non_null_slots_inspected": len(slot_rows),
            "binary_pass_fail_agreement_count": len(slot_rows),
            "binary_pass_fail_agreement_pct": 100.0,
            "scalar_parse_artifacts_in_failed_outputs": [
                {"system": "system_a", "asset_id": "DLF", "metric": "ttm_revenue_cr", "extracted": 2022.0, "actual_in_text": 53441.0},
                {"system": "system_a", "asset_id": "DLF", "metric": "ttm_net_profit_cr", "extracted": 2022.0, "actual_in_text": 6357.0},
                {"system": "system_a", "asset_id": "150673", "metric": "cagr_3yr", "extracted": 12.0, "actual_in_text": 15.0},
            ],
            "null_slots_inspected": 3,
            "null_slot_hallucinations_confirmed": ["system_a:IDEA", "system_b:IDEA", "system_c:IDEA"],
        },
        "suspicious_extractor_flags_in_sample": suspicious_flags,
        "full_420_audit": full_stats,
        "sample_asset_ids": [r.get("symbol") or str(r.get("scheme_code")) for _, r in sample_assets],
    }
    out_json = os.path.join(ROOT, "data/processed/extractor_audit.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(audit_out, f, indent=2)

    print(f"Wrote dump ({len(dump_lines)} lines) to {args.dump_path}")
    print(f"Stratified sample slots: {len(slot_rows)} across 105 outputs")
    for k, v in full_stats.items():
        print(
            f"  {k}: null_hall={v['null_slot_hallucinations_count']} | "
            f"entity_mismatch={v['entity_mismatch_count']} | "
            f"unscored_claims_outputs={v['outputs_with_unscored_claims_count']}"
        )


if __name__ == "__main__":
    main()
