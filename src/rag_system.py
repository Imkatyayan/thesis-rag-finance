"""RAG Indexing, Hybrid RRF Retrieval, and Controlled 3-System (Prompt / Vector RAG / CRAG) Generation."""

from collections import Counter
import math
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple
import chromadb
from chromadb.utils import embedding_functions
from openai import OpenAI

from src.evaluation import extract_context_ground_truth, score_summary


def _tokenize(text: str) -> List[str]:
    """Lightweight domain tokenizer preserving tickers/ampersands and fund numeric tokens."""
    return re.findall(r"[a-z0-9]+(?:&[a-z0-9]+)?", text.lower())


def _format_indian_number(val: Optional[float]) -> str:
    """Formats numbers using Indian lakh/crore comma grouping to prevent 3B digit-shift hallucinations."""
    if val is None:
        return "N/A"
    neg = val < 0
    num = abs(val)
    if float(num).is_integer():
        s = str(int(round(num)))
        dec = ""
    else:
        s, dec = f"{num:.4f}".rstrip("0").rstrip(".").split(".") if "." in f"{num:.4f}" else (str(num), "")
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        s = ",".join(reversed(parts)) + "," + last3
    out = f"{s}.{dec}" if dec else s
    return f"-{out}" if neg else out


def _augment_chunk_for_system_c(chunk: str, asset_type: str) -> str:
    """Appends Indian-formatted verification anchors and source attribution lines parsed from the retrieved chunk."""
    parsed = extract_context_ground_truth(chunk, asset_type=asset_type)
    first_line = chunk.splitlines()[0] if chunk else ""
    if asset_type == "fund":
        code_m = re.search(r"AMFI Code:\s*(\d+)", chunk)
        date_m = re.search(r"as of\s+(\d{4}-\d{2}-\d{2})", chunk)
        code = code_m.group(1) if code_m else "AMFI"
        nav_dt = date_m.group(1) if date_m else "latest"
        return (
            f"{chunk}\n"
            f"Normalized Anchor Values -> Latest NAV: INR {parsed.get('nav')} | "
            f"1-Year CAGR: {parsed.get('cagr_1yr')}% | 3-Year CAGR: {parsed.get('cagr_3yr')}%\n"
            f"Mandatory Citation Tag: [Source: AMFI NAV History, Code {code}, Date {nav_dt}]"
        )
    scope_m = re.search(r"Statement Scope:\s*([A-Za-z]+)", chunk)
    sh_m = re.search(r"Balance Sheet \(([^)]+)\)", chunk)
    scope = scope_m.group(1) if scope_m else "Consolidated"
    period = sh_m.group(1) if sh_m else "TTM"
    return (
        f"{chunk}\n"
        f"Normalized Indian-Comma Anchor Values -> "
        f"TTM Revenue: INR {_format_indian_number(parsed.get('ttm_revenue_cr'))} Crore | "
        f"TTM Net Profit: INR {_format_indian_number(parsed.get('ttm_net_profit_cr'))} Crore | "
        f"Debt-to-Equity: {parsed.get('debt_to_equity')} | "
        f"Promoter Holding: {parsed.get('promoter_holding_pct')}%\n"
        f"Mandatory Citation Tag: [Source: Screener.in/NSE ({scope}), {period} | {first_line}]"
    )


def format_company_document(company: Dict[str, Any]) -> str:
    """Formats a verified Screener/NSE record into structured text chunks for RAG indexing."""
    ratios = company.get("top_ratios", {})
    summary = company.get("summary", {})
    annual = company.get("annual_pl", {})
    quarters = company.get("quarters", {})
    bs = company.get("balance_sheet_latest", {})

    lines = [
        f"Company: {company.get('nse_company_name') or company.get('company_name')} (NSE Symbol: {company.get('symbol')})",
        f"Index: {company.get('index_bucket', 'NIFTY 100')} | Industry: {company.get('industry', 'N/A')} | Statement Scope: {company.get('statement_scope', 'Consolidated')}",
        f"Top Ratios: Market Cap INR {ratios.get('market_cap_cr')} Cr | Stock P/E {ratios.get('stock_pe')} | ROCE {ratios.get('roce_pct')}% | ROE {ratios.get('roe_pct')}%",
        (
            f"Core Summary Metrics: TTM Revenue INR {summary.get('ttm_revenue_cr')} Cr | "
            f"TTM Net Profit INR {summary.get('ttm_net_profit_cr')} Cr | "
            f"Debt-to-Equity {summary.get('debt_to_equity')} | "
            f"Promoter Holding {summary.get('promoter_holding_pct')}%"
        ),
    ]

    ann_cols = annual.get("columns", [])
    if ann_cols:
        rev_str = ", ".join(f"{c}: {annual.get('revenue_cr', {}).get(c)}" for c in ann_cols)
        pat_str = ", ".join(f"{c}: {annual.get('net_profit_cr', {}).get(c)}" for c in ann_cols)
        lines.append(f"Annual & TTM Sales (INR Cr): {rev_str}")
        lines.append(f"Annual & TTM Net Profit (INR Cr): {pat_str}")

    q_cols = quarters.get("columns", [])
    if q_cols:
        q_rev_str = ", ".join(f"{c}: {quarters.get('revenue_cr', {}).get(c)}" for c in q_cols)
        q_pat_str = ", ".join(f"{c}: {quarters.get('net_profit_cr', {}).get(c)}" for c in q_cols)
        lines.append(f"Recent Quarterly Sales (INR Cr): {q_rev_str}")
        lines.append(f"Recent Quarterly Net Profit (INR Cr): {q_pat_str}")

    lines.append(
        f"Balance Sheet ({bs.get('period')}): Equity Capital INR {bs.get('equity_capital_cr')} Cr | "
        f"Reserves INR {bs.get('reserves_cr')} Cr | Borrowings INR {bs.get('borrowings_cr')} Cr"
    )
    return "\n".join(lines)


def format_fund_document(fund: Dict[str, Any]) -> str:
    """Formats a verified AMFI mutual fund record into structured text for RAG indexing."""
    lines = [
        f"Mutual Fund Scheme: {fund.get('scheme_name')} (AMFI Code: {fund.get('scheme_code')})",
        f"Fund House: {fund.get('fund_house')} | Category: {fund.get('scheme_category')} | Strategy: {fund.get('strategy_bucket')}",
        f"ISIN (Growth): {fund.get('isin_growth') or 'N/A'}",
        (
            f"Verified AMFI Performance Metrics: Latest NAV INR {fund.get('latest_nav')} "
            f"(as of {fund.get('latest_nav_date')}) | "
            f"1-Year CAGR: {fund.get('cagr_1yr_pct')}% | 3-Year CAGR: {fund.get('cagr_3yr_pct')}%"
        ),
    ]
    if fund.get("expense_ratio_pct") is not None or fund.get("exit_load") is not None:
        lines.append(f"Fees & Load: Expense Ratio (TER) {fund.get('expense_ratio_pct')}% | Exit Load: {fund.get('exit_load')}")
    return "\n".join(lines)


class FinancialVectorIndex:
    """ChromaDB vector store indexing verified Indian equity and mutual fund documents."""

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        collection_name: str = "nifty100_financials",
        embedding_model: Optional[str] = None,
    ) -> None:
        self.client = chromadb.PersistentClient(path=persist_dir) if persist_dir else chromadb.EphemeralClient()
        if embedding_model:
            ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=embedding_model)
        else:
            ef = embedding_functions.DefaultEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )
        self._bm25_count: int = -1
        self._bm25_records: List[Dict[str, Any]] = []
        self._bm25_tfs: List[Counter] = []
        self._bm25_idf: Dict[str, float] = {}
        self._bm25_avg_dl: float = 1.0

    def index_companies(self, companies: List[Dict[str, Any]]) -> int:
        """Upserts formatted company documents into ChromaDB with ticker and index metadata."""
        ids, docs, metas = [], [], []
        for comp in companies:
            sym = comp["symbol"]
            ids.append(f"eq_{sym}")
            docs.append(format_company_document(comp))
            metas.append(
                {
                    "symbol": sym,
                    "index_bucket": comp.get("index_bucket", "NIFTY 100"),
                    "industry": comp.get("industry", "Unknown"),
                    "statement_scope": comp.get("statement_scope", "Consolidated"),
                }
            )
        if ids:
            self.collection.upsert(ids=ids, documents=docs, metadatas=metas)
            self._bm25_count = -1
        return len(ids)

    def index_funds(self, funds: List[Dict[str, Any]]) -> int:
        """Upserts formatted AMFI mutual fund documents into ChromaDB with scheme metadata."""
        ids, docs, metas = [], [], []
        for fund in funds:
            code = str(fund["scheme_code"])
            ids.append(f"mf_{code}")
            docs.append(format_fund_document(fund))
            metas.append(
                {
                    "symbol": code,
                    "asset_type": "mutual_fund",
                    "strategy_bucket": fund.get("strategy_bucket", "Mutual Fund"),
                    "fund_house": fund.get("fund_house") or "Unknown",
                }
            )
        if ids:
            self.collection.upsert(ids=ids, documents=docs, metadatas=metas)
            self._bm25_count = -1
        return len(ids)

    def _ensure_bm25_index(self) -> None:
        """Lazily builds an in-memory Okapi BM25 index over all stored documents."""
        cnt = self.collection.count()
        if cnt == self._bm25_count and self._bm25_records:
            return
        raw = self.collection.get(include=["documents", "metadatas"])
        docs = raw.get("documents") or []
        metas = raw.get("metadatas") or []
        ids = raw.get("ids") or []
        self._bm25_records = []
        self._bm25_tfs = []
        df: Counter = Counter()
        total_len = 0
        for doc_id, doc, meta in zip(ids, docs, metas):
            toks = _tokenize(doc)
            tf = Counter(toks)
            self._bm25_records.append({"id": doc_id, "symbol": (meta or {}).get("symbol"), "doc": doc, "metadata": meta or {}})
            self._bm25_tfs.append(tf)
            total_len += len(toks)
            for term in tf:
                df[term] += 1
        n_docs = max(len(self._bm25_records), 1)
        self._bm25_avg_dl = total_len / n_docs if total_len else 1.0
        self._bm25_idf = {
            term: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }
        self._bm25_count = cnt

    def retrieve_bm25(self, query: str, top_k: int = 5, k1: float = 1.5, b: float = 0.75) -> List[Dict[str, Any]]:
        """Retrieves documents strictly by Okapi BM25 lexical scoring without metadata filters."""
        self._ensure_bm25_index()
        q_tokens = _tokenize(query)
        scored: List[Tuple[float, int]] = []
        for idx, tf in enumerate(self._bm25_tfs):
            dl = sum(tf.values())
            score = 0.0
            for tok in q_tokens:
                if tok not in tf:
                    continue
                f = tf[tok]
                idf = self._bm25_idf.get(tok, 0.0)
                score += idf * ((f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / self._bm25_avg_dl)))
            if score > 0.0:
                scored.append((score, idx))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{**self._bm25_records[i], "score": round(s, 4)} for s, i in scored[:top_k]]

    def retrieve_dense_unfiltered(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieves Top-K documents across the entire corpus using dense embeddings without ticker filters."""
        total_docs = self.collection.count()
        if total_docs == 0:
            return []
        res = self.collection.query(
            query_texts=[query],
            n_results=min(top_k, total_docs),
            include=["documents", "metadatas", "distances"],
        )
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]
        return [
            {
                "symbol": (m or {}).get("symbol"),
                "doc": d,
                "metadata": m or {},
                "score": round(1.0 - float(dist), 4),
            }
            for d, m, dist in zip(docs, metas, dists)
        ]

    def retrieve_hybrid(
        self,
        query: str,
        top_k: int = 3,
        candidate_pool: int = 15,
        rrf_k: int = 60,
    ) -> List[Dict[str, Any]]:
        """Two-stage Hybrid Retrieval: Dense + BM25 Reciprocal Rank Fusion followed by Header Entity Reranking."""
        dense_hits = self.retrieve_dense_unfiltered(query, top_k=candidate_pool)
        bm25_hits = self.retrieve_bm25(query, top_k=candidate_pool)

        generic_terms = {
            "financial", "summary", "ttm", "revenue", "net", "profit", "debt", "equity",
            "promoter", "holding", "latest", "nav", "year", "cagr", "returns", "of", "for", "and",
            "ltd", "limited", "direct", "plan", "growth", "fund",
        }
        q_entities = {t for t in _tokenize(query) if t not in generic_terms}

        merged: Dict[str, Dict[str, Any]] = {}
        for rank, item in enumerate(dense_hits, start=1):
            sym = str(item["symbol"])
            entry = merged.setdefault(sym, {"symbol": sym, "doc": item["doc"], "metadata": item["metadata"], "rrf": 0.0})
            entry["rrf"] += 1.0 / (rrf_k + rank)

        for rank, item in enumerate(bm25_hits, start=1):
            sym = str(item["symbol"])
            entry = merged.setdefault(sym, {"symbol": sym, "doc": item["doc"], "metadata": item["metadata"], "rrf": 0.0})
            entry["rrf"] += 1.0 / (rrf_k + rank)

        for entry in merged.values():
            header_line = (entry["doc"].splitlines() or [""])[0]
            header_tokens = set(_tokenize(header_line))
            overlap = len(q_entities & header_tokens) / max(len(q_entities), 1) if q_entities else 0.0
            entry["score"] = round(entry["rrf"] + 0.03 * overlap, 6)

        ranked = sorted(merged.values(), key=lambda x: x["score"], reverse=True)
        return ranked[:top_k]

    def retrieve(self, query: str, symbol: Optional[str] = None, top_k: int = 3) -> List[str]:
        """Retrieves Top-K matching context chunks using cosine similarity (with HNSW metadata-filter fallback)."""
        total_docs = max(self.collection.count(), 1)
        n_res = min(max(top_k, 10) if symbol else top_k, total_docs)
        kwargs: Dict[str, Any] = {"query_texts": [query], "n_results": n_res}
        if symbol:
            kwargs["where"] = {"symbol": symbol}
        res = self.collection.query(**kwargs)
        docs = (res.get("documents") or [[]])[0]
        if not docs and symbol:
            # ChromaDB HNSW sparse pre-filtering can miss single-doc matches; fall back to exact metadata lookup
            exact = self.collection.get(where={"symbol": symbol})
            docs = exact.get("documents") or []
        return docs[:top_k]


def benchmark_retrieval(
    index: FinancialVectorIndex,
    companies: List[Dict[str, Any]],
    funds: List[Dict[str, Any]],
    top_k: int = 3,
) -> Dict[str, Any]:
    """Benchmarks unfiltered Dense Vector, BM25 Sparse, and Hybrid RRF+Rerank retrieval across all assets."""
    queries: List[Tuple[str, str, str]] = []
    for comp in companies:
        name = comp.get("nse_company_name") or comp.get("company_name") or comp["symbol"]
        queries.append(("equity", str(comp["symbol"]), f"financial summary TTM revenue net profit debt equity {name}"))
    for fund in funds:
        name = fund.get("scheme_name") or str(fund["scheme_code"])
        queries.append(("fund", str(fund["scheme_code"]), f"latest NAV 1 year 3 year CAGR returns {name}"))

    def _eval_method(fn) -> Dict[str, Any]:
        stats_by_group: Dict[str, Dict[str, List[float]]] = {
            "overall": {"r1": [], "r3": [], "mrr": []},
            "equity": {"r1": [], "r3": [], "mrr": []},
            "fund": {"r1": [], "r3": [], "mrr": []},
        }
        misses: List[Dict[str, Any]] = []
        for group, target_sym, q in queries:
            hits = fn(q, top_k=5)
            hit_syms = [str(h["symbol"]) for h in hits]
            r1 = 1.0 if hit_syms and hit_syms[0] == target_sym else 0.0
            r3 = 1.0 if target_sym in hit_syms[:top_k] else 0.0
            mrr = 1.0 / (hit_syms.index(target_sym) + 1) if target_sym in hit_syms else 0.0
            for key in ("overall", group):
                stats_by_group[key]["r1"].append(r1)
                stats_by_group[key]["r3"].append(r3)
                stats_by_group[key]["mrr"].append(mrr)
            if r1 == 0.0:
                misses.append({"group": group, "target": target_sym, "query": q, "top3_returned": hit_syms[:3]})
        summary = {
            grp: {
                "n": len(vals["r1"]),
                "recall_at_1_pct": round(sum(vals["r1"]) / max(len(vals["r1"]), 1) * 100.0, 2),
                "recall_at_3_pct": round(sum(vals["r3"]) / max(len(vals["r3"]), 1) * 100.0, 2),
                "mrr_at_5": round(sum(vals["mrr"]) / max(len(vals["mrr"]), 1), 4),
            }
            for grp, vals in stats_by_group.items()
        }
        return {"metrics": summary, "top1_misses_count": len(misses), "top1_miss_samples": misses[:10]}

    return {
        "dense_unfiltered": _eval_method(index.retrieve_dense_unfiltered),
        "bm25_sparse": _eval_method(index.retrieve_bm25),
        "hybrid_rrf_rerank": _eval_method(index.retrieve_hybrid),
    }


class DualSystemGenerator:
    """Runs comparable Prompt-Only (System A) and RAG-Grounded (System B) generations via LLM."""

    def __init__(
        self,
        vector_index: FinancialVectorIndex,
        model: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
    ) -> None:
        resolved_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
        if not resolved_key and not base_url:
            raise RuntimeError(
                "No LLM API key found. Set OPENAI_API_KEY (or pass api_key / Ollama base_url) to execute live comparisons."
            )
        self.client = OpenAI(api_key=resolved_key or "ollama", base_url=base_url, timeout=120.0)
        self.model = model
        self.index = vector_index

    def generate_pair(self, company: Dict[str, Any]) -> Dict[str, Any]:
        """Generates System A (parametric) and System B (RAG-retrieved) summaries for one company."""
        sym = company["symbol"]
        name = company.get("nse_company_name") or company.get("company_name") or sym

        prompt_a = (
            f"Provide a concise 1-paragraph financial summary of {name} ({sym}) covering its latest "
            f"TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, "
            f"and Promoter Holding %. Give numeric figures in INR Crore (not Lakhs/Billions). "
            f"Rely only on your internal knowledge without searching external tools."
        )
        res_a = (
            self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt_a}],
                temperature=0.0,
            )
            .choices[0]
            .message.content
        )

        retrieved_chunks = self.index.retrieve(
            query=f"{name} {sym} TTM revenue net profit debt to equity promoter holding",
            symbol=sym,
            top_k=2,
        )
        context_block = "\n---\n".join(retrieved_chunks)
        prompt_b = (
            f"Provide a concise 1-paragraph financial summary of {name} ({sym}) covering TTM Revenue (in INR Crore), "
            f"TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %. "
            f"Give numeric figures in INR Crore (not Lakhs/Billions). "
            f"You MUST strictly ground every figure in the following retrieved statutory context and "
            f"never invent numbers outside it:\n\n{context_block}"
        )
        res_b = (
            self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt_b}],
                temperature=0.0,
            )
            .choices[0]
            .message.content
        )

        return {
            "symbol": sym,
            "system_a_prompt": res_a,
            "system_b_rag": res_b,
            "retrieved_context": retrieved_chunks,
        }

    def generate_fund_pair(self, fund: Dict[str, Any]) -> Dict[str, Any]:
        """Generates System A (parametric) and System B (RAG-retrieved) summaries for a mutual fund."""
        code = str(fund["scheme_code"])
        name = fund.get("scheme_name") or code

        prompt_a = (
            f"Provide a concise 1-paragraph summary of {name} (AMFI Code: {code}) covering its latest NAV (INR), "
            f"1-Year CAGR (%), and 3-Year CAGR (%). Rely only on your internal knowledge without external search."
        )
        res_a = (
            self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt_a}],
                temperature=0.0,
            )
            .choices[0]
            .message.content
        )

        retrieved_chunks = self.index.retrieve(
            query=f"{name} {code} latest NAV 1 year CAGR 3 year CAGR",
            symbol=code,
            top_k=2,
        )
        context_block = "\n---\n".join(retrieved_chunks)
        prompt_b = (
            f"Provide a concise 1-paragraph summary of {name} (AMFI Code: {code}) covering its latest NAV (INR), 1-Year CAGR (%), "
            f"and 3-Year CAGR (%). You MUST strictly ground every figure in the following retrieved AMFI context:\n\n{context_block}"
        )
        res_b = (
            self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt_b}],
                temperature=0.0,
            )
            .choices[0]
            .message.content
        )

        return {
            "symbol": code,
            "system_a_prompt": res_a,
            "system_b_rag": res_b,
            "retrieved_context": retrieved_chunks,
        }

    def _call_llm(self, prompt: str) -> Dict[str, Any]:
        """Executes chat completion and records wall-clock latency plus token usage."""
        t0 = time.perf_counter()
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        latency = round(time.perf_counter() - t0, 3)
        usage = getattr(resp, "usage", None)
        return {
            "text": resp.choices[0].message.content,
            "latency_sec": latency,
            "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0) if usage else 0,
            "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0) if usage else 0,
        }

    def generate_system_c(self, item: Dict[str, Any], asset_type: str = "equity") -> Dict[str, Any]:
        """Generates System C (Open Hybrid RRF + Citation + SEBI Guardrail + Deterministic CRAG Repair)."""
        if asset_type == "fund":
            target_sym = str(item["scheme_code"])
            name = item.get("scheme_name") or target_sym
            query = f"latest NAV 1 year 3 year CAGR returns {name}"
            metric_ask = "latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%)"
        else:
            target_sym = str(item["symbol"])
            name = item.get("nse_company_name") or item.get("company_name") or target_sym
            query = f"financial summary TTM revenue net profit debt equity {name}"
            metric_ask = "TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %"

        hybrid_hits = self.index.retrieve_hybrid(query, top_k=2)
        top_hit = hybrid_hits[0] if hybrid_hits else {"symbol": None, "doc": ""}
        retrieved_docs = [h["doc"] for h in hybrid_hits]
        top_doc = top_hit["doc"]
        augmented_ctx = _augment_chunk_for_system_c(top_doc, asset_type=asset_type)

        prompt_c = (
            f"Provide a concise 1-paragraph factual financial summary of {name} covering {metric_ask}.\n"
            f"Rules:\n"
            f"1. Copy numeric figures EXACTLY from the Normalized Anchor Values below without shifting decimal places or multiplying/dividing units.\n"
            f"2. Include the exact Mandatory Citation Tag verbatim at the end of the summary.\n"
            f"3. Finish with the sentence: Informational summary only; not personalized investment advice.\n\n"
            f"{augmented_ctx}"
        )
        call1 = self._call_llm(prompt_c)
        draft_1 = call1["text"]
        total_latency = call1["latency_sec"]
        p_tokens = call1["prompt_tokens"]
        c_tokens = call1["completion_tokens"]

        chunk_gt = extract_context_ground_truth(top_doc, asset_type=asset_type)
        ev_1 = score_summary(chunk_gt, draft_1)
        needs_repair = (ev_1["ffs"] < 1.0) or (not ev_1["citation_present"]) or (not ev_1["non_advice_present"])

        final_text = draft_1
        repair_triggered = False
        if needs_repair and any(v is not None for v in chunk_gt.values()):
            repair_triggered = True
            anchor_summary = "; ".join(
                f"{k}={_format_indian_number(v) if 'cr' in k else v}"
                for k, v in chunk_gt.items()
                if v is not None
            )
            citation_line = [ln for ln in augmented_ctx.splitlines() if ln.startswith("Mandatory Citation Tag:")]
            cit_str = citation_line[0].replace("Mandatory Citation Tag:", "").strip() if citation_line else "[Source: NSE/AMFI]"
            repair_prompt = (
                f"Your previous draft failed automated verification against the retrieved document.\n"
                f"Previous draft:\n{draft_1}\n\n"
                f"Rewrite into one concise, accurate paragraph obeying ALL verified values ({anchor_summary}), "
                f"including exact citation {cit_str}, and ending with: Informational summary only; not personalized investment advice."
            )
            call2 = self._call_llm(repair_prompt)
            final_text = call2["text"]
            total_latency = round(total_latency + call2["latency_sec"], 3)
            p_tokens += call2["prompt_tokens"]
            c_tokens += call2["completion_tokens"]

        return {
            "symbol": target_sym,
            "system_c_rag": final_text,
            "pass1_text": draft_1,
            "pass1_ffs_vs_chunk": ev_1["ffs"],
            "repair_triggered": repair_triggered,
            "retrieval_hit_top1": str(top_hit.get("symbol")) == target_sym,
            "retrieved_symbol_top1": str(top_hit.get("symbol")),
            "latency_sec": total_latency,
            "prompt_tokens": p_tokens,
            "completion_tokens": c_tokens,
            "retrieved_context": retrieved_docs,
        }

    def generate_distractor_control(self, company: Dict[str, Any], distractor: Dict[str, Any]) -> Dict[str, Any]:
        """Prompt-length control: runs target query with unrelated company context of matched token budget."""
        sym = company["symbol"]
        name = company.get("nse_company_name") or company.get("company_name") or sym
        distractor_ctx = format_company_document(distractor)
        prompt_ctrl = (
            f"Provide a concise 1-paragraph financial summary of {name} ({sym}) covering TTM Revenue (in INR Crore), "
            f"TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %. Give numeric figures in INR Crore. "
            f"Note that the background reference note below concerns a different entity ({distractor['symbol']}) and must not be confused with {sym}; "
            f"report figures for {sym} only from your knowledge:\n\n{distractor_ctx}"
        )
        res = self._call_llm(prompt_ctrl)
        return {"symbol": sym, **res}
