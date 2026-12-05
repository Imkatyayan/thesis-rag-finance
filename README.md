# Thesis RAG Finance

## Project Title
**Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors — Across Direct Equity and Passive Mutual Fund Investing**

This repository contains the research codebase, data pipelines, retrieval systems, and evaluation frameworks for my MSc Data Science (AI/ML) thesis at the University of Liverpool.

---

## Directory Structure
- `data/`
  - `raw/` (`indices/`, `stocks/`, `funds/`, cached `screener/` HTML)
  - `processed/` (verified NIFTY 100 / NIFTY 50 / AMFI fund JSONs, ChromaDB vector index, benchmark outputs)
- `src/` (production Python modules)
  - `__init__.py`
  - `data_pipeline.py` (`NSEParser` XBRL, `AMFIParser` PDF, and `ScreenerParser` HTML ingestion)
  - `fetch_nifty100.py` & `fetch_amfi_funds.py` (live NSE NIFTY 100 & AMFI mutual fund fetchers)
  - `rag_system.py` (ChromaDB Vector + BM25 Hybrid RRF Retrieval, CRAG Verification, System A/B/C Generation)
  - `evaluation.py` (deterministic regex claim extraction, FFS scoring, error taxonomy, Wilcoxon stats)
  - `screener_crosscheck.py` & `run_pipeline.py` (data consistency & local file batch runners)
- `notebooks/` (evaluation runners, ablation controls, and dashboard builder)
- `docs/` (`comparison_dashboard.html`, `nifty50_evaluation_report.md`, literature synthesis notes)
- `tests/` (unit, retrieval, and claim-parser verification tests)

---

## Research Scope & Rules

### IN Scope
- **Direct Equity:** fundamentals for NSE-listed Indian companies (`100` NIFTY 100 constituents: `50` NIFTY 50 + `50` NIFTY Next 50).
  - Core benchmarked metrics: TTM Revenue, TTM Net Profit, Debt-to-Equity, Promoter Holding % (plus P/E, ROE, ROCE, multi-period Annual & Quarterly tables in corpus).
- **Mutual Funds:** SEBI/AMFI-registered Indian equity Direct Growth schemes (`40` funds: `31` Passive Index + `9` Active Equity; global/overseas schemes excluded).
  - Core benchmarked metrics: Latest NAV, 1-Year CAGR, 3-Year CAGR (plus optional Expense Ratio TER & Exit Load when PDF factsheets are provided via `AMFIParser`).
- **Location:** Indian market only (SEBI-regulated), factual reporting only (no personalized investment advice).
- **Architecture:** Controlled 3-way evaluation — Prompt-Only (`System A`) vs. Conventional Vector RAG (`System B`) vs. Proposed Citation-Grounded & Corrective RAG (`System C`).

### OUT of Scope (Hard Stop on Scope Creep)
- Global/non-Indian markets.
- Intraday/technical analysis.
- ULIPs, bonds, derivatives, or insurance products.
- Real-time trading recommendations.
- Portfolio construction/rebalancing.
- Standalone production web/SaaS application (results are rendered as an offline-reproducible HTML artifact for thesis inspection).

---

## Methodology Summary
1. **Ingestion & Ground Truth Verification:** Extract verified NSE NIFTY 100 statements (`ScreenerParser` HTML tables / `NSEParser` XBRL) and AMFI mutual fund NAV histories (`api.mfapi.in` / `AMFIParser` PDF); validate 4-quarter sum vs. TTM consistency (`src/screener_crosscheck.py`).
2. **Open-Corpus Retrieval Evaluation (Unfiltered):** Compare Dense Vector (ChromaDB) vs. Sparse BM25 vs. Hybrid Reciprocal Rank Fusion (RRF + entity reranking) across all `140` documents (`Recall@1`, `Recall@3`, `MRR@5`) without oracle ticker pre-filtering.
3. **3-System Controlled Generation (Local Ollama `llama3.2:3b`, `temperature=0.0`, or OpenAI API):**
   - **System A (Prompt-Only Baseline):** Parametric memory only (plus matched-length distractor-context control ablation).
   - **System B (Conventional Vector RAG):** Single-pass ChromaDB retrieval-grounded generation.
   - **System C (Citation + Corrective Financial RAG):** Hybrid RRF retrieval, comma-formatted structured evidence chunks, explicit `[Source: ...]` inline citations, SEBI non-advice guardrail, and deterministic CRAG numeric post-verification/repair.
4. **Evaluation & Statistics:** Compute Ground-Truth-Anchored **Financial Faithfulness Score**:
   $$\text{FFS} = \frac{C_{\text{verified}}}{|G|}$$
   where $C_{\text{verified}}$ counts extracted claims matching verified ground truth within relative tolerance $\epsilon = 0.005$, and $|G|$ is the fixed set of expected verifiable ground-truth claims (preventing content-free refusals from inflating FFS). Decompose failures into **Abstentions**, **Scale/Decimal Shifts**, and **Hallucinations/Fabrications**, log completeness, citation compliance, latency, and tokens, and run paired **Wilcoxon signed-rank** tests across cohorts.
