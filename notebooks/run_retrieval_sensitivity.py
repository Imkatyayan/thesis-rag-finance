"""Retrieval sensitivity, query-regime ablation, and entity-linker baseline audit.

Saves results to data/processed/retrieval_sensitivity.json without modifying
existing evaluation JSON artifacts or ChromaDB state.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.rag_system import FinancialVectorIndex, _tokenize


GENERIC_QUERY_TERMS = {
    "financial",
    "summary",
    "ttm",
    "revenue",
    "sales",
    "net",
    "profit",
    "debt",
    "equity",
    "promoter",
    "holding",
    "latest",
    "nav",
    "year",
    "1y",
    "3y",
    "cagr",
    "returns",
    "of",
    "for",
    "and",
    "the",
    "ltd",
    "limited",
    "direct",
    "plan",
    "growth",
    "fund",
}


def _strip_equity_suffix(name: str) -> str:
    cleaned = re.sub(r"\b(limited|ltd\.?|india|corp\.?|corporation)\b", "", name, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" ,.-") or name


def _strip_fund_suffix(name: str) -> str:
    cleaned = re.sub(r"\s*-\s*direct\s*(plan)?\s*(-\s*growth|\(g\)|growth)?", "", name, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bdirect\s+plan\s+growth\b", "", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" ,.-") or name


def _canonical_queries(companies: List[Dict[str, Any]], funds: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    out = []
    for c in companies:
        name = c.get("nse_company_name") or c.get("company_name") or c["symbol"]
        out.append({
            "asset_type": "equity",
            "target_id": str(c["symbol"]),
            "name": name,
            "query": f"financial summary TTM revenue net profit debt equity {name}",
        })
    for f in funds:
        name = f.get("scheme_name") or str(f["scheme_code"])
        out.append({
            "asset_type": "fund",
            "target_id": str(f["scheme_code"]),
            "name": name,
            "query": f"latest NAV 1 year 3 year CAGR returns {name}",
        })
    return out


def _noisy_investor_queries(companies: List[Dict[str, Any]], funds: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    out = []
    for c in companies:
        base = c.get("company_name") or c.get("nse_company_name") or c["symbol"]
        short_name = _strip_equity_suffix(base)
        out.append({
            "asset_type": "equity",
            "target_id": str(c["symbol"]),
            "name": base,
            "query": f"what is TTM revenue profit debt and promoter stake of {short_name}",
        })
    for f in funds:
        base = f.get("scheme_name") or str(f["scheme_code"])
        short_name = _strip_fund_suffix(base)
        out.append({
            "asset_type": "fund",
            "target_id": str(f["scheme_code"]),
            "name": base,
            "query": f"latest NAV 1Y 3Y returns for {short_name}",
        })
    return out


def _eval_cached_hybrid(
    cached_items: List[Dict[str, Any]],
    pool: int,
    rrf_k: int,
    header_weight: float,
) -> Dict[str, Any]:
    r1_hits = 0
    r3_hits = 0
    rr_sum = 0.0
    misses: List[str] = []
    top_rrf_scores: List[float] = []
    top_bonus_scores: List[float] = []

    for item in cached_items:
        dense_hits = item["dense"][:pool]
        bm25_hits = item["bm25"][:pool]
        q_ent = item["q_ent"]
        merged: Dict[str, Dict[str, Any]] = {}

        for rnk, hit in enumerate(dense_hits, 1):
            sym = str(hit["symbol"])
            entry = merged.setdefault(sym, {"symbol": sym, "hdr": hit["hdr"], "rrf": 0.0})
            entry["rrf"] += 1.0 / (rrf_k + rnk)

        for rnk, hit in enumerate(bm25_hits, 1):
            sym = str(hit["symbol"])
            entry = merged.setdefault(sym, {"symbol": sym, "hdr": hit["hdr"], "rrf": 0.0})
            entry["rrf"] += 1.0 / (rrf_k + rnk)

        for entry in merged.values():
            ov = len(q_ent & entry["hdr"]) / max(len(q_ent), 1) if q_ent else 0.0
            entry["bonus"] = header_weight * ov
            entry["score"] = entry["rrf"] + entry["bonus"]

        ranked = sorted(merged.values(), key=lambda x: x["score"], reverse=True)
        if ranked:
            top_rrf_scores.append(ranked[0]["rrf"])
            top_bonus_scores.append(ranked[0]["bonus"])

        rank_pos = next((i + 1 for i, x in enumerate(ranked) if x["symbol"] == item["target_id"]), None)
        if rank_pos == 1:
            r1_hits += 1
        else:
            misses.append(item["target_id"])
        if rank_pos is not None and rank_pos <= 3:
            r3_hits += 1
        if rank_pos is not None:
            rr_sum += 1.0 / rank_pos

    n = len(cached_items)
    return {
        "pool": pool,
        "rrf_k": rrf_k,
        "header_weight": header_weight,
        "recall_at_1_pct": round(r1_hits / n * 100.0, 2),
        "recall_at_3_pct": round(r3_hits / n * 100.0, 2),
        "mrr": round(rr_sum / n, 4),
        "misses_count": len(misses),
        "misses": misses,
        "mean_top_rrf": round(sum(top_rrf_scores) / max(len(top_rrf_scores), 1), 6),
        "mean_top_bonus": round(sum(top_bonus_scores) / max(len(top_bonus_scores), 1), 6),
    }


def _eval_single_stage(cached_items: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
    r1 = 0
    r3 = 0
    rr = 0.0
    misses: List[str] = []
    for item in cached_items:
        hits = item[key]
        pos = next((i + 1 for i, h in enumerate(hits) if str(h["symbol"]) == item["target_id"]), None)
        if pos == 1:
            r1 += 1
        else:
            misses.append(item["target_id"])
        if pos is not None and pos <= 3:
            r3 += 1
        if pos is not None:
            rr += 1.0 / pos
    n = len(cached_items)
    return {
        "recall_at_1_pct": round(r1 / n * 100.0, 2),
        "recall_at_3_pct": round(r3 / n * 100.0, 2),
        "mrr": round(rr / n, 4),
        "misses_count": len(misses),
        "misses": misses,
    }


def _eval_exact_identifier_lookup(
    queries: List[Dict[str, str]],
    corpus_aliases: Dict[str, List[str]],
) -> Dict[str, Any]:
    sym_code_hits = 0
    full_name_hits = 0
    unique_short_name_hits = 0
    for q in queries:
        ql = q["query"].lower()
        target_id = q["target_id"].lower()
        if re.search(rf"\b{re.escape(target_id)}\b", ql):
            sym_code_hits += 1
        canonical_name = q["name"].lower()
        if canonical_name in ql:
            full_name_hits += 1
        # Check which corpus records match by identifier or core stripped name in query
        matched_ids = [
            cid for cid, aliases in corpus_aliases.items()
            if any(al in ql for al in aliases if al)
        ]
        if matched_ids == [q["target_id"]]:
            unique_short_name_hits += 1
    n = len(queries)
    return {
        "exact_symbol_or_code_r1_pct": round(sym_code_hits / n * 100.0, 2),
        "exact_canonical_name_r1_pct": round(full_name_hits / n * 100.0, 2),
        "unique_alias_substring_r1_pct": round(unique_short_name_hits / n * 100.0, 2),
    }


def _precompute_cache(idx: FinancialVectorIndex, queries: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    cached = []
    for q in queries:
        dense = idx.retrieve_dense_unfiltered(q["query"], top_k=20)
        bm25 = idx.retrieve_bm25(q["query"], top_k=20)
        q_ent = {t for t in _tokenize(q["query"]) if t not in GENERIC_QUERY_TERMS}

        def pack(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            return [
                {
                    "symbol": str(r["symbol"]),
                    "hdr": set(_tokenize((r["doc"].splitlines() or [""])[0])),
                }
                for r in rows
            ]

        cached.append({
            "asset_type": q["asset_type"],
            "target_id": q["target_id"],
            "query": q["query"],
            "q_ent": q_ent,
            "dense": pack(dense),
            "bm25": pack(bm25),
        })
    return cached


def main() -> None:
    with open(os.path.join(ROOT, "data/processed/nifty100_verified.json")) as f:
        companies = json.load(f)["companies"]
    with open(os.path.join(ROOT, "data/processed/amfi_funds_verified.json")) as f:
        funds = json.load(f)["funds"]

    idx = FinancialVectorIndex(
        persist_dir=os.path.join(ROOT, "data/processed/chroma_db"),
        collection_name="thesis_verified_corpus",
    )
    doc_headers: Dict[str, List[str]] = {}
    for c in companies:
        sym = str(c["symbol"])
        doc_headers[sym] = list({
            sym.lower(),
            (c.get("company_name") or "").lower(),
            (c.get("nse_company_name") or "").lower(),
            _strip_equity_suffix(c.get("company_name") or "").lower(),
        })
    for fund in funds:
        sc = str(fund["scheme_code"])
        doc_headers[sc] = list({
            sc.lower(),
            (fund.get("scheme_name") or "").lower(),
            _strip_fund_suffix(fund.get("scheme_name") or "").lower(),
        })

    canon_q = _canonical_queries(companies, funds)
    noisy_q = _noisy_investor_queries(companies, funds)

    canon_cache = _precompute_cache(idx, canon_q)
    noisy_cache = _precompute_cache(idx, noisy_q)

    grid: List[Dict[str, Any]] = []
    for pool in (5, 10, 15, 20):
        for rrf_k in (20, 60, 100):
            for w in (0.0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05):
                grid.append(_eval_cached_hybrid(canon_cache, pool=pool, rrf_k=rrf_k, header_weight=w))

    # Also evaluate pool=15, rrf_k=60 sweep on noisy short-form investor queries
    noisy_sweep = [
        _eval_cached_hybrid(noisy_cache, pool=15, rrf_k=60, header_weight=w)
        for w in (0.0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05)
    ]

    # Live-run 150677 diagnostic against persisted store
    q_150677 = "latest NAV 1 year 3 year CAGR returns SBI Nifty Smallcap 250 Index Fund - Direct Plan - Growth"
    d_150677 = [{"symbol": r["symbol"], "score": round(r["score"], 4)} for r in idx.retrieve_dense_unfiltered(q_150677, top_k=5)]
    b_150677 = [{"symbol": r["symbol"], "score": round(r["score"], 4)} for r in idx.retrieve_bm25(q_150677, top_k=5)]
    h_150677 = [{"symbol": r["symbol"], "score": round(r["score"], 6)} for r in idx.retrieve_hybrid(q_150677, top_k=5)]

    out = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "corpus_size": len(canon_q),
        "canonical_regime": {
            "exact_lookup_baseline": _eval_exact_identifier_lookup(canon_q, doc_headers),
            "dense_only": _eval_single_stage(canon_cache, "dense"),
            "bm25_only": _eval_single_stage(canon_cache, "bm25"),
            "hybrid_sensitivity_grid": grid,
        },
        "noisy_short_name_regime": {
            "description": "Strips Ltd/Limited/India from equity names and - Direct Plan - Growth from mutual fund names, mimicking casual investor queries.",
            "exact_lookup_baseline": _eval_exact_identifier_lookup(noisy_q, doc_headers),
            "dense_only": _eval_single_stage(noisy_cache, "dense"),
            "bm25_only": _eval_single_stage(noisy_cache, "bm25"),
            "hybrid_weight_sweep_pool15_k60": noisy_sweep,
        },
        "fund_150677_current_chroma_diagnostic": {
            "query": q_150677,
            "dense_top5": d_150677,
            "bm25_top5": b_150677,
            "hybrid_top5": h_150677,
        },
    }

    out_path = os.path.join(ROOT, "data/processed/retrieval_sensitivity.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print("Saved retrieval_sensitivity.json")
    print("Canonical Dense:", out["canonical_regime"]["dense_only"])
    print("Canonical BM25 :", out["canonical_regime"]["bm25_only"])
    print("Canonical w=0.0, k=60, pool=15:", next(x for x in grid if x["pool"] == 15 and x["rrf_k"] == 60 and x["header_weight"] == 0.0))
    print("Canonical w=0.002, k=60, pool=15:", next(x for x in grid if x["pool"] == 15 and x["rrf_k"] == 60 and x["header_weight"] == 0.002))
    print("Canonical w=0.03, k=60, pool=15:", next(x for x in grid if x["pool"] == 15 and x["rrf_k"] == 60 and x["header_weight"] == 0.03))
    print("Noisy Exact Lookup:", out["noisy_short_name_regime"]["exact_lookup_baseline"])
    print("Noisy Dense:", out["noisy_short_name_regime"]["dense_only"])
    print("Noisy BM25 :", out["noisy_short_name_regime"]["bm25_only"])
    print("Noisy Hybrid w=0.0:", noisy_sweep[0])
    print("Noisy Hybrid w=0.03:", noisy_sweep[-2])


if __name__ == "__main__":
    main()
