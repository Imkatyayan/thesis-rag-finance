"""Build the MSc Final Thesis Report PDF following strict official LJMU/upGrad formatting guidelines.

Formatting specifications enforced from the attached template:
- Margins: Top 2.5 cm, Bottom 2.5 cm, Left 3.0 cm, Right 2.0 cm (no top running header)
- Font & Spacing: Times New Roman size 12 pt throughout; 1.5 line spacing for prose and lists
- Page Numbers: Centered at 1.25 cm from bottom edge (Times New Roman 12 pt)
  * Cover page: unnumbered (implicit i)
  * Front Matter (Dedication, Acknowledgements, Abstract, TOC, Lists): lowercase Roman (ii, iii, ...)
  * Main Body (Chapter 1 through Appendices): Arabic (1, 2, 3, ...)
- Indents & Headings:
  * Chapter opener: centered ALL CAPS CHAPTER X, 1 line space, centered ALL CAPS TITLE, 1 line space
  * Body paragraph first-line indent: 1.27 cm (wrapped full width across column)
  * Level-1 (X.Y) & Level-2 (X.Y.Z): flush left bold TNR 12 pt, 1 line space before/after
  * Level-3 (X.Y.Z.W): indented 1.90 cm bold TNR 12 pt
  * Bulleted & numbered lists: marker at 0.63 cm, text aligned at 1.27 cm, 1.5 spacing
- Exact 2-pass TOC / List of Tables / List of Figures extracted via pdfplumber + merged via pypdfium2
"""

import base64
import os
import re
import subprocess
from typing import Dict, List, Tuple

import pdfplumber
import pypdfium2 as pdfium


BASE_DIR = "/Users/prakharkatyayan/Desktop/thesis-rag-finance/docs/submission"
HTML_DIR = os.path.join(BASE_DIR, "html")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(HTML_DIR, exist_ok=True)


def b64_img(filename: str) -> str:
    path = os.path.join(FIG_DIR, filename)
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def to_roman(num: int) -> str:
    vals = [
        (1000, "m"), (900, "cm"), (500, "d"), (400, "cd"),
        (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
        (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"),
    ]
    res = []
    for v, s in vals:
        while num >= v:
            res.append(s)
            num -= v
    return "".join(res)


COMMON_STYLE = """
* { box-sizing: border-box; }
body {
    font-family: "Times New Roman", Times, serif;
    font-size: 12pt;
    line-height: 1.5;
    color: #000000;
    margin: 0;
    padding: 0;
    text-align: justify;
}
.cover-page {
    height: 24.5cm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    align-items: center;
    text-align: center;
    padding: 2.0cm 0.5cm 1.5cm 0.5cm;
    page-break-after: always;
}
.cover-title {
    font-family: "Times New Roman", Times, serif;
    font-size: 16pt;
    font-weight: bold;
    line-height: 1.5;
    text-align: center;
    margin-top: 2.0cm;
    max-width: 92%;
}
.cover-student {
    font-size: 13pt;
    font-weight: bold;
    text-align: center;
    line-height: 1.6;
}
.cover-report {
    font-size: 13pt;
    font-weight: bold;
    text-align: center;
    line-height: 1.6;
}
.cover-date {
    font-size: 12pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    line-height: 1.5;
}
.front-section {
    page-break-before: always;
}
.front-heading {
    font-size: 12pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin: 0 0 18pt 0;
    page-break-after: avoid;
}
.chapter-start {
    page-break-before: always;
}
.chapter-first {
    page-break-before: auto;
}
.ch-num {
    font-size: 12pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin: 0 0 18pt 0;
    page-break-after: avoid;
}
.ch-title {
    font-size: 12pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin: 0 0 18pt 0;
    page-break-after: avoid;
}
.h-lvl1 {
    font-size: 12pt;
    font-weight: bold;
    text-align: left;
    margin: 18pt 0 18pt 0;
    page-break-after: avoid;
}
.h-lvl2 {
    font-size: 12pt;
    font-weight: bold;
    text-align: left;
    margin: 18pt 0 18pt 0;
    page-break-after: avoid;
}
.h-lvl3 {
    font-size: 12pt;
    font-weight: bold;
    text-align: left;
    margin: 18pt 0 18pt 1.90cm;
    page-break-after: avoid;
}
p {
    margin: 0 0 9pt 0;
    text-indent: 1.27cm;
    line-height: 1.5;
    font-size: 12pt;
}
p.no-indent {
    text-indent: 0;
}
ul.tpl-list, ol.tpl-list {
    margin: 0 0 12pt 0.63cm;
    padding-left: 0.64cm;
    font-size: 12pt;
    line-height: 1.5;
}
ul.tpl-list li, ol.tpl-list li {
    margin-bottom: 6pt;
    padding-left: 0;
    text-align: justify;
}
ul.tpl-list { list-style-type: disc; }
table.acad-tbl {
    width: 100%;
    border-collapse: collapse;
    margin: 14pt 0 18pt 0;
    font-family: "Times New Roman", Times, serif;
    font-size: 10pt;
    line-height: 1.35;
    break-inside: avoid;
}
table.acad-tbl caption {
    caption-side: top;
    text-align: left;
    font-weight: bold;
    font-size: 11pt;
    margin-bottom: 6pt;
    line-height: 1.4;
}
table.acad-tbl th, table.acad-tbl td {
    border-top: 1px solid #000000;
    border-bottom: 1px solid #000000;
    padding: 4.5pt 5.5pt;
    text-align: left;
    vertical-align: top;
}
table.acad-tbl thead th {
    border-top: 1.5px solid #000000;
    border-bottom: 1.5px solid #000000;
    font-weight: bold;
}
table.acad-tbl tbody tr:last-child td, table.acad-tbl tbody tr:last-child th {
    border-bottom: 1.5px solid #000000;
}
.num { text-align: right !important; font-variant-numeric: tabular-nums; }
.fig-wrap {
    margin: 10pt 0 12pt 0;
    text-align: center;
    break-inside: avoid;
}
.fig-wrap img {
    max-width: 100%;
    max-height: 8.4cm;
    height: auto;
    display: block;
    margin: 0 auto 5pt auto;
}
.fig-cap {
    font-family: "Times New Roman", Times, serif;
    font-size: 11pt;
    line-height: 1.4;
    text-align: left;
}
.eq-block {
    margin: 12pt 0 12pt 0;
    padding: 8pt 12pt;
    border-top: 1px solid #000000;
    border-bottom: 1px solid #000000;
    text-align: center;
    font-size: 11.5pt;
    line-height: 1.5;
    break-inside: avoid;
}
.verbatim-quote {
    margin: 8pt 0 10pt 1.27cm;
    padding: 6pt 10pt;
    border-left: 2px solid #000000;
    font-size: 11pt;
    line-height: 1.45;
    text-align: justify;
    break-inside: avoid;
}
pre.prompt-box {
    font-family: "Courier New", Courier, monospace;
    font-size: 9.5pt;
    line-height: 1.35;
    border: 1px solid #000000;
    padding: 8pt;
    margin: 6pt 0 12pt 0;
    white-space: pre-wrap;
    text-align: left;
    break-inside: avoid;
}
code {
    font-family: "Courier New", Courier, monospace;
    font-size: 10pt;
}
.toc-row {
    display: flex;
    align-items: flex-end;
    font-size: 12pt;
    line-height: 1.5;
    text-align: left;
    margin-bottom: 4pt;
}
.toc-ch { font-weight: bold; margin-top: 6pt; }
.toc-l1 { padding-left: 0.63cm; }
.toc-l2 { padding-left: 1.27cm; }
.toc-l3 { padding-left: 1.90cm; }
.toc-dots {
    flex: 1;
    border-bottom: 1px dotted #000000;
    margin: 0 6pt 4pt 6pt;
    min-width: 14pt;
}
.toc-pg {
    white-space: nowrap;
}
.abbr-row {
    display: flex;
    align-items: baseline;
    font-size: 12pt;
    line-height: 1.20;
    text-align: left;
    margin-bottom: 1pt;
}
.abbr-key {
    width: 3.6cm;
    font-weight: bold;
    flex-shrink: 0;
}
.ref-item,
.dataset-item {
    padding-left: 1.27cm;
    text-indent: -1.27cm;
    margin: 0 0 9pt 0;
    font-size: 12pt;
    line-height: 1.5;
    text-align: left;
    overflow-wrap: anywhere;
}
.ref-subhead {
    font-size: 12pt;
    font-weight: bold;
    line-height: 1.5;
    text-align: left;
    margin: 16pt 0 8pt 0;
    page-break-after: avoid;
    break-after: avoid;
}
a {
    color: #0563c1;
    text-decoration: underline;
    overflow-wrap: anywhere;
}
"""

FRONT_PAGE_CSS = """
@page {
    size: A4 portrait;
    margin: 2.5cm 2.0cm 2.5cm 3.0cm;
    @bottom-center {
        content: counter(page, lower-roman);
        font-family: "Times New Roman", Times, serif;
        font-size: 12pt;
        color: #000000;
        vertical-align: middle;
    }
}
@page :first {
    @bottom-center { content: ""; }
}
""" + COMMON_STYLE

BODY_PAGE_CSS = """
@page {
    size: A4 portrait;
    margin: 2.5cm 2.0cm 2.5cm 3.0cm;
    @bottom-center {
        content: counter(page);
        font-family: "Times New Roman", Times, serif;
        font-size: 12pt;
        color: #000000;
        vertical-align: middle;
    }
}
""" + COMMON_STYLE


# Ordered catalog of exact TOC, Table, and Figure entries tracked dynamically
TOC_ITEMS: List[Tuple[str, str, str]] = [
    ("front", "DEDICATION", "DEDICATION"),
    ("front", "ACKNOWLEDGEMENTS", "ACKNOWLEDGEMENTS"),
    ("front", "ABSTRACT", "ABSTRACT"),
    ("front", "LIST OF TABLES", "LIST OF TABLES"),
    ("front", "LIST OF FIGURES", "LIST OF FIGURES"),
    ("front", "LIST OF ABBREVIATIONS", "LIST OF ABBREVIATIONS"),
    ("ch", "CHAPTER 1: INTRODUCTION", "1.1 Background of the Study"),
    ("l1", "1.1 Background of the Study", "1.1 Background of the Study"),
    ("l1", "1.2 Problem Statement", "1.2 Problem Statement"),
    ("l1", "1.3 Aim and Objectives", "1.3 Aim and Objectives"),
    ("l1", "1.4 Research Questions", "1.4 Research Questions"),
    ("l1", "1.5 Scope of the Study", "1.5 Scope of the Study"),
    ("l1", "1.6 Significance of the Study", "1.6 Significance of the Study"),
    ("l1", "1.7 Structure of the Study", "1.7 Structure of the Study"),
    ("ch", "CHAPTER 2: LITERATURE REVIEW", "2.1 Introduction"),
    ("l1", "2.1 Introduction", "2.1 Introduction"),
    ("l1", "2.2 Hallucination Taxonomies, Sub-Word Numeracy and Claim-Level Evaluation", "2.2 Hallucination Taxonomies, Sub-Word Numeracy and Claim-Level Evaluation"),
    ("l2", "2.2.1 Numerical Representation and Sub-Word Tokenization Fragility", "2.2.1 Numerical Representation and Sub-Word Tokenization Fragility"),
    ("l2", "2.2.2 Atomic Claim Decomposition and Evaluator Biases", "2.2.2 Atomic Claim Decomposition and Evaluator Biases"),
    ("l1", "2.3 Retrieval-Augmented Generation, Sparse-Dense Geometry and Hybrid Fusion", "2.3 Retrieval-Augmented Generation, Sparse-Dense Geometry and Hybrid Fusion"),
    ("l1", "2.4 Self-Correction Loops, Corrective Verification and Meta-Benchmarks", "2.4 Self-Correction Loops, Corrective Verification and Meta-Benchmarks"),
    ("l1", "2.5 Financial LLMs, Tabular Verification and Indian Regulatory Context", "2.5 Financial LLMs, Tabular Verification and Indian Regulatory Context"),
    ("l1", "2.6 Related Research Publications Comparison", "2.6 Related Research Publications Comparison"),
    ("l1", "2.7 Discussion", "2.7 Discussion"),
    ("l1", "2.8 Summary", "2.8 Summary"),
    ("ch", "CHAPTER 3: RESEARCH METHODOLOGY", "3.1 Introduction"),
    ("l1", "3.1 Introduction", "3.1 Introduction"),
    ("l1", "3.2 Research Methodology", "3.2 Research Methodology"),
    ("l2", "3.2.1 Data Selection, Investment Contexts and Screening Funnel", "3.2.1 Data Selection, Investment Contexts and Screening Funnel"),
    ("l2", "3.2.2 Data Pre-processing and Deterministic Ingestion Pipelines", "3.2.2 Data Pre-processing and Deterministic Ingestion Pipelines"),
    ("l2", "3.2.3 Data Transformation and Dual Lexical-Dense Indexing", "3.2.3 Data Transformation and Dual Lexical-Dense Indexing"),
    ("l2", "3.2.4 Proposed Hybrid RRF Retrieval and Indian-Comma Normalization", "3.2.4 Proposed Hybrid RRF Retrieval and Indian-Comma Normalization"),
    ("l2", "3.2.5 Corrective Verification and Two-Pass Verify-Regenerate Loop", "3.2.5 Corrective Verification and Two-Pass Verify-Regenerate Loop"),
    ("l2", "3.2.6 Anchored Evaluation Metrics and Statistical Testing", "3.2.6 Anchored Evaluation Metrics and Statistical Testing"),
    ("l3", "3.2.6.1 Financial Faithfulness Score and Error Taxonomy", "3.2.6.1 Financial Faithfulness Score and Error Taxonomy"),
    ("l3", "3.2.6.2 Fixed Denominator Rationale and Deterministic Audit", "3.2.6.2 Fixed Denominator Rationale and Deterministic Audit"),
    ("l3", "3.2.6.3 Dispersion, Contingency Tests and Sensitivity Protocol", "3.2.6.3 Dispersion, Contingency Tests and Sensitivity Protocol"),
    ("l1", "3.3 Experimental Architecture, Confounder Control and Proposal Reconciliation", "3.3 Experimental Architecture, Confounder Control and Proposal Reconciliation"),
    ("l1", "3.4 Software Architecture, Automated Tests and Validity Controls", "3.4 Software Architecture, Automated Tests and Validity Controls"),
    ("l1", "3.5 Summary", "3.5 Summary"),
    ("ch", "CHAPTER 4: ANALYSIS", "4.1 Introduction"),
    ("l1", "4.1 Introduction", "4.1 Introduction"),
    ("l1", "4.2 Dataset Description and Distributional Properties", "4.2 Dataset Description and Distributional Properties"),
    ("l2", "4.2.1 Univariate Financial Distributions and Structural Edge Cases", "4.2.1 Univariate Financial Distributions and Structural Edge Cases"),
    ("l1", "4.3 Data Preparation and Numerical Tokenization Mechanics", "4.3 Data Preparation and Numerical Tokenization Mechanics"),
    ("l1", "4.4 Exploratory Open-Corpus Retrieval Analysis", "4.4 Exploratory Open-Corpus Retrieval Analysis"),
    ("l2", "4.4.1 RRF Parameter Sensitivity and Short-Query Disambiguation", "4.4.1 RRF Parameter Sensitivity and Short-Query Disambiguation"),
    ("l1", "4.5 Summary", "4.5 Summary"),
    ("ch", "CHAPTER 5: RESULTS AND DISCUSSIONS", "5.1 Introduction"),
    ("l1", "5.1 Introduction", "5.1 Introduction"),
    ("l1", "5.2 Three-System Cohort Faithfulness and Non-Parametric Dispersion", "5.2 Three-System Cohort Faithfulness and Non-Parametric Dispersion"),
    ("l1", "5.3 Claim-Level Error Taxonomy, Metric Matrix and Contingency Tests", "5.3 Claim-Level Error Taxonomy, Metric Matrix and Contingency Tests"),
    ("l2", "5.3.1 Metric-Wise Breakdown and Contingency Significance", "5.3.1 Metric-Wise Breakdown and Contingency Significance"),
    ("l1", "5.4 Matched-Length Distractor Control and Cross-Entity Leakage", "5.4 Matched-Length Distractor Control and Cross-Entity Leakage"),
    ("l2", "5.4.1 Cross-Entity Numerical Contamination Evidence", "5.4.1 Cross-Entity Numerical Contamination Evidence"),
    ("l1", "5.5 Mega-Cap Scale-Shift Rescue and Tolerance Sensitivity", "5.5 Mega-Cap Scale-Shift Rescue and Tolerance Sensitivity"),
    ("l2", "5.5.1 Tolerance Sensitivity Sweep (\u03b5 = \u00b10.1% to \u00b12.0%)", "5.5.1 Tolerance Sensitivity Sweep"),
    ("l1", "5.6 Critical Discussion and Forensic Error Analysis", "5.6 Critical Discussion and Forensic Error Analysis"),
    ("l2", "5.6.1 Parametric Abstention Calibration Failure in SLMs", "5.6.1 Parametric Abstention Calibration Failure in SLMs"),
    ("l2", "5.6.2 Indian Lakh/Crore Scale Collapse and Differential Context Behaviour", "5.6.2 Indian Lakh/Crore Scale Collapse and Differential Context Behaviour"),
    ("l2", "5.6.3 Pass-2 Sign-Erasure Recovery, Isolator Check and AMFI 150677 Audit", "5.6.3 Pass-2 Sign-Erasure Recovery, Isolator Check and AMFI 150677 Audit"),
    ("l2", "5.6.4 Disclaimer Omissions, Null-Slot Hallucinations (IDEA) and Chunk Probes", "5.6.4 Disclaimer Omissions, Null-Slot Hallucinations (IDEA) and Chunk Probes"),
    ("l2", "5.6.5 Local Inference Latency and Token Economics", "5.6.5 Local Inference Latency and Token Economics"),
    ("l1", "5.7 Stratified Extractor Validation Audit (105 Outputs, 387 Slots)", "5.7 Stratified Extractor Validation Audit (105 Outputs, 387 Slots)"),
    ("l1", "5.8 Factorial Component Ablation and Out-of-Sample Holdout (N = 35)", "5.8 Factorial Component Ablation and Out-of-Sample Holdout (N = 35)"),
    ("l1", "5.9 Summary", "5.9 Summary"),
    ("ch", "CHAPTER 6: CONCLUSIONS AND RECOMMENDATIONS", "6.1 Introduction"),
    ("l1", "6.1 Introduction", "6.1 Introduction"),
    ("l1", "6.2 Research-Question Synthesis and Proposal-Prediction Closure", "6.2 Research-Question Synthesis and Proposal-Prediction Closure"),
    ("l1", "6.3 Contribution to Knowledge and Operational Deployment Checklist", "6.3 Contribution to Knowledge and Operational Deployment Checklist"),
    ("l1", "6.4 Scope Limitations and Future Recommendations", "6.4 Scope Limitations and Future Recommendations"),
    ("ch", "REFERENCES", "REFERENCES"),
    ("ch", "APPENDIX A: RESEARCH PROPOSAL", "APPENDIX A: RESEARCH PROPOSAL"),
    ("ch", "APPENDIX B: ETHICS FORMS AND DATA GOVERNANCE", "APPENDIX B: ETHICS FORMS AND DATA GOVERNANCE"),
    ("ch", "APPENDIX C: VERBATIM PROMPTS, TELEMETRY AND CODEBASE MAPPING", "APPENDIX C: VERBATIM PROMPTS, TELEMETRY AND CODEBASE MAPPING"),
]

TABLE_ITEMS: List[Tuple[str, str]] = [
    ("Table 2.1: Comparative Numeracy, Factuality and Financial QA Frameworks", "Table 2.1:"),
    ("Table 3.1: Deterministic Multi-Asset Data Acquisition and Filtering Funnel", "Table 3.1:"),
    ("Table 3.2: Reconciliation Between Research Proposal and Final Implementation", "Table 3.2:"),
    ("Table 3.3: Production Codebase Architecture and Unit Test Map", "Table 3.3:"),
    ("Table 3.4: Threats to Experimental Validity and Engineering Mitigations", "Table 3.4:"),
    ("Table 4.1: Verified Multi-Asset Financial Benchmark Corpus Composition", "Table 4.1:"),
    ("Table 4.2: NSE NIFTY 100 Equity Sector and Consolidation Scope", "Table 4.2:"),
    ("Table 4.3: Univariate Descriptive Distribution Across Core and Auxiliary Metrics", "Table 4.3:"),
    ("Table 4.4: Empirical cl100k_base BPE Token Splits Across Equities and Funds", "Table 4.4:"),
    ("Table 4.5: Open-Corpus Unfiltered Retrieval Ablation (N = 140)", "Table 4.5:"),
    ("Table 4.6: Complete Failure Breakdown of Dense and BM25 Top-1 Misses", "Table 4.6:"),
    ("Table 4.7: RRF Parameter Sensitivity and Query-Regime Comparison (N = 140)", "Table 4.7:"),
    ("Table 5.1: Cohort-Level FFS Mean (SD), Median (IQR), and Relative Error (%)", "Table 5.1:"),
    ("Table 5.2: Paired Non-Parametric Tests (Exact Wilcoxon, Sign Test, McNemar, Q)", "Table 5.2:"),
    ("Table 5.3: Claim-Level Error Decomposition, Attribution and Disclaimer Rates", "Table 5.3:"),
    ("Table 5.4: Metric-Wise Outcome Breakdown Across Systems A, B, and C", "Table 5.4:"),
    ("Table 5.5: Objective 4 Matched-Length Distractor & Padded Controls (N = 10)", "Table 5.5:"),
    ("Table 5.6: Documented Distractor Cross-Entity Contamination Excerpts", "Table 5.6:"),
    ("Table 5.7: Numerical Scale-Shift Breakdown Across NIFTY 50 Mega-Caps", "Table 5.7:"),
    ("Table 5.8: Relative Tolerance Sensitivity Sweep Across Stored Outputs", "Table 5.8:"),
    ("Table 5.9: System C Compute Distribution and Pass-2 Trigger Breakdown", "Table 5.9:"),
    ("Table 5.10: Factorial Component Ablation & Negative-CAGR Prompt Isolator", "Table 5.10:"),
    ("Table 5.11: Out-of-Sample Holdout Generalization (25 Midcap 150 + 10 MFs)", "Table 5.11:"),
    ("Table 6.1: Closure Matrix Across Research Questions (RQ1\u2013RQ5) and Predictions", "Table 6.1:"),
    ("Table C.1: Prompt Architecture Specifications Across Experimental Conditions", "Table C.1:"),
    ("Table C.2: Worked End-to-End Trace Across RELIANCE and AMFI Scheme 150902", "Table C.2:"),
]

FIGURE_ITEMS: List[Tuple[str, str]] = [
    ("Figure 3.1: Experimental Pipeline and Two-Pass Verification Architecture", "Figure 3.1:"),
    ("Figure 4.1: Multi-Asset Corpus Composition and Sectoral Coverage", "Figure 4.1:"),
    ("Figure 4.2: Empirical Magnitude Error Distribution and Tokenization Hypothesis", "Figure 4.2:"),
    ("Figure 4.3: Corpus Dynamic Range and BPE Sub-Word Fragmentation Mechanics", "Figure 4.3:"),
    ("Figure 5.1: Three-System Mean FFS Across Equity and Fund Cohorts", "Figure 5.1:"),
    ("Figure 5.2: Error Decomposition, Feed Attribution and Disclaimer Presence", "Figure 5.2:"),
    ("Figure 5.3: Open-Corpus Hybrid Retrieval and Distractor Control", "Figure 5.3:"),
    ("Figure 5.4: Mega-Cap Scale-Shift Elimination and Pass-2 Repair", "Figure 5.4:"),
    ("Figure 5.5: Pass-2 Verify-Regenerate Rescues, Trigger Audit and Runtime", "Figure 5.5:"),
    ("Figure 5.6: Metric-Wise Audit Matrix and Negative 1-Year CAGR Sign Erasures", "Figure 5.6:"),
    ("Figure 5.7: Factorial Component Ablation and Unseen Midcap/AMFI Holdout", "Figure 5.7:"),
]


def build_body_html() -> str:
    f31 = b64_img("fig3_1_architecture_pipeline.png")
    f41 = b64_img("fig4_1_corpus_composition.png")
    f42 = b64_img("fig4_2_root_cause_scale_collapse.png")
    f43 = b64_img("fig4_3_bpe_tokenization_and_corpus_eda.png")
    f1 = b64_img("fig1_three_system_ffs.png")
    f2 = b64_img("fig2_error_taxonomy.png")
    f3 = b64_img("fig3_retrieval_ablation.png")
    f4 = b64_img("fig4_megacap_rescue_and_crag.png")
    f55 = b64_img("fig5_5_crag_and_compute_profile.png")
    f56 = b64_img("fig5_6_metric_matrix_and_sign_erasure.png")
    f57 = b64_img("fig5_7_ablation_and_holdout.png")

    html = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Main Body</title>
<style>__BODY_CSS__</style>
</head>
<body>

<!-- ==================== CHAPTER 1 ==================== -->
<section class="chapter-first">
  <div class="ch-num">CHAPTER 1</div>
  <div class="ch-title">INTRODUCTION</div>

  <div class="h-lvl1">1.1 Background of the Study</div>
  <p>Indian household participation in domestic capital markets has broadened considerably over the last several years, visible in expanding demat account registrations (NSE India, 2024) and regular monthly Systematic Investment Plan (SIP) flows into equity mutual funds (AMFI, 2026). Individual savers now research both direct stocks and pooled fund schemes on their own. Understanding those products requires reading quarterly profit-and-loss statements, balance sheets, shareholding disclosures, and trailing return tables. Compact language models can rewrite dense tables into short, readable paragraphs, yet fluency in prose often hides subtle errors in the underlying figures.</p>
  <p>Accuracy across financial numbers carries practical consequences for retail readers. A short company note that misstates Trailing Twelve Months (TTM) revenue, net profit after tax (PAT), Debt-to-Equity ratio, promoter ownership, Net Asset Value (NAV), or multi-year Compound Annual Growth Rate (CAGR) alters how an investor judges risk and profitability. Independent analysts and small fintech teams also prefer running quantized Small Language Models (SLMs) on local hardware rather than calling external cloud APIs, both to protect user query privacy and to keep inference costs predictable.</p>
  <p>Domestic Indian filings pose formatting difficulties rarely seen in U.S. or European benchmarks. Listed Indian companies report figures in Indian Rupees (INR) per Crore (10<sup>7</sup>) and group large numbers under the two-digit lakh comma convention, placing the first comma after three digits and subsequent commas every two digits (such as <code>11,99,033</code> for roughly 1.199&nbsp;million Crore). When compact open-weight models read ungrouped floats or guess figures from training memory, sub-word Byte-Pair Encoding (BPE) splits long digit runs unpredictably. The resulting text frequently fabricates metrics outright or shifts values by two to three orders of magnitude.</p>
  <p>Most automated factuality research evaluates English encyclopedic text or short U.S. SEC filing questions, leaving practical gaps around complete Indian retail briefings. Three questions sit at the centre of this work: whether explicit zero-shot abstention rules restrain fabrication in a 3B local model, why standard vector retrieval succeeds on mutual funds yet slips on mega-cap equities, and whether hybrid retrieval combined with Indian-comma formatting and lightweight corrective checks fixes those errors locally.</p>

  <div class="h-lvl1">1.2 Problem Statement</div>
  <p>Existing financial RAG literature focuses largely on single-hop arithmetic or isolated table lookup rather than multi-attribute retail narratives. When prompted without external documents, instruction-tuned 3B models commonly open with a nominal knowledge-cutoff caveat and immediately follow it with plausible but invented revenue and profit numbers. Adding retrieved source chunks solves memory fabrication only in part. Pure dense vector search often mixes up issuers with shared conglomerate prefixes or near-identical index fund titles once ticker filters are disabled, while single-pass decoders still misread long raw floats and omit provenance tags.</p>
  <p>Regulatory expectations in India add another requirement. Under the Securities and Exchange Board of India (SEBI) Investment Advisers Regulations (SEBI, 2013) and Listing Obligations and Disclosure Requirements (SEBI, 2015), informational market tools must separate factual reporting from unregistered personalized advice and maintain source traceability. A working pipeline for this setting therefore has to handle ingestion, unfiltered entity disambiguation, lakh/crore numeric stability, claim checking, and non-advice disclaimers together.</p>

  <div class="h-lvl1">1.3 Aim and Objectives</div>
  <p>Following the August 2026 research proposal, this study evaluates whether Retrieval-Augmented Generation reduces quantitative slot errors and lifts the <em>Reference-Grounded Slot Accuracy</em> (tracked via the fixed-denominator Financial Faithfulness Score, FFS) of plain-language summaries across active Indian equities and open-ended mutual funds compared with zero-context prompting. The 10 granular objectives from the approved proposal map directly onto five implemented workstreams:</p>
  <ol class="tpl-list">
    <li><strong>Benchmark &amp; Literature Synthesis (Proposal Objectives 1–2):</strong> Synthesize RAG, sub-word numeracy, and Indian regulatory literature, and assemble an auditable multi-asset corpus across all NSE NIFTY 100 equities (<em>n</em>&nbsp;=&nbsp;100) and 40 AMFI Direct Growth funds covering 519 non-null reference targets.</li>
    <li><strong>System Comparison (Proposal Objectives 3–4):</strong> Compare zero-context prompting (System&nbsp;A), symbol-filtered Vector RAG over raw text (System&nbsp;B), and an unfiltered hybrid architecture pairing top-level normalized anchors with a deterministic two-pass verify-regenerate loop (System&nbsp;C) on quantized local 3B weights.</li>
    <li><strong>Deterministic Slot Verification (Proposal Objectives 5–7):</strong> Apply fixed-denominator regex claim extraction with human audit checks, tracking scalar accuracy beside explicit feed attribution and informational non-advice disclaimer rates rather than evaluating uncalibrated prose readability.</li>
    <li><strong>Exploratory Cross-Asset Comparison &amp; Confound Controls (Proposal Objectives 8–10):</strong> Contrast equity and fund error mechanisms across 140 securities, test matched-length distractors alongside clean-context padding across 10 mega-cap stocks (RQ5), and isolate retrieval, formatting, and prompt-anchor contributions via factorial ablations.</li>
    <li><strong>Out-of-Sample Holdout Confirmation (Proposal Scope Extension):</strong> Address the proposal's large-cap-only scope restriction by testing zero-tuning retrieval and single-pass versus two-pass generation over a disjoint 35-asset holdout cohort of 25 NIFTY Midcap 150 equities and 10 unseen AMFI Direct Growth funds.</li>
  </ol>

  <div class="h-lvl1">1.4 Research Questions</div>
  <p>Five research questions structure the evaluation, retaining the four questions defined in the approved proposal (RQ1–RQ4) plus a matched-token confounder check (RQ5):</p>
  <ol class="tpl-list">
    <li><strong>RQ1:</strong> To what extent does retrieval grounding reduce invented figures and missing-slot failures compared with zero-context prompting in a compact local SLM?</li>
    <li><strong>RQ2:</strong> Does Hybrid Reciprocal Rank Fusion paired with top-level normalized anchoring and deterministic two-pass verification (System&nbsp;C) achieve higher slot accuracy than both Prompt-Only generation and baseline Vector RAG, and which individual components drive the improvement?</li>
    <li><strong>RQ3:</strong> Do quantitative accuracy and error shapes differ systematically between multi-digit Indian corporate Crore statements and shorter mutual-fund NAV/CAGR series?</li>
    <li><strong>RQ4:</strong> Which numerical errors (such as lakh/crore decimal shifts, unary sign drops, null-slot fabrications, or sibling-scheme swaps) and governance omissions still appear even when relevant source text is retrieved?</li>
    <li><strong>RQ5 (Confounder Control):</strong> When prompt length is matched or padded with unrelated corporate text, does slot faithfulness still depend on entity-matched evidence rather than token budget alone?</li>
  </ol>

  <div class="h-lvl1">1.5 Scope of the Study</div>
  <p>The primary benchmark covers 140 regulated Indian retail securities spanning two formats: all 100 NSE NIFTY 100 constituents (50 NIFTY 50 and 50 NIFTY Next 50 firms; 96 Consolidated and four Standalone filings) audited across TTM Revenue (INR Crore), TTM Net Profit (INR Crore), Debt-to-Equity ratio, and Promoter Holding percentage, paired with a convenience sample of 40 active Indian Direct Growth mutual funds aligned to NAV date <code>2026-11-23</code> across Latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%). Whereas the August 2026 proposal scoped equity coverage solely to NIFTY 50 large caps and listed P/E, Expense Ratio, and Exit Load as target slots, the executed study expanded equities to NIFTY 100, retained Stock P/E as an auxiliary ratio beside TTM fundamentals, kept unavailable AMC fee fields and Vodafone Idea's negative-equity Debt-to-Equity explicitly <code>null</code>, and added a strictly unseen 35-asset holdout set (25 NIFTY Midcap 150 stocks and 10 unseen Direct Growth funds) evaluated inside a 175-document index.</p>
  <p>This dissertation assesses numeric slot faithfulness, explicit source-feed attribution, and non-advice disclaimer presence only. It does not evaluate price prediction, portfolio construction, investor comprehension, prose fluency, or full legal compliance. All language-model experiments ran offline via quantized 3B local weights at zero sampling temperature.</p>

  <div class="h-lvl1">1.6 Significance of the Study</div>
  <p>Separating retrieval crowding, inline dense-table distraction, unary minus erasure, and missing attribution provides concrete design evidence for small local fintech deployments. Rather than assuming RAG alone prevents numeric distortion, the controlled ablations distinguish what top-level anchors fix from what requires hybrid lexical-dense search, deterministic post-processing suffixes, or permanent <code>null</code>-slot checks.</p>
  <p>All three proposal commitments are fulfilled alongside reproducible logs: comparative benchmarks across 140 NIFTY 100/AMFI assets plus 35 unseen Midcap/MF assets, a deterministic fixed-denominator verifier verified via a 105-output stratified manual audit, and raw JSON logs across every claim and ablation arm.</p>

  <div class="h-lvl1">1.7 Structure of the Study</div>
  <p>Chapter&nbsp;2 reviews prior research on hallucination classification, hybrid sparse-dense retrieval, corrective verification loops, financial QA suites, and Indian disclosure rules. Chapter&nbsp;3 details dataset construction, HTML/XBRL parsers, System&nbsp;A–C pipelines, evaluation formulas, and proposal reconciliation. Chapter&nbsp;4 analyses sector mix, raw numeric tokenization, and open-corpus retrieval behaviour. Chapter&nbsp;5 presents cohort FFS scores, hypothesis tests, distractor controls, scale-shift fixes, and error audits. Chapter&nbsp;6 summarizes main conclusions and practical engineering recommendations.</p>
</section>

<!-- ==================== CHAPTER 2 ==================== -->
<section class="chapter-start">
  <div class="ch-num">CHAPTER 2</div>
  <div class="ch-title">LITERATURE REVIEW</div>

  <div class="h-lvl1">2.1 Introduction</div>
  <p>Building dependable plain-language briefings for retail investors sits at the intersection of five technical threads: hallucination taxonomies and atomic scoring, numerical representation under sub-word tokenization, hybrid sparse-dense retrieval geometry, self-correction and corrective verification loops, and financial question answering under Indian market regulation. While recent work has advanced each thread individually, published benchmarks predominantly assume English U.S. dollar reporting and server-scale GPU budgets. This chapter critically examines the relevant studies across all five themes and explains why Indian retail disclosures require a unified, formatting-aware architecture runnable within 8&nbsp;GB of local memory.</p>

  <div class="h-lvl1">2.2 Hallucination Taxonomies, Sub-Word Numeracy and Claim-Level Evaluation</div>
  <p>Autoregressive transformers generate text by predicting sequential token probabilities rather than querying structured ledgers, leaving factual reliability vulnerable whenever figures fall outside dense pre-training coverage. Early survey work by Ji et&nbsp;al. (2023) distinguishes intrinsic hallucinations, which directly contradict supplied source text, from extrinsic hallucinations, which introduce claims unverifiable from the input context. Extending this taxonomy, Huang et&nbsp;al. (2025) separate factuality failures against external world knowledge from faithfulness failures against retrieved evidence or task instructions. Both failure modes sharpen in compact quantized models around 3B parameters, whose constrained weight matrices cannot memorize volatile corporate earnings or little-cited fund histories and instead produce plausible templates populated with fabricated numbers.</p>

  <div class="h-lvl2">2.2.1 Numerical Representation and Sub-Word Tokenization Fragility</div>
  <p>Before retrieval or prompt design takes effect, language models struggle at the token level with multi-digit numerals. Spithourakis and Riedel (2018) showed that standard vocabulary memorization ignores continuous magnitude, whereas separating numerals hierarchically from lexical words drops numeric perplexity by two orders of magnitude on clinical notes (18% MAPE reduction) and four orders of magnitude on scientific articles (54% MAPE reduction). Probing representations directly, Wallace et&nbsp;al. (2019) demonstrated that contextual embeddings retain local magnitude only within numbers frequently seen during training and degrade sharply when extrapolating across longer spans or unusual magnitudes.</p>
  <p>Subsequent architectural studies pinpointed sub-word segmentation as a primary cause of digit instability. Thawani et&nbsp;al. (2021) organized numeracy across granularity (exact versus approximate) and contextual grounding, evaluating 18 encoders and showing that byte-pair sub-words scatter numeric place value across unrelated vocabulary entries. Nogueira, Jiang and Lin (2021) confirmed that standard sub-word tokenizers fail outright on basic addition once operands exceed five digits, whereas adding explicit place-value markers recovers exact multi-digit manipulation up to 60 digits. Similarly, Golkar et&nbsp;al. (2023) proposed continuous scalar scaling (<em>xVal</em>) in place of discrete digit tokens because discrete BPE splits obscure decimal magnitude, though continuous heads require training models from scratch rather than prompting pre-trained weights.</p>
  <p>Critically for inference-time engineering over frozen off-the-shelf models, Singh and Strouse (2024) established that standard left-to-right Byte-Pair Encoding induces stereotyped off-by-one and carry errors because human and tabular place value operates right-to-left from the units digit. Enforcing explicit three-digit Western comma separators at inference time restored right-to-left chunk alignment and sharply improved arithmetic in frontier models. Indian disclosures add two distinct hypotheses: monetary values appear in INR Crore under two-digit lakh grouping (<code>11,99,033</code>) rather than Western three-digit commas, and dense multi-year statutory tables surround summary numbers with historical look-alike rows. Whether Indian comma formatting alone eliminates compact-model scale shifts or whether structured key-value anchor placement is also required must be resolved through controlled ablation.</p>

  <div class="h-lvl2">2.2.2 Atomic Claim Decomposition and Evaluator Biases</div>
  <p>Surface overlap metrics fail on financial prose because a single swapped decimal inside an otherwise fluent paragraph invalidates an investment summary. Min et&nbsp;al. (2023) introduced <em>FActScore</em>, breaking long biographies into atomic factual propositions verified independently against external sources. Adapting atomic decomposition to equity and mutual-fund metrics exposes a dangerous denominator flaw if implemented naively: scoring precision solely over attempted claims rewards an evasive model that skips revenue and profit lines to report only one easy ratio. Manakul, Liusie and Gales (2023) proposed zero-resource <em>SelfCheckGPT</em>, flagging hallucinations via stochastic variance across sampled generations. Under deterministic greedy decoding (<code>temperature = 0.0</code>), however, sample variance drops to zero, allowing repeated template fabrications to pass undetected. Meanwhile, Zheng et&nbsp;al. (2023) documented verbosity, self-enhancement, and position biases in LLM-as-a-judge protocols, supporting deterministic regex extraction and exact tolerance bounds over secondary generative judges in quantitative finance.</p>

  <div class="h-lvl1">2.3 Retrieval-Augmented Generation, Sparse-Dense Geometry and Hybrid Fusion</div>
  <p>Lewis et&nbsp;al. (2020) codified Retrieval-Augmented Generation (RAG), coupling parametric decoders with non-parametric passage stores so generation tracks verifiable external corpora. As reviewed by Gao et&nbsp;al. (2024), architectures progressed from single-shot retrieve-and-read pipelines through pre-retrieval query rewriting and post-retrieval reranking. In dense passage retrieval (Karpukhin et&nbsp;al., 2020), dual encoders project queries and documents into fixed-width dense vectors scored by cosine similarity, excelling at semantic paraphrase but struggling on rare identifiers.</p>
  <p>Luan et&nbsp;al. (2021) proved analytically and empirically that fixed-dimensional dense vectors suffer an information-capacity bottleneck whenever retrieval demands exact lexical matching over rare named entities or alphanumeric codes. Token-level late interaction architectures such as <em>ColBERT</em> (Khattab and Zaharia, 2020) recover fine-grained matching via multi-vector token matrices, while learned sparse expansion models such as <em>SPLADE</em> (Formal, Piwowarski and Clinchant, 2021) and unified multi-granularity encoders such as <em>BGE-M3</em> (Chen et&nbsp;al., 2024) jointly learn dense, multi-vector, and sparse lexical signals at substantially higher index or parameter cost. On an 8&nbsp;GB local workstation, lightweight ONNX embeddings in Chroma (Chroma, 2024) paired with in-memory Okapi BM25 (Robertson and Zaragoza, 2009) preserve exact ticker and scheme-code matches without multi-gigabyte encoder overhead. Because unbounded BM25 log-odds and bounded dense cosine similarities inhabit incompatible scales, Cormack, Clarke and B&uuml;ttcher (2009) introduced unsupervised Reciprocal Rank Fusion (RRF). Unfiltered Indian financial indexes test this fusion directly: conglomerate issuers share lexical stems (<code>TATACAP</code>, <code>TATACONSUM</code>, <code>TATASTEEL</code>), tickers contain ampersands (<code>M&amp;M</code>) stripped by naive tokenizers, and mutual-fund names differ by subtle plan or index suffixes.</p>

  <div class="h-lvl1">2.4 Iterative Verification Loops, Constrained Decoding and Meta-Benchmarks</div>
  <p>Accurate retrieval still leaves generation vulnerable to copy errors, decimal drift, and omitted attribution. Iterative self-improvement frameworks such as <em>Self-Refine</em> (Madaan et&nbsp;al., 2023) and <em>Reflexion</em> (Shinn et&nbsp;al., 2023) prompt a model to critique and rewrite its own drafts across turns, whereas <em>Self-RAG</em> (Asai et&nbsp;al., 2024) trains specialized reflection tokens inside a fine-tuned model. Separately, Yan et&nbsp;al. (2024) introduced Corrective Retrieval-Augmented Generation (<em>CRAG</em>), which deploys a lightweight trained retrieval evaluator between document fetch and generation so ambiguous or low-scoring contexts trigger knowledge refinement and external web-search fallback. Unlike Yan et&nbsp;al.'s web-augmented retrieval evaluator, deterministic chunk verification aligns more closely with externally grounded Self-Refine: an inspectable rule checker audits a draft strictly against the retrieved local passage and requests a single corrective pass when numeric slots or provenance tags fail.</p>
  <p>An orthogonal line of work constrains surface syntax at decode time: Willard and Louf (2023) compile regular expressions and context-free grammars into finite-state logit masks (<em>Outlines</em>) so compact decoders cannot violate JSON schemas or bracketed citation tags. Finite-state constrained decoding guarantees structural well-formedness cleanly, yet regex grammars alone cannot verify semantic identity between prose clauses and ground-truth scalars when a decoder hallucinates a wrong-row metric or drops a unary minus sign inside a syntactically valid number token. Meanwhile, evaluation suites probe complementary failure facets: <em>TRUE</em> (Honovich et&nbsp;al., 2022) tests NLI factual consistency; <em>ALCE</em> (Gao et&nbsp;al., 2023) measures inline citation support; <em>RAGAS</em> (Es et&nbsp;al., 2024) scores context relevance via LLM judges; <em>FAVA</em> (Mishra et&nbsp;al., 2024) trains a secondary span editor; and <em>HaluBench</em> (Ravi et&nbsp;al., 2024) alongside <em>PHANTOM</em> (Ji et&nbsp;al., 2025) score SEC filing QA. General NLI judges often miss INR Crore scale shifts and auxillary critic models breach compact 8&nbsp;GB RAM envelopes.</p>

  <div class="h-lvl1">2.5 Financial LLMs, Tabular Benchmarks and Indian Regulatory Context</div>
  <p>Domain benchmarks in financial NLP fall largely into US corporate table QA and large-parameter pre-training. Wu et&nbsp;al. (2023) trained <em>BloombergGPT</em> (50B parameters) over mixed general and proprietary text, while Yang, Liu and Wang (2023) released <em>FinGPT</em> for open market feeds and lightweight adaptation. On tabular numerical QA, <em>TAT-QA</em> (Zhu et&nbsp;al., 2021) pairs hybrid annual-report tables and prose paragraphs across 16,552 numerical questions, showing sequence-tagging baselines lag human experts by over 30 F1 points. Extending single-turn earnings calculation in <em>FinQA</em> (Chen et&nbsp;al., 2021), <em>ConvFinQA</em> (Chen et&nbsp;al., 2022) measures multi-turn numerical reasoning chains across SEC filings, while <em>FinanceBench</em> (Islam et&nbsp;al., 2023) recorded 81% incorrect or refused responses in GPT-4-Turbo with vanilla vector search, and <em>FAITH</em> (Zhang et&nbsp;al., 2025) targets intrinsic table contradiction detection.</p>
  <p>Transferring these benchmarks to India exposes gaps across unit formatting and governance. Retail participation has scaled steadily through domestic demat accounts and monthly SIPs (NSE India, 2024; AMFI, 2026), grounded in NSE filings, Screener.in statements (NSE India, 2026), and public index archives (Rao, 2021). Regulatory framing under SEBI (2013; 2015) separates informational summarization from unregistered personalized investment advice and enforces disclosure fidelity, reinforced by SEBI (2025) and the Reserve Bank of India FREE-AI guidelines (RBI, 2025). Open local stacks using quantized Llama 3.2 (Meta AI, 2024) inside Ollama (Ollama, 2024) with reproducible tokenization (<code>tiktoken</code>, OpenAI, 2023) and paired non-parametric tooling (<code>SciPy</code>, Virtanen et&nbsp;al., 2020) allow researchers to test whether Indian numerical formatting, prompt anchors, and disclaimer checks hold offline.</p>

  <div class="h-lvl1">2.6 Related Research Publications Comparison</div>
  <p>Table&nbsp;2.1 positions representative numeracy, retrieval, constrained-decoding, and financial QA studies against the architectural requirements examined here.</p>

  <table class="acad-tbl">
    <caption>Table 2.1: Comparative Positioning Against Representative Numeracy, Factuality and Financial QA Frameworks</caption>
    <thead>
      <tr>
        <th>Framework / Authors</th>
        <th>Domain &amp; Primary Task</th>
        <th>Core Mechanism / Verification</th>
        <th>Identified Gap for Indian Retail Investment Summaries</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Wallace et&nbsp;al. (2019); Singh &amp; Strouse (2024)</strong></td><td>Probing numeracy &amp; frontier LLM arithmetic</td><td>Embedding probes &amp; right-to-left comma triplets</td><td>Establish Western 3-digit delimiter gains without isolating Indian commas versus structured prompt anchors.</td></tr>
      <tr><td><strong>Luan et&nbsp;al. (2021); Formal et&nbsp;al. (2021); Chen et&nbsp;al. (2024)</strong></td><td>Dense capacity limits &amp; hybrid/sparse retrieval</td><td>Dual-encoder bounds, SPLADE, BGE-M3</td><td>Require heavy encoder footprints or omit Indian ticker/AMC prefix crowding on compact 8&nbsp;GB stacks.</td></tr>
      <tr><td><strong>TAT-QA / FinQA / ConvFinQA</strong> (Zhu et&nbsp;al., 2021; Chen et&nbsp;al., 2021; 2022)</td><td>Hybrid table-prose &amp; multi-turn SEC arithmetic</td><td>Tagging &amp; symbolic program execution</td><td>Evaluate USD derivation spans rather than multi-slot prose generation, source tags, and disclaimers.</td></tr>
      <tr><td><strong>TRUE / ALCE / RAGAS</strong> (Honovich et&nbsp;al., 2022; Gao et&nbsp;al., 2023; Es et&nbsp;al., 2024)</td><td>General NLI consistency &amp; RAG judges</td><td>Trained NLI or LLM-as-a-judge prompting</td><td>Insensitive to 100&times;–1,000&times; Indian Crore collapses and subject to 3B judge bias (Zheng et&nbsp;al., 2023).</td></tr>
      <tr><td><strong>BloombergGPT / FinGPT / FinanceBench</strong> (Wu et&nbsp;al., 2023; Yang et&nbsp;al., 2023; Islam et&nbsp;al., 2023)</td><td>Financial LLMs &amp; SEC 10-K/10-Q QA</td><td>50B pre-training / LoRA / frontier RAG audit</td><td>Focus on U.S. GAAP or server-grade VRAM; omit Indian Crore magnitudes and local edge constraints.</td></tr>
      <tr><td><strong>Outlines / CRAG / Self-Refine / FAITH</strong> (Willard &amp; Louf, 2023; Yan et&nbsp;al., 2024; Madaan et&nbsp;al., 2023; Zhang et&nbsp;al., 2025)</td><td>Guided grammar, retrieval fallback, self-edit &amp; tabular audit</td><td>FSM token masking, trained retrieval evaluator, iterative rewrite</td><td>Syntax masks omit scalar grounding; CRAG relies on web fallback; none isolate Indian Crore scaling vs. unary sign drops locally.</td></tr>
      <tr><td><strong>Current Study (System&nbsp;C)</strong></td><td>NSE NIFTY 100 &amp; Midcap 150 Equities + AMFI Funds</td><td>Hybrid RRF, top anchors, fixed |<em>G</em>| check &amp; two-pass loop</td><td>Combines unfiltered retrieval, factorial format/anchor isolation, explicit feed attribution, and unseen holdout checks locally.</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">2.7 Discussion</div>
  <p>Cross-examining these threads exposes four architectural gaps rather than isolated problems. First, sub-word BPE splits coincide with multi-order scalar errors (Nogueira et&nbsp;al., 2021; Singh and Strouse, 2024), yet dense tabular chunks in real filings simultaneously introduce layout distraction alongside grouping commas, requiring factorial testing of Indian commas against structured key-value anchors. Second, dense retrieval capacity bottlenecks (Luan et&nbsp;al., 2021) surface sharply on ampersand tickers and shared Indian AMC fund prefixes, making sparse-dense fusion valuable even before large encoders like BGE-M3 are introduced. Third, because grammar constraints (Willard and Louf, 2023) only validate syntax and web-fallback CRAG (Yan et&nbsp;al., 2024) breaks offline assumptions, compact local models need chunk-grounded generate-verify loops focused strictly on numeric fidelity. Fourth, non-advice disclaimer and explicit provenance checks reflect SEBI (2025) and RBI FREE-AI (2025) disclosure priorities even though full legal adjudication lies beyond prose verification.</p>

  <div class="h-lvl1">2.8 Summary</div>
  <p>Prior work supplies atomic decomposition, RRF retrieval, constrained generation, and self-correction primitives (Table&nbsp;2.1), while leaving open which formatting versus prompt-anchor controls prevent Indian Crore errors on compact quantized models and how well hybrid retrieval generalizes to unseen mid-cap stocks. Chapter&nbsp;3 sets out the data pipeline, algorithm specifications, factorial ablation design, holdout validation protocol, and threats-to-validity controls.</p>
</section>

<!-- ==================== CHAPTER 3 ==================== -->
<section class="chapter-start">
  <div class="ch-num">CHAPTER 3</div>
  <div class="ch-title">RESEARCH METHODOLOGY</div>

  <div class="h-lvl1">3.1 Introduction</div>
  <p>All stages of acquisition, parsing, indexing, local generation, and statistical testing run through deterministic Python pipelines pinned to static November 2026 disclosures. Fixing static snapshots guarantees that measured accuracy differences across prompting, vector retrieval, hybrid retrieval, and two-pass verification reflect architectural controls rather than market fluctuations or upstream webpage edits. Software module names and raw symbol tables are consolidated in Table&nbsp;3.3 and Appendix&nbsp;C so the narrative below focuses on design logic, mathematical definitions, and experimental controls.</p>

  <div class="h-lvl1">3.2 Research Methodology</div>

  <div class="h-lvl2">3.2.1 Data Selection, Investment Contexts and Screening Funnel</div>
  <p>Two complementary asset pools model how Indian retail investors allocate capital across individual stocks and managed mutual funds. On the equity side, automated NSE index ingestion spans the entire 100-stock NIFTY 100 universe, comprising the 50 NIFTY 50 flagship blue-chips and the 50 NIFTY Next 50 large-to-mid challengers (NSE India, 2026; Screener.in, 2026). Every issuer resolved cleanly at UTC <code>2026-11-25T19:13:45Z</code> across 104 locally cached HTML filings (96 Consolidated and four Standalone fallbacks). Each stock supplies four target slots: TTM Revenue (INR Crore), TTM Net Profit/Loss (INR Crore), Debt-to-Equity ratio, and Promoter Holding percentage, alongside auxiliary top ratios (Market Cap, Stock P/E, ROCE, and ROE).</p>
  <p>On the mutual-fund side, automated queries hit public AMFI-backed historical NAV feeds (AMFI, 2026; MFapi.in, 2026) across 10 equity search keywords covering NIFTY 50, NIFTY Next 50, Sensex, Midcap 150, Smallcap 250, Large Cap, Flexi Cap, and Bluechip schemes. Rule-based filters retain only domestic open-ended Direct Plan Growth funds, excluding IDCW, dividend, segregated portfolio, and international feeder schemes (<code>us</code>, <code>s&amp;p 500</code>, <code>nasdaq</code>, and <code>overseas</code>). As summarized in Table&nbsp;3.1, 109 cached scheme payloads narrowed via history-length (&ge;250 daily points, removing 17 thin histories) and active-2026 recency checks (removing 17 stale plans) to 75 qualifying candidates. From those candidates, the first 40 active Direct Growth targets aligned to <code>2026-11-23</code> form a convenience benchmark subsample (31 Passive Index Funds and nine Active Equity Funds). To evaluate out-of-sample generalization cleanly without selection leakage, Section&nbsp;5.8 adds a strictly disjoint 35-asset holdout cohort of 25 randomly shuffled NIFTY Midcap 150 stocks and 10 additional unseen Direct Growth schemes (three unused cached candidates plus seven freshly fetched schemes).</p>

  <table class="acad-tbl">
    <caption>Table 3.1: Deterministic Multi-Asset Data Acquisition and Filtering Funnel (N = 140 Assets)</caption>
    <thead>
      <tr>
        <th>Screening Stage</th>
        <th>NSE Equities Pipeline</th>
        <th class="num">Equity Count</th>
        <th>AMFI Mutual Funds Pipeline</th>
        <th class="num">Fund Count</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Stage 1: Raw Discovery</strong></td>
        <td>NSE NIFTY 50 + NIFTY Next 50 constituent CSVs &amp; raw HTML cache</td>
        <td class="num">104 files</td>
        <td>10 search queries filtered for Indian Direct Growth (no IDCW/global)</td>
        <td class="num">109 files</td>
      </tr>
      <tr>
        <td><strong>Stage 2: History &amp; Recency</strong></td>
        <td>Consolidated primary fetch; Standalone fallback where consolidated absent</td>
        <td class="num">100 firms</td>
        <td>Require &ge;250 NAV rows (&minus;17) and latest NAV in 2026 (&minus;17 stale)</td>
        <td class="num">75 eligible</td>
      </tr>
      <tr>
        <td><strong>Stage 3: Ground-Truth Audit</strong></td>
        <td>96 Consolidated + four Standalone (<code>POWERINDIA</code>, <code>IRFC</code>, <code>SBILIFE</code>, <code>ENRIN</code>)</td>
        <td class="num">100 verified</td>
        <td>Select 40 active Direct Growth targets pinned to <code>2026-11-23</code> NAV</td>
        <td class="num">40 verified</td>
      </tr>
      <tr>
        <td><strong>Stage 4: Non-Null Slot Vector</strong></td>
        <td>4 slots/stock; <code>IDEA</code> negative net worth preserves <code>D/E = null</code></td>
        <td class="num">399 claims</td>
        <td>3 slots/fund (NAV, 1Y, 3Y CAGR); missing TER/Exit Load remain <code>null</code></td>
        <td class="num">120 claims</td>
      </tr>
    </tbody>
  </table>

  <div class="h-lvl2">3.2.2 Data Pre-processing and Accounting Edge-Case Rules</div>
  <p>Automated HTML, XBRL, and PDF parsers eliminate manual transcription across all disclosures. Where Screener annual tables lack an explicit trailing-twelve-month column (notably on banks and insurers), the ingestion rule sums the trailing four quarterly sales and net-profit rows directly, cross-validated against quarterly statement totals. Corporate Debt-to-Equity evaluates <code>Borrowings / (Equity Capital + Reserves)</code> strictly when total shareholders' equity is positive. Nine deposit-taking banks retain their positive published balance-sheet borrowings ratio in Screener source tables (distinguished via a bank-deposit flag rather than excluded, unlike customer deposits), whereas Vodafone Idea Ltd. (<code>IDEA</code>) carried INR&nbsp;1,08,343&nbsp;Crore share capital against INR&nbsp;&minus;1,52,641&nbsp;Crore reserves (INR&nbsp;&minus;44,298&nbsp;Crore negative net worth), so its Debt-to-Equity ratio remains explicitly <code>null</code>. On mutual funds, trailing 1-Year and 3-Year CAGRs annualize NAV ratios over a 15-day prior trading lookback using exact calendar days divided by 365.25.</p>

  <div class="h-lvl2">3.2.3 Dual Lexical-Dense Indexing and Query Construction</div>
  <p>Verified records serialize into plain-text documents pairing a single-line entity header (<code>Company: {name} (NSE Symbol: {sym})</code> or <code>Mutual Fund Scheme: {name} (AMFI Code: {code})</code>) with summary scalars, five-year annual histories, trailing quarters, and balance-sheet lines. For baseline System&nbsp;B diagnostics, equity scalars were intentionally serialized as bare unformatted floats (such as <code>1199033.0</code>) without Screener's display commas to test tokenizer vulnerability under raw numeric exports; Chapter&nbsp;5 later disentangles raw floats, plain integers, Western commas, Indian commas, and structured top-level anchors via controlled ablation. All 140 documents sit inside a ChromaDB HNSW cosine store (Chroma, 2024) using local ONNX <code>all-MiniLM-L6-v2</code> embeddings paired with an in-memory Okapi BM25 retriever (<em>k</em><sub>1</sub>&nbsp;=&nbsp;1.5, <em>b</em>&nbsp;=&nbsp;0.75) whose tokenizer preserves ampersands (<code>M&amp;M</code>) and six-digit AMFI codes intact.</p>
  <p>Canonical retrieval queries prepend metric keywords before the full issuer or scheme string: <code>"financial summary TTM revenue net profit debt equity {name}"</code> for stocks and <code>"latest NAV 1 year 3 year CAGR returns {name}"</code> for funds (live System&nbsp;B queries append symbol/code filters explicitly). Because canonical full-name queries behave close to entity linking on 140 distinct documents, Section&nbsp;4.4.1 also evaluates stripped short-form investor queries removing legal suffixes (<code>Limited</code>, <code>Ltd</code>, <code>- Direct Plan - Growth</code>) alongside exact-identifier and alias substring baselines.</p>

  <div class="h-lvl2">3.2.4 Hybrid RRF Retrieval and Top-Level Normalized Anchoring</div>
  <p>System&nbsp;B restricts ChromaDB lookups via an oracle ticker metadata filter, whereas System&nbsp;C searches the unfiltered corpus via dense-sparse Hybrid Reciprocal Rank Fusion (Algorithm&nbsp;1): blending top-15 dense cosine and top-15 BM25 candidates under <em>k</em>&nbsp;=&nbsp;60 plus a boilerplate-stripped line-one header overlap boost (<em>w</em>&nbsp;=&nbsp;0.03 heuristic default). Because pure two-list RRF caps at <code>2 / (60 + 1) = 0.0328</code>, a 0.03 header weight acts as a strong exact-title tiebreaker; Chapter&nbsp;4 sweeps <em>w</em> across <code>0.000–0.050</code> and pool depths <code>5–20</code> across both canonical and short noisy queries. Once retrieved, System&nbsp;C prepends a <code>[NORMALIZED ANCHORS]</code> key-value summary block formatted with 2-2-3 Indian Crore commas (Algorithm&nbsp;2) and an explicit bracketed provenance tag.</p>

  <div class="verbatim-quote" style="margin-left:0.6cm; text-align:left; font-size:10.5pt; line-height:1.38;">
    <strong>Algorithm 1: Unfiltered Hybrid RRF Retrieval with Header Entity Boost (<code>retrieve_hybrid</code>)</strong><br>
    <strong>Input:</strong> Query <em>q</em>, Dense Index <em>D</em>, BM25 Index <em>B</em>, stopwords <em>S</em> = {financial, summary, ltd, fund, direct, plan, growth, ...}, depth <em>M</em> = 15, RRF constant <em>k</em> = 60, overlap weight <em>w</em> = 0.03.<br>
    1.&nbsp;Retrieve ranked top-<em>M</em> candidates <em>R<sub>D</sub></em> &larr; <em>D</em>(<em>q</em>, <em>M</em>) and <em>R<sub>B</sub></em> &larr; <em>B</em>(<em>q</em>, <em>M</em>) with no metadata pre-filter.<br>
    2.&nbsp;Extract entity tokens <em>T<sub>q</sub></em> &larr; <code>tokenize</code>(<em>q</em>) \ <em>S</em>.<br>
    3.&nbsp;For each candidate document <em>d</em> &isin; <em>R<sub>D</sub></em> &cup; <em>R<sub>B</sub></em>:<br>
    &nbsp;&nbsp;&nbsp;&nbsp;a.&nbsp;<em>s</em><sub>RRF</sub>(<em>d</em>) &larr; <strong>1</strong>[<em>d</em> &isin; <em>R<sub>D</sub></em>]/(<em>k</em> + rank<sub><em>D</em></sub>(<em>d</em>)) + <strong>1</strong>[<em>d</em> &isin; <em>R<sub>B</sub></em>]/(<em>k</em> + rank<sub><em>B</em></sub>(<em>d</em>)).<br>
    &nbsp;&nbsp;&nbsp;&nbsp;b.&nbsp;Extract line-one header tokens <em>T</em><sub>hdr</sub>(<em>d</em>) &larr; <code>tokenize</code>(first line of <em>d</em>) \ <em>S</em>.<br>
    &nbsp;&nbsp;&nbsp;&nbsp;c.&nbsp;Compute normalized overlap <em>O</em>(<em>q</em>, <em>d</em>) &larr; |<em>T<sub>q</sub></em> &cap; <em>T</em><sub>hdr</sub>(<em>d</em>)| / max(1, min(|<em>T<sub>q</sub></em>|, |<em>T</em><sub>hdr</sub>(<em>d</em>)|)).<br>
    &nbsp;&nbsp;&nbsp;&nbsp;d.&nbsp;Final score <em>s</em>(<em>d</em>) &larr; <em>s</em><sub>RRF</sub>(<em>d</em>) + <em>w</em> &middot; <em>O</em>(<em>q</em>, <em>d</em>).<br>
    4.&nbsp;<strong>Return</strong> top-ranked document arg&nbsp;max<sub><em>d</em></sub>&nbsp;<em>s</em>(<em>d</em>).
  </div>

  <p>Once retrieval completes, <code>_augment_chunk_for_system_c</code> parses quantitative fields from the selected passage and converts magnitudes into canonical 2-2-3 Indian lakh grouping via <code>_format_indian_number</code> (Algorithm&nbsp;2), turning raw floats such as <code>1199033.0</code> into <code>INR 11,99,033 Crore</code> and appending both a <code>Normalized Indian-Comma Anchor Values</code> block and the verbatim <code>Mandatory Citation Tag</code> directly into the Pass-1 prompt context.</p>

  <div class="verbatim-quote" style="margin-left:0.6cm; text-align:left; font-size:10.5pt; line-height:1.38;">
    <strong>Algorithm 2: Canonical 2-2-3 Indian-Comma Anchor Transformation (<code>_format_indian_number</code>)</strong><br>
    <strong>Input:</strong> Scalar float <em>x</em>, slot type (INR Crore currency vs.&nbsp;ratio/NAV/CAGR), chunk provenance header <em>H</em>.<br>
    1.&nbsp;Preserve sign prefix <em>&sigma;</em> &larr; "&minus;" if <em>x</em> &lt; 0 else ""; let <em>v</em> &larr; |<em>x</em>|.<br>
    2.&nbsp;If <em>x</em> represents INR Crore magnitude: round integer string <em>I</em> &larr; str(int(round(<em>v</em>))); if |<em>I</em>| &le; 3 return <em>&sigma;I</em>; else take trailing 3 digits <em>L</em> &larr; <em>I</em>[&minus;3:] and partition prefix <em>P</em> &larr; <em>I</em>[:&minus;3] right-to-left in 2-digit groups joined by commas &rarr; <em>&sigma;</em> + join(<em>P</em><sub>2</sub>, ",") + "," + <em>L</em>.<br>
    3.&nbsp;Append line <code>Normalized Indian-Comma Anchor Values</code> plus mandatory tag (<code>[Source: Screener.in/NSE (scope), period | H]</code> or <code>[Source: AMFI NAV History, Code c, Date t]</code>) to Pass-1 chunk.
  </div>

  <div class="h-lvl2">3.2.5 Corrective Verification and Two-Pass Verify-Regenerate Loop</div>
  <p>After Pass&nbsp;1 receives a candidate summary, the pipeline audits the draft deterministically against scalar values parsed directly from the retrieved top-1 chunk itself (Algorithm&nbsp;3), maintaining zero-oracle separation from offline evaluation ground-truth files. Because this mechanism performs single-chunk slot and string auditing rather than trained retrieval scoring with web search fallback as in CRAG (Yan et&nbsp;al., 2024), it functions strictly as an externally grounded generate-verify-regenerate loop related to Self-Refine (Madaan et&nbsp;al., 2023). Any missed numeric metric, unary minus flip, omitted source attribution, or missing non-advice disclaimer triggers a corrective Pass-2 prompt showing the draft beside exact chunk anchors.</p>

  <div class="verbatim-quote" style="margin-left:0.6cm; text-align:left; font-size:10.5pt; line-height:1.38;">
    <strong>Algorithm 3: Chunk-Grounded Two-Pass Verify-Regenerate Loop</strong><br>
    <strong>Input:</strong> Query <em>q</em>, augmented top-1 chunk <em>C</em><sup>+</sup>, expected asset type <em>&tau;</em> &isin; {equity, fund}.<br>
    1.&nbsp;<em>y</em><sub>1</sub> &larr; LLM(<em>q</em>, <em>C</em><sup>+</sup>, temp = 0.0); extract local chunk truth <em>G<sub>C</sub></em> directly from <em>C</em><sup>+</sup>.<br>
    2.&nbsp;Score <em>y</em><sub>1</sub> against <em>G<sub>C</sub></em> at &plusmn;0.5% tolerance; check (a) chunk slot match == 1.0, (b) source attribution present, and (c) non-advice disclaimer present.<br>
    3.&nbsp;If all three conditions hold: return <em>y</em><sub>1</sub> without Pass&nbsp;2.<br>
    4.&nbsp;Else: issue Pass-2 regeneration pairing <em>y</em><sub>1</sub> with explicit normalized values, mandatory source tag, and non-advice sentence; return <em>y</em><sub>2</sub>.
  </div>

  <div class="h-lvl2">3.2.6 Anchored Slot Extraction, Null-Slot Checks and Statistical Testing</div>
  <p>All outputs undergo identical automated evaluation rules. Before regex extraction, date sanitization purges ISO dates (<code>2026-11-23</code>), fiscal years (<code>FY2025-26</code>), month-year phrases, and prepositional years (<code>in 2023</code>) while removing commas and Markdown markers. Ordered slot patterns then locate the first numerical match per metric inside non-refusal sentences, negating Net Profit figures immediately preceded by loss markers (Section&nbsp;5.7 audits extractor precision and boundary artifacts across 105 stratified outputs). The evaluator also records declared <code>null</code> slots where prose still fabricates values, tracks strict bracketed source tags separately from explicit feed names (eliminating legacy false positives from echoed bare tickers or scheme codes), and computes FFS over the fixed non-null denominator |<em>G</em>|:</p>
  <div class="eq-block">
    Verified(<em>&#375;<sub>i</sub></em>, <em>g<sub>i</sub></em>) = 1 if |<em>&#375;<sub>i</sub></em> &minus; <em>g<sub>i</sub></em>| / |<em>g<sub>i</sub></em>| &le; 0.005 (or |<em>&#375;<sub>i</sub></em>| &lt; 0.01 for <em>g<sub>i</sub></em> = 0), else 0<br>
    Financial Faithfulness Score (FFS) = ( &Sigma;<sub><em>i</em>&isin;<em>G</em></sub> Verified(<em>&#375;<sub>i</sub></em>, <em>g<sub>i</sub></em>) ) / |<em>G</em>|
  </div>
  <p>Wrong extractions whose magnitude ratio |<em>&#375;<sub>i</sub></em>&nbsp;/&nbsp;<em>g<sub>i</sub></em>| lies within &plusmn;2% of powers 10<sup><em>k</em></sup> (<em>k</em>&nbsp;&isin;&nbsp;{&minus;3,&nbsp;&minus;2,&nbsp;&minus;1,&nbsp;1,&nbsp;2,&nbsp;3}) classify as scale-shift drift; remaining errors log as value hallucinations or abstentions. Attribution scoring distinguishes strict bracketed tags (<code>[Source: ...</code> or <code>(Source: ...</code>) from explicit data-feed references (naming <code>Screener.in</code> or <code>AMFI NAV History</code>) alongside presence of an informational non-advice suffix. Because both evaluation and Pass-2 auditing share chunk-local slot rules, Section&nbsp;5.6.4 also tests corrupted-chunk perturbations and entity source-tag consistency to establish audit boundaries.</p>

  <div class="h-lvl3">3.2.6.2 Fixed Denominator Rationale and Confirmatory vs. Exploratory Inference</div>
  <p>Pinning FFS to |<em>G</em>| prevents conservative models from inflating precision via selective abstention (earning 1/1 = 100% by skipping three hard metrics instead of 1/4 = 25%). Completeness (%) measures attempted coverage separately. Because FFS and claim error distributions are sharply boundary-skewed with massive outlier shifts, Chapter&nbsp;5 pairs mean &plusmn; SD with median (IQR) and non-parametric tests (SciPy; Virtanen et&nbsp;al., 2020). Critically, the initial 140-asset comparison evolved iteratively while diagnosing System&nbsp;B failures, so its C-vs-B contrast is treated as exploratory rather than strict confirmatory hypothesis testing; where only six of 140 pairs differ (134 ties), Chapter&nbsp;5 reports exact one-sided signed-rank <em>p</em>-values (Wilcoxon, 1945), exact binomial Sign tests, and non-tied rank-biserial correlations <em>r</em><sub>rb</sub>&nbsp;=&nbsp;(<em>W</em><sup>+</sup>&nbsp;&minus;&nbsp;<em>W</em><sup>&minus;</sup>)&nbsp;/&nbsp;<em>W</em><sub>tot</sub> beside tie-diluted <em>z</em>/&radic;<em>N</em>. Across the 519 paired within-asset claim slots, dependent Cochran's <em>Q</em> (<em>df</em>&nbsp;=&nbsp;2) and paired claim-level McNemar exact tests replace independence-assuming Pearson chi-square tests as primary inference, complemented by out-of-sample testing on 35 unseen Midcap/MF assets.</p>

  <div class="h-lvl1">3.3 Experimental Design, Ablation Controls and Hardware Telemetry</div>
  <p>Because System&nbsp;C bundles retrieval, formatting, anchoring, governance rules, and two-pass checking simultaneously while System&nbsp;B omits citations, disclaimers, and grouping commas by construction, three controlled follow-up experiments accompany the 140-asset run: (a) a factorial ablation across 15 equities isolating plain integers, Western commas, Indian commas, top anchors with raw floats, unfiltered Dense RAG, single-pass System&nbsp;C, two-pass System&nbsp;C, and a deterministic slot template; (b) a 10-fund negative-CAGR isolator plus clean-chunk padding and corrupted-chunk perturbations; and (c) an unseen 35-asset NIFTY Midcap 150 plus AMFI holdout comparing unfiltered Dense, a fair single-pass Western-comma Hybrid baseline given full citation/disclaimer instructions, and System&nbsp;C inside a 175-document index. Figure&nbsp;3.1 depicts the pipeline design without leaking empirical results, and Table&nbsp;3.2 reconciles all August 2026 proposal adaptations.</p>

  <div class="fig-wrap">
    <img src="__F31__" alt="Figure 3.1" style="max-height:9.0cm;">
    <div class="fig-cap"><strong>Figure 3.1:</strong> End-to-end comparative methodology illustrating verified NSE/AMFI ingestion, dual ChromaDB/BM25 indexing, Systems&nbsp;A–C workflows, and deterministic two-pass chunk verification.</div>
  </div>

  <table class="acad-tbl">
    <caption>Table 3.2: Reconciliation Between August 2026 Research Proposal and Final Executed Implementation</caption>
    <thead>
      <tr><th>Research Dimension</th><th>August 2026 Proposal Baseline</th><th>Final Executed Implementation (Dec 2026)</th><th>Empirical &amp; Engineering Justification</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Generative LLM &amp; Embedder</strong></td><td>OpenAI GPT-4o + <code>text-embedding-3-small</code> (Phase&nbsp;3 local fallback noted)</td><td>Local Ollama <code>llama3.2:3b</code> (Q4_K_M, 2.0&nbsp;GB, <code>temp=0.0</code>) + ONNX <code>all-MiniLM-L6-v2</code></td><td>Executes approved Phase&nbsp;3 fallback cleanly offline inside 2.58&nbsp;GB measured resident RAM at zero API cost.</td></tr>
      <tr><td><strong>Experimental Conditions</strong></td><td>Two conditions: Prompt-Only vs. Standard Top-5 Vector RAG</td><td>Systems&nbsp;A/B/C + factorial baselines, fair Hybrid Western, Distractor Controls &amp; Template</td><td>Isolates individual anchor vs. formatting mechanisms and provides non-strawman baselines.</td></tr>
      <tr><td><strong>Active Equity &amp; Fund Scope</strong></td><td>50 NIFTY 50 stocks (P/E, D/E, Prom%, Earnings) + Passive Funds (NAV, CAGR, TER, Load)</td><td>100 NIFTY 100 + 25 Midcap 150 holdout equities (Rev, PAT, D/E, Prom%) + 40+10 Funds</td><td>Overcomes proposal large-cap restriction; keeps Stock P/E auxiliary and missing fee fields / <code>IDEA</code> D/E <code>null</code>.</td></tr>
      <tr><td><strong>Retrieval Evaluation</strong></td><td>Recall@5 &amp; Precision@5 on held-out queries</td><td>Dense, BM25 &amp; Hybrid RRF sensitivity + noisy queries + unseen 35/175 holdout Recall@1</td><td>Unfiltered top-1 accuracy determines single-summary grounding across look-alike tickers and schemes.</td></tr>
      <tr><td><strong>Verification &amp; Reliability Audit</strong></td><td>LLM extraction + 20% 2nd-rater Cohen's &kappa; + FFS = <code>S / V</code></td><td>Deterministic regex extraction + fixed |<em>G</em>| FFS + 105-output (387-slot) manual audit</td><td>Avoids judge bias (Zheng et&nbsp;al., 2023) and abstention inflation; validates regex decisions empirically.</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">3.4 Software Architecture, Automated Tests and Validity Controls</div>
  <p>Table&nbsp;3.3 maps all repository modules and the 12 automated <code>pytest</code> unit tests (covering XBRL/PDF/HTML parsing, date stripping, null-slot hallucination logging, strict/explicit citations, Indian formatting, Hybrid R@1, exact Wilcoxon, and exact Sign tests), while Table&nbsp;3.4 maps validity threats to implemented mitigations.</p>

  <table class="acad-tbl" style="font-size:9.3pt; line-height:1.25;">
    <caption>Table 3.3: Production Codebase Architecture and Automated Verification Map</caption>
    <thead>
      <tr><th style="width:28%">Repository Module</th><th style="width:32%">Key Classes &amp; Functions</th><th>Pipeline Role &amp; Verification Scope</th></tr>
    </thead>
    <tbody>
      <tr><td><code>src/data_pipeline.py</code></td><td><code>DataPipeline</code>, <code>NSEParser</code>, <code>AMFIParser</code>, <code>_TableParser</code>, <code>ScreenerParser</code></td><td>Session downloads, XBRL/PDF parsing, Screener HTML tables, 4Q TTM fallback, D/E calculation.</td></tr>
      <tr><td><code>src/fetch_nifty100.py</code> &amp; <code>screener_crosscheck.py</code></td><td><code>load_index_csv</code>, <code>verify_ground_truth_integrity</code></td><td>Fetches 100 NIFTY 100 equities with 429 backoff; verifies TTM sales sum vs.&nbsp;trailing quarters.</td></tr>
      <tr><td><code>src/fetch_amfi_funds.py</code> &amp; <code>fetch_midcap_holdout.py</code></td><td><code>find_nav_on_or_before</code>, <code>compute_cagr</code>, <code>fetch_midcap_25</code></td><td>Selects 40 dev funds pinned <code>2026-11-23</code> plus 35 unseen Midcap 150 &amp; AMFI holdout assets.</td></tr>
      <tr><td><code>src/rag_system.py</code></td><td><code>FinancialVectorIndex</code>, <code>retrieve_hybrid</code>, <code>_format_indian_number</code>, <code>DualSystemGenerator</code></td><td>ChromaDB + BM25 indexing, RRF (<em>k</em>=60) + overlap (<em>w</em>=0.03), 2-2-3 formatting, Systems A/B/C &amp; controls.</td></tr>
      <tr><td><code>src/evaluation.py</code></td><td><code>strip_date_tokens</code>, <code>extract_metric_value</code>, <code>score_summary</code>, <code>compute_wilcoxon_report</code></td><td>Regex slot extraction, fixed |<em>G</em>| FFS, null-slot checks, strict/explicit citations, exact Wilcoxon &amp; Sign test.</td></tr>
      <tr><td><code>notebooks/run_*.py</code></td><td><code>run_nifty100_eval.py</code>, <code>run_retrieval_sensitivity.py</code>, <code>run_extractor_audit.py</code>, <code>run_factorial_and_diagnostics.py</code>, <code>run_holdout_eval.py</code></td><td>Primary benchmark, RRF sensitivity sweep, 105-output audit, factorial/negative-CAGR/corrupt probes, and 35-asset holdout runner.</td></tr>
      <tr><td><code>tests/test_pipelines.py</code> &amp; <code>test_rag_and_eval.py</code></td><td>12 automated <code>pytest</code> unit tests</td><td>Verifies parsers, date stripping, abstentions, null-slot flags, strict citations, exact Wilcoxon/Sign tests, and Hybrid R@1.</td></tr>
    </tbody>
  </table>

  <table class="acad-tbl" style="font-size:9.3pt; line-height:1.25;">
    <caption>Table 3.4: Threats to Experimental Validity and Engineering Mitigations</caption>
    <thead>
      <tr><th style="width:20%">Validity Class</th><th style="width:36%">Identified Threat</th><th>Implemented Control &amp; Residual Boundary</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Construct Validity</strong></td><td>Regex extractors mistaking years/distances for metrics, or missing <code>null</code> slots and unscored extra text.</td><td>105-output manual audit quantifies agreement &amp; boundary artifacts (<code>DLF</code>, <code>150387</code>); null-slot &amp; source-tag ID checks added; fluency/comprehension left outside scope.</td></tr>
      <tr><td><strong>Internal Validity</strong></td><td>Bundled changes in System&nbsp;C vs.&nbsp;strawman System&nbsp;B; shared verifier logic in Pass-2.</td><td>Factorial ablation separates formatting vs.&nbsp;anchors; fair Western Hybrid baseline tested; corrupted-chunk test confirms verifier only enforces chunk copy fidelity.</td></tr>
      <tr><td><strong>External Validity</strong></td><td>Single quantized 3B model (Meta AI, 2024; December 2023 cutoff) and 140-doc large-cap corpus.</td><td>Unseen 35-asset Midcap 150 &amp; AMFI holdout evaluated inside 175-doc index without parameter retuning; larger 7B+ weights remain future work.</td></tr>
      <tr><td><strong>Conclusion Validity</strong></td><td>High tie counts (134/140), dependent paired claims (519 &times; 3), and single tolerance threshold.</td><td>Reports exact Wilcoxon, binomial Sign test, paired Cochran's <em>Q</em>, claim McNemar, non-tied rank-biserial <em>r</em><sub>rb</sub>, and &plusmn;0.1%–&plusmn;2.0% sensitivity.</td></tr>
    </tbody>
  </table>

  <p>Inference and vector indexing executed offline on an Apple&nbsp;M1 workstation (8&nbsp;GB unified RAM, 8,589,934,592&nbsp;bytes) running Ollama&nbsp;<code>v0.40.18</code> with quantized <code>llama3.2:3b</code> (2.0&nbsp;GB model file, Q4_K_M quantization, blob digest <code>a80c4f17acd5</code>, December 2023 knowledge cutoff; OpenAI <code>tiktoken</code>, 2023). Direct process memory profiling recorded 2,392.8&nbsp;MB RSS for the active <code>llama-server</code> runner, 12.3&nbsp;MB RSS for the Ollama supervisor, and 238.4&nbsp;MB peak RSS for Python embeddings and scoring (2,643.5&nbsp;MB / ~2.58&nbsp;GB total resident memory). Persistent datasets occupy 38&nbsp;MB on disk (5.4&nbsp;MB ChromaDB HNSW store).</p>

  <div class="h-lvl1">3.5 Summary</div>
  <p>This chapter established an auditable NSE/Screener and AMFI benchmark pipeline alongside open-corpus Hybrid RRF (Algorithm&nbsp;1), top-level normalized anchoring (Algorithm&nbsp;2), deterministic two-pass chunk verification (Algorithm&nbsp;3), dependent non-parametric hypothesis tests, factorial ablation controls, and hardware telemetry inside a verified 2.58&nbsp;GB RSS footprint. Chapter&nbsp;4 next characterizes corpus distributions, tokenizer behavior, and unfiltered retrieval sensitivity before Chapter&nbsp;5 presents empirical generation outcomes.</p>
</section>

<!-- ==================== CHAPTER 4 ==================== -->
<section class="chapter-start">
  <div class="ch-num">CHAPTER 4</div>
  <div class="ch-title">ANALYSIS</div>

  <div class="h-lvl1">4.1 Introduction</div>
  <p>Pre-generation exploratory analysis verifies that architectural comparisons rest on sound inputs rather than missing values or synthetic imputation. This chapter profiles the 140-asset corpus, reports full univariate distributions and structural accounting anomalies across equity and mutual-fund indicators, empirically measures Byte-Pair Encoding sub-word fragmentation on representative scalar strings, and dissects every unfiltered top-1 retrieval failure across Dense Cosine and Okapi BM25 baselines.</p>

  <div class="h-lvl1">4.2 Dataset Description and Distributional Properties</div>
  <p>Table&nbsp;4.1 summarizes the 140 Indian securities and 519 auditable target claims across corporate fundamentals and mutual-fund series. Equity issuers supply four indicators per stock across NIFTY 50 (<em>n</em>&nbsp;=&nbsp;50, 200 claims) and NIFTY Next 50 (<em>n</em>&nbsp;=&nbsp;50, 199 claims once Vodafone Idea's negative-equity Debt-to-Equity ratio stays <code>null</code>). Direct Plan Growth funds supply three claims per scheme across Passive Index Funds (<em>n</em>&nbsp;=&nbsp;31, 93 claims) and Active Equity Funds (<em>n</em>&nbsp;=&nbsp;9, 27 claims).</p>

  <table class="acad-tbl">
    <caption>Table 4.1: Verified Multi-Asset Financial Benchmark Corpus Composition (N = 140 Assets, 519 Claims)</caption>
    <thead>
      <tr>
        <th>Asset Cohort</th>
        <th>Sub-Cohort Classification</th>
        <th class="num">Assets</th>
        <th>Audited Metrics</th>
        <th class="num">Slots |<em>G</em>|</th>
        <th>Disclosure Provenance &amp; Null Policy</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td rowspan="2">NSE Equities (<em>n</em>=100)</td>
        <td>NIFTY 50 Mega-Cap</td>
        <td class="num">50</td>
        <td>TTM Rev, PAT, D/E, Prom %</td>
        <td class="num">200</td>
        <td>Screener.in / NSE (49 Consolidated, 1 Standalone: <code>SBILIFE</code>)</td>
      </tr>
      <tr>
        <td>NIFTY Next 50</td>
        <td class="num">50</td>
        <td>TTM Rev, PAT, D/E, Prom %</td>
        <td class="num">199</td>
        <td>47 Consolidated, 3 Standalone; <code>IDEA</code> D/E = <code>null</code></td>
      </tr>
      <tr>
        <td rowspan="2">AMFI Funds (<em>n</em>=40)</td>
        <td>Passive Index Funds</td>
        <td class="num">31</td>
        <td>NAV, 1Y CAGR, 3Y CAGR</td>
        <td class="num">93</td>
        <td>Direct Growth; NAV date pinned <code>2026-11-23</code></td>
      </tr>
      <tr>
        <td>Active Equity Funds</td>
        <td class="num">9</td>
        <td>NAV, 1Y CAGR, 3Y CAGR</td>
        <td class="num">27</td>
        <td>TER &amp; Exit Load preserved cleanly as <code>null</code></td>
      </tr>
      <tr>
        <th colspan="2">Total Benchmark Corpus</th>
        <th class="num">140</th>
        <th>Equities (4) &amp; Funds (3)</th>
        <th class="num">519</th>
        <th>Zero synthetic imputation</th>
      </tr>
    </tbody>
  </table>

  <p>Industry diversification across the 100 NSE stocks (Table&nbsp;4.2 and Figure&nbsp;4.1) covers Financial Services (23 issuers, including nine deposit-taking banks flagged via <code>is_bank_or_deposit_taker</code>: <code>AXISBANK</code>, <code>BANKBARODA</code>, <code>CANBK</code>, <code>HDFCBANK</code>, <code>ICICIBANK</code>, <code>KOTAKBANK</code>, <code>PNB</code>, <code>SBIN</code>, and <code>UNIONBANK</code>), Capital Goods (11), Automobile &amp; Auto Components (nine), Metals &amp; Mining (eight), Healthcare (eight), FMCG (seven), Power (six), Oil, Gas &amp; Consumable Fuels (six), Information Technology (six), and 16 additional firms across construction materials, telecommunications, chemicals, and consumer services. Four issuers (<code>POWERINDIA</code>, <code>IRFC</code>, <code>SBILIFE</code>, and <code>ENRIN</code>) fall back cleanly from empty Consolidated ratio pages to Audited Standalone filings.</p>

  <table class="acad-tbl">
    <caption>Table 4.2: NSE NIFTY 100 Equity Corpus Sector Distribution and Statement Consolidation Scope</caption>
    <thead>
      <tr>
        <th>NSE Industry Classification</th>
        <th class="num">Count</th>
        <th>Representative Tickers in Cohort</th>
        <th>Statement Scope &amp; Accounting Summary</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>Financial Services (incl. 9 Banks)</td><td class="num">23</td><td><code>HDFCBANK</code>, <code>ICICIBANK</code>, <code>SBIN</code>, <code>JIOFIN</code>, <code>SBILIFE</code></td><td rowspan="6" style="vertical-align:middle;">96 Consolidated statements<br>4 Standalone statements (<code>POWERINDIA</code>, <code>IRFC</code>, <code>SBILIFE</code>, <code>ENRIN</code>)<br><br>Zero missing TTM Revenue or Net Profit fields across all 100 equities</td></tr>
      <tr><td>Capital Goods</td><td class="num">11</td><td><code>ABB</code>, <code>POWERINDIA</code>, <code>ENRIN</code>, engineering leaders</td></tr>
      <tr><td>Automobile &amp; Auto Components</td><td class="num">9</td><td><code>M&amp;M</code>, <code>TMPV</code> (Tata Motors Passenger Vehicles)</td></tr>
      <tr><td>Metals &amp; Mining / Healthcare</td><td class="num">8 + 8</td><td><code>TATASTEEL</code>, <code>VEDL</code>, <code>ADANIENT</code> (Metals); Pharma leaders</td></tr>
      <tr><td>FMCG / Power / Oil Gas / IT</td><td class="num">7+6+6+6</td><td><code>TATACONSUM</code>, <code>RELIANCE</code>, <code>ADANIPOWER</code>, <code>INFY</code>, <code>TCS</code></td></tr>
      <tr><td>Other Diversified Sectors</td><td class="num">16</td><td><code>GRASIM</code>, <code>IDEA</code>, Construction &amp; Consumer Services</td></tr>
    </tbody>
  </table>

  <div class="fig-wrap">
    <img src="__F41__" alt="Figure 4.1">
    <div class="fig-cap"><strong>Figure 4.1:</strong> Multi-asset corpus composition showing NSE NIFTY 100 industry representation (left) and verifiable ground-truth claim slots |<em>G</em>| across equity and mutual-fund sub-cohorts (right).</div>
  </div>

  <div class="h-lvl2">4.2.1 Univariate Financial Distributions and Structural Edge Cases</div>
  <p>Table&nbsp;4.3 reports complete non-parametric and parametric distributions across all seven core benchmark targets and three auxiliary corporate valuation metrics. Corporate revenue spans over three orders of magnitude from INR&nbsp;924&nbsp;Crore to INR&nbsp;11,99,033&nbsp;Crore (<code>RELIANCE</code>; median INR&nbsp;65,296.5&nbsp;Crore, IQR&nbsp;1,12,180.8&nbsp;Crore, SD&nbsp;1,83,584.1&nbsp;Crore), while TTM Net Profit spans INR&nbsp;&minus;4,105&nbsp;Crore (<code>INDIGO</code>) to INR&nbsp;95,625&nbsp;Crore, capturing two loss-making equities (<code>INDIGO</code> at &minus;4,105 and <code>TMPV</code> at &minus;2,197) that test negative-sign fidelity. Six widely held equities carry exactly <code>0.00%</code> Promoter Holding (<code>BSE</code>, <code>ETERNAL</code>, <code>HDFCBANK</code>, <code>ICICIBANK</code>, <code>ITC</code>, and <code>LT</code>), tempting ungrounded decoders to hallucinate typical majority-promoter percentages.</p>
  <p>Across the 40 mutual funds, Latest NAV averages INR&nbsp;53.52 (SD&nbsp;124.50, median&nbsp;18.31) because three older funds sit between INR&nbsp;119 and INR&nbsp;789.57 while younger index plans trade below INR&nbsp;50. Eighteen of 40 funds carry negative trailing 1-Year CAGRs ranging from &minus;3.14% (scheme&nbsp;<code>150313</code>) to &minus;0.60% (scheme&nbsp;<code>149832</code>), with a cohort median of 2.06% (IQR&nbsp;7.46%) versus 10.99% (IQR&nbsp;5.07%) on positive 3-Year CAGRs, alongside nine deposit-taking banks retaining positive ledger leverage ratios while Vodafone Idea's negative net worth holds Debt-to-Equity as <code>null</code>.</p>

  <table class="acad-tbl" style="font-size:9.1pt; line-height:1.25;">
    <caption>Table 4.3: Univariate Descriptive Distribution Across Core and Auxiliary Corpus Metrics (N = 140)</caption>
    <thead>
      <tr>
        <th>Metric (Unit)</th>
        <th class="num"><em>n</em></th>
        <th class="num">Min</th>
        <th class="num">Q1</th>
        <th class="num">Median</th>
        <th class="num">Q3</th>
        <th class="num">IQR</th>
        <th class="num">Mean</th>
        <th class="num">SD</th>
        <th class="num">Max</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>TTM Revenue (INR Cr)</td><td class="num">100</td><td class="num">924</td><td class="num">26,169</td><td class="num">65,297</td><td class="num">1,38,350</td><td class="num">1,12,181</td><td class="num">1,21,666</td><td class="num">1,83,584</td><td class="num">11,99,033</td></tr>
      <tr><td>TTM Net Profit (INR Cr)</td><td class="num">100</td><td class="num">&minus;4,105</td><td class="num">2,947</td><td class="num">6,355</td><td class="num">20,424</td><td class="num">17,477</td><td class="num">14,678</td><td class="num">18,744</td><td class="num">95,625</td></tr>
      <tr><td>Debt-to-Equity (ratio)</td><td class="num">99</td><td class="num">0.00</td><td class="num">0.06</td><td class="num">0.40</td><td class="num">1.15</td><td class="num">1.10</td><td class="num">1.14</td><td class="num">2.29</td><td class="num">17.47</td></tr>
      <tr><td>Promoter Holding (%)</td><td class="num">100</td><td class="num">0.00</td><td class="num">44.97</td><td class="num">53.86</td><td class="num">66.36</td><td class="num">21.38</td><td class="num">51.75</td><td class="num">20.63</td><td class="num">85.41</td></tr>
      <tr><td><em>Aux: Market Cap (INR Cr)</em></td><td class="num">100</td><td class="num">72,560</td><td class="num">1,27,052</td><td class="num">1,80,304</td><td class="num">3,12,630</td><td class="num">1,85,578</td><td class="num">2,84,571</td><td class="num">2,88,938</td><td class="num">18,57,173</td></tr>
      <tr><td><em>Aux: Stock P/E (ratio)</em></td><td class="num">98</td><td class="num">4.18</td><td class="num">16.70</td><td class="num">32.50</td><td class="num">50.45</td><td class="num">33.75</td><td class="num">44.79</td><td class="num">74.57</td><td class="num">726.00</td></tr>
      <tr><td><em>Aux: ROCE (%)</em></td><td class="num">99</td><td class="num">&minus;1.72</td><td class="num">9.66</td><td class="num">15.50</td><td class="num">28.35</td><td class="num">18.69</td><td class="num">20.36</td><td class="num">15.96</td><td class="num">85.30</td></tr>
      <tr><td>AMFI Latest NAV (INR)</td><td class="num">40</td><td class="num">12.85</td><td class="num">15.74</td><td class="num">18.31</td><td class="num">39.65</td><td class="num">23.91</td><td class="num">53.52</td><td class="num">124.50</td><td class="num">789.57</td></tr>
      <tr><td>1-Year CAGR (%)</td><td class="num">40</td><td class="num">&minus;3.14</td><td class="num">&minus;1.73</td><td class="num">2.06</td><td class="num">5.73</td><td class="num">7.46</td><td class="num">1.86</td><td class="num">3.75</td><td class="num">7.92</td></tr>
      <tr><td>3-Year CAGR (%)</td><td class="num">40</td><td class="num">7.03</td><td class="num">9.41</td><td class="num">10.99</td><td class="num">14.48</td><td class="num">5.07</td><td class="num">11.88</td><td class="num">3.07</td><td class="num">18.30</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">4.3 Data Preparation and Numerical Tokenization Mechanics</div>
  <p>Pre-generation corpus inspection examines how equity and mutual-fund scalars fragment before decoding. Standard equity text blocks serialize summary scalars as ungrouped bare floats (for example <code>INR 1199033.0 Crore</code> on <code>RELIANCE</code> or <code>194234.0</code> on <code>GRASIM</code>) embedded inside dense pipe-delimited rows beside five-year annual histories and balance-sheet tables. Figure&nbsp;4.2 contrasts ground-truth claim magnitudes |<em>g<sub>i</sub></em>| against observed residual patterns across the corpus while illustrating how multi-digit equities differ from three-digit mutual-fund NAVs.</p>

  <div class="fig-wrap">
    <img src="__F42__" alt="Figure 4.2">
    <div class="fig-cap"><strong>Figure 4.2:</strong> Empirical scalar error distribution against claim magnitude |<em>g<sub>i</sub></em>| across 519 corpus targets (left) paired with candidate tokenization mechanics (right).</div>
  </div>

  <p>Tokenizing the exact corpus scalars directly through <code>tiktoken cl100k_base</code> BPE illustrates sub-word segmentation across asset types (Table&nbsp;4.4 and Figure&nbsp;4.3). Standard left-to-right digit chunking splits six- and seven-digit bare floats into arbitrary three-digit blocks ahead of trailing decimals (such as <code>1199033.0 &rarr; ['119', '903', '3', '.', '0']</code> and <code>10793.0 &rarr; ['107', '93', '.', '0']</code>), obscuring lakh and crore boundaries relative to 2-2-3 grouping (<code>11,99,033 &rarr; ['11', ',', '99', ',', '033']</code>). By contrast, verified mutual-fund NAVs (such as <code>13.6163</code> on SBI BSE Sensex scheme <code>151769</code> or <code>124.45</code> on ICICI Prudential Large Cap scheme <code>120586</code>) fit inside two or three integer digits, whereas signed short floats (<code>-1.27%</code>) isolate a standalone unary minus token (<code>['-', '1', '.', '27', '%']</code>). Chapter&nbsp;5 tests via factorial ablation whether comma segmentation itself or top-level anchor separation drives numerical reliability.</p>

  <table class="acad-tbl" style="font-size:9.3pt; line-height:1.25;">
    <caption>Table 4.4: Empirical cl100k_base BPE Token Splits Across Representative Equity and AMFI Scalars</caption>
    <thead>
      <tr>
        <th>Sample Security &amp; Metric</th>
        <th>Input Representation</th>
        <th class="num">Tokens</th>
        <th>Sub-Word BPE Segmentation</th>
        <th>Structural Tokenization Property</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>RELIANCE</code> Revenue (Raw)</td><td><code>1199033.0</code></td><td class="num">5</td><td><code>['119', '903', '3', '.', '0']</code></td><td>Left-to-right 3-digit splits cross Crore/Lakh place values</td></tr>
      <tr><td><code>RELIANCE</code> Revenue (2-2-3)</td><td><code>11,99,033</code></td><td class="num">5</td><td><code>['11', ',', '99', ',', '033']</code></td><td>Explicit 2-2-3 grouping isolates Crore, Lakh, and thousand tokens</td></tr>
      <tr><td><code>GRASIM</code> Net Profit (Raw)</td><td><code>10793.0</code></td><td class="num">4</td><td><code>['107', '93', '.', '0']</code></td><td>Ungrouped 5-digit float fractures ten-thousand prefix</td></tr>
      <tr><td><code>TMPV</code> Net Profit (Raw)</td><td><code>-2197.0</code></td><td class="num">5</td><td><code>['-', '219', '7', '.', '0']</code></td><td>Negative magnitude combines unary prefix and unaligned triplet</td></tr>
      <tr><td><code>TMPV</code> Net Profit (2-2-3)</td><td><code>-2,197</code></td><td class="num">4</td><td><code>['-', '2', ',', '197']</code></td><td>Preserves unary sign beside aligned thousand comma separator</td></tr>
      <tr><td><code>150902</code> 1Y CAGR (Float)</td><td><code>-1.27%</code></td><td class="num">5</td><td><code>['-', '1', '.', '27', '%']</code></td><td>Exposes standalone unary minus token susceptible to instruction drift</td></tr>
      <tr><td><code>151769</code> SBI Sensex NAV</td><td><code>13.6163</code></td><td class="num">4</td><td><code>['13', '.', '616', '3']</code></td><td>Compact two-digit integer prefix stays intact ahead of decimal</td></tr>
      <tr><td><code>120586</code> ICICI Large Cap NAV</td><td><code>124.45</code></td><td class="num">3</td><td><code>['124', '.', '45']</code></td><td>Three-digit NAV encodes directly inside single integer token</td></tr>
    </tbody>
  </table>

  <div class="fig-wrap">
    <img src="__F43__" alt="Figure 4.3">
    <div class="fig-cap"><strong>Figure 4.3:</strong> Corpus scalar dynamic ranges across 140 securities (Panel&nbsp;A) paired with empirical <code>cl100k_base</code> BPE token segmentation of bare floats versus 2-2-3 Indian-comma strings (Panel&nbsp;B).</div>
  </div>

  <div class="h-lvl1">4.4 Exploratory Open-Corpus Retrieval Analysis</div>
  <p>Table&nbsp;4.5 summarizes unfiltered canonical-query retrieval performance measured in the November 2026 baseline benchmark across all 140 indexed securities when metadata filters are disabled. Pure dense cosine retrieval (<code>all-MiniLM-L6-v2</code>) failed top-1 on 11 queries (92.14% Recall@1 overall; 91.00% equities; 95.00% funds; 0.9482 MRR@5), while sparse Okapi BM25 lifted Recall@1 to 98.57% with two misses. Combining dense and sparse rankings via Hybrid RRF (<em>k</em>&nbsp;=&nbsp;60) plus header overlap (<em>w</em>&nbsp;=&nbsp;0.03) raised canonical Recall@1 to 100.00% and MRR@5 to 1.0000 in the benchmark snapshot (shown beside distractor controls in Figure&nbsp;5.3).</p>

  <table class="acad-tbl">
    <caption>Table 4.5: Open-Corpus Unfiltered Retrieval Ablation Benchmark Across 140 Indexed Assets</caption>
    <thead>
      <tr>
        <th>Retriever Architecture</th>
        <th class="num">Overall R@1</th>
        <th class="num">Overall R@3</th>
        <th class="num">MRR@5</th>
        <th class="num">Equity R@1</th>
        <th class="num">Fund R@1</th>
        <th>Observed Top-1 Misses</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Dense Vector (Unfiltered ChromaDB)</td>
        <td class="num">92.14%</td>
        <td class="num">97.14%</td>
        <td class="num">0.9482</td>
        <td class="num">91.00%</td>
        <td class="num">95.00%</td>
        <td>11 misses (9 equities + 2 funds)</td>
      </tr>
      <tr>
        <td>Sparse Okapi BM25 (<em>k</em><sub>1</sub>=1.5, <em>b</em>=0.75)</td>
        <td class="num">98.57%</td>
        <td class="num">100.00%</td>
        <td class="num">0.9929</td>
        <td class="num">99.00%</td>
        <td class="num">97.50%</td>
        <td>Two misses (<code>VEDL</code>, <code>149868</code>)</td>
      </tr>
      <tr>
        <td><strong>Hybrid RRF + Header Entity Rerank</strong></td>
        <td class="num"><strong>100.00%</strong></td>
        <td class="num"><strong>100.00%</strong></td>
        <td class="num"><strong>1.0000</strong></td>
        <td class="num"><strong>100.00%</strong></td>
        <td class="num"><strong>100.00%</strong></td>
        <td><strong>Zero misses across 140 canonical benchmark queries</strong></td>
      </tr>
    </tbody>
  </table>

  <p>Inspecting all 11 Dense misses and two BM25 misses from that snapshot (Table&nbsp;4.6) clarifies three collision mechanisms: conglomerate stem attraction (<code>TCS</code> beat <code>TATACAP</code>, <code>TATACONSUM</code>, and <code>TATASTEEL</code>; <code>ADANIGREEN</code> beat <code>ADANIENT</code>; <code>HDFCBANK</code> beat <code>HDFCAMC</code>), shared AMC/index fund prefixes (<code>149447 &rarr; 149832</code>, <code>118617 &rarr; 140175</code>), and ampersand/sector dilution (<code>M&amp;M &rarr; TECHM</code>, <code>JIOFIN &rarr; SBIN</code>, <code>KOTAKBANK &rarr; TECHM</code>, <code>WIPRO &rarr; LTM</code>). Sparse BM25 resolved all 11 of those dense collisions cleanly while slipping only on near-homographs (<code>VEDL &rarr; VAML</code>; <code>149868</code> HDFC Nifty 100 &rarr; <code>149870</code> HDFC Nifty 100 Equal Weight). When the persisted ChromaDB store is queried directly post-reindexing in our sensitivity audit, dense cosine misses drop from 11 to eight (94.29% Recall@1) and scheme <code>150677</code> ranks first (Hybrid score 0.0542 vs.&nbsp;0.0486 for sibling <code>151727</code>), explaining why the live November generation run (Table&nbsp;5.4) suffered one swap on an earlier index state before re-indexing resolved it.</p>

  <table class="acad-tbl" style="font-size:9.3pt; line-height:1.25;">
    <caption>Table 4.6: Complete Failure Breakdown of All 11 Dense Top-1 Misses and Two BM25 Top-1 Misses</caption>
    <thead>
      <tr>
        <th>Retriever &amp; Cohort</th>
        <th>Miss Category</th>
        <th>Target Asset(s)</th>
        <th>False Top-1 Returned &amp; Underlying Cause</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>Dense: Equities (<em>n</em>=5)</td><td>Conglomerate stem crowding</td><td><code>ADANIENT</code>, <code>HDFCAMC</code>, <code>TATACAP</code>, <code>TATACONSUM</code>, <code>TATASTEEL</code></td><td><code>ADANIGREEN</code>, <code>HDFCBANK</code>, <code>TCS</code> rank higher on shared corporate tokens.</td></tr>
      <tr><td>Dense: Equities (<em>n</em>=4)</td><td>Ampersand &amp; sector blur</td><td><code>M&amp;M</code>, <code>JIOFIN</code>, <code>KOTAKBANK</code>, <code>WIPRO</code></td><td><code>TECHM</code> (twice), <code>SBIN</code>, <code>LTM</code> win cosine similarity on sector/boilerplate overlap.</td></tr>
      <tr><td>Dense: Funds (<em>n</em>=2)</td><td>AMC / Index stem collision</td><td><code>149832</code> (Bandhan N100), <code>140175</code> (Edelweiss L&amp;M)</td><td>Replaced by <code>149447</code> (Navi Next 50) and <code>118617</code> (Edelweiss Large Cap).</td></tr>
      <tr><td>BM25: Combined (<em>n</em>=2)</td><td>Prefix / Equal-Weight overlap</td><td><code>VEDL</code> (Vedanta), <code>149868</code> (HDFC N100)</td><td>Replaced by <code>VAML</code> (rank-2 target) and <code>149870</code> (HDFC N100 Equal Weight).</td></tr>
    </tbody>
  </table>

  <div class="h-lvl2">4.4.1 RRF Parameter Sensitivity and Short-Query Disambiguation</div>
  <p>Because pure two-list RRF with <em>k</em>&nbsp;=&nbsp;60 caps at 0.0328 while header weight <em>w</em>&nbsp;=&nbsp;0.03 contributes up to 0.0276 on canonical names, and canonical full-name lookups over 140 assets approximate entity linking, Table&nbsp;4.7 sweeps <em>w</em>&nbsp;&isin;&nbsp;[0.000,&nbsp;0.050], pool depths 5–20, and RRF constants 20–100 across both canonical queries and stripped short-form investor queries (removing legal suffixes such as <code>Ltd</code>/<code>Limited</code> and <code>- Direct Plan - Growth</code>). On canonical queries, pure unweighted RRF (<em>w</em>&nbsp;=&nbsp;0.000) already hits 99.29% Recall@1 (139/140, missing solely <code>ADANIENT</code>), and even a tiny tiebreaker <em>w</em>&nbsp;=&nbsp;0.002 (mean bonus 0.0018, under 6% of max RRF) achieves 100.00% across all pool sizes. Under noisy short-form investor queries, exact symbol/code lookup drops to 15.71% and unique alias matching falls to 90.71%, whereas Hybrid RRF (<em>w</em>&nbsp;=&nbsp;0.03) maintains 97.86% Recall@1 (100.00% Recall@3, MRR 0.9893).</p>

  <table class="acad-tbl" style="font-size:9.1pt; line-height:1.25;">
    <caption>Table 4.7: RRF Parameter Sensitivity and Query-Regime Comparison Across Persisted 140-Asset Store</caption>
    <thead>
      <tr>
        <th>Query Regime (<em>N</em>=140)</th>
        <th>Retriever / Lookup Configuration</th>
        <th class="num">Recall@1 (%)</th>
        <th class="num">Recall@3 (%)</th>
        <th class="num">MRR</th>
        <th>Miss Count &amp; Boundary Cases</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>Canonical Benchmark</td><td>Exact Full-Name / ID Substring</td><td class="num">100.00%</td><td class="num">&ndash;</td><td class="num">&ndash;</td><td>Near entity-linking upper bound when legal string exact</td></tr>
      <tr><td>Canonical Benchmark</td><td>Dense Only / BM25 Only (Persisted)</td><td class="num">94.29% / 98.57%</td><td class="num">99.29% / 100.0%</td><td class="num">0.9696 / 0.9929</td><td>8 Dense misses; 2 BM25 misses (<code>VEDL</code>, <code>149868</code>)</td></tr>
      <tr><td>Canonical Benchmark</td><td>Pure Unweighted RRF (<em>w</em>=0.000, pool 5–20)</td><td class="num">99.29%</td><td class="num">100.00%</td><td class="num">0.9952</td><td>1 miss only (<code>ADANIENT</code>) across all pools</td></tr>
      <tr><td>Canonical Benchmark</td><td><strong>Hybrid RRF + Overlap (<em>w</em>=0.002–0.050)</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>1.0000</strong></td><td>0 misses across all <em>k</em>&isin;{20,60,100}, pool&isin;{5..20}</td></tr>
      <tr><td>Noisy Short-Form</td><td>Exact Ticker/Code / Unique Alias Match</td><td class="num">15.71% / 90.71%</td><td class="num">&ndash;</td><td class="num">&ndash;</td><td>13 ambiguous collisions (Tata, HDFC, SBI stems)</td></tr>
      <tr><td>Noisy Short-Form</td><td>Dense / BM25 / Pure RRF (<em>w</em>=0.000)</td><td class="num">90.00% / 95.71% / 95.00%</td><td class="num">98.57–100.0%</td><td class="num">0.9440–0.9738</td><td>14 Dense misses; 7 pure-RRF misses</td></tr>
      <tr><td>Noisy Short-Form</td><td><strong>Hybrid RRF + Header Boost (<em>w</em>=0.03)</strong></td><td class="num"><strong>97.86%</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>0.9893</strong></td><td>Only 3 misses (<code>M&amp;M</code>, <code>TMCV</code>, <code>149250</code>); 100% R@3</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">4.5 Summary</div>
  <p>Pre-generation diagnostics establish complete slot lineage across 519 corpus claims (Table&nbsp;4.1), wide dynamic variation including negative profits and 18 negative-1Y CAGR funds (Table&nbsp;4.3), exact sub-word BPE token boundaries across equities and funds (Table&nbsp;4.4 and Figure&nbsp;4.3), and sensitivity evidence showing hybrid RRF works reliably across weights down to <em>w</em>&nbsp;=&nbsp;0.002 while helping resolve stripped short-form investor queries (Tables&nbsp;4.5 to&nbsp;4.7). Chapter&nbsp;5 next presents generative accuracy outcomes, factorial component ablations, extractor audits, and the 35-asset unseen Midcap/AMFI holdout evaluation.</p>
</section>

<!-- ==================== CHAPTER 5 ==================== -->
<section class="chapter-start">
  <div class="ch-num">CHAPTER 5</div>
  <div class="ch-title">RESULTS AND DISCUSSIONS</div>

  <div class="h-lvl1">5.1 Introduction</div>
  <p>All three primary systems (Prompt-Only System&nbsp;A, symbol-filtered Vector RAG System&nbsp;B, and Hybrid Normalized Two-Pass System&nbsp;C) executed locally under greedy decoding (<code>llama3.2:3b</code>, <code>temperature = 0.0</code>) across 140 Indian securities and 519 ground-truth targets. This chapter reports cohort accuracy with dispersion metrics, dependent non-parametric significance tests using updated exact methods, claim-level breakdowns with corrected attribution checks, distractor and padded-context controls, tolerance sweeps, negative-CAGR prompt isolator diagnostics, a stratified 105-output extractor audit, factorial component ablations, and confirmatory out-of-sample generalization across 35 unseen Midcap 150 and AMFI securities.</p>

  <div class="h-lvl1">5.2 Three-System Cohort Faithfulness and Non-Parametric Dispersion</div>
  <p>Table&nbsp;5.1 and Figure&nbsp;5.1 report fixed-denominator Reference-Grounded Slot Accuracy (FFS, &plusmn;0.5% tolerance) beside parametric and non-parametric dispersion across all seven benchmark slices. Zero-context prompting (System&nbsp;A) collapsed to a per-asset mean of 0.71% (SD&nbsp;4.18%, median&nbsp;0.00%, pooled claim accuracy 4/519 = 0.77%), scoring 1.00% across stocks and 0.00% across funds with 100.00% median error. Supplying symbol-filtered chunks (System&nbsp;B) lifted mean FFS to 98.21% (SD&nbsp;9.31%, median&nbsp;100.00%, micro-claim accuracy 509/519 = 98.07%), scoring 100.00% across NIFTY Next 50 and all 40 funds while dropping to 95.00% (SD&nbsp;15.15%) on NIFTY 50 mega-caps. Ten multi-order scale shifts inflated System&nbsp;B's mean relative claim error to 846.63% (2,197.00% within NIFTY 50) while median error stayed 0.00%. System&nbsp;C achieved 100.00% across all 100 NSE equities and 99.76% per-asset macro-mean overall (518/519 = 99.81% micro-claim accuracy; minor 0.05 pp difference reflects 4-claim equities vs.&nbsp;3-claim funds).</p>

  <table class="acad-tbl" style="font-size:8.7pt; line-height:1.25;">
    <caption>Table 5.1: Cohort-Level FFS Mean (SD), Median (IQR), and Relative Claim Error (%) Across N = 140 Assets</caption>
    <thead>
      <tr>
        <th>Cohort (<em>n</em>)</th>
        <th class="num">Sys A Mean &plusmn; SD</th>
        <th class="num">Sys A Err%<br>(Mean/Med)</th>
        <th class="num">Sys B Mean &plusmn; SD<br>(Med / IQR)</th>
        <th class="num">Sys B Err%<br>(Mean/Med)</th>
        <th class="num">Sys C Mean &plusmn; SD<br>(Med / IQR)</th>
        <th class="num">Sys C Err%<br>(Mean/Med)</th>
        <th class="num">Pass-1<br>Chunk %</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Combined (140)</strong></td><td class="num">0.71 &plusmn; 4.18%</td><td class="num">216.27 / 100.0</td><td class="num">98.21 &plusmn; 9.31% (100/0)</td><td class="num">846.63 / 0.0</td><td class="num"><strong>99.76 &plusmn; 2.82% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">97.44%</td></tr>
      <tr><td>Equities (100)</td><td class="num">1.00 &plusmn; 4.92%</td><td class="num">227.61 / 72.0</td><td class="num">97.50 &plusmn; 10.95% (100/0)</td><td class="num">1,101.25 / 0.0</td><td class="num"><strong>100.00 &plusmn; 0.00% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">99.75%</td></tr>
      <tr><td>&nbsp;&nbsp;NIFTY 50 (50)</td><td class="num">1.50 &plusmn; 6.00%</td><td class="num">214.53 / 72.5</td><td class="num">95.00 &plusmn; 15.15% (100/0)</td><td class="num">2,197.00 / 0.0</td><td class="num"><strong>100.00 &plusmn; 0.00% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">100.00%</td></tr>
      <tr><td>&nbsp;&nbsp;Next 50 (50)</td><td class="num">0.50 &plusmn; 3.54%</td><td class="num">240.75 / 69.0</td><td class="num">100.00 &plusmn; 0.00% (100/0)</td><td class="num">0.00 / 0.0</td><td class="num"><strong>100.00 &plusmn; 0.00% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">99.50%</td></tr>
      <tr><td>Funds (40)</td><td class="num">0.00 &plusmn; 0.00%</td><td class="num">178.56 / 100.0</td><td class="num"><strong>100.00 &plusmn; 0.00% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">99.17 &plusmn; 5.27% (100/0)</td><td class="num">0.01 / 0.0</td><td class="num">91.67%</td></tr>
      <tr><td>&nbsp;&nbsp;Passive (31)</td><td class="num">0.00 &plusmn; 0.00%</td><td class="num">96.62 / 100.0</td><td class="num"><strong>100.00 &plusmn; 0.00% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">98.92 &plusmn; 5.99% (100/0)</td><td class="num">0.01 / 0.0</td><td class="num">91.40%</td></tr>
      <tr><td>&nbsp;&nbsp;Active (9)</td><td class="num">0.00 &plusmn; 0.00%</td><td class="num">460.78 / 100.0</td><td class="num">100.00 &plusmn; 0.00% (100/0)</td><td class="num">0.00 / 0.0</td><td class="num"><strong>100.00 &plusmn; 0.00% (100/0)</strong></td><td class="num"><strong>0.00 / 0.0</strong></td><td class="num">92.59%</td></tr>
    </tbody>
  </table>

  <div class="fig-wrap">
    <img src="__F1__" alt="Figure 5.1">
    <div class="fig-cap"><strong>Figure 5.1:</strong> Three-System Mean FFS (&plusmn;0.5% tolerance) across Combined, Equity, and Mutual Fund cohorts on local <code>llama3.2:3b</code> (<code>temp = 0.0</code>).</div>
  </div>

  <p>Because System&nbsp;C was engineered iteratively after inspecting System&nbsp;B's equity failures, C-versus-B inference on the 140-asset corpus is framed transparently as exploratory rather than pre-registered confirmatory testing (confirmatory holdout results follow in Section&nbsp;5.8). Both RAG pipelines beat System&nbsp;A decisively across every slice (<em>p</em>&nbsp;&le;&nbsp;2.02&nbsp;&times;&nbsp;10<sup>&minus;10</sup>; non-tied rank-biserial <em>r</em><sub>rb</sub>&nbsp;=&nbsp;1.000). Comparing System&nbsp;C against System&nbsp;B (Table&nbsp;5.2), 134 of 140 pairs tie at 1.00, leaving only six non-zero pairs: five equity wins (+0.50) and one fund loss (&minus;0.3333 on <code>150677</code>). Under the proper exact finite-sample Wilcoxon signed-rank test recommended when non-zero <em>n</em>&nbsp;&le;&nbsp;25, combined C&nbsp;&gt;&nbsp;B reaches <strong>exact <em>p</em>&nbsp;=&nbsp;0.0313</strong> (<em>W</em>&nbsp;=&nbsp;20.0; non-tied rank-biserial <em>r</em><sub>rb</sub>&nbsp;=&nbsp;0.9048 vs.&nbsp;tie-diluted <em>r</em>&nbsp;=&nbsp;0.178), whereas an exact binomial Sign test over five wins and one loss yields <strong><em>p</em>&nbsp;=&nbsp;0.1094</strong> (identical to asset-level McNemar exact <em>p</em>&nbsp;=&nbsp;0.1094). Within equities alone (5 wins, 0 losses), both exact Wilcoxon and Sign tests give <strong><em>p</em>&nbsp;=&nbsp;0.0313</strong> (<em>r</em><sub>rb</sub>&nbsp;=&nbsp;1.000), while across the 519 paired claim slots, dependent Cochran's <em>Q</em> (1,008.35, <em>p</em>&nbsp;=&nbsp;1.09&nbsp;&times;&nbsp;10<sup>&minus;219</sup>) and exact paired McNemar B&nbsp;vs.&nbsp;C (10 C-only wins vs.&nbsp;1 B-only win, <strong><em>p</em>&nbsp;=&nbsp;0.0059</strong>) confirm reliable claim-level improvement tempered by small asset-level sample fragility (5 wins vs.&nbsp;1 loss).</p>

  <table class="acad-tbl" style="font-size:8.9pt; line-height:1.25;">
    <caption>Table 5.2: Paired Non-Parametric Tests (Exact Wilcoxon, Sign Test, McNemar &amp; Cochran's Q)</caption>
    <thead>
      <tr>
        <th>Comparison &amp; Method</th>
        <th>Slice (<em>n</em>)</th>
        <th class="num">Pairs / Non-Zero</th>
        <th class="num">Delta / Win-Loss</th>
        <th class="num">Test Stat</th>
        <th class="num">Exact <em>p</em></th>
        <th class="num">Effect Size</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>Wilcoxon: System B &gt; System A</td><td>Combined (140)</td><td class="num">140 / 140</td><td class="num">+97.50 pp</td><td class="num"><em>W</em> = 9,870.0</td><td class="num">4.68 &times; 10<sup>&minus;31</sup></td><td class="num"><em>r</em><sub>rb</sub> = 1.000</td></tr>
      <tr><td>Wilcoxon: System C &gt; System A</td><td>Combined (140)</td><td class="num">140 / 140</td><td class="num">+99.05 pp</td><td class="num"><em>W</em> = 9,870.0</td><td class="num">1.35 &times; 10<sup>&minus;31</sup></td><td class="num"><em>r</em><sub>rb</sub> = 1.000</td></tr>
      <tr><td>Wilcoxon: System B &gt; System A</td><td>Equities (100) / MF (40)</td><td class="num">100 / 40</td><td class="num">+96.5 / +100 pp</td><td class="num">5,050 / 820</td><td class="num">&le; 1.27 &times; 10<sup>&minus;10</sup></td><td class="num"><em>r</em><sub>rb</sub> = 1.000</td></tr>
      <tr><td><strong>Wilcoxon (Exact): Sys C &gt; Sys B</strong></td><td><strong>Combined (140)</strong></td><td class="num">140 / 6</td><td class="num">+1.55 pp (5W/1L)</td><td class="num"><em>W</em> = 20.0</td><td class="num"><strong>0.0313</strong> (asymp 0.0174)</td><td class="num"><strong><em>r</em><sub>rb</sub> = 0.9048</strong> (<em>r</em>=0.178)</td></tr>
      <tr><td><strong>Sign Test / Asset McNemar: C &gt; B</strong></td><td><strong>Combined (140)</strong></td><td class="num">6 discordant</td><td class="num">5W vs. 1L</td><td class="num">Binom (5/6)</td><td class="num"><strong>0.1094</strong></td><td class="num">Fragile asset diff</td></tr>
      <tr><td><strong>Wilcoxon &amp; Sign Test: Sys C &gt; Sys B</strong></td><td><strong>Equities (100)</strong></td><td class="num">100 / 5</td><td class="num">+2.50 pp (5W/0L)</td><td class="num"><em>W</em> = 15.0</td><td class="num"><strong>0.0313</strong></td><td class="num"><strong><em>r</em><sub>rb</sub> = 1.000</strong> (<em>r</em>=0.224)</td></tr>
      <tr><td><strong>Cochran's <em>Q</em> (A, B, C Paired Claims)</strong></td><td><strong>Claims (519)</strong></td><td class="num">519 &times; 3</td><td class="num">4 / 509 / 518</td><td class="num"><em>Q</em> = 1,008.35</td><td class="num"><strong>1.09 &times; 10<sup>&minus;219</sup></strong></td><td class="num">Dependent omnibus</td></tr>
      <tr><td><strong>McNemar (Exact One-Sided): C &gt; B</strong></td><td><strong>Claims (519)</strong></td><td class="num">11 discordant</td><td class="num">10 C-only vs. 1 B</td><td class="num">Binom (10/11)</td><td class="num"><strong>0.0059</strong></td><td class="num">Exact claim test</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">5.3 Claim-Level Error Taxonomy, Metric Matrix and Corrected Attribution</div>
  <p>Table&nbsp;5.3 and Figure&nbsp;5.2 decompose all 519 auditable claims beside revised provenance attribution and informational disclaimer rates. Without retrieval (System&nbsp;A), <code>llama3.2:3b</code> hallucinated 332 values (63.97%), abstained on 182 slots (35.07%), shifted scale once (0.19%), and matched four values (0.77%, 64.93% Completeness). System&nbsp;B eliminated value invention and abstention (100.00% Completeness) while incurring 10 scale shifts (1.93%). System&nbsp;C verified 518 of 519 targets (99.81%) with zero scale collapses. Notably, fixing our legacy citation regex (which previously awarded false positives to bare echoed codes like <code>AMFI Code</code> or casual <code>NSE</code> mentions in 29.29% of System&nbsp;A and 25.71% of System&nbsp;B texts) reveals true provenance rates: System&nbsp;A and System&nbsp;B both emit <strong>0.00% (0/140)</strong> explicit source-feed attributions and <strong>0.00%</strong> strict bracketed <code>[Source: ...]</code> tags (consistent with their prompts not requesting tags or disclaimers), whereas System&nbsp;C achieves <strong>97.86% (137/140)</strong> explicit source attribution (omitted on <code>ETERNAL</code>, <code>PNB</code>, <code>TCS</code>), <strong>57.86% (81/140)</strong> strict bracketed <code>[Source: ...]</code> formatting, and <strong>98.57% (138/140)</strong> non-advice disclaimer presence.</p>

  <table class="acad-tbl" style="font-size:9.0pt; line-height:1.25;">
    <caption>Table 5.3: Claim-Level Error Decomposition (519 Claims) and Corrected Attribution / Disclaimer Rates</caption>
    <thead>
      <tr>
        <th>Architecture</th>
        <th class="num">Verified (Micro %)</th>
        <th class="num">Scale Shift</th>
        <th class="num">Value Halluc.</th>
        <th class="num">Abstained</th>
        <th class="num">Compl.</th>
        <th class="num">Explicit Feed (Strict Tag)</th>
        <th class="num">Non-Advice Discl.</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>System A (Prompt-Only)</td><td class="num">4 (0.77%)</td><td class="num">1 (0.19%)</td><td class="num">332 (63.97%)</td><td class="num">182 (35.07%)</td><td class="num">64.93%</td><td class="num">0.00% (0.00%)</td><td class="num">0.00%</td></tr>
      <tr><td>System B (Vector RAG)</td><td class="num">509 (98.07%)</td><td class="num">10 (1.93%)</td><td class="num">0 (0.00%)</td><td class="num">0 (0.00%)</td><td class="num">100.00%</td><td class="num">0.00% (0.00%)</td><td class="num">0.00%</td></tr>
      <tr><td><strong>System C (Hybrid+Verify)</strong></td><td class="num"><strong>518 (99.81%)</strong></td><td class="num"><strong>0 (0.00%)</strong></td><td class="num"><strong>1 (0.19%)</strong></td><td class="num"><strong>0 (0.00%)</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>97.86% (57.86%)</strong></td><td class="num"><strong>98.57%</strong></td></tr>
    </tbody>
  </table>

  <div class="fig-wrap">
    <img src="__F2__" alt="Figure 5.2">
    <div class="fig-cap"><strong>Figure 5.2:</strong> Claim-level error breakdown across 519 auditable claims (left) beside corrected explicit feed attribution, strict <code>[Source:]</code> tag compliance, and disclaimer presence across 140 assets (right).</div>
  </div>

  <div class="h-lvl2">5.3.1 Metric-Wise Breakdown and Within-System Asymmetries</div>
  <p>Disaggregating outcomes per metric (Table&nbsp;5.4 and Figure&nbsp;5.6) reveals systematic differences by asset class. Under System&nbsp;A, equities generated 324 value hallucinations and 71 abstentions, whereas unfamiliar mutual funds produced 111 abstentions (including 40 of 40 on 1-Year CAGR) and only 8 hallucinations (Fisher's exact <em>p</em>&nbsp;=&nbsp;5.88&nbsp;&times;&nbsp;10<sup>&minus;53</sup>). On mutual funds, System&nbsp;B scored 40/40 across every metric (100.00% FFS) whereas System&nbsp;C scored 99.17% due to the <code>150677</code> retrieval swap, showing plainly that System&nbsp;C outperformed System&nbsp;B on equities (100.0% vs.&nbsp;97.5%) and trailed slightly on funds (99.17% vs.&nbsp;100.0%).</p>

  <table class="acad-tbl" style="font-size:9.1pt; line-height:1.25;">
    <caption>Table 5.4: Metric-Wise Outcome Breakdown Across Systems A, B, and C (519 Claims)</caption>
    <thead>
      <tr>
        <th>Financial Indicator (<em>n</em>)</th>
        <th>System A (Ver / Halluc / Abst / Scale)</th>
        <th>System B (Ver / Scale)</th>
        <th>System C (Ver / Halluc)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>TTM Revenue INR Cr (100)</td><td>0 / 90 / 10 / 0</td><td>95 / 5 scale shifts</td><td><strong>100 / 0</strong></td></tr>
      <tr><td>TTM Net Profit INR Cr (100)</td><td>0 / 90 / 10 / 0</td><td>95 / 5 scale shifts</td><td><strong>100 / 0</strong></td></tr>
      <tr><td>Debt-to-Equity (99; <code>IDEA</code> null)</td><td>2 / 78 / 19 / 0</td><td><strong>99 / 0</strong></td><td><strong>99 / 0</strong></td></tr>
      <tr><td>Promoter Holding % (100)</td><td>2 / 66 / 32 / 0</td><td><strong>100 / 0</strong></td><td><strong>100 / 0</strong></td></tr>
      <tr><td>AMFI Latest NAV (40)</td><td>0 / 1 / 38 / 1</td><td><strong>40 / 0</strong></td><td><strong>40 / 0</strong></td></tr>
      <tr><td>AMFI 1-Year CAGR % (40)</td><td>0 / 0 / 40 / 0</td><td><strong>40 / 0</strong></td><td>39 / 1 (<code>150677</code>)</td></tr>
      <tr><td>AMFI 3-Year CAGR % (40)</td><td>0 / 7 / 33 / 0</td><td><strong>40 / 0</strong></td><td><strong>40 / 0</strong></td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">5.4 Matched-Length Distractor Control, Padded Noise and Cross-Entity Leakage</div>
  <p>To test whether extra prompt token count alone improves accuracy (RQ5), Table&nbsp;5.5 and Figure&nbsp;5.3 first evaluate 10 NIFTY 50 stocks paired with equal-length unrelated corporate passages (+5 cyclic offset) alongside explicit instructions not to mix issuers. Note transparently that these 10 stocks intentionally include all five System-B scale-shift firms, so System&nbsp;B's 75.00% slice average reflects that targeted failure-enriched selection rather than its 95.00% NIFTY 50 population average. Replacing retrieved company facts with wrong-entity text pushed Prompt-A FFS from 5.00% down to 0.00% across all 40 claims. Because an irrelevant-only passage cannot establish whether co-occurring noise degrades accurate grounding, we also evaluated a <strong>padded-context control</strong> appending an unrelated <code>PNB</code> corporate chunk alongside each equity's verified chunk under System&nbsp;B's prompt: mean FFS stayed 90.00% (<code>GRASIM</code>, <code>RELIANCE</code>, and <code>TMPV</code> even avoided scale collapses while <code>ICICIBANK</code> and <code>M&amp;M</code> still slipped to 0.50), confirming that accuracy requires target evidence rather than token length while inline table layout leaves residual vulnerability.</p>

  <table class="acad-tbl">
    <caption>Table 5.5: Objective 4 Wrong-Chunk Distractor &amp; Padded Clean-Chunk Controls (N = 10 Mega-Cap Equities)</caption>
    <thead>
      <tr>
        <th>Target Equity</th>
        <th>Distractor Entity</th>
        <th class="num">Short Prompt-A</th>
        <th class="num">Wrong-Chunk A</th>
        <th class="num">Padded Clean+PNB (B)</th>
        <th class="num">Vector RAG (B)</th>
        <th class="num">System C (Verify)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>ABB</code> / <code>BEL</code>*</td><td><code>INFY</code> / <code>PNB</code></td><td class="num">0.25</td><td class="num">0.00</td><td class="num">1.00 (BEL)</td><td class="num">1.00</td><td class="num">1.00</td></tr>
      <tr><td><code>ADANIENT</code> / <code>TECHM</code>*</td><td><code>M&amp;M</code> / <code>PNB</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">1.00 (TECHM)</td><td class="num">1.00</td><td class="num">1.00</td></tr>
      <tr><td><code>GRASIM</code></td><td><code>RELIANCE</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">1.00</td><td class="num">0.50</td><td class="num">1.00</td></tr>
      <tr><td><code>HDFCBANK</code></td><td><code>TCS</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">1.00</td><td class="num">1.00</td><td class="num">1.00</td></tr>
      <tr><td><code>ICICIBANK</code></td><td><code>TMPV</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">0.50</td><td class="num">0.50</td><td class="num">1.00</td></tr>
      <tr><td><code>INFY</code></td><td><code>ABB</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">1.00</td><td class="num">1.00</td><td class="num">1.00</td></tr>
      <tr><td><code>M&amp;M</code></td><td><code>ADANIENT</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">0.50</td><td class="num">0.50</td><td class="num">1.00</td></tr>
      <tr><td><code>RELIANCE</code></td><td><code>GRASIM</code></td><td class="num">0.25</td><td class="num">0.00</td><td class="num">1.00</td><td class="num">0.50</td><td class="num">1.00</td></tr>
      <tr><td><code>TCS</code></td><td><code>HDFCBANK</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">1.00</td><td class="num">1.00</td><td class="num">1.00</td></tr>
      <tr><td><code>TMPV</code></td><td><code>ICICIBANK</code></td><td class="num">0.00</td><td class="num">0.00</td><td class="num">1.00</td><td class="num">0.50</td><td class="num">1.00</td></tr>
      <tr><th colspan="2">Control Group Mean FFS (%)</th><th class="num">5.00%</th><th class="num">0.00%</th><th class="num">90.00%</th><th class="num">75.00%</th><th class="num">100.00%</th></tr>
    </tbody>
  </table>
  <p style="font-size:9.5pt; margin-top:-6pt;"><em>*Note: Objective&nbsp;4 cyclic wrong-chunk runs tested <code>ABB</code> and <code>ADANIENT</code>; the clean+noise padding probe paired verified chunks with unrelated <code>PNB</code> profiles across <code>BEL</code> and <code>TECHM</code> plus the 8 shared mega-caps.</em></p>

  <div class="fig-wrap">
    <img src="__F3__" alt="Figure 5.3">
    <div class="fig-cap"><strong>Figure 5.3:</strong> Open-corpus unfiltered retrieval comparison across 140 assets (left) paired with Objective&nbsp;4 distractor control FFS scores across 10 flagship equities (right).</div>
  </div>

  <div class="h-lvl2">5.4.1 Cross-Entity Numerical Contamination Evidence</div>
  <p>Inspecting generated distractor text exposes a deeper hazard than simple abstention: epiphenomenal cross-entity leakage. On <code>ADANIENT</code> (paired with <code>M&amp;M</code>), the decoder copied <code>M&amp;M</code>'s INR&nbsp;2,22,822&nbsp;Crore revenue, INR&nbsp;21,446&nbsp;Crore profit, and 1.57 Debt-to-Equity verbatim onto Adani Enterprises. On <code>HDFCBANK</code> (GT&nbsp;0.0% promoter), pairing with <code>TCS</code> induced <code>HDFCBANK</code> to claim INR&nbsp;51,858&nbsp;Crore profit and 71.77% promoter stake directly from <code>TCS</code>. Even more tellingly, on <code>GRASIM</code> (paired with <code>RELIANCE</code>), the model explicitly warned in its opening sentence that the supplied note belonged to Reliance Industries rather than Grasim, yet still copied Reliance's 0.43 Debt-to-Equity and 50.44% promoter holding onto Grasim (Table&nbsp;5.6). Surface guardrails fail whenever irrelevant passages sit in context, reinforcing why top-1 unfiltered retrieval must reach near-perfect precision.</p>

  <table class="acad-tbl" style="font-size:9.1pt; line-height:1.25;">
    <caption>Table 5.6: Documented Distractor Cross-Entity Contamination Excerpts (context_control_eval.json)</caption>
    <thead>
      <tr>
        <th>Target &amp; Distractor</th>
        <th>True Target Values</th>
        <th>Verbatim Distractor Prompt-A Leakage</th>
        <th>Contamination Mechanism</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>ADANIENT</code> &larr; <code>M&amp;M</code></td><td>Rev 1,27,398; PAT 5,319; D/E 1.20</td><td>&ldquo;...Revenue of ₹2,22,822 crore and PAT of ₹21,446 crore... D/E stands at 1.57...&rdquo;</td><td>Verbatim copy of three <code>M&amp;M</code> metrics onto <code>ADANIENT</code>.</td></tr>
      <tr><td><code>HDFCBANK</code> &larr; <code>TCS</code></td><td>Rev 3,59,956; PAT 83,685; Prom 0.0%</td><td>&ldquo;...TTM Net Profit of ₹51,858 crore. D/E stands at 0.1... Promoter 71.77%.&rdquo;</td><td>Bank falsely receives IT firm's <code>71.77%</code> promoter stake.</td></tr>
      <tr><td><code>ICICIBANK</code> &larr; <code>TMPV</code></td><td>PAT 62,827; D/E 0.76; Prom 0.0%</td><td>&ldquo;...Debt-to-Equity ratio stands at 0.84... Promoter Holding 65.15%.&rdquo;</td><td>Copies auto maker's <code>0.84</code> leverage ratio onto bank.</td></tr>
      <tr><td><code>GRASIM</code> &larr; <code>RELIANCE</code></td><td>D/E 2.39; Prom 45.2%</td><td>Cautions note is Reliance, then states &ldquo;D/E: 0.43 | Promoter: 50.44%.&rdquo;</td><td>Explicit warning fails to stop copy from wrong passage.</td></tr>
      <tr><td><code>ABB</code> &larr; <code>INFY</code></td><td>Rev 13,904; Prom 75.0%</td><td>&ldquo;I couldn't find any information on ABB India Ltd...&rdquo; (0.00 FFS)</td><td>Distractor pushes 0.25 Short Prompt-A score down to full refusal.</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">5.5 Mega-Cap Scale-Shift Rescue and Tolerance Sensitivity</div>
  <p>Table&nbsp;5.7 and Figure&nbsp;5.4 inspect all 10 System&nbsp;B decimal shifts across five NIFTY 50 issuers (<code>RELIANCE</code>, <code>GRASIM</code>, <code>ICICIBANK</code>, <code>M&amp;M</code>, and <code>TMPV</code>). Each failure struck high-magnitude INR Crore sales or earnings strings: dividing <code>RELIANCE</code> by 1,000 (<code>1,199.33</code> vs.&nbsp;<code>11,99,033</code>) and inflating the remaining four stocks by 100&times; or 1,000&times;, including shifting <code>TMPV</code>'s negative loss (<code>-2,197</code>) to <code>-2,197,000</code>. Injecting canonical 2-2-3 Indian commas cleared every decimal collapse across all five stocks cleanly (0.50&nbsp;&rarr;&nbsp;1.00 FFS).</p>

  <table class="acad-tbl">
    <caption>Table 5.7: Numerical Scale-Shift Rescue Across Affected NIFTY 50 Mega-Cap Companies (INR Crore)</caption>
    <thead>
      <tr>
        <th>Ticker</th>
        <th>Metric</th>
        <th class="num">Ground Truth</th>
        <th class="num">System B Output</th>
        <th class="num">Error / Shift</th>
        <th class="num">System C Output</th>
        <th class="num">B &rarr; C FFS</th>
      </tr>
    </thead>
    <tbody>
      <tr><td rowspan="2"><code>RELIANCE</code></td><td>TTM Revenue</td><td class="num">11,99,033</td><td class="num">1,199.33</td><td class="num">99.90% (&divide;1,000)</td><td class="num">11,99,033</td><td class="num" rowspan="2">0.50 &rarr; 1.00</td></tr>
      <tr><td>TTM Net Profit</td><td class="num">95,625</td><td class="num">95.62</td><td class="num">99.90% (&divide;1,000)</td><td class="num">95,625</td></tr>
      <tr><td rowspan="2"><code>GRASIM</code></td><td>TTM Revenue</td><td class="num">1,94,234</td><td class="num">19,423,400</td><td class="num">9,900% (&times;100)</td><td class="num">1,94,234</td><td class="num" rowspan="2">0.50 &rarr; 1.00</td></tr>
      <tr><td>TTM Net Profit</td><td class="num">10,793</td><td class="num">10,793,000</td><td class="num">99,900% (&times;1,000)</td><td class="num">10,793</td></tr>
      <tr><td rowspan="2"><code>ICICIBANK</code></td><td>TTM Revenue</td><td class="num">2,06,190</td><td class="num">20,619,000</td><td class="num">9,900% (&times;100)</td><td class="num">2,06,190</td><td class="num" rowspan="2">0.50 &rarr; 1.00</td></tr>
      <tr><td>TTM Net Profit</td><td class="num">62,827</td><td class="num">62,827,000</td><td class="num">99,900% (&times;1,000)</td><td class="num">62,827</td></tr>
      <tr><td rowspan="2"><code>M&amp;M</code></td><td>TTM Revenue</td><td class="num">2,22,822</td><td class="num">22,282,000</td><td class="num">9,899.91% (&times;100)</td><td class="num">2,22,822</td><td class="num" rowspan="2">0.50 &rarr; 1.00</td></tr>
      <tr><td>TTM Net Profit</td><td class="num">21,446</td><td class="num">21,446,000</td><td class="num">99,900% (&times;1,000)</td><td class="num">21,446</td></tr>
      <tr><td rowspan="2"><code>TMPV</code></td><td>TTM Revenue</td><td class="num">3,68,274</td><td class="num">36,827,400</td><td class="num">9,900% (&times;100)</td><td class="num">3,68,274</td><td class="num" rowspan="2">0.50 &rarr; 1.00</td></tr>
      <tr><td>TTM Net Profit</td><td class="num">&minus;2,197</td><td class="num">&minus;2,197,000</td><td class="num">99,900% (&times;1,000)</td><td class="num">&minus;2,197</td></tr>
    </tbody>
  </table>

  <div class="fig-wrap">
    <img src="__F4__" alt="Figure 5.4">
    <div class="fig-cap"><strong>Figure 5.4:</strong> Asset-level FFS rescue across five NIFTY 50 equities suffering System&nbsp;B decimal shifts plus Pass-1 to Pass-2 re-formatting on <code>IDEA</code>.</div>
  </div>

  <p class="no-indent"><strong>Verbatim Case Study Trace (Reliance Industries Ltd., <code>RELIANCE</code>):</strong></p>
  <div class="verbatim-quote"><strong>System A (FFS = 0.25):</strong> &ldquo;As of December 2023, Reliance Industries Ltd. (RELIANCE) reported a two-year trailing (TTM) revenue of ₹5,93,111 Crore and a TTM net profit of ₹1,23,111 Crore. The company's debt-to-equity ratio is around 0.43 ... a promoter holding of around 58.2%.&rdquo;</div>
  <div class="verbatim-quote"><strong>System B (FFS = 0.50):</strong> &ldquo;Reliance Industries Ltd. (RELIANCE) reported a Total Trailing Twelve Months (TTM) Revenue of ₹1199.33 Crore and a TTM Net Profit of ₹95.62 Crore. The company's Debt-to-Equity ratio stands at 0.43 ... Promoter Holding percentage is 50.44%.&rdquo;</div>
  <div class="verbatim-quote"><strong>System C (FFS = 1.00):</strong> &ldquo;Reliance Industries Ltd. has reported the following financial metrics: TTM Revenue of INR 11,99,033 Crore, TTM Net Profit of INR 95,625 Crore, a Debt-to-Equity ratio of 0.43, and Promoter Holding of 50.44%. As of the latest available data, the company's market capitalization stands at INR 18,57,173 Crore. [Source: Screener.in/NSE (Consolidated), Sep 2026 | Company: Reliance Industries Ltd. (NSE Symbol: RELIANCE)]. Informational summary only; not personalized investment advice.&rdquo;</div>

  <div class="h-lvl2">5.5.1 Tolerance Sensitivity Sweep (&epsilon; = &plusmn;0.1% to &plusmn;2.0%)</div>
  <p>To check whether headline rankings depend on the fixed &plusmn;0.5% tolerance cutoff, Table&nbsp;5.8 re-scores all 519 stored claims across &epsilon;&nbsp;&isin;&nbsp;{0.1%,&nbsp;0.5%,&nbsp;1.0%,&nbsp;2.0%}. System&nbsp;B remains invariant at exactly 98.21% (509 verified, 10 scale shifts) from &plusmn;0.1% to &plusmn;2.0%, proving every System&nbsp;B failure is a severe order-of-magnitude collapse rather than rounding noise. System&nbsp;A fluctuates only between 0.36% and 1.61%. System&nbsp;C records 99.76% at &plusmn;0.1% and &plusmn;0.5%, reaching 100.00% (519 of 519 verified) at &plusmn;1.0% only because the borderline sibling swap on scheme <code>150677</code> (5.55% vs.&nbsp;5.52%) sits at a 0.54% difference.</p>

  <table class="acad-tbl">
    <caption>Table 5.8: Relative Tolerance Sensitivity Sweep Across Stored Outputs (519 Claims, Systems A–C)</caption>
    <thead>
      <tr>
        <th>Tolerance Threshold (&epsilon;)</th>
        <th class="num">Sys A Mean FFS (Verified/519)</th>
        <th class="num">Sys B Mean FFS (Verified/519)</th>
        <th class="num">Sys C Mean FFS (Verified/519)</th>
        <th>Boundary Behaviour Observed</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>Strict (&plusmn;0.1%)</td><td class="num">0.36% (2)</td><td class="num">98.21% (509)</td><td class="num">99.76% (518)</td><td>System&nbsp;B invariant (10 scale errors); System&nbsp;C drops only <code>150677</code>.</td></tr>
      <tr><td><strong>Primary (&plusmn;0.5%)</strong></td><td class="num"><strong>0.71% (4)</strong></td><td class="num"><strong>98.21% (509)</strong></td><td class="num"><strong>99.76% (518)</strong></td><td>Primary benchmark criterion; 518/519 verified in System&nbsp;C.</td></tr>
      <tr><td>Relaxed (&plusmn;1.0%)</td><td class="num">1.25% (7)</td><td class="num">98.21% (509)</td><td class="num">100.00% (519)</td><td>System&nbsp;C reaches 100.0% as 0.54% swap on <code>150677</code> enters band.</td></tr>
      <tr><td>Broad (&plusmn;2.0%)</td><td class="num">1.61% (9)</td><td class="num">98.21% (509)</td><td class="num">100.00% (519)</td><td>Even at &plusmn;2%, System&nbsp;B stays stuck at 98.21% (&times;100/&times;1,000 shifts).</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">5.6 Critical Discussion and Forensic Error Analysis</div>

  <div class="h-lvl2">5.6.1 Parametric Abstention Calibration Failure in SLMs</div>
  <p>Inspecting System&nbsp;A logs exposes how small models hallucinate behind polite refusal prose. Although instructed never to guess, <code>llama3.2:3b</code> opened numerous stock outputs with a December 2023 cutoff disclaimer before emitting recycled template anchors across unrelated companies, fabricating TTM revenues near <code>1,43,811 Crore</code> on <code>ADANIENT</code>, <code>IDEA</code>, and <code>TMPV</code> and near <code>2,43,819 Crore</code> on <code>ICICIBANK</code> and <code>M&amp;M</code>. Extending Huang et&nbsp;al. (2025) and <em>FinanceBench</em> (Islam et&nbsp;al., 2023), smaller quantized decoders strongly favour completing plausible corporate templates over abstaining when training priors contain recognizable company names, while defaulting to conservative refusal across unknown mutual-fund scheme identifiers.</p>

  <div class="h-lvl2">5.6.2 Why Mega-Cap Shifts Coincide with Dense Context Layout</div>
  <p>System&nbsp;B hit 100.00% across all 40 mutual funds yet collapsed 10 times across five stocks exceeding 1.94&nbsp;lakh&nbsp;Crore revenue (while high-revenue banks like <code>HDFCBANK</code> at 3,59,956&nbsp;Crore and IT leaders like <code>TCS</code> at 2,83,248&nbsp;Crore still passed despite identical <code>cl100k_base</code> 3-digit splits). Because six-digit BPE chunking alone does not explain why those five specific firms collapsed while others passed, Section&nbsp;5.8 tests formatting versus top-anchor separation directly.</p>

  <div class="h-lvl2">5.6.3 Pass-2 Sign-Erasure Recovery, Isolator Check and AMFI 150677 Audit</div>
  <p>Inspecting Pass-1 drafts beside Pass-2 outputs across the 140-asset run (Figure&nbsp;5.5 and Figure&nbsp;5.6) establishes why negative-CAGR repairs happened and what caused the lone <code>150677</code> error:</p>
  <ol class="tpl-list">
    <li><strong>Why Pass-1 Dropped Negative 1-Year CAGRs and How Prompt Isolation Fixes It:</strong> On equities, Pass-1 failed chunk audit on zero scale shifts (only <code>IDEA</code> triggered for missing regex promoter syntax despite containing <code>25.64%</code> and missing <code>[Source:</code>). On mutual funds, Pass-1 chunk alignment dropped to 91.67% because 10 negative 1-Year CAGR funds flipped signs or drifted numerically (<code>150902</code>, <code>149250</code>, <code>149803</code>, <code>118791</code>, <code>150428</code>, <code>150313</code>, <code>149254</code>, <code>147666</code>, <code>151917</code>, and <code>150390</code>): six dropped the minus sign outright (such as <code>&minus;1.27% &rarr; +1.27%</code>) and four drifted by integer-complement arithmetic (<code>&minus;0.67 &rarr; +0.33</code>, <code>&minus;0.75 &rarr; +0.25</code>, <code>&minus;0.79 &rarr; +0.21</code>, and <code>&minus;2.54 &rarr; +2.46</code>). In contrast, System&nbsp;B emitted all 40 funds with <strong>zero sign errors</strong> under identical tokenization, proving Pass-1's bug was introduced by System&nbsp;C's own Pass-1 instruction phrasing rather than BPE token splits. Our controlled negative-CAGR isolator across all 10 schemes (Table&nbsp;5.10) confirms this directly: pairing System&nbsp;B prompt with System&nbsp;C's anchor chunk scores 10/10 (100.00%), and adding a single explicit instruction preserving <code>'-'</code> signs inside System&nbsp;C's Pass-1 prompt recovers <strong>10/10 (100.00% FFS) on Pass&nbsp;1</strong> without needing Pass&nbsp;2.</li>
    <li><strong>Root Cause of Sole Residual Miss (<code>AMFI 150677</code>, 99.76% Combined FFS):</strong> Scheme <code>150677</code> (<em>SBI Nifty Smallcap 250 Index Fund</em>; GT NAV&nbsp;19.253, 1Y CAGR&nbsp;5.52%, 3Y CAGR&nbsp;10.75%) was the sole live retrieval swap (139/140 = 99.29%) under the earlier store snapshot, retrieving sibling tracker <code>151727</code> (<em>HDFC NIFTY Smallcap 250 Index Fund</em>; NAV&nbsp;19.2388, 1Y CAGR&nbsp;5.55%, 3Y CAGR&nbsp;10.74%). Notice that the LLM generated the requested SBI scheme name while outputting HDFC's numbers and <code>[Source: AMFI NAV History, Code 151727]</code> verbatim; NAV (0.07%) and 3Y CAGR (0.09%) passed coincidentally within &plusmn;0.5%, flagging only 1Y CAGR (0.54%) and exposing a concrete evaluation blind spot unless source-tag scheme codes are checked explicitly.</li>
  </ol>

  <div class="fig-wrap">
    <img src="__F55__" alt="Figure 5.5">
    <div class="fig-cap"><strong>Figure 5.5:</strong> Pass-1 to Pass-2 repairs across 11 flagged drafts plus 140-query trigger audit (left) and 8&nbsp;GB Apple&nbsp;M1 wall-clock runtime across equities and funds (right).</div>
  </div>

  <div class="fig-wrap">
    <img src="__F56__" alt="Figure 5.6">
    <div class="fig-cap"><strong>Figure 5.6:</strong> Metric-wise verification heatmap across 519 claims (Panel&nbsp;A) and Pass-2 recovery across all 10 negative 1-Year CAGR Pass-1 regressions (Panel&nbsp;B).</div>
  </div>

  <div class="h-lvl2">5.6.4 Disclaimer Omissions, Null-Slot Hallucinations (IDEA) and Chunk Probes</div>
  <p>Three boundary audits clarify exactly what deterministic verification does and does not catch. First, non-advice disclaimer presence reached 98.57% (138/140) because <code>ADANIENT</code> and <code>ADANIPOWER</code> stopped right after the citation tag; static string appending guarantees 100% presence at zero token cost. Second, on Vodafone Idea (<code>IDEA</code>), where negative book equity leaves <code>debt_to_equity = null</code> (|<em>G</em>|&nbsp;=&nbsp;3), fixed-slot FFS awarded 1.00 even though Pass-1 and Pass-2 falsely wrote <code>Debt-to-Equity ratio of 25.64%</code> (copied from promoter holding), while System&nbsp;A invented <code>0.63</code> and System&nbsp;B invented <code>0</code>; scanning <code>null</code> slots across all 420 outputs flags these three fabrications cleanly, alongside 20 System&nbsp;C (and two System&nbsp;B) outputs emitting unscored chunk metrics (Market Cap, P/E, ROCE, and <code>ETERNAL</code>'s historical Mar 2023 figure, all verified verbatim in source chunks). Third, perturbing five company chunks (+15% TTM revenue) before System&nbsp;C shows <strong>100.00% alignment to the corrupted chunk</strong> versus 75.00% against true records, confirming empirically that two-pass verification audits chunk copy fidelity rather than catching stale databases or upstream retrieval swaps.</p>

  <div class="h-lvl2">5.6.5 Local Inference Latency and Token Economics</div>
  <p>Table&nbsp;5.9 summarizes System&nbsp;C runtimes alongside measured Apple&nbsp;M1 baselines. Across all 140 assets, System&nbsp;C averaged 12.38&nbsp;seconds (SD&nbsp;2.74&nbsp;s, median&nbsp;11.77&nbsp;s) at 784.0 prompt and 224.6 completion tokens within 2,643.5&nbsp;MB combined RSS. Auditing the 136 Pass-2 triggers (four clean single-pass completions: <code>ETERNAL</code>, <code>PNB</code>, <code>TCS</code>, <code>151160</code>; 11 flagged slot/clause drafts: 10 negative-CAGR funds plus <code>IDEA</code>) shows <strong>125 triggers (91.9% of 136 triggers; 89.3% of all 140 calls)</strong> fired purely for omitted bracketed citations or disclaimers. In paired 15-equity timing checks, System&nbsp;A averaged 7.87&nbsp;s, System&nbsp;B oracle 5.98&nbsp;s, unfiltered dense RAG 4.29&nbsp;s, and deterministic template generation 0.00&nbsp;s.</p>

  <table class="acad-tbl" style="font-size:9.1pt; line-height:1.25;">
    <caption>Table 5.9: System C Compute Distribution and Pass-2 Trigger Breakdown Across N = 140 Assets</caption>
    <thead>
      <tr>
        <th>Operational Dimension</th>
        <th class="num"><em>n</em></th>
        <th class="num">Min</th>
        <th class="num">Median (IQR)</th>
        <th class="num">Mean &plusmn; SD</th>
        <th class="num">Max</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>System C End-to-End Latency (s)</td><td class="num">140</td><td class="num">5.64</td><td class="num">11.77 (2.51)</td><td class="num">12.38 &plusmn; 2.74</td><td class="num">22.73</td></tr>
      <tr><td>Prompt Tokens Consumed</td><td class="num">140</td><td class="num">313</td><td class="num">873.5 (339.5)</td><td class="num">784.0 &plusmn; 168.8</td><td class="num">981</td></tr>
      <tr><td>Completion Tokens Generated</td><td class="num">140</td><td class="num">80</td><td class="num">216.0 (36.3)</td><td class="num">224.6 &plusmn; 50.4</td><td class="num">376</td></tr>
      <tr><td><strong>Pass-1 Clean / Trigger Split</strong></td><td colspan="5"><strong>4 single-pass passes (2.9%) | 11 slot/clause fixes (7.9%) | 125 boilerplate-only (91.9% of 136 triggers; 89.3% of calls)</strong></td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">5.7 Stratified Extractor Validation Audit (105 Outputs, 387 Slots)</div>
  <p>To verify automated scoring against direct human reading, a seeded stratified audit inspected 105 outputs (35 per system spanning 25 equities and 10 funds = 387 non-null target slots plus three <code>IDEA</code> null slots). Automated binary pass/fail labels matched human inspection on <strong>387 of 387 slots (100.0% agreement)</strong>. Inspecting extracted scalar values exposed three minor extraction boundary artifacts inside already-failed System&nbsp;A hallucinated drafts (2/387 on <code>DLF</code> where <code>TTM Revenue (2022): ₹53,441</code> captured <code>2022.0</code> instead of <code>53441.0</code>, and 1/387 on scheme <code>150673</code> where nested 1Y/3Y phrasing captured <code>12.0</code> instead of <code>15.0</code>), without flipping any binary verdict. All three <code>IDEA</code> null-slot hallucinations were flagged, and source-tag ID matching across all 420 outputs isolated <code>150677 &rarr; Code 151727</code> as the sole entity-code substitution.</p>

  <div class="h-lvl1">5.8 Factorial Component Ablation and Out-of-Sample Holdout (N = 35)</div>
  <p>To unpack the four bundled architectural changes inside System&nbsp;C and verify generalization beyond NIFTY&nbsp;100, Tables&nbsp;5.10 and&nbsp;5.11 (visualized in Figure&nbsp;5.7) isolate component causal contributions and test 35 strictly unseen securities.</p>

  <table class="acad-tbl" style="font-size:8.8pt; line-height:1.22;">
    <caption>Table 5.10: Factorial Component Ablation (N=15 Equities) &amp; Negative-CAGR Prompt Isolator (N=10 Funds)</caption>
    <thead>
      <tr>
        <th>Experimental Arm / Ablation</th>
        <th>Retrieval &amp; Format Isolation</th>
        <th class="num">5-Failure Cohort</th>
        <th class="num">All 15 Equities</th>
        <th class="num">Mean Latency (s)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>template_baseline</code></td><td>Deterministic slot f-string (no LLM)</td><td class="num">100.00% (5/5)</td><td class="num">100.00% (15/15)</td><td class="num">0.000</td></tr>
      <tr><td><code>system_a</code></td><td>Parametric prompt-only baseline</td><td class="num">5.00% (0/5)</td><td class="num">1.67% (0/15)</td><td class="num">7.872</td></tr>
      <tr><td><code>b_unfiltered_dense</code></td><td>Unfiltered Dense RAG + bare floats (misses <code>M&amp;M</code>)</td><td class="num">40.00% (0/5)</td><td class="num">80.00% (10/15)</td><td class="num">4.292</td></tr>
      <tr><td><code>b_raw_float_oracle</code></td><td>Oracle filter + bare floats in dense table</td><td class="num">50.00% (0/5)</td><td class="num">83.33% (10/15)</td><td class="num">5.983</td></tr>
      <tr><td><code>b_plain_int</code></td><td>Oracle + integers stripped of <code>.0</code> in dense table</td><td class="num">50.00% (0/5)</td><td class="num">83.33% (10/15)</td><td class="num">4.087</td></tr>
      <tr><td><code>b_western_comma</code></td><td>Oracle + Western 3-digit commas in dense table</td><td class="num">50.00% (0/5)</td><td class="num">83.33% (10/15)</td><td class="num">4.104</td></tr>
      <tr><td><code>b_indian_only</code></td><td>Oracle + 2-2-3 Indian commas in dense table (no anchor)</td><td class="num">50.00% (0/5)</td><td class="num">83.33% (10/15)</td><td class="num">4.107</td></tr>
      <tr><td><strong><code>b_anchor_only</code></strong></td><td><strong>Oracle + top <code>[NORMALIZED ANCHORS]</code> (raw floats)</strong></td><td class="num"><strong>100.00% (5/5)</strong></td><td class="num"><strong>100.00% (15/15)</strong></td><td class="num"><strong>5.898</strong></td></tr>
      <tr><td><code>c_single_pass</code> / <code>c_two_pass_full</code></td><td>Hybrid RRF + 2-2-3 + anchors + governance (1- vs 2-pass)</td><td class="num">100.00% / 100.00%</td><td class="num">100.00% / 100.00%</td><td class="num">12.377 (2-pass)</td></tr>
      <tr><td colspan="5"><strong>Negative-CAGR Isolator (10 Loss Funds):</strong> System&nbsp;B+AugChunk = <strong>10/10 (100.0%)</strong> | Sys&nbsp;C+RawChunk = 10/10 sign ok (93.33% FFS) | <strong>Sys&nbsp;C+Explicit '-' Rule = 10/10 (100.0%) on Pass&nbsp;1</strong></td></tr>
    </tbody>
  </table>

  <p>Table&nbsp;5.10 alters our causal explanation substantially and honestly. On the five mega-caps that collapsed in System&nbsp;B (<code>GRASIM</code>, <code>ICICIBANK</code>, <code>M&amp;M</code>, <code>RELIANCE</code>, <code>TMPV</code>), stripping <code>.0</code> (50.0%), injecting Western commas (50.0%), and injecting Indian 2-2-3 commas directly inside the dense multi-table passage (50.0%) rescued <strong>zero of five</strong> firms, whereas placing ungrouped bare floats inside a structured top-level key-value anchor block (<code>b_anchor_only</code>) rescued <strong>five of five (100.0%)</strong> on the first pass. While 2-2-3 grouping localizes Crore readability cleanly, extracting scalars into a prominent header block ahead of five-year P&amp;L and balance-sheet tables is the primary driver removing scale-shift hallucinations. Meanwhile, deterministic template rendering scores 100.00% at zero LLM latency, clarifying that language models contribute flexible narrative phrasing rather than numeric extraction.</p>

  <table class="acad-tbl" style="font-size:8.8pt; line-height:1.22;">
    <caption>Table 5.11: Unseen Holdout Generalization (25 NIFTY Midcap 150 Equities + 10 AMFI Funds in 175-Doc Index)</caption>
    <thead>
      <tr>
        <th>Holdout Configuration (<em>N</em> = 35, 130 Claims)</th>
        <th class="num">Overall FFS</th>
        <th class="num">Midcap Eq (25)</th>
        <th class="num">AMFI MF (10)</th>
        <th class="num">Explicit Cite (Strict)</th>
        <th class="num">Non-Advice Discl.</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>template_baseline</code> (Deterministic Slot Formatter)</td><td class="num">100.00% (35/35)</td><td class="num">100.00%</td><td class="num">100.00%</td><td class="num">100.0% (100.0%)</td><td class="num">100.00%</td></tr>
      <tr><td><code>b_unfiltered_dense_raw</code> (Dense misses <code>GODREJIND</code>, <code>UPL</code>)</td><td class="num">94.29% (33/35)</td><td class="num">92.00%</td><td class="num">100.00%</td><td class="num">0.0% (0.0%)</td><td class="num">0.00%</td></tr>
      <tr><td><code>b_fair_hybrid_western</code> (Hybrid + Western + Cite/Discl Prompt)</td><td class="num">99.05%* (34/35)</td><td class="num">100.00%</td><td class="num">96.67%*</td><td class="num">100.0% (100.0%)</td><td class="num">82.86% (50% MF)</td></tr>
      <tr><td><code>c_single_pass</code> (<code>DABUR</code> 0.75, <code>149104</code> -0.1%&rarr;+0.1% on Pass 1)</td><td class="num">98.33% (33/35)</td><td class="num">99.00%</td><td class="num">96.67%</td><td class="num">48.57% (48.57%)</td><td class="num">51.43%</td></tr>
      <tr><td><strong><code>c_two_pass_full</code> (Hybrid RRF + Anchors + Pass-2 Loop)</strong></td><td class="num"><strong>100.00% (35/35)</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>100.0% (71.4%)</strong></td><td class="num"><strong>100.00%</strong></td></tr>
      <tr><td colspan="6"><strong>Zero-Tuning Holdout Retrieval (35/175):</strong> Hybrid RRF = <strong>100.0% (35/35)</strong> &amp; BM25 = 100.0% on both canonical &amp; noisy queries vs.&nbsp;Dense = 94.29% (missed <code>GODREJIND</code> &amp; <code>UPL &rarr; LTM</code>).<br><em>*Note: Inspection shows <code>150387</code> emitted accurate <code>INR 17.1828</code> in <code>b_fair</code> prose (100% true numeric accuracy); automated NAV regex matched <code>Code 150387</code> after long scheme-name distance.</em></td></tr>
    </tbody>
  </table>

  <div class="fig-wrap">
    <img src="__F57__" alt="Figure 5.7">
    <div class="fig-cap"><strong>Figure 5.7:</strong> Factorial component ablation across 15 equities (Panel&nbsp;A) and unseen 35-asset NIFTY Midcap 150 plus AMFI holdout evaluation inside a 175-document store (Panel&nbsp;B).</div>
  </div>

  <p>The unseen 35-asset holdout confirms two practical generalizations. Without retuning any hyperparameter, Hybrid RRF eliminated both dense retrieval collisions on <code>GODREJIND</code> and <code>UPL</code> against the 175-document index (100.0% vs.&nbsp;94.29%), keeping practical dense RAG at 94.29% FFS. Meanwhile, because NIFTY Midcap 150 issuers carry revenues below 53,000&nbsp;Crore, giving System&nbsp;B fair Hybrid RRF plus Western commas and governance prompts elevated single-pass accuracy to 99.05% automated (100.0% prose truth, exact Wilcoxon <em>p</em>&nbsp;=&nbsp;0.25 vs.&nbsp;<code>b_dense</code> and 0.50 vs.&nbsp;<code>b_fair</code>), while System&nbsp;C's Pass-2 loop remained necessary to rescue an unseen negative-CAGR flip (scheme <code>149104</code>, &minus;0.1%&nbsp;&rarr;&nbsp;+0.1%), <code>DABUR</code> omission, and 17% single-pass disclaimer omissions down to 100.00% compliance.</p>

  <div class="h-lvl1">5.9 Summary</div>
  <p>Controlled trials confirm strong gains from retrieval grounding (0.71% to 98.21%–99.76%), verify exact claim-level separation via Cochran's <em>Q</em> and McNemar tests while honestly noting small asset-level sample fragility (exact Wilcoxon <em>p</em>&nbsp;=&nbsp;0.0313, Sign test <em>p</em>&nbsp;=&nbsp;0.1094), validate 100.0% binary extractor agreement across 387 audited slots, isolate structured top-level anchors as the operative equity fix via factorial ablation, and confirm 100.0% out-of-sample Hybrid R@1 and two-pass accuracy on 35 unseen Midcap/AMFI assets. Chapter&nbsp;6 synthesizes final answers and operational recommendations.</p>
</section>

<!-- ==================== CHAPTER 6 ==================== -->
<section class="chapter-start">
  <div class="ch-num">CHAPTER 6</div>
  <div class="ch-title">CONCLUSIONS AND RECOMMENDATIONS</div>

  <div class="h-lvl1">6.1 Introduction</div>
  <p>This concluding chapter synthesizes findings across all five research questions and three proposal predictions, reconciles exploratory results with confirmatory out-of-sample tests, defines exact methodological and software contributions alongside an operational deployment checklist, and states honest scope boundaries with prioritized directions for future research.</p>

  <div class="h-lvl1">6.2 Research-Question Synthesis and Proposal-Prediction Closure</div>
  <p>Across 140 NIFTY 100 and AMFI securities spanning 519 auditable target claims, supplemented by controlled factorial ablations, a 105-output stratified human audit, and a 35-asset unseen NIFTY Midcap 150 plus AMFI holdout test, factual reliability from compact quantized 3B models depends on three concrete controls: unfiltered entity disambiguation, structured key-value anchor extraction ahead of multi-row tables, and lightweight deterministic post-checks. Prompt-Only generation equipped with explicit refusal rules collapsed to 0.71% mean FFS (332 invented claims and 182 abstentions), while wrong-entity distractor controls failed at 0.00% FFS alongside direct cross-company numerical copying.</p>
  <p>Symbol-filtered raw RAG eliminated arbitrary invention (98.21% mean FFS; micro accuracy 98.07%) and verified RQ1 cleanly, while uncovering an asset-class divergence (RQ3): all 40 short-scalar funds achieved 100.00%, whereas five mega-cap equities above 1.94&nbsp;lakh&nbsp;Crore revenue incurred 10 severe decimal collapses alongside zero attribution or disclaimer text by prompt omission. System&nbsp;C achieved 100.00% across all 100 equities and 99.76% per-asset FFS (99.81% across 519 claims; exploratory C&nbsp;&gt;&nbsp;B exact Wilcoxon <em>p</em>&nbsp;=&nbsp;0.0313; exact Sign test <em>p</em>&nbsp;=&nbsp;0.1094; claim-level McNemar <em>p</em>&nbsp;=&nbsp;0.0059), while trailing System&nbsp;B slightly on funds (99.17% vs.&nbsp;100.0%) from a single live sibling-fund swap on scheme <code>150677</code>. More importantly, controlled factorial ablation corrected the causal attribution: replacing floats with plain integers, Western commas, or Indian 2-2-3 commas in-place inside dense tables rescued zero of five mega-caps (50.0%), whereas surfacing bare floats inside top-level normalized anchors rescued all five (100.0%). Similarly, our negative-CAGR isolator proved that Pass-1 unary sign drops stemmed from System&nbsp;C's uncalibrated Pass-1 prompt rules rather than tokenization, disappearing on Pass&nbsp;1 once explicit minus preservation is specified. Finally, on 35 unseen Midcap 150 and AMFI holdout securities inside a 175-document index, Hybrid RRF scored 100.00% Recall@1 versus 94.29% for unfiltered Dense retrieval (eliminating misses on <code>GODREJIND</code> and <code>UPL</code>), while System&nbsp;C achieved 100.00% FFS, 100.00% explicit attribution, and 100.00% non-advice disclaimers against 82.86% disclaimers on a fair Western-comma single-pass Hybrid baseline. Table&nbsp;6.1 closes each question against empirical outcomes.</p>

  <table class="acad-tbl" style="font-size:9.0pt; line-height:1.25;">
    <caption>Table 6.1: Closure Matrix Across Research Questions (RQ1–RQ5) and Proposal Predictions</caption>
    <thead>
      <tr>
        <th style="width:18%">Question / Prediction</th>
        <th style="width:32%">Verified Quantitative Outcome</th>
        <th>Analytical Conclusion</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>RQ1 &amp; Prediction 1</strong><br>(Hallucination drop vs.&nbsp;prompting)</td><td>Sys&nbsp;A: 0.71% FFS &rarr; Sys&nbsp;B: 98.21% (<em>r</em><sub>rb</sub>=1.00); Sys&nbsp;C: 99.76% (Cochran's <em>Q</em>=1,008.35, <em>p</em>=1.09&times;10<sup>&minus;219</sup>)</td><td><strong>Confirmed:</strong> Retrieval grounding removes parametric fabrication across both asset classes.</td></tr>
      <tr><td><strong>RQ2 &amp; Prediction 2</strong><br>(System C vs.&nbsp;RAG &amp; component drivers)</td><td>Exploratory 140: exact Wilcoxon <em>p</em>=0.0313 (Sign <em>p</em>=0.1094, Claim McNemar <em>p</em>=0.0059); Holdout 35: 100% vs. 94.29% Dense / 99.05% Fair Hybrid</td><td><strong>Nuanced Confirmation:</strong> Top normalized anchors isolate mega-cap scaling (5/5 rescue); Hybrid RRF fixes unseen retrieval misses; Pass-2 recovers disclaimers &amp; sign drops.</td></tr>
      <tr><td><strong>RQ3 &amp; Prediction 3</strong><br>(Stocks vs.&nbsp;Mutual Funds divergence)</td><td>Sys&nbsp;A: Eq 324H/71A vs.&nbsp;MF 8H/111A (<em>p</em>=5.88&times;10<sup>&minus;53</sup>); Sys&nbsp;B Eq 97.5% vs.&nbsp;MF 100%; Midcap &lt;53k Cr Eq avoids scale shift</td><td><strong>Confirmed &amp; Bounded:</strong> Mega-cap dense table scale shifts arise above 1.94 lakh Cr; funds face sibling swaps &amp; negative-CAGR Pass-1 regressions.</td></tr>
      <tr><td><strong>RQ4</strong><br>(Residual errors &amp; boundaries)</td><td>1 swap (<code>150677 &larr; 151727</code>); 2 discl. drops; <code>IDEA</code> null D/E hallucinations; 20 extra MCap/ROCE clauses; corrupted chunk 100% echoed</td><td><strong>Isolated:</strong> Chunk-grounded Pass-2 enforces copy fidelity, not upstream retrieval or <code>null</code> slots.</td></tr>
      <tr><td><strong>RQ5</strong><br>(Length vs.&nbsp;evidence control)</td><td>Short A: 5.0% &rarr; Wrong-Chunk A: 0.0%; Padded Clean+Noise B: 90.0% (<em>N</em>=10 failure-enriched slice)</td><td><strong>Confirmed:</strong> Accuracy relies on target-entity evidence rather than prompt token budget.</td></tr>
    </tbody>
  </table>

  <div class="h-lvl1">6.3 Contribution to Knowledge and Operational Deployment Checklist</div>
  <p>Four reproducible contributions emerge from this investigation:</p>
  <ol class="tpl-list">
    <li><strong>Auditable Multi-Asset Indian Benchmark &amp; Holdout:</strong> Delivers 140 NIFTY 100 plus AMFI Direct Growth evaluation targets (519 claims) alongside a strictly disjoint 35-asset NIFTY Midcap 150 and AMFI holdout set (130 claims), transparent <code>null</code> policies, and a verified 105-output stratified extractor audit.</li>
    <li><strong>Factorial Disentanglement of Anchors vs. Commas:</strong> Establishes empirically that extracting metrics into structured top-level key-value anchor headers fixes 5/5 mega-cap decimal shifts locally even with unformatted numbers, while Indian 2-2-3 commas provide readable localization inside the prompt and summary text.</li>
    <li><strong>Sensitivity-Verified Hybrid RRF Entity Disambiguation:</strong> Demonstrates across canonical and noisy short-form investor queries inside 140- and 175-document stores that dense plus ampersand-preserving BM25 fusion outperforms dense cosine similarity without ticker pre-filters down to minimal overlap weights (<em>w</em>&nbsp;=&nbsp;0.002), while documenting clearly that exact identifier lookup suffices when canonical ticker codes are typed.</li>
    <li><strong>Transparent Characterization of Two-Pass Auditing &amp; Governance:</strong> Isolates both the usefulness (recovering Pass-1 negative CAGR sign drops and disclaimers) and boundaries (inability to detect upstream swaps or stale/corrupted source chunks; 91.9% of Pass-2 triggers avoidable via static post-processing) within a measured 2.58&nbsp;GB RSS local runtime.</li>
  </ol>
  <p>For engineering teams building retail Indian investor assistants on small local models, five concrete safeguards carry immediate practical value: enforce exact query-to-tag identifier matching (such as scheme code <code>150677</code>) before prose output to stop sibling substitutions; inject non-advice disclaimers and bracketed source tags deterministically in post-processing rather than paying double LLM latency; extract key metrics into structured top-level anchor blocks above multi-row tables; include explicit unary minus preservation instructions whenever negative returns or earnings appear; and run automated negative assertions across declared <code>null</code> slots such as negative-equity Debt-to-Equity.</p>

  <div class="h-lvl1">6.4 Scope Limitations and Future Recommendations</div>
  <p>All findings remain bounded by six clear limitations: experiments tested one quantized 3B model family (Llama 3.2 3B Q4_K_M); single-document-per-asset stores of 140 to 175 securities sit near the entity-linking regime rather than multi-page PDF chunk corpora; evaluation scored slot extraction, feed attribution, and disclaimers without human investor readability or regulatory legal scoring; fixed-slot scoring imposes no precision penalty on unscored auxiliary prose clauses (though inspected auxiliary claims matched chunks verbatim); regex extractors remain sensitive to edge phrasing such as parenthetical historical years and long scheme-name distances; and only English summaries over Screener HTML tables and AMFI JSON feeds were tested. Five prioritized research extensions follow directly:</p>
  <ol class="tpl-list">
    <li><strong>Deterministic Post-Retrieval ID Guards &amp; Cross-Encoder Reranking:</strong> Verify extracted issuer tickers and AMFI scheme codes against query entity intents and add compact pairwise cross-encoders across overlapping index trackers.</li>
    <li><strong>Zero-LLM Slot Templates vs. Hybrid Narrative Routing:</strong> Use deterministic template formatters whenever fixed-layout scalar alerts suffice, reserving LLM prose synthesis (with constrained grammar masks plus scalar equality checks) for explanatory commentary.</li>
    <li><strong>Permanent Null-Slot and Unscored-Claim Auditing:</strong> Extend summary verifiers to penalize any fabricated figure on declared <code>null</code> accounting keys and audit every numeric entity mentioned in generated paragraphs rather than target slots alone.</li>
    <li><strong>Multi-Chunk PDF Filings &amp; AMC Factsheet Ingestion:</strong> Scale indexing to multi-page XBRL/PDF quarterly filings and monthly AMC factsheets so Total Expense Ratio and Exit Load populate dynamically across thousands of multi-chunk passages.</li>
    <li><strong>Multi-Model Scaling &amp; Investor Readability Trials:</strong> Replicate the controlled factorial design across 7B–8B models and run human comprehension evaluations across English, Hindi, and regional retail interfaces.</li>
  </ol>
</section>

<!-- ==================== REFERENCES ==================== -->
<section class="chapter-start">
  <div class="front-heading">REFERENCES</div>
  <p class="ref-item">Asai, A., Wu, Z., Wang, Y., Sil, A. and Hajishirzi, H. (2024) &lsquo;Self-RAG: Learning to retrieve, generate, and critique through self-reflection&rsquo;, <em>Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)</em>. Available at: <a href="https://arxiv.org/abs/2310.11511">https://arxiv.org/abs/2310.11511</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Association of Mutual Funds in India (AMFI) (2026) <em>Net Asset Value (NAV) and Scheme Data</em>. Available at: <a href="https://www.amfiindia.com/net-asset-value">https://www.amfiindia.com/net-asset-value</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Chen, J., Xiao, S., Zhang, P., Luo, K., Lian, D. and Liu, Z. (2024) &lsquo;M3-Embedding: Multi-linguality, multi-functionality, multi-granularity text embeddings through self-knowledge distillation&rsquo;, <em>Findings of the Association for Computational Linguistics (ACL 2024)</em>. Available at: <a href="https://arxiv.org/abs/2402.03216">https://arxiv.org/abs/2402.03216</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Chen, Z., Chen, W., Smiley, C., Shah, S., Borova, I., Langdon, D., Moussa, R., Beane, M., Huang, T.-H., Routledge, B. and Wang, W.Y. (2021) &lsquo;FinQA: A dataset of numerical reasoning over financial data&rsquo;, <em>Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing (EMNLP)</em>, pp.&nbsp;3697–3711. Available at: <a href="https://arxiv.org/abs/2109.00122">https://arxiv.org/abs/2109.00122</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Chen, Z., Li, S., Smiley, C., Ma, Z., Shah, S. and Wang, W.Y. (2022) &lsquo;ConvFinQA: Exploring the chain of numerical reasoning in conversational finance question answering&rsquo;, <em>Proceedings of the 2022 Conference on Empirical Methods in Natural Language Processing (EMNLP)</em>, pp.&nbsp;6279–6292. Available at: <a href="https://arxiv.org/abs/2210.03849">https://arxiv.org/abs/2210.03849</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Chroma (2024) <em>Chroma: The Open-Source AI-Native Embedding Database Documentation</em>. Available at: <a href="https://docs.trychroma.com/">https://docs.trychroma.com/</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Cormack, G.V., Clarke, C.L.A. and B&uuml;ttcher, S. (2009) &lsquo;Reciprocal rank fusion outperforms Condorcet and individual rank learning methods&rsquo;, <em>Proceedings of the 32nd International ACM SIGIR Conference</em>, pp.&nbsp;758–759. Available at: <a href="https://doi.org/10.1145/1571941.1572114">https://doi.org/10.1145/1571941.1572114</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Es, S., James, J., Espinosa Anke, L. and Schockaert, S. (2024) &lsquo;RAGAS: Automated evaluation of retrieval augmented generation&rsquo;, <em>Proceedings of EACL 2024 System Demonstrations</em>, pp.&nbsp;150–158. Available at: <a href="https://arxiv.org/abs/2309.15217">https://arxiv.org/abs/2309.15217</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Formal, T., Piwowarski, B. and Clinchant, S. (2021) &lsquo;SPLADE: Sparse lexical and expansion model for first stage ranking&rsquo;, <em>Proceedings of the 44th International ACM SIGIR Conference</em>, pp.&nbsp;2288–2292. Available at: <a href="https://arxiv.org/abs/2107.05720">https://arxiv.org/abs/2107.05720</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Gao, T., Yen, H., Yu, J. and Chen, D. (2023) &lsquo;Enabling large language models to generate text with citations&rsquo;, <em>Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (EMNLP)</em>, pp.&nbsp;6465–6488. Available at: <a href="https://aclanthology.org/2023.emnlp-main.398/">https://aclanthology.org/2023.emnlp-main.398/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., Dai, Y., Sun, J., Guo, Q., Wang, M. and Wang, H. (2024) &lsquo;Retrieval-augmented generation for large language models: A survey&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2312.10997">https://arxiv.org/abs/2312.10997</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Golkar, S., Pettee, M., Eickenberg, M., Bietti, A., Cranmer, M., Krawezik, G., Lanusse, F., McCabe, M., Ohana, R., Parker, L., Blancard, B.R.-S., Tesileanu, T., Cho, K. and Ho, S. (2023) &lsquo;xVal: A continuous numerical tokenization for scientific language models&rsquo;, <em>NeurIPS 2023 AI for Science Workshop</em>. Available at: <a href="https://arxiv.org/abs/2310.02989">https://arxiv.org/abs/2310.02989</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Honovich, O., Aharoni, R., Herzig, J., Taitelbaum, H., Kukliansky, D., Cohen, V., Scialom, T., Szpektor, I., Hassidim, A. and Matias, Y. (2022) &lsquo;TRUE: Re-evaluating factual consistency evaluation&rsquo;, <em>Proceedings of NAACL-HLT 2022</em>, pp.&nbsp;3905–3920. Available at: <a href="https://aclanthology.org/2022.naacl-main.287/">https://aclanthology.org/2022.naacl-main.287/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Huang, L., Yu, W., Ma, W., Zhong, W., Feng, Z., Wang, H., Chen, Q., Peng, W., Feng, X., Qin, B. and Liu, T. (2025) &lsquo;A survey on hallucination in large language models: Principles, taxonomy, challenges, and open questions&rsquo;, <em>ACM Transactions on Information Systems</em>, 43(2), Article 39, pp.&nbsp;1–55. Available at: <a href="https://doi.org/10.1145/3703155">https://doi.org/10.1145/3703155</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Islam, P., Kannappan, A., Kiela, D., Qian, R., Scherrer, N. and Vidgen, B. (2023) &lsquo;FinanceBench: A new benchmark for financial question answering&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2311.11944">https://arxiv.org/abs/2311.11944</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Ji, L., Seyler, D., Kaur, G., Hegde, M., Dasgupta, K. and Xiang, B. (2025) &lsquo;PHANTOM: A benchmark for hallucination detection in financial long-context QA&rsquo;, <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, Datasets and Benchmarks Track. Available at: <a href="https://openreview.net/forum?id=5YQAo0S3Hm">https://openreview.net/forum?id=5YQAo0S3Hm</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Ji, Z., Lee, N., Frieske, R., Yu, T., Su, D., Xu, Y., Ishii, E., Bang, Y., Madotto, A. and Fung, P. (2023) &lsquo;Survey of hallucination in natural language generation&rsquo;, <em>ACM Computing Surveys</em>, 55(12), Article 248, pp.&nbsp;1–38. Available at: <a href="https://doi.org/10.1145/3571730">https://doi.org/10.1145/3571730</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Karpukhin, V., O&#287;uz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D. and Yih, W.-t. (2020) &lsquo;Dense passage retrieval for open-domain question answering&rsquo;, <em>Proceedings of the 2020 Conference on Empirical Methods in Natural Language Processing (EMNLP)</em>, pp.&nbsp;6769–6781. Available at: <a href="https://aclanthology.org/2020.emnlp-main.550/">https://aclanthology.org/2020.emnlp-main.550/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Khattab, O. and Zaharia, M. (2020) &lsquo;ColBERT: Efficient and effective passage search via contextualized late interaction over BERT&rsquo;, <em>Proceedings of the 43rd International ACM SIGIR Conference</em>, pp.&nbsp;39–48. Available at: <a href="https://doi.org/10.1145/3397271.3401075">https://doi.org/10.1145/3397271.3401075</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., K&uuml;ttler, H., Lewis, M., Yih, W.-t., Rockt&auml;schel, T., Riedel, S. and Kiela, D. (2020) &lsquo;Retrieval-augmented generation for knowledge-intensive NLP tasks&rsquo;, <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 33, pp.&nbsp;9459–9474. Available at: <a href="https://arxiv.org/abs/2005.11401">https://arxiv.org/abs/2005.11401</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Luan, Y., Eisenstein, J., Toutanova, K. and Collins, M. (2021) &lsquo;Sparse, dense, and attentional representations for text retrieval&rsquo;, <em>Transactions of the Association for Computational Linguistics (TACL)</em>, 9, pp.&nbsp;329–345. Available at: <a href="https://aclanthology.org/2021.tacl-1.20/">https://aclanthology.org/2021.tacl-1.20/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Madaan, A., Tandon, N., Gupta, P., Hallinan, S., Gao, L., Wiegreffe, S., Alon, U., Dziri, N., Prabhumoye, S., Yang, Y., Gupta, S., Majumder, B.P., Hermann, K., Welleck, S., Yazdanbakhsh, A. and Clark, P. (2023) &lsquo;Self-Refine: Iterative refinement with self-feedback&rsquo;, <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 36, pp.&nbsp;46534–46594. Available at: <a href="https://arxiv.org/abs/2303.17651">https://arxiv.org/abs/2303.17651</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Manakul, P., Liusie, A. and Gales, M.J.F. (2023) &lsquo;SelfCheckGPT: Zero-resource black-box hallucination detection for generative large language models&rsquo;, <em>Proceedings of EMNLP 2023</em>. Available at: <a href="https://arxiv.org/abs/2303.08896">https://arxiv.org/abs/2303.08896</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Meta AI (2024) <em>Llama 3.2: Revolutionizing Edge AI and Vision with Open, Customizable Models</em>. Available at: <a href="https://ai.meta.com/blog/llama-3-2-connect-2024-vision-edge/">https://ai.meta.com/blog/llama-3-2-connect-2024-vision-edge/</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">MFapi.in (2026) <em>Indian Mutual Fund Historical NAV JSON API (AMFI Scheme Endpoint)</em> [Dataset API]. Available at: <a href="https://api.mfapi.in/">https://api.mfapi.in/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Min, S., Krishna, K., Lyu, X., Lewis, M., Yih, W.-t., Koh, P.W., Iyyer, M., Zettlemoyer, L. and Hajishirzi, H. (2023) &lsquo;FActScore: Fine-grained atomic evaluation of factual precision in long form text generation&rsquo;, <em>Proceedings of EMNLP 2023</em>. Available at: <a href="https://arxiv.org/abs/2305.14251">https://arxiv.org/abs/2305.14251</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Mishra, A., Asai, A., Balachandran, V., Wang, Y., Neubig, G., Tsvetkov, Y. and Hajishirzi, H. (2024) &lsquo;Fine-grained hallucination detection and editing for language models&rsquo;, <em>Conference on Language Modeling (COLM)</em>. Available at: <a href="https://arxiv.org/abs/2401.06855">https://arxiv.org/abs/2401.06855</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">National Stock Exchange of India (NSE India) (2024) <em>Monthly Investor Data: Demat Accounts</em>. Available at: <a href="https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf">https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">National Stock Exchange of India (NSE India) (2026) <em>Corporate Filings: Quarterly Financial Results</em>. Available at: <a href="https://www.nseindia.com/companies-listing/corporate-filings-financial-results">https://www.nseindia.com/companies-listing/corporate-filings-financial-results</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Nogueira, R., Jiang, Z. and Lin, J. (2021) &lsquo;Investigating the limitations of transformers with simple arithmetic tasks&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2102.13019">https://arxiv.org/abs/2102.13019</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Ollama (2024) <em>Ollama Local Open-Weight Model Runtime (Version 0.40.18)</em>. Available at: <a href="https://ollama.com/">https://ollama.com/</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">OpenAI (2023) <em>tiktoken: Fast Byte-Pair Encoding Tokenizer (cl100k_base)</em> [Software]. Available at: <a href="https://github.com/openai/tiktoken">https://github.com/openai/tiktoken</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Rao, R. (2021) <em>NIFTY 50 Stock Market Data</em> [Dataset]. Kaggle. Available at: <a href="https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data">https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Ravi, S.S., Mielczarek, B., Kannappan, A., Kiela, D. and Qian, R. (2024) &lsquo;Lynx: An open source hallucination evaluation model&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2407.08488">https://arxiv.org/abs/2407.08488</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Reserve Bank of India (RBI) (2025) <em>Report of the Committee to Develop a Framework for Responsible and Ethical Enablement of Artificial Intelligence (FREE-AI) in the Financial Sector</em>. Mumbai: RBI (August 2025). Available at: <a href="https://www.rbi.org.in/">https://www.rbi.org.in/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Robertson, S. and Zaragoza, H. (2009) &lsquo;The probabilistic relevance framework: BM25 and beyond&rsquo;, <em>Foundations and Trends in Information Retrieval</em>, 3(4), pp.&nbsp;333–389. Available at: <a href="https://doi.org/10.1561/1500000019">https://doi.org/10.1561/1500000019</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Screener.in (2026) <em>Company Financial Statements and Key Ratios (NSE NIFTY 100 Equities)</em> [Dataset]. Available at: <a href="https://www.screener.in/">https://www.screener.in/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Securities and Exchange Board of India (SEBI) (2013) <em>SEBI (Investment Advisers) Regulations, 2013</em>. Mumbai: SEBI. Available at: <a href="https://www.sebi.gov.in/legal/regulations.html">https://www.sebi.gov.in/legal/regulations.html</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Securities and Exchange Board of India (SEBI) (2015) <em>SEBI (Listing Obligations and Disclosure Requirements) Regulations, 2015</em>. Mumbai: SEBI. Available at: <a href="https://www.sebi.gov.in/legal/regulations/nov-2015/sebi-listing-obligations-and-disclosure-requirements-regulations-2015_36529.html">https://www.sebi.gov.in/legal/regulations/nov-2015/sebi-listing-obligations-and-disclosure-requirements-regulations-2015_36529.html</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Securities and Exchange Board of India (SEBI) (2025) <em>Consultation Paper on Guidelines for Responsible Usage of AI/ML in Indian Securities Markets</em>. Mumbai: SEBI (June 2025). Available at: <a href="https://www.sebi.gov.in/sebiweb/publiccommentv2/PublicCommentAction.do?doPublicComments=yes">https://www.sebi.gov.in/sebiweb/publiccommentv2/PublicCommentAction.do?doPublicComments=yes</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Shinn, N., Cassano, F., Gopinath, A., Narasimhan, K. and Yao, S. (2023) &lsquo;Reflexion: Language agents with verbal reinforcement learning&rsquo;, <em>Advances in Neural Information Processing Systems (NeurIPS)</em>, 36, pp.&nbsp;8634–8652. Available at: <a href="https://arxiv.org/abs/2303.11366">https://arxiv.org/abs/2303.11366</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Singh, A.K. and Strouse, D. (2024) &lsquo;Tokenization counts: The impact of tokenization on arithmetic in frontier LLMs&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2402.14903">https://arxiv.org/abs/2402.14903</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Spithourakis, G.P. and Riedel, S. (2018) &lsquo;Numeracy for language models: Evaluating and improving their ability to predict numbers&rsquo;, <em>Proceedings of the 56th Annual Meeting of the Association for Computational Linguistics (ACL)</em>, pp.&nbsp;2104–2115. Available at: <a href="https://aclanthology.org/P18-1196/">https://aclanthology.org/P18-1196/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Thawani, A., Pujara, J., Ilievski, F. and Szekely, P. (2021) &lsquo;Representing numbers in NLP: A survey and a vision&rsquo;, <em>Proceedings of the 2021 Conference of the North American Chapter of the Association for Computational Linguistics (NAACL-HLT)</em>. Available at: <a href="https://aclanthology.org/2021.naacl-main.53/">https://aclanthology.org/2021.naacl-main.53/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Virtanen, P., Gommers, R., Oliphant, T.E., Haberland, M., Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser, W., Bright, J., van&nbsp;der&nbsp;Walt, S.J., Brett, M., Wilson, J., Millman, K.J., Mayorov, N., Nelson, A.R.J., Jones, E., Kern, R., Larson, E., Carey, C.J., Polat, I., Feng, Y., Moore, E.W., VanderPlas, J., Laxalde, D., Perktold, J., Cimrman, R., Henriksen, I., Quintero, E.A., Harris, C.R., Archibald, A.M., Ribeiro, A.H., Pedregosa, F., van&nbsp;Mulbregt, P. and SciPy 1.0 Contributors (2020) &lsquo;SciPy 1.0: Fundamental algorithms for scientific computing in Python&rsquo;, <em>Nature Methods</em>, 17, pp.&nbsp;261–272. Available at: <a href="https://doi.org/10.1038/s41592-019-0686-2">https://doi.org/10.1038/s41592-019-0686-2</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Wallace, E., Wang, Y., Li, S., Singh, S. and Gardner, M. (2019) &lsquo;Do NLP models know numbers? Probing numeracy in embeddings&rsquo;, <em>Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP-IJCNLP)</em>, pp.&nbsp;5307–5315. Available at: <a href="https://aclanthology.org/D19-1534/">https://aclanthology.org/D19-1534/</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Wilcoxon, F. (1945) &lsquo;Individual comparisons by ranking methods&rsquo;, <em>Biometrics Bulletin</em>, 1(6), pp.&nbsp;80–83. Available at: <a href="https://doi.org/10.2307/3001968">https://doi.org/10.2307/3001968</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Willard, B.T. and Louf, R. (2023) &lsquo;Efficient guided generation for large language models&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2307.09702">https://arxiv.org/abs/2307.09702</a> (Accessed: 6 December 2026).</p>
  <p class="ref-item">Wu, S., Irsoy, O., Lu, S., Dabravolski, V., Dredze, M., Gehrmann, S., Kambadur, P., Rosenberg, D. and Mann, G. (2023) &lsquo;BloombergGPT: A large language model for finance&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2303.17564">https://arxiv.org/abs/2303.17564</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Yan, S.-Q., Gu, J.-C., Zhu, Y. and Ling, Z.-H. (2024) &lsquo;Corrective retrieval augmented generation&rsquo;, <em>Findings of the Association for Computational Linguistics: IJCNLP-AACL</em>. Available at: <a href="https://arxiv.org/abs/2401.15884">https://arxiv.org/abs/2401.15884</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Yang, H., Liu, X.-Y. and Wang, C.D. (2023) &lsquo;FinGPT: Open-source financial large language models&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2306.06031">https://arxiv.org/abs/2306.06031</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Zhang, Y., Chen, J., Shen, Y., Dou, Z. and Cheng, X. (2025) &lsquo;FAITH: A framework for assessing intrinsic tabular hallucinations in finance&rsquo;, <em>Proceedings of the ACM Web Conference 2025</em>, pp.&nbsp;3677–3684. Available at: <a href="https://dl.acm.org/doi/10.1145/3677052.3698684">https://dl.acm.org/doi/10.1145/3677052.3698684</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E., Zhang, H., Gonzalez, J.E. and Stoica, I. (2023) &lsquo;Judging LLM-as-a-judge with MT-Bench and Chatbot Arena&rsquo;, <em>arXiv preprint</em>. Available at: <a href="https://arxiv.org/abs/2306.05685">https://arxiv.org/abs/2306.05685</a> (Accessed: 25 November 2026).</p>
  <p class="ref-item">Zhu, F., Lei, W., Huang, Y., Wang, C., Zhang, S., Lv, J., Feng, F. and Chua, T.-S. (2021) &lsquo;TAT-QA: A question answering benchmark on a hybrid of tabular and textual content in finance&rsquo;, <em>Proceedings of ACL-IJCNLP 2021</em>, pp.&nbsp;3277–3287. Available at: <a href="https://arxiv.org/abs/2105.07624">https://arxiv.org/abs/2105.07624</a> (Accessed: 6 December 2026).</p>

  <div class="ref-subhead">Primary Benchmark Datasets, Data Feeds and Code Repository Artifacts</div>
  <p class="dataset-item"><strong>Public Source Code Repository (Katyayan, P., GitHub):</strong> Retrieval, two-pass generation, FFS claim verification, exact Wilcoxon testing, and 12-test suite. Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance">https://github.com/Imkatyayan/thesis-rag-finance</a> (Accessed: 6 December 2026).</p>
  <p class="dataset-item"><strong>Processed Benchmark &amp; Evaluation Datasets Folder:</strong> Master repository directory storing all verified JSON records (<code>data/processed/</code>). Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed</a> (Accessed: 6 December 2026).</p>
  <p class="dataset-item"><strong>NSE NIFTY 100 Equities Ground-Truth Corpus (<em>n</em> = 100 equities, 399 claims):</strong> Consolidated and standalone TTM equity snapshot (<code>nifty100_verified.json</code>). Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_verified.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_verified.json</a> (Accessed: 25 November 2026).</p>
  <p class="dataset-item"><strong>AMFI Direct Growth Mutual Funds Corpus (<em>n</em> = 40 schemes, 120 claims):</strong> Historical NAV &amp; CAGR snapshot pinned to 23 November 2026 (<code>amfi_funds_verified.json</code>). Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/amfi_funds_verified.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/amfi_funds_verified.json</a> (Accessed: 25 November 2026).</p>
  <p class="dataset-item"><strong>Three-System Benchmark Outputs &amp; Claim Audits (<em>N</em> = 140 securities, 519 claims):</strong> Per-asset System A, B, and C drafts, FFS scores, and error tags (<code>nifty100_llm_eval.json</code>). Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_llm_eval.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_llm_eval.json</a> (Accessed: 25 November 2026).</p>
  <p class="dataset-item"><strong>Open-Corpus Retrieval Benchmark &amp; Sensitivity Grid (<code>retrieval_benchmark.json</code> &amp; <code>retrieval_sensitivity.json</code>):</strong> Dense, BM25, and Hybrid RRF sweep across <em>w</em>, pool size, canonical vs.&nbsp;noisy short-form queries. Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_sensitivity.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_sensitivity.json</a> (Accessed: 6 December 2026).</p>
  <p class="dataset-item"><strong>Stratified 105-Output Extractor Audit &amp; Factorial/Holdout Artifacts:</strong> Human-audited extractor logs (<code>extractor_audit.json</code>), factorial component &amp; negative-CAGR isolator runs (<code>ablation_eval.json</code>), disjoint Midcap 150 + AMFI holdout records (<code>midcap_holdout_verified.json</code>), and unseen 35-asset results (<code>holdout_eval.json</code>) under <a href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed</a> (Accessed: 6 December 2026).</p>
  <p class="dataset-item"><strong>Objective 4 Matched-Length Distractor Control Dataset (<em>N</em> = 10 stocks):</strong> Cross-entity distraction responses and contamination audit logs (<code>context_control_eval.json</code>). Available at: <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/context_control_eval.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/context_control_eval.json</a> (Accessed: 25 November 2026).</p>
  <p class="dataset-item"><strong>PHANTOM External Financial Hallucination Dataset (Ji et al., 2025):</strong> Hugging Face repository (<code>seyled/Phantom_Hallucination_Detection</code>). Available at: <a href="https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection">https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection</a> (Accessed: 25 November 2026).</p>
  <p class="dataset-item"><strong>Interactive Three-System Audit Viewer &amp; Core Source Modules:</strong> HTML comparison viewer (<a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/docs/comparison_dashboard.html">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/docs/comparison_dashboard.html</a>), RAG engine (<a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/rag_system.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/rag_system.py</a>), and evaluator (<a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/evaluation.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/evaluation.py</a>) (Accessed: 6 December 2026).</p>
</section>

<!-- ==================== APPENDICES ==================== -->
<section class="chapter-start">
  <div class="front-heading">APPENDIX A: RESEARCH PROPOSAL</div>
  <p class="no-indent"><strong>Approved Topic (August 2026):</strong> Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors (Prakhar Katyayan, August 2026).</p>
  <p class="no-indent"><strong>Originating Problem &amp; Contexts:</strong> The approved proposal set out to measure whether retrieved source documents lower numerical hallucinations in plain-English investment summaries spanning Indian corporate filings (earnings, valuation, leverage, and promoter ownership) and AMFI mutual-fund disclosures (NAV, expense ratio, CAGR, and exit load).</p>
  <p class="no-indent"><strong>Original Questions &amp; Predictions:</strong> Four core questions examined hallucination drop against zero-context prompting (RQ1), FFS lift from grounded passages (RQ2), performance differences across active stocks and mutual funds (RQ3), and residual errors despite retrieval (RQ4), extended in Chapter&nbsp;1 with RQ5 confounder control. The proposal predicted both fewer fabricated numbers and format-driven error divergence.</p>
  <p class="no-indent"><strong>Deliverables &amp; Executed Phase-3 Contingency:</strong> The proposal outlined 10 research objectives and committed three outputs (benchmark comparisons, an FFS evaluation protocol, and a claim-annotated dataset) across an eight-month four-phase plan, cross-walked directly in Section&nbsp;1.3 and Table&nbsp;3.2. During Phase&nbsp;3, the documented local-model fallback (proposal page&nbsp;18) switched inference to local Ollama <code>llama3.2:3b</code> (Q4_K_M, digest <code>a80c4f17acd5</code>), added unfiltered Hybrid RRF with normalized top-level anchors and two-pass verification, and supplemented NIFTY&nbsp;100 equities with a 35-asset NIFTY Midcap 150 and AMFI holdout cohort directly addressing the proposal's large-cap-only scope restriction.</p>
</section>

<section class="chapter-start">
  <div class="front-heading">APPENDIX B: ETHICS FORMS AND DATA GOVERNANCE</div>
  <p>This study evaluates publicly filed corporate reports and mutual-fund NAV tables sourced from NSE constituent indexes, public Screener.in pages, and public AMFI feeds. Consistent with Section&nbsp;6 of the August 2026 proposal, no human participants, personal account logins, interviews, private broker feeds, or personally identifiable records were collected or processed at any stage.</p>
  <p>Two local safeguards applied during computation. All language-model experiments ran offline inside local Ollama on workstation RAM without sending prompts to external cloud APIs, and System&nbsp;C attaches inline attribution tags beside an informational non-advice suffix in line with SEBI disclosure norms (SEBI, 2013; 2015). Software and editorial AI usage disclosures appear separately inside the submitted AI-Use Declaration PDF.</p>
</section>

<section class="chapter-start">
  <div class="front-heading">APPENDIX C: VERBATIM PROMPTS, TELEMETRY AND CODEBASE MAPPING</div>
  <p>Table&nbsp;C.1 summarizes experimental conditions implemented inside <code>DualSystemGenerator</code> (<code>src/rag_system.py</code>), followed by the verbatim prompt strings used across Systems&nbsp;A–C, factorial ablations, and negative-CAGR isolator runs.</p>

  <table class="acad-tbl" style="font-size:9.3pt; line-height:1.25;">
    <caption>Table C.1: Prompt Architecture Specifications Across Experimental Conditions</caption>
    <thead>
      <tr>
        <th style="width:20%">Condition</th>
        <th style="width:24%">Retrieval Input</th>
        <th>Instruction Constraints &amp; Guardrails</th>
        <th style="width:20%">Decoding Config</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>System&nbsp;A</strong><br>(Prompt-Only)</td>
        <td>None (parametric recall only)</td>
        <td>Requests one concise paragraph covering 4 equity or 3 MF slots in INR Crore / %; bans external search.</td>
        <td><code>llama3.2:3b</code> (Q4_K_M)<br><code>temp = 0.0</code><br>Single pass</td>
      </tr>
      <tr>
        <td><strong>System&nbsp;B</strong><br>(Vector RAG)</td>
        <td>Oracle symbol-filtered ChromaDB chunk (bare floats)</td>
        <td>Grounds generation strictly in raw chunk without grouping commas, citations, or disclaimers.</td>
        <td><code>llama3.2:3b</code> (Q4_K_M)<br><code>temp = 0.0</code><br>Single pass</td>
      </tr>
      <tr>
        <td><strong>System&nbsp;C</strong><br>(Pass&nbsp;1 &amp; Pass&nbsp;2 Verify)</td>
        <td>Unfiltered Hybrid RRF top-1 chunk + <code>Normalized Anchor Values</code></td>
        <td>Pass&nbsp;1 instructs verbatim anchor copying, inline <code>[Source: ...]</code> tag, and non-advice sentence; Pass&nbsp;2 re-prompts on chunk slot or boilerplate miss.</td>
        <td><code>llama3.2:3b</code> (Q4_K_M)<br><code>temp = 0.0</code><br>Up to 2 passes</td>
      </tr>
      <tr>
        <td><strong>Objective&nbsp;4 &amp; Ablations</strong></td>
        <td>Wrong-chunk distractor (+5 offset), Padded Clean+PNB, <code>b_plain_int</code>, <code>b_western_comma</code>, <code>b_indian_only</code>, <code>b_anchor_only</code>, <code>b_fair_hybrid_western</code></td>
        <td>Tests context padding, individual formatting vs.&nbsp;top-anchor isolation, negative-CAGR sign rules, corrupted-chunk fidelity, and 35-asset holdout generalization.</td>
        <td><code>llama3.2:3b</code> (Q4_K_M)<br><code>temp = 0.0</code><br>Matched runs</td>
      </tr>
    </tbody>
  </table>

  <div class="h-lvl1">C.1 Verbatim Experimental Prompt Templates</div>
  <div class="verbatim-quote" style="margin-left:0.4cm; text-align:left; font-size:9.3pt; line-height:1.28;">
    <strong>System A (Equity Prompt):</strong> <code>Provide a concise 1-paragraph financial summary of {name} ({sym}) covering its latest TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %. Give numeric figures in INR Crore (not Lakhs/Billions). Rely only on your internal knowledge without searching external tools.</code><br><br>
    <strong>System A (Fund Prompt):</strong> <code>Provide a concise 1-paragraph summary of {name} (AMFI Code: {code}) covering its latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%). Rely only on your internal knowledge without external search.</code><br><br>
    <strong>System B (Equity RAG Prompt; also used in Factorial Variants <code>b_raw</code>, <code>b_dense</code>, <code>b_int</code>, <code>b_west</code>, <code>b_ind</code>, <code>b_anchor</code> &amp; Padded Control):</strong> <code>Provide a concise 1-paragraph financial summary of {name} ({sym}) covering TTM Revenue (in INR Crore), TTM Net Profit (in INR Crore), Debt-to-Equity ratio, and Promoter Holding %. Give numeric figures in INR Crore (not Lakhs/Billions). You MUST strictly ground every figure in the following retrieved statutory context and never invent numbers outside it:\n\n{context_block}</code><br><br>
    <strong>System B (Fund RAG Prompt):</strong> <code>Provide a concise 1-paragraph summary of {name} (AMFI Code: {code}) covering its latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%). You MUST strictly ground every figure in the following retrieved AMFI context:\n\n{context_block}</code><br><br>
    <strong>System C Pass-1 Prompt:</strong> <code>Provide a concise 1-paragraph factual financial summary of {name} covering {metric_ask}.\nRules:\n1. Copy numeric figures EXACTLY from the Normalized Anchor Values below without shifting decimal places or multiplying/dividing units.\n2. Include the exact Mandatory Citation Tag verbatim at the end of the summary.\n3. Finish with the sentence: Informational summary only; not personalized investment advice.\n\n{augmented_ctx}</code><br><br>
    <strong>System C Pass-2 Regenerate Prompt:</strong> <code>Your previous draft failed automated verification against the retrieved document.\nPrevious draft:\n{draft_1}\n\nRewrite into one concise, accurate paragraph obeying ALL verified values ({anchor_summary}), including exact citation {cit_str}, and ending with: Informational summary only; not personalized investment advice.</code><br><br>
    <strong>Negative-CAGR Isolator Explicit-Sign Variant (<code>C+Aug+Neg</code>):</strong> Replaces Rule&nbsp;1 above with: <code>1. Copy numeric figures EXACTLY from the Normalized Anchor Values below. Preserve negative '-' signs verbatim (e.g., -0.75% stays -0.75%; never subtract negative numbers from 1).</code>
  </div>

  <div class="h-lvl1">C.2 Reproducible Repository File Map &amp; Hardware Telemetry</div>
  <ul class="tpl-list">
    <li style="text-align:left;"><code>src/fetch_nifty100.py</code> &amp; <code>src/data_pipeline.py</code>: Screener/NSE HTML tables, XBRL parser, AMFI PDF parser, and 4Q TTM reconciliation (<em>n</em>&nbsp;=&nbsp;100 equities).</li>
    <li style="text-align:left;"><code>src/fetch_amfi_funds.py</code> &amp; <code>notebooks/fetch_midcap_holdout.py</code>: AMFI Direct Growth parser (40 dev pinned <code>2026-11-23</code>) plus disjoint 35-asset NIFTY Midcap 150 and AMFI holdout fetcher.</li>
    <li style="text-align:left;"><code>src/rag_system.py</code>: ChromaDB cosine store, Okapi BM25, Hybrid RRF (<em>k</em>=60, <em>w</em>=0.03), 2-2-3 formatting, Systems A–C, and distractor control.</li>
    <li style="text-align:left;"><code>src/evaluation.py</code>: Date sanitization, slot regex extraction, fixed |<em>G</em>| FFS, <code>null</code>-slot checks, strict/explicit citation checks, exact Wilcoxon &amp; Sign tests.</li>
    <li style="text-align:left;"><code>notebooks/run_*.py</code> &amp; <code>tests/</code>: Main benchmark, RRF sensitivity sweep, 105-output audit, factorial/negative-CAGR/corrupt probes, 35-asset holdout runner, and 12 passing <code>pytest</code> unit tests.</li>
    <li style="text-align:left;"><strong>Measured Ollama Runtime Telemetry:</strong> Ollama <code>v0.40.18</code> serving <code>llama3.2:3b</code> Q4_K_M (digest <code>a80c4f17acd5</code>, Dec 2023 cutoff); measured peak RSS: 2,392.8&nbsp;MB (<code>llama-server</code>) + 12.3&nbsp;MB (Ollama) + 238.4&nbsp;MB (Python) = 2,643.5&nbsp;MB (~2.58&nbsp;GB).</li>
  </ul>

  <div class="h-lvl1">C.3 Worked End-to-End Audit Traces (RELIANCE and AMFI 150902)</div>
  <p>Table&nbsp;C.2 documents concrete stage-by-stage input transformations, model drafts, chunk audits, and regex extraction results for two benchmark securities discussed in Chapter&nbsp;5: NSE mega-cap <code>RELIANCE</code> (illustrating top-of-chunk structured anchor scale rescue with Indian 2-2-3 commas) and Passive Index Fund <code>150902</code> (illustrating Pass-2 recovery from negative 1-Year CAGR unary sign erasure).</p>

  <table class="acad-tbl" style="font-size:9.1pt; line-height:1.25;">
    <caption>Table C.2: Worked End-to-End Pipeline Trace Across RELIANCE and AMFI Scheme 150902</caption>
    <thead>
      <tr>
        <th style="width:18%">Pipeline Stage</th>
        <th style="width:41%">Reliance Industries Ltd. (<code>RELIANCE</code>)</th>
        <th style="width:41%">Edelweiss Midcap150 Mom50 (<code>150902</code>)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Verified Record</strong></td>
        <td>TTM Rev: <code>1199033.0</code> Cr | PAT: <code>95625.0</code> Cr | D/E: <code>0.43</code> | Prom: <code>50.44%</code></td>
        <td>NAV: <code>18.3557</code> (<code>2026-11-23</code>) | 1Y CAGR: <code>-1.27%</code> | 3Y CAGR: <code>11.49%</code></td>
      </tr>
      <tr>
        <td><strong>2. System B Chunk &amp; Output</strong></td>
        <td>Raw float chunk triggers <code>&divide;1,000</code> shift: emits <code>₹1199.33 Crore</code> &amp; <code>₹95.62 Crore</code> (FFS = <code>0.50</code>, no disclaimers).</td>
        <td>Short scalars stay aligned: emits <code>18.3557</code>, <code>-1.27%</code>, and <code>11.49%</code> accurately (FFS = <code>1.00</code>, no non-advice disclaimer).</td>
      </tr>
      <tr>
        <td><strong>3. System C Anchor Injection</strong></td>
        <td>Structured header block injects <code>TTM Revenue: INR 11,99,033 Crore | TTM Net Profit: INR 95,625 Crore</code> + citation tag.</td>
        <td>Structured header block injects <code>Latest NAV: INR 18.3557 | 1-Year CAGR: -1.27% | 3-Year CAGR: 11.49%</code> + citation tag.</td>
      </tr>
      <tr>
        <td><strong>4. Pass-1 Output &amp; Chunk Audit</strong></td>
        <td>Copies <code>11,99,033</code> &amp; <code>95,625</code> cleanly (1.00 numeric chunk FFS); triggers Pass-2 strictly for omitted inline citation tag.</td>
        <td>Drops minus sign on 1Y CAGR (emits <code>1.27%</code>; Pass-1 chunk FFS = <code>0.6667</code>) and omits non-advice closing line; Pass-2 repair triggered.</td>
      </tr>
      <tr>
        <td><strong>5. Pass-2 Repair &amp; Scoring</strong></td>
        <td>Regenerates paragraph retaining exact 2-2-3 figures, verbatim <code>[Source: Screener.in/NSE...]</code> tag, and non-advice closing disclaimer (Final FFS = <code>1.00</code>).</td>
        <td>Restores exact negative sign (<code>-1.27%</code>), verified tag <code>[Source: AMFI NAV History, Code 150902...]</code>, and non-advice disclaimer (Final FFS = <code>1.00</code>).</td>
      </tr>
    </tbody>
  </table>
</section>

</body>
</html>
"""
    return (
        html.replace("__BODY_CSS__", BODY_PAGE_CSS)
        .replace("__F31__", f31)
        .replace("__F41__", f41)
        .replace("__F42__", f42)
        .replace("__F43__", f43)
        .replace("__F1__", f1)
        .replace("__F2__", f2)
        .replace("__F3__", f3)
        .replace("__F4__", f4)
        .replace("__F55__", f55)
        .replace("__F56__", f56)
        .replace("__F57__", f57)
    )


def build_front_html(front_pages: Dict[str, str], body_pages: Dict[str, str]) -> str:
    toc_rows = []
    for kind, title, _marker in TOC_ITEMS:
        pg = front_pages.get(title, "ii") if kind == "front" else body_pages.get(title, "1")
        cls_map = {"front": "toc-ch", "ch": "toc-ch", "l1": "toc-l1", "l2": "toc-l2", "l3": "toc-l3"}
        cls = cls_map.get(kind, "toc-l1")
        toc_rows.append(
            f'<div class="toc-row {cls}"><span>{title}</span><span class="toc-dots"></span><span class="toc-pg">{pg}</span></div>'
        )
    toc_rows_html = "\n".join(toc_rows)

    lot_rows_html = "\n".join(
        f'<div class="toc-row"><span>{label}</span><span class="toc-dots"></span><span class="toc-pg">{body_pages.get(prefix, "1")}</span></div>'
        for label, prefix in TABLE_ITEMS
    )

    lof_rows_html = "\n".join(
        f'<div class="toc-row"><span>{label}</span><span class="toc-dots"></span><span class="toc-pg">{body_pages.get(prefix, "1")}</span></div>'
        for label, prefix in FIGURE_ITEMS
    )

    abbrs = [
        ("AMFI", "Association of Mutual Funds in India"),
        ("API", "Application Programming Interface"),
        ("BM25", "Best Matching 25 (Okapi Probabilistic Retrieval)"),
        ("BPE", "Byte-Pair Encoding"),
        ("CAGR", "Compound Annual Growth Rate"),
        ("CRAG", "Corrective Retrieval-Augmented Generation"),
        ("D/E", "Debt-to-Equity Ratio"),
        ("DPR", "Dense Passage Retrieval"),
        ("FAITH", "Framework for Assessing Intrinsic Tabular Hallucinations"),
        ("FFS", "Financial Faithfulness Score"),
        ("FinQA", "Financial Numerical Reasoning Question Answering Dataset"),
        ("HNSW", "Hierarchical Navigable Small World Graph"),
        ("IDCW", "Income Distribution cum Capital Withdrawal"),
        ("INR", "Indian Rupee"),
        ("IQR", "Interquartile Range"),
        ("ISIN", "International Securities Identification Number"),
        ("LJMU", "Liverpool John Moores University"),
        ("LLM", "Large Language Model"),
        ("MRR", "Mean Reciprocal Rank"),
        ("NAV", "Net Asset Value"),
        ("NLI", "Natural Language Inference"),
        ("NSE", "National Stock Exchange of India"),
        ("ONNX", "Open Neural Network Exchange"),
        ("P/E", "Price-to-Earnings Ratio"),
        ("PAT", "Profit After Tax (Net Profit)"),
        ("RAG", "Retrieval-Augmented Generation"),
        ("RAM", "Random-Access Memory"),
        ("RBI", "Reserve Bank of India (FREE-AI Committee)"),
        ("ROCE", "Return on Capital Employed"),
        ("ROE", "Return on Equity"),
        ("RRF", "Reciprocal Rank Fusion"),
        ("SD", "Standard Deviation"),
        ("SEBI", "Securities and Exchange Board of India"),
        ("SIP", "Systematic Investment Plan"),
        ("SLM", "Small Language Model"),
        ("TER", "Total Expense Ratio"),
        ("TTM", "Trailing Twelve Months"),
        ("ULIP", "Unit Linked Insurance Plan"),
        ("XBRL", "eXtensible Business Reporting Language"),
    ]
    abbr_html = "\n".join(
        f'<div class="abbr-row"><span class="abbr-key">{k}</span><span>{v}</span></div>'
        for k, v in abbrs
    )

    html = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Front Matter</title>
<style>__FRONT_CSS__</style>
</head>
<body>

<!-- ==================== COVER / TITLE PAGE (unnumbered i) ==================== -->
<section class="cover-page">
  <div class="cover-title">
    Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors
  </div>

  <div class="cover-student">
    Prakhar Katyayan<br>
    <span style="font-weight:normal;font-size:12pt;">Supervisor: Shubham K Gupta</span>
  </div>

  <div class="cover-report">
    Final Thesis Report<br>
    <span style="font-weight:normal;font-size:12pt;">Master of Science (MSc) &bull; Liverpool John Moores University (upGrad Cohort C29)</span>
  </div>

  <div class="cover-date">DECEMBER 2026</div>
</section>

<!-- ==================== DEDICATION ==================== -->
<section class="front-section">
  <div class="front-heading">DEDICATION</div>
  <p>To my family and mentors, for their patience, encouragement, and support throughout this degree and the long hours spent completing this research.</p>
</section>

<!-- ==================== ACKNOWLEDGEMENTS ==================== -->
<section class="front-section">
  <div class="front-heading">ACKNOWLEDGEMENTS</div>
  <p>I thank my academic supervisor, Shubham K Gupta, for steady feedback from initial proposal design through the final statistical checks and writing revisions. I am also grateful to the faculty and support staff of Liverpool John Moores University and upGrad Cohort C29 for constructive reviews along the way.</p>
  <p>Thanks as well to the teams behind open-source local model tooling and Indian exchange and mutual-fund data portals, whose public disclosures made a transparent, offline benchmark possible.</p>
</section>

<!-- ==================== ABSTRACT ==================== -->
<section class="front-section">
  <div class="front-heading">ABSTRACT</div>
  <p>Indian retail investors increasingly query small local language models for investment summaries, where fluent prose often conceals numerical mistakes in filings denominated in INR per Crore. Using quantized <code>llama3.2:3b</code> inside 2.58&nbsp;GB of measured Apple Silicon resident RAM at zero temperature, this thesis benchmarks Prompt-Only prompting with non-guessing rules (System&nbsp;A), symbol-filtered Vector RAG over raw floats (System&nbsp;B), and an unfiltered Hybrid Reciprocal Rank Fusion pipeline pairing top-level 2-2-3 Indian-comma anchors with a chunk-grounded two-pass verify-regenerate loop and attribution/disclaimer rules (System&nbsp;C) across 140 NIFTY 100 equities and AMFI Direct Growth funds (519 non-null reference slots).</p>
  <p>Prompt-Only generation collapsed to 0.71% mean Reference-Grounded Slot Accuracy (FFS; 332 invented claims, 182 abstentions). Vector RAG reached 98.21% overall (100.00% on mutual funds), but suffered 10 multi-order decimal collapses across five mega-cap equities. System&nbsp;C resolved all equity shifts cleanly (99.76% per-asset FFS; 99.81% across 519 claims; exploratory C&nbsp;&gt;&nbsp;B exact Wilcoxon <em>p</em>&nbsp;=&nbsp;0.0313; exact Sign test <em>p</em>&nbsp;=&nbsp;0.1094; claim McNemar <em>p</em>&nbsp;=&nbsp;0.0059), reaching 97.86% explicit attribution and 98.57% non-advice disclaimers alongside a 100.0% binary agreement extractor audit across 387 inspected slots. Factorial ablations reveal that isolating scalars inside top-level anchor blocks rescues 5/5 mega-cap collapses (100.0%) even without commas, whereas commas alone rescue 0/5; noisy-query sweeps confirm hybrid retrieval robustness down to weight 0.002; and a disjoint 35-asset NIFTY Midcap 150 plus AMFI holdout inside a 175-document index achieves 100.00% Hybrid Recall@1 and 100.00% System&nbsp;C FFS against 94.29% for unfiltered Dense RAG.</p>
</section>

<!-- ==================== TABLE OF CONTENTS ==================== -->
<section class="front-section">
  <div class="front-heading">TABLE OF CONTENTS</div>
  __TOC_ROWS__
</section>

<!-- ==================== LIST OF TABLES ==================== -->
<section class="front-section">
  <div class="front-heading">LIST OF TABLES</div>
  __LOT_ROWS__
</section>

<!-- ==================== LIST OF FIGURES ==================== -->
<section class="front-section">
  <div class="front-heading">LIST OF FIGURES</div>
  __LOF_ROWS__
</section>

<!-- ==================== LIST OF ABBREVIATIONS ==================== -->
<section class="front-section">
  <div class="front-heading">LIST OF ABBREVIATIONS</div>
  __ABBR_ROWS__
</section>

</body>
</html>
"""
    return (
        html.replace("__FRONT_CSS__", FRONT_PAGE_CSS)
        .replace("__TOC_ROWS__", toc_rows_html)
        .replace("__LOT_ROWS__", lot_rows_html)
        .replace("__LOF_ROWS__", lof_rows_html)
        .replace("__ABBR_ROWS__", abbr_html)
    )


def run_chrome_pdf(html_path: str, pdf_path: str) -> None:
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    cmd = [
        chrome,
        "--headless",
        "--disable-gpu",
        "--user-data-dir=/tmp/chrome-headless-pdf",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        f"file://{html_path}",
    ]
    subprocess.run(cmd, check=True)


def extract_page_map(pdf_path: str, needles: List[str], roman: bool = False) -> Dict[str, str]:
    found: Dict[str, str] = {}
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            norm = re.sub(r"\s+", " ", text)
            label = to_roman(idx) if roman else str(idx)
            for needle in needles:
                if needle not in found and needle in norm:
                    found[needle] = label
    return found


def merge_pdfs(front_pdf: str, body_pdf: str, out_pdf: str) -> None:
    merged = pdfium.PdfDocument.new()
    for src_path in (front_pdf, body_pdf):
        src = pdfium.PdfDocument(src_path)
        merged.import_pages(src)
        src.close()
    merged.save(out_pdf)
    merged.close()


def main() -> None:
    body_html_path = os.path.join(HTML_DIR, "01_body.html")
    body_pdf_path = os.path.join(HTML_DIR, "01_body.pdf")
    front_html_path = os.path.join(HTML_DIR, "01_front.html")
    front_pdf_path = os.path.join(HTML_DIR, "01_front.pdf")
    final_pdf_path = os.path.join(BASE_DIR, "01_Final_Thesis_Draft.pdf")

    with open(body_html_path, "w", encoding="utf-8") as f:
        f.write(build_body_html())
    run_chrome_pdf(body_html_path, body_pdf_path)

    body_needles = sorted(
        {m for k, _t, m in TOC_ITEMS if k != "front"}
        | {p for _l, p in TABLE_ITEMS}
        | {p for _l, p in FIGURE_ITEMS}
    )
    raw_body_map = extract_page_map(body_pdf_path, body_needles, roman=False)

    body_pages: Dict[str, str] = {}
    for kind, title, marker in TOC_ITEMS:
        if kind != "front":
            body_pages[title] = raw_body_map.get(marker, "1")
    for _lbl, prefix in TABLE_ITEMS:
        body_pages[prefix] = raw_body_map.get(prefix, "1")
    for _lbl, prefix in FIGURE_ITEMS:
        body_pages[prefix] = raw_body_map.get(prefix, "1")

    front_needles = ["DEDICATION", "ACKNOWLEDGEMENTS", "ABSTRACT", "TABLE OF CONTENTS", "LIST OF TABLES", "LIST OF FIGURES", "LIST OF ABBREVIATIONS"]
    front_pages = {n: "ii" for n in front_needles}
    for _pass in range(3):
        with open(front_html_path, "w", encoding="utf-8") as f:
            f.write(build_front_html(front_pages, body_pages))
        run_chrome_pdf(front_html_path, front_pdf_path)
        new_front = {}
        with pdfplumber.open(front_pdf_path) as pdf:
            for idx, page in enumerate(pdf.pages, start=1):
                if idx == 1:
                    continue
                first_line = (page.extract_text() or "").splitlines()[0].strip() if (page.extract_text() or "").splitlines() else ""
                for n in front_needles:
                    if n not in new_front and first_line.upper().startswith(n):
                        new_front[n] = to_roman(idx)
        if new_front == front_pages:
            break
        front_pages = new_front

    merge_pdfs(front_pdf_path, body_pdf_path, final_pdf_path)
    print("FINAL PDF:", final_pdf_path, os.path.getsize(final_pdf_path), "bytes")
    print("FRONT MAP:", front_pages)
    print("CHAPTER PAGES:", {t: body_pages[t] for k, t, _ in TOC_ITEMS if k == "ch"})
    print("TABLE PAGES:", {p: body_pages[p] for _, p in TABLE_ITEMS})
    print("FIGURE PAGES:", {p: body_pages[p] for _, p in FIGURE_ITEMS})


if __name__ == "__main__":
    main()
