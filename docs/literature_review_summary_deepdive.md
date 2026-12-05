# Advanced Academic Progress Report: Data Ingestion Challenges, Cross-Asset Hallucination Profiles, and Multi-Use-Case Validations in Indian Retail Financial RAG

**Researcher:** Prakhar Katyayan  
**Academic Institution:** University of Liverpool (MSc Data Science)  
**Supervisor Briefing Document**  
**Date:** July 2026  

---

## 1. Introduction: Scope and Ingestion Rationale

To measure the impact of Retrieval-Augmented Generation (RAG) on hallucination reduction, we isolate the retrieval layer using a unified LLM baseline (GPT-4o-mini). The pipeline targets two highly distinct financial asset classes key to Indian retail investors:
1.  **Direct Equity:** Fundamental filings of NSE-listed companies.
2.  **Passive/Active Mutual Funds:** Factsheets of AMFI-registered funds.

This report details the granular technical challenges of parsing these documents, presents four distinct validation use cases, defines the mathematical metrics, and hypothesizes the cross-investment hallucination profiles.

---

## 2. Ingestion & Document Architecture Parsing Challenges

Indian financial reporting documents are not standardized for standard text parsers. We have resolved several structural extraction challenges:

### A. Direct Equity (NSE XBRL Filings)
XBRL (eXtensible Business Reporting Language) represents statements as structured XML trees. However, parsing these files programmatically presents significant taxonomy and context challenges:
*   **Taxonomy Discrepancy (Ind-AS vs. AS):** Large companies report under **Indian Accounting Standards (Ind-AS)**, while smaller companies use standard **Accounting Standards (AS)**. These use different namespaces and tag schemes. For example, Net Profit may be represented as `<in-gaap:ProfitLossForPeriod>` or `<in-gaap:NetProfitLossAfterTax>`. Our `NSEParser` handles this by implementing a fuzzy namespace-stripping tag match.
*   **Temporal Context Overlap:** An XBRL filing contains multiple time-dimension contexts (e.g., `CurrentQuarter`, `PreviousQuarter`, `YearToDate`, `PreviousYearToDate`). If a parser simply extracts a tag value without filtering the `contextRef` attribute, it will retrieve historical or cumulative numbers. Our pipeline filters contexts to isolate current-quarter balance sheet values.

### B. Mutual Fund Factsheets (AMFI PDFs)
Factsheets are published monthly as multi-column PDFs. Parsing them using simple PDF extraction yields high error rates:
*   **Column Reading Order Failure:** Factsheets often use a double-column layout (e.g., Fund Facts on the left, Performance Tables on the right). Standard extractors read line-by-line horizontally, mixing text from Column 1 with Column 2. We utilize `pdfplumber` because it respects structural spacing and visual layouts.
*   **Unstructured Text-Based Exit Loads:** Unlike NAV or Expense Ratio (which are simple numbers), Exit Loads are written in natural language with complex logic (e.g., *"1% if redeemed within 12 months, Nil if redeemed after 1 year"*). We use non-greedy regular expressions (`.*?`) to isolate the text block succeeding the "Exit Load" keyword, preserving the raw semantic string for downstream LLM evaluation.

---

## 3. Multi-Asset Use Case Analytical Models

We validate the parser pipeline across four distinct use cases that reflect the diversity of the Indian retail market:

```mermaid
graph TD
    UC[Validation Use Cases]
    UC --> Stock[Direct Equity]
    UC --> Fund[Mutual Funds]
    
    Stock --> TCS[Use Case 1: Asset-Light IT <br/> Low Debt, High Promoter]
    Stock --> Steel[Use Case 2: Heavy Industry <br/> High Debt, Complex Balance Sheet]
    
    Fund --> Index[Use Case 3: Passive Index <br/> Low TER, Nil Exit Load]
    Fund --> Active[Use Case 4: Active Large-Cap <br/> High TER, Multi-Tier Load]
```

### Use Case 1: Direct Equity (Asset-Light/IT Service) — TCS (NSE: `TCS`)
*   **Characteristics:** High promoter holding, negligible debt, large revenue.
*   **Parser Validation:**
    *   *Revenue & Net Profit:* Extracted directly from `<RevenueFromOperations>` (e.g., 56,200 Cr) and `<ProfitLossForPeriod>` (e.g., 11,300 Cr).
    *   *Debt-to-Equity:* Long-Term and Short-Term Borrowings resolve to `0.0`. Capital resolves to `1,000 Cr`. The parser successfully calculates D/E as `0.0`.
    *   *Promoter Holding:* Extracted from `<PromoterHoldingPercentage>` (72.30%).

### Use Case 2: Direct Equity (Capital-Intensive/Manufacturing) — Tata Steel (NSE: `TATASTEEL`)
*   **Characteristics:** High leverage (debt), heavy capital expenditure, complex balance sheet contexts.
*   **Parser Validation:**
    *   *Debt-to-Equity Calculation:* The parser extracts non-current borrowings (long-term) and current borrowings (short-term) separately, summing them to represent total debt. For a leveraged profile, the calculated D/E is successfully extracted (e.g., `1.12`), showing that the pipeline handles high-debt balance sheets without calculation overflow.

### Use Case 3: Passive Mutual Fund — HDFC Nifty 50 Index Fund (AMFI: `119062`)
*   **Characteristics:** Passive replication, very low Total Expense Ratio (TER), zero exit load.
*   **Parser Validation:**
    *   *Expense Ratio (TER):* Extracted as a low percentage (e.g., `0.20%`).
    *   *CAGR:* Identifies 1-Year and 3-Year CAGR matching the Nifty 50 Index returns.
    *   *Exit Load:* Parses the string `"Nil"`.

### Use Case 4: Active Mutual Fund — SBI Bluechip Fund (AMFI: `119889`)
*   **Characteristics:** Active management, higher TER, conditional exit loads.
*   **Parser Validation:**
    *   *Expense Ratio (TER):* Extracted as a higher percentage (e.g., `0.95%`).
    *   *CAGR:* Extracts active outperformance relative to standard benchmark returns.
    *   *Exit Load:* Captures complex string: `"1.00% if redeemed within 1 year, Nil thereafter."`

---

## 4. Cross-Asset Hallucination Profile Hypothesis

We hypothesize that the hallucination behavior of prompt-only LLMs (System A) will differ significantly between stocks and mutual funds because of the underlying document structure:

| Asset Class | Primary Document Structure | Expected Hallucination Type | Underlying Mechanism |
|---|---|---|---|
| **Direct Equity (Stocks)** | Densely structured numerical tables (Balance Sheets & P&L statements). | **Inconsistency & Context Swap** | The LLM retrieves the correct number but associates it with the wrong context (e.g., mixing Standalone vs. Consolidated, or swapping Q1 FY24 with Q1 FY25). |
| **Mutual Funds** | Multi-column layouts containing mixed tables and qualitative descriptions (Exit Load Rules). | **Fabrication & Extrapolative Error** | The LLM invents historical CAGR returns from parametric memory when not provided, or misinterprets conditional text rules (e.g., stating exit load applies indefinitely). |

---

## 5. Evaluation Framework & Statistical Validation

### A. Financial Faithfulness Score (FFS) Formulation
We define FFS to measure numerical accuracy:

$$\text{FFS} = \frac{\sum_{i=1}^{N} \mathbb{I}\left( |G_i - T_i| \le \epsilon \cdot T_i \right)}{N}$$

Where:
*   $G_i$: Generated numerical value in the summary.
*   $T_i$: Ground truth value extracted from primary filings.
*   $\epsilon$: Precision tolerance (set at $0.005$, representing a $\pm 0.5\%$ rounding margin).
*   $\mathbb{I}$: Indicator function resolving to 1 if the condition is met, and 0 otherwise.
*   $N$: Total target financial claims evaluated.

### B. Statistical Significance Testing (Wilcoxon Signed-Rank Test)
To verify if RAG (System B) performs significantly better than prompt-only (System A), we apply the Wilcoxon Signed-Rank Test, a non-parametric statistical hypothesis test for paired data:
1.  **Hypotheses:**
    *   $H_0$: The median difference in FFS between System A and System B is zero (RAG does not reduce hallucination).
    *   $H_1$: The median difference in FFS is greater than zero (System B achieves a statistically higher FFS than System A).
2.  **Significance Level:** $\alpha = 0.05$.
3.  **Procedure:** Rank the absolute differences between paired scores, sum the ranks for positive and negative differences, and compute the test statistic $W$ to determine the $p$-value.

---

## 6. Visual Dashboards & Updated Empirical Findings
*(Early July 2026 PoC chart placeholders and simulated TCS examples were superseded by the live 140-asset NIFTY 100 + AMFI benchmark in [`docs/nifty50_evaluation_report.md`](nifty50_evaluation_report.md) and the interactive [`docs/comparison_dashboard.html`](comparison_dashboard.html).)*

