"""Build HTML sources and render the 4 pointer/declaration/presentation PDFs via headless Chrome."""

import base64
import os
import subprocess

BASE_DIR = "/Users/prakharkatyayan/Desktop/thesis-rag-finance/docs/submission"
HTML_DIR = os.path.join(BASE_DIR, "html")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(HTML_DIR, exist_ok=True)


def b64_img(filename: str) -> str:
    path = os.path.join(FIG_DIR, filename)
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


COMMON_DOC_CSS = """
@page {
    size: A4 portrait;
    margin: 12mm 15mm 12mm 15mm;
}
* { box-sizing: border-box; }
body {
    font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
    color: #1e293b;
    font-size: 9.4pt;
    line-height: 1.38;
    margin: 0;
}
.header-band {
    border-bottom: 2px solid #0f172a;
    padding-bottom: 7px;
    margin-bottom: 10px;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
}
.header-band h1 {
    font-size: 14.5pt;
    margin: 0;
    color: #0f172a;
    letter-spacing: -0.2px;
}
.header-sub {
    font-size: 8.5pt;
    color: #475569;
    margin-top: 2px;
}
.badge-cohort {
    background: #0f172a;
    color: #ffffff;
    font-size: 8pt;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 4px;
    white-space: nowrap;
}
.action-banner {
    background: #fffbeb;
    border: 1px solid #f59e0b;
    border-left: 4px solid #d97706;
    border-radius: 5px;
    padding: 7px 10px;
    margin-bottom: 10px;
    font-size: 8.6pt;
    color: #78350f;
}
.placeholder {
    background: #fef3c7;
    color: #92400e;
    border: 1px dashed #d97706;
    padding: 1px 5px;
    border-radius: 3px;
    font-weight: 700;
}
h2 {
    font-size: 10.8pt;
    color: #0f172a;
    border-left: 4px solid #2563eb;
    padding-left: 7px;
    margin: 10px 0 6px 0;
}
table {
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 8px 0;
    font-size: 8.9pt;
}
th, td {
    border: 1px solid #cbd5e1;
    padding: 5px 7px;
    text-align: left;
    vertical-align: top;
}
th {
    background: #f1f5f9;
    color: #0f172a;
    font-weight: 700;
    width: 26%;
}
a { color: #1d4ed8; text-decoration: none; word-break: normal; overflow-wrap: anywhere; }
.code-url {
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    font-size: 8.3pt;
    color: #0f172a;
}
.sig-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 10px;
}
.sig-box {
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 8px 10px;
    background: #f8fafc;
    font-size: 8.8pt;
}
.footer-note {
    margin-top: 9px;
    padding-top: 6px;
    border-top: 1px solid #e2e8f0;
    font-size: 7.9pt;
    color: #64748b;
}
ul { margin: 4px 0 7px 16px; padding: 0; }
li { margin-bottom: 3px; }
p { margin: 4px 0 6px 0; }
.email-box {
    border: 1px solid #94a3b8;
    border-radius: 5px;
    padding: 9px 11px;
    background: #f8fafc;
    font-size: 8.4pt;
    line-height: 1.32;
    white-space: pre-wrap;
    font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
}
"""


def build_supervisor_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Supervisor Email Acknowledgement Template</title>
<style>{COMMON_DOC_CSS}</style>
</head>
<body>
  <div class="header-band">
    <div>
      <h1>Supervisor Email Acknowledgement</h1>
      <div class="header-sub">MSc Thesis Submission Document &bull; Deadline: 9 December 2026</div>
    </div>
    <div class="badge-cohort">Cohort C29</div>
  </div>

  <div class="action-banner">
    <strong>Submission Action Note:</strong> Send the ready-to-use email below (also saved as plain text in <code>03_Supervisor_Email_CopyPaste.txt</code>) to your thesis supervisor today. Once your supervisor replies confirming acknowledgement, print/export the actual email thread to PDF and replace this template before uploading to both the First Marker and Second Marker Turnitin links.
  </div>

  <table>
    <tr><th>Student Name</th><td>Prakhar Katyayan</td></tr>
    <tr><th>Programme / Cohort</th><td>Master of Science (MSc) &bull; upGrad Cohort C29 &bull; Liverpool John Moores University (LJMU)</td></tr>
    <tr><th>Supervisor Name</th><td>Shubham K Gupta</td></tr>
    <tr><th>Thesis Title</th><td>Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors</td></tr>
    <tr><th>Repository URL</th><td><a class="code-url" href="https://github.com/Imkatyayan/thesis-rag-finance">https://github.com/Imkatyayan/thesis-rag-finance</a></td></tr>
  </table>

  <h2>Ready-to-Send Supervisor Request &amp; Verification Record</h2>
  <div class="email-box">Subject: Request for Final Thesis Submission Acknowledgement: Cohort C29 (Deadline: 9 December 2026)

Dear Shubham K Gupta,

I am writing to respectfully request your written email acknowledgement for my final MSc Thesis submission ahead of the Cohort C29 deadline on 9 December 2026.

My final thesis empirical pipeline, holdout validation, dataset artifacts, and evaluation reports are complete and published for reproducibility at:
https://github.com/Imkatyayan/thesis-rag-finance

Summary of Final Deliverables &amp; Key Results:
&bull; Verified &amp; Holdout Corpus: 140 benchmark assets (100 NSE NIFTY 100 equities + 40 AMFI Direct Growth mutual funds; 519 claims) plus a disjoint 35-asset NIFTY Midcap 150 + AMFI holdout inside a 175-document index.
&bull; Controlled 3-System Local Benchmark (llama3.2:3b, temp=0.0, ~2.58 GB RSS): Prompt-Only System A (0.71% FFS) vs. Vector RAG System B (98.21% FFS) vs. Hybrid RRF + Top Normalized Anchors + Two-Pass Verify-Regenerate System C (99.76% FFS; exploratory exact Wilcoxon p = 0.0313 vs. B, Sign test p = 0.1094, Claim McNemar p = 0.0059; Holdout N=35: 100.00% FFS vs. 94.29% Unfiltered Dense RAG).
&bull; Component Ablations &amp; Distractor Control: Factorial isolation (N=15) confirmed top normalized anchor blocks rescue 5/5 mega-caps (100.0% vs. 50.0% commas-only inside dense tables); distractor controls scored 0.00% Prompt-A vs. 75.00% (selected B) / 90.00% (padded clean+PNB) vs. 100.00% System C.
&bull; Governance &amp; Extractor Audit: System C achieved 97.86% explicit source attribution (57.86% strict [Source: ...] tags) and 98.57% non-advice disclaimer compliance across N=140 (0.00% A/B where omitted by prompt), backed by a 105-output (387-slot) manual audit (100.0% binary agreement).

Please reply to confirm your acknowledgement so I may archive our email thread as the mandatory "Supervisor Email Acknowledgement - PDF" in both Turnitin submission links.

Thank you for your guidance throughout this research.

Kind regards,
Prakhar Katyayan</div>

  <div class="sig-grid">
    <div class="sig-box">
      <strong>Student Confirmation</strong><br><br>
      Name: Prakhar Katyayan<br>
      Cohort: upGrad Cohort C29 (LJMU)<br>
      Date: December 2026
    </div>
    <div class="sig-box">
      <strong>Supervisor Reply Status</strong><br><br>
      Supervisor: Shubham K Gupta<br>
      Email Reply Attached: <span class="placeholder">[PENDING REPLY]</span><br>
      Confirmation Date: <span class="placeholder">[INSERT DATE]</span>
    </div>
  </div>

  <div class="footer-note">
    Replace this template page with the exported PDF of your supervisor's email acknowledgement reply prior to final Turnitin submission on or before 9 December 2026.
  </div>
</body>
</html>"""


def build_ai_use_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>AI-Use Declaration</title>
<style>{COMMON_DOC_CSS}</style>
</head>
<body>
  <div class="header-band">
    <div>
      <h1>Declaration of Generative AI Use</h1>
      <div class="header-sub">Academic Integrity &amp; Research Transparency Statement &bull; Cohort C29</div>
    </div>
    <div class="badge-cohort">Mandatory PDF 4/6</div>
  </div>

  <div class="action-banner">
    <strong>Verification Note:</strong> Confirm author and supervisor metadata below matches your Final Thesis Report prior to uploading identically to both Marker submission links.
  </div>

  <table>
    <tr><th>Student Name</th><td>Prakhar Katyayan</td></tr>
    <tr><th>Cohort / Awarding Body</th><td>Cohort C29 (upGrad / Liverpool John Moores University)</td></tr>
    <tr><th>Supervisor Name</th><td>Shubham K Gupta</td></tr>
    <tr><th>Thesis Title</th><td>Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors</td></tr>
    <tr><th>Submission Date</th><td>December 2026 (Deadline: 9 December 2026)</td></tr>
  </table>

  <h2>1. Generative AI Systems Evaluated as Experimental Research Subjects</h2>
  <p>The primary object of investigation in this empirical study is the numerical factuality and hallucination behaviour of quantized open-source Small Language Models under different grounding architectures:</p>
  <ul>
    <li><strong><code>llama3.2:3b</code> (via local Ollama server):</strong> Executed deterministically at <code>temperature = 0.0</code> (~<code>2.58 GB</code> measured peak RSS) across 140 benchmark assets, 10 distractor and 10 padded-context controls, factorial component ablations (<code>N=15</code> + 10 negative-CAGR funds), and a disjoint 35-asset NIFTY Midcap 150 + AMFI holdout (<code>nifty100_llm_eval.json</code>, <code>ablation_eval.json</code>, <code>holdout_eval.json</code>).</li>
    <li><strong><code>all-MiniLM-L6-v2</code> (via ChromaDB local ONNX <code>DefaultEmbeddingFunction</code>):</strong> Used strictly as the local dense embedding index inside ChromaDB and benchmarked across Okapi BM25, pure RRF, and Hybrid Reciprocal Rank Fusion (RRF) on canonical and stripped noisy queries across 140- and 175-document stores.</li>
  </ul>

  <h2>2. AI-Assisted Research, Coding &amp; Editorial Tools Used by the Author</h2>
  <table>
    <tr>
      <th>Tool / Category</th>
      <th>Permitted Purpose &amp; Scope</th>
      <th>Human Verification &amp; Ownership</th>
    </tr>
    <tr>
      <td>AI Coding &amp; Drafting Assistant</td>
      <td>Code refactoring assistance for evaluation harnesses, HTML/CSS and OOXML document formatting scripts, figure layout generation (<code>matplotlib</code>), grammar refinement, and editorial structuring of thesis chapters.</td>
      <td>The author designed the research methodology, constructed the 140-asset Screener.in/AMFI corpus, executed all local model benchmarks, audited raw JSON outputs line-by-line (including catching unit scale drift, <code>IDEA</code> null debt-to-equity artifacts, and sibling AMFI chunk <code>150677</code>/<code>151727</code> errors), and accepts full responsibility for every factual claim, table, and citation.</td>
    </tr>
  </table>

  <h2>3. Academic Integrity Confirmation</h2>
  <ul>
    <li>No proprietary client-confidential data or unauthorized third-party datasets were uploaded to external cloud LLM APIs; all experimental inference on the 140-asset financial dataset ran locally on Apple Silicon hardware via Ollama.</li>
    <li>All numerical metrics, statistical hypothesis tests (exact one-sided Wilcoxon signed-rank <code>W</code>, exact binomial Sign test, paired Cochran's <code>Q</code>, claim-level exact McNemar <code>p</code>, non-tied rank-biserial <code>r<sub>rb</sub></code>, effect size <code>r = z/&radic;N</code>, and Fisher's exact <code>p</code>), error counts across 519 claims, 387-slot manual audit records, factorial ablations, 35-asset holdout runs, and verbatim case outputs match committed repository JSON outputs without fabrication or selective omission.</li>
    <li>All academic literature citations were independently verified against published bibliographic metadata and written in original Harvard-formatted synthesis to maintain Turnitin similarity strictly below 10%.</li>
  </ul>

  <div class="sig-grid">
    <div class="sig-box">
      <strong>Author Declaration Signature</strong><br><br>
      Signature: <em>Prakhar Katyayan</em><br>
      Date: December 2026
    </div>
    <div class="sig-box">
      <strong>Repository Verification Reference</strong><br><br>
      GitHub: <a class="code-url" href="https://github.com/Imkatyayan/thesis-rag-finance">Imkatyayan/thesis-rag-finance</a><br>
      Public Main Branch (HTTP 200 Verified)
    </div>
  </div>
</body>
</html>"""


def build_external_links_html() -> str:
    thesis_css = """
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
body {
  font-family: "Times New Roman", Times, serif;
  font-size: 12pt;
  line-height: 1.5;
  color: #000000;
  margin: 0;
  padding: 0;
  text-align: justify;
}
.front-heading {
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
  margin: 18pt 0 12pt 0;
  page-break-after: avoid;
  break-after: avoid;
}
.meta-item {
  margin: 0 0 6pt 0;
  font-size: 12pt;
  line-height: 1.5;
  text-align: left;
}
.body-p {
  margin: 0 0 12pt 0;
  font-size: 12pt;
  line-height: 1.5;
  text-align: justify;
}
.dataset-item {
  padding-left: 1.27cm;
  text-indent: -1.27cm;
  margin: 0 0 9pt 0;
  font-size: 12pt;
  line-height: 1.5;
  text-align: left;
  overflow-wrap: anywhere;
  page-break-inside: avoid;
  break-inside: avoid;
}
code {
  font-family: "Courier New", Courier, monospace;
  font-size: 10pt;
}
a {
  color: #0563c1;
  text-decoration: underline;
  overflow-wrap: anywhere;
}
"""
    html = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>External Links Document</title>
<style>__THESIS_CSS__</style>
</head>
<body>
  <div class="front-heading">EXTERNAL LINKS DOCUMENT</div>

  <p class="meta-item"><strong>Thesis Title:</strong> Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors</p>
  <p class="meta-item"><strong>Student Name:</strong> Prakhar Katyayan</p>
  <p class="meta-item"><strong>Programme:</strong> Master of Science (MSc) Data Science, Liverpool John Moores University (upGrad Cohort C29)</p>
  <p class="meta-item"><strong>Supervisor Name:</strong> Shubham K Gupta</p>

  <h2 class="h-lvl1">1. Video Presentation and Submission Archive</h2>
  <p class="body-p">The recorded thesis defense presentation and complete submission PDFs folder are hosted on Google Drive with link-sharing enabled (<em>"Anyone on the internet with this link can view"</em>, no sign-in required). The presenter's face remains clearly visible throughout the recording.</p>
  <p class="dataset-item"><strong>Video Presentation Link:</strong> <a href="https://drive.google.com/file/d/1KXNGztDbnw9eBV9Lcru3RItBVxAEktD9/view?usp=sharing">https://drive.google.com/file/d/1KXNGztDbnw9eBV9Lcru3RItBVxAEktD9/view?usp=sharing</a></p>
  <p class="dataset-item"><strong>All Submission PDFs Folder Link:</strong> <a href="https://drive.google.com/drive/folders/1MVbNwg_4BoUdkTO0VbAT9PEqwSucD9R8?usp=sharing">https://drive.google.com/drive/folders/1MVbNwg_4BoUdkTO0VbAT9PEqwSucD9R8?usp=sharing</a></p>

  <h2 class="h-lvl1">2. Source Code Repository (Public Main Branch)</h2>
  <p class="body-p">All RAG pipeline modules, deterministic factuality evaluators, sensitivity benchmarks, extractor audits, factorial ablations, and holdout evaluation scripts are publicly hosted in the project repository on GitHub (<code>main</code> branch).</p>
  <p class="dataset-item"><strong>Primary GitHub Repository:</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance">https://github.com/Imkatyayan/thesis-rag-finance</a></p>
  <p class="dataset-item"><strong>Hybrid RRF, Anchors, and Verify-Regenerate Engine (<code>src/rag_system.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/rag_system.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/rag_system.py</a></p>
  <p class="dataset-item"><strong>Factuality Scorer and Exact Statistical Suite (<code>src/evaluation.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/evaluation.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/evaluation.py</a></p>
  <p class="dataset-item"><strong>Primary 140-Asset Benchmark Runner (<code>notebooks/run_nifty100_eval.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_nifty100_eval.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_nifty100_eval.py</a></p>
  <p class="dataset-item"><strong>Retrieval Hyperparameter Sensitivity Sweep (<code>notebooks/run_retrieval_sensitivity.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_retrieval_sensitivity.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_retrieval_sensitivity.py</a></p>
  <p class="dataset-item"><strong>Extractor Validation Audit Script (<code>notebooks/run_extractor_audit.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_extractor_audit.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_extractor_audit.py</a></p>
  <p class="dataset-item"><strong>Factorial Ablation and Diagnostics Runner (<code>notebooks/run_factorial_and_diagnostics.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_factorial_and_diagnostics.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_factorial_and_diagnostics.py</a></p>
  <p class="dataset-item"><strong>Unseen 35-Asset Holdout Runner (<code>notebooks/run_holdout_eval.py</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_holdout_eval.py">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_holdout_eval.py</a></p>
  <p class="dataset-item"><strong>Interactive Comparison Dashboard (<code>docs/comparison_dashboard.html</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/docs/comparison_dashboard.html">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/docs/comparison_dashboard.html</a></p>

  <h2 class="h-lvl1">3. Public Study Datasets and Evaluation Artifacts</h2>
  <p class="body-p">All verified equity and mutual fund ground-truth datasets, constituent lists, and frozen evaluation JSON artifacts are archived under the <code>data/processed/</code> and <code>data/raw/</code> directories of the public repository.</p>
  <p class="dataset-item"><strong>Processed Datasets Directory (<code>data/processed/</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed</a></p>
  <p class="dataset-item"><strong>NSE NIFTY 50 Verified Equities Ground Truth (<code>nifty50_verified.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty50_verified.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty50_verified.json</a></p>
  <p class="dataset-item"><strong>NSE NIFTY 100 Verified Equities Ground Truth (N = 100 Equities, <code>nifty100_verified.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_verified.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_verified.json</a></p>
  <p class="dataset-item"><strong>AMFI Verified Mutual Funds Ground Truth (N = 40 Schemes, <code>amfi_funds_verified.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/amfi_funds_verified.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/amfi_funds_verified.json</a></p>
  <p class="dataset-item"><strong>Full Three-System LLM Evaluation (140 Assets / 519 Claims, <code>nifty100_llm_eval.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_llm_eval.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_llm_eval.json</a></p>
  <p class="dataset-item"><strong>Open-Corpus Retrieval Benchmark (140 Queries, <code>retrieval_benchmark.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_benchmark.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_benchmark.json</a></p>
  <p class="dataset-item"><strong>Retrieval Sensitivity Sweep Results (<code>retrieval_sensitivity.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_sensitivity.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_sensitivity.json</a></p>
  <p class="dataset-item"><strong>Factorial Ablation and Error-Origin Diagnostics Results (<code>ablation_eval.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/ablation_eval.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/ablation_eval.json</a></p>
  <p class="dataset-item"><strong>Extractor Precision/Recall Audit (387 Claim Slots, <code>extractor_audit.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/extractor_audit.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/extractor_audit.json</a></p>
  <p class="dataset-item"><strong>Relevant-Plus-Distractor Context Control Results (<code>context_control_eval.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/context_control_eval.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/context_control_eval.json</a></p>
  <p class="dataset-item"><strong>Unseen Holdout Ground Truth (25 Midcap 150 Equities + 10 AMFI Funds, <code>midcap_holdout_verified.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/midcap_holdout_verified.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/midcap_holdout_verified.json</a></p>
  <p class="dataset-item"><strong>Unseen 35-Asset Holdout Evaluation Results (<code>holdout_eval.json</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/holdout_eval.json">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/holdout_eval.json</a></p>
  <p class="dataset-item"><strong>Raw Data and Index Directory (<code>data/raw/</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/raw">https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/raw</a></p>
  <p class="dataset-item"><strong>NSE NIFTY 50 Index Constituent List (<code>ind_nifty50list.csv</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/raw/indices/ind_nifty50list.csv">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/raw/indices/ind_nifty50list.csv</a></p>
  <p class="dataset-item"><strong>NSE NIFTY 100 Index Constituent List (<code>ind_nifty100list.csv</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/raw/indices/ind_nifty100list.csv">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/raw/indices/ind_nifty100list.csv</a></p>
  <p class="dataset-item"><strong>NSE NIFTY Midcap 150 Index Constituent List (<code>ind_niftymidcap150list.csv</code>):</strong> <a href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/raw/indices/ind_niftymidcap150list.csv">https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/raw/indices/ind_niftymidcap150list.csv</a></p>

  <h2 class="h-lvl1">4. External Public Market Data Portals and Benchmark Datasets</h2>
  <p class="body-p">All public financial filings portals, mutual-fund APIs, and open academic datasets referenced and utilized during corpus construction and evaluation are listed below.</p>
  <p class="dataset-item"><strong>PHANTOM External Financial Hallucination Dataset (Ji et al., 2025, Hugging Face):</strong> <a href="https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection">https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection</a></p>
  <p class="dataset-item"><strong>NIFTY 50 Stock Market Data (Rao, 2021, Kaggle):</strong> <a href="https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data">https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data</a></p>
  <p class="dataset-item"><strong>Screener.in Company Financial Statements and Key Ratios (NSE NIFTY 100 and Midcap 150 Equities):</strong> <a href="https://www.screener.in/">https://www.screener.in/</a></p>
  <p class="dataset-item"><strong>Association of Mutual Funds in India (AMFI) Net Asset Value and Scheme Data Portal:</strong> <a href="https://www.amfiindia.com/net-asset-value">https://www.amfiindia.com/net-asset-value</a></p>
  <p class="dataset-item"><strong>MFapi.in Indian Mutual Fund Historical NAV JSON API (AMFI Scheme Endpoint):</strong> <a href="https://api.mfapi.in/">https://api.mfapi.in/</a></p>
  <p class="dataset-item"><strong>National Stock Exchange of India (NSE India) Corporate Filings (Quarterly Financial Results):</strong> <a href="https://www.nseindia.com/companies-listing/corporate-filings-financial-results">https://www.nseindia.com/companies-listing/corporate-filings-financial-results</a></p>
  <p class="dataset-item"><strong>National Stock Exchange of India (NSE India) Monthly Investor Data (Demat Accounts):</strong> <a href="https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf">https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf</a></p>

  <p class="body-p">All video, submission PDF, source-code, and dataset links above resolve publicly via Google Drive link-sharing, official public market data portals, open dataset repositories, or the <code>main</code> branch of the GitHub repository.</p>
</body>
</html>"""
    return html.replace("__THESIS_CSS__", thesis_css)


def build_presentation_html() -> str:
    f31 = b64_img("fig3_1_architecture_pipeline.png")
    f42 = b64_img("fig4_2_root_cause_scale_collapse.png")
    f43 = b64_img("fig4_3_bpe_tokenization_and_corpus_eda.png")
    f1 = b64_img("fig1_three_system_ffs.png")
    f2 = b64_img("fig2_error_taxonomy.png")
    f3 = b64_img("fig3_retrieval_ablation.png")
    f4 = b64_img("fig4_megacap_rescue_and_crag.png")
    f55 = b64_img("fig5_5_crag_and_compute_profile.png")
    f56 = b64_img("fig5_6_metric_matrix_and_sign_erasure.png")
    f57 = b64_img("fig5_7_ablation_and_holdout.png")
    logo_cover = b64_img("upgrad_cover_logo.png")
    badge_cover = b64_img("upgrad_cover_badge.png")
    logo_banner_white = b64_img("upgrad_banner_white.png")
    logo_red_only = b64_img("upgrad_red_wordmark.png")

    slide_css = """
@page {
    size: 720pt 405pt;
    margin: 0;
}
* { box-sizing: border-box; }
body {
    margin: 0;
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    color: #111827;
    background: #ffffff;
}
a.ppt-link {
    color: #0563c1;
    text-decoration: underline;
    overflow-wrap: anywhere;
}
.slide {
    width: 720pt;
    height: 405pt;
    page-break-after: always;
    position: relative;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: #ffffff;
}
.slide:last-child { page-break-after: auto; }

/* ---- SLIDE 1: OFFICIAL UPGRAD WHITE COVER ---- */
.cover-slide {
    background: #ffffff;
    justify-content: space-between;
    padding: 0;
}
.cover-top {
    position: relative;
    height: 112pt;
    width: 100%;
}
.cover-logo {
    position: absolute;
    left: 38pt;
    top: 30pt;
    width: 142pt;
    height: auto;
}
.cover-badge {
    position: absolute;
    right: 20pt;
    top: 0;
    width: 92pt;
    height: auto;
}
.cover-center {
    padding: 0 48pt;
    text-align: center;
    margin-top: -12pt;
}
.cover-center h1 {
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 21.5pt;
    line-height: 1.24;
    font-weight: 700;
    color: #000000;
    margin: 0 0 10pt 0;
}
.cover-center .cover-sub {
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    font-size: 11pt;
    line-height: 1.4;
    color: #374151;
    max-width: 590pt;
    margin: 0 auto 14pt auto;
    text-align: center;
}
.cover-by {
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    font-size: 12.5pt;
    font-weight: 700;
    color: #000000;
    margin-bottom: 10pt;
}
.cover-meta-box {
    display: inline-grid;
    grid-template-columns: repeat(3, auto);
    gap: 18pt;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-top: 2.5px solid #f5333f;
    border-radius: 5pt;
    padding: 7pt 16pt;
    font-size: 8.8pt;
    line-height: 1.4;
    text-align: left;
    color: #1f2937;
}
.cover-foot {
    padding: 0 42pt 16pt 42pt;
    display: flex;
    justify-content: space-between;
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    font-size: 9pt;
    color: #c92a35;
}

/* ---- SLIDE 2: OFFICIAL UPGRAD CORAL-RED AGENDA ---- */
.agenda-slide {
    background: #f5333f;
    color: #ffffff;
    justify-content: space-between;
}
.agenda-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: 22pt 28pt 0 36pt;
}
.agenda-top h2 {
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 27pt;
    font-weight: 400;
    color: #ffffff;
    margin: 0;
}
.agenda-logo {
    width: 66pt;
    height: auto;
    margin-top: -4pt;
}
.agenda-body {
    padding: 0 24pt;
    display: flex;
    flex-direction: column;
    gap: 14pt;
}
.chevron-row {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 4pt;
}
.node-wrap {
    width: 104pt;
    height: 104pt;
    border-radius: 50%;
    background: #3d4e63;
    border: 2.5pt solid #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2pt 6pt rgba(0,0,0,0.18);
    flex-shrink: 0;
}
.node-inner {
    width: 92pt;
    height: 92pt;
    border-radius: 50%;
    background: #d8dce1;
    border: 1.5pt solid #ffffff;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 6pt;
    color: #111827;
}
.node-inner .n-title {
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    font-size: 9.2pt;
    font-weight: 700;
    line-height: 1.2;
}
.node-inner .n-sub {
    font-size: 7.8pt;
    color: #374151;
    margin-top: 2pt;
}
.node-arrow {
    color: #3d4e63;
    font-size: 13pt;
    font-weight: 800;
    margin: 0 -2pt;
}
.agenda-rubric-bar {
    background: rgba(255,255,255,0.95);
    color: #111827;
    border-radius: 6pt;
    padding: 8pt 14pt;
    font-size: 8.6pt;
    line-height: 1.4;
    text-align: center;
}
.agenda-foot {
    padding: 0 42pt 14pt 42pt;
    display: flex;
    justify-content: space-between;
    font-size: 9pt;
    color: #ffffff;
}

/* ---- CONTENT SLIDES: OFFICIAL UPGRAD #F5333F TOP BANNER ---- */
.up-banner {
    height: 48pt;
    width: 100%;
    background: #f5333f;
    padding: 0 26pt 0 28pt;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-shrink: 0;
}
.up-banner-left {
    display: flex;
    align-items: center;
    gap: 9pt;
    min-width: 0;
}
.ch-badge {
    background: rgba(255,255,255,0.2);
    border: 1px solid rgba(255,255,255,0.55);
    color: #ffffff;
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    font-size: 7.6pt;
    font-weight: 700;
    padding: 2pt 6pt;
    border-radius: 3pt;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    white-space: nowrap;
}
.up-banner h2 {
    margin: 0;
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 16.5pt;
    font-weight: 400;
    color: #ffffff;
    letter-spacing: -0.2px;
    white-space: nowrap;
}
.up-banner-logo {
    width: 62pt;
    height: auto;
    flex-shrink: 0;
}
.s-body {
    flex: 1;
    min-height: 0;
    padding: 9pt 28pt 4pt 28pt;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 7pt;
}
.s-body-tight {
    padding: 6pt 28pt 2pt 28pt;
    gap: 5pt;
}
.up-foot {
    height: 22pt;
    padding: 0 42pt 7pt 42pt;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: "Calibri", "Tahoma", "Arial", sans-serif;
    font-size: 8.5pt;
    color: #6b7280;
    flex-shrink: 0;
}

/* ---- LAYOUT GRIDS & UPGRAD TEMPLATE BLOCKS ---- */
.cols-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14pt; align-items: stretch; }
.cols-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 11pt; align-items: stretch; }
.cols-wide-img { display: grid; grid-template-columns: 1.46fr 0.84fr; gap: 13pt; align-items: center; }
.cols-asym { display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 13pt; align-items: stretch; }

.up-box {
    background: #ffffff;
    border: 1.2pt solid #8c8c8c;
    border-radius: 6pt;
    padding: 8pt 11pt;
}
.up-box-accent {
    background: #f9fafb;
    border: 1.2pt solid #9ca3af;
    border-top: 3pt solid #f5333f;
    border-radius: 6pt;
    padding: 8pt 11pt;
}
.up-box-slate {
    background: #f9fafb;
    border: 1.2pt solid #9ca3af;
    border-top: 3pt solid #3d4e63;
    border-radius: 6pt;
    padding: 8pt 11pt;
}
.up-box h3, .up-box-accent h3, .up-box-slate h3 {
    margin: 0 0 4pt 0;
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 10.3pt;
    font-weight: 700;
    color: #111827;
}

.hr-list {
    display: flex;
    flex-direction: column;
    width: 100%;
    border-top: 1px solid #8c8c8c;
}
.hr-row {
    border-bottom: 1px solid #8c8c8c;
    padding: 5.8pt 4pt;
    font-size: 9.4pt;
    line-height: 1.34;
    text-align: left;
}
.hr-row strong { color: #000000; }

p, li {
    font-size: 9.2pt;
    line-height: 1.33;
    margin: 2.2pt 0;
    text-align: left;
}
ul, ol { margin: 2.5pt 0 3pt 14pt; padding: 0; }
li { margin-bottom: 2.2pt; }

.kpi-num { font-family: "Tahoma", "Calibri", sans-serif; font-size: 20pt; font-weight: 700; line-height: 1.05; margin: 1pt 0 3pt 0; }
.kpi-red { color: #e12633; }
.kpi-slate { color: #3d4e63; }

table.up-tbl {
    width: 100%;
    border-collapse: collapse;
    font-size: 8.2pt;
    line-height: 1.26;
}
table.up-tbl caption {
    caption-side: top;
    text-align: left;
    font-family: "Tahoma", "Calibri", sans-serif;
    font-weight: 700;
    font-size: 8.6pt;
    color: #000000;
    margin-bottom: 3pt;
}
table.up-tbl thead th {
    background: #000000;
    color: #ffffff;
    font-weight: 700;
    padding: 4pt 5.5pt;
    border: 0.8pt solid #ffffff;
    text-align: left;
}
table.up-tbl tbody td {
    padding: 3.6pt 5.5pt;
    border: 0.8pt solid #ffffff;
    color: #111827;
    vertical-align: top;
    text-align: left;
}
table.up-tbl tbody tr:nth-child(odd) td,
table.up-tbl tbody tr:nth-child(odd) th {
    background: #d9d9d9;
}
table.up-tbl tbody tr:nth-child(even) td,
table.up-tbl tbody tr:nth-child(even) th {
    background: #efefef;
}
table.up-tbl tbody tr.tot-row th {
    background: #3d4e63;
    color: #ffffff;
    padding: 3.8pt 5.5pt;
    border: 0.8pt solid #ffffff;
    font-weight: 700;
}
table.up-tbl th.num, table.up-tbl td.num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}

.fig-box {
    display: flex;
    flex-direction: column;
    align-items: center;
    background: #ffffff;
    border: 1.2pt solid #8c8c8c;
    border-radius: 6pt;
    padding: 5pt 7pt;
}
.fig-box img {
    max-width: 100%;
    max-height: 224pt;
    width: auto;
    height: auto;
}
.fig-cap {
    margin-top: 4pt;
    font-size: 7.9pt;
    line-height: 1.28;
    color: #1f2937;
    text-align: left;
    width: 100%;
    border-top: 1px solid #d1d5db;
    padding-top: 3pt;
}
.quote-box {
    font-family: "Times New Roman", Times, serif;
    font-size: 8.5pt;
    line-height: 1.28;
    background: #f9fafb;
    border: 1px solid #9ca3af;
    border-radius: 4pt;
    padding: 4.5pt 8pt;
    margin-top: 3.5pt;
    text-align: left;
}
.eq-pill {
    font-family: "Times New Roman", Times, serif;
    background: #f3f4f6;
    border: 1px solid #8c8c8c;
    border-left: 3pt solid #f5333f;
    border-radius: 4pt;
    padding: 5pt 9pt;
    margin: 4pt 0;
    font-size: 8.9pt;
    line-height: 1.38;
    color: #000000;
}
.flow-bar {
    display: grid;
    grid-template-columns: repeat(7, 1fr);
    gap: 5pt;
    margin-top: 2pt;
}
.flow-step {
    background: #ededed;
    border: 1px solid #8c8c8c;
    border-top: 2.5pt solid #f5333f;
    border-radius: 4pt;
    padding: 4.5pt 4pt;
    font-size: 7.5pt;
    text-align: center;
    line-height: 1.24;
    font-weight: 700;
    color: #111827;
}
.ref-list p {
    font-family: "Times New Roman", Times, serif;
    font-size: 6.1pt;
    line-height: 1.12;
    margin: 0 0 1.6pt 0;
    padding-left: 8pt;
    text-indent: -8pt;
    text-align: left;
    overflow-wrap: anywhere;
}
code {
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    background: #e5e7eb;
    padding: 0.5pt 3pt;
    border-radius: 2.5pt;
    font-size: 7.9pt;
}

/* ---- CLOSING SLIDE: OFFICIAL UPGRAD WHITE THANK YOU SLIDE ---- */
.thank-slide {
    background: #ffffff;
    justify-content: space-between;
}
.thank-top {
    padding: 30pt 0 0 38pt;
}
.thank-top img {
    width: 140pt;
    height: auto;
}
.thank-center {
    text-align: center;
    padding: 0 48pt;
    margin-top: -12pt;
}
.thank-center h1 {
    font-family: "Tahoma", "Calibri", sans-serif;
    font-size: 36pt;
    font-weight: 400;
    color: #f5333f;
    margin: 0 0 14pt 0;
}
.thank-info {
    display: inline-block;
    border: 1.2pt solid #8c8c8c;
    border-top: 3pt solid #f5333f;
    border-radius: 6pt;
    background: #f9fafb;
    padding: 10pt 22pt;
    font-size: 9.5pt;
    line-height: 1.55;
    color: #111827;
}
table.compact-tbl {
    font-size: 7.5pt;
    line-height: 1.18;
}
table.compact-tbl caption {
    font-size: 8.1pt;
    margin-bottom: 2pt;
}
table.compact-tbl thead th {
    padding: 2.8pt 4.5pt;
}
table.compact-tbl tbody td {
    padding: 2.5pt 4.5pt;
}
.tight-box {
    padding: 5.5pt 9pt !important;
}
.tight-box h3 {
    font-size: 9.5pt !important;
    margin-bottom: 2pt !important;
}
.tight-box p, .tight-box li {
    font-size: 8.4pt !important;
    line-height: 1.24 !important;
    margin: 1.5pt 0 !important;
}
.tight-box .kpi-num {
    font-size: 16pt !important;
    margin: 0 0 2pt 0 !important;
}
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>MSc Thesis Final Presentation: Prakhar Katyayan</title>
<style>{slide_css}</style>
</head>
<body>

  <!-- SLIDE 1: OFFICIAL UPGRAD COVER -->
  <section class="slide cover-slide">
    <div class="cover-top">
      <img class="cover-logo" src="{logo_cover}" alt="upGrad">
      <img class="cover-badge" src="{badge_cover}" alt="upGrad corner graphic">
    </div>
    <div class="cover-center">
      <h1>Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors</h1>
      <div class="cover-by" style="margin-top: 16pt; font-size: 13.5pt;">By Prakhar Katyayan</div>
    </div>
    <div class="cover-foot"><span>09-12-2026</span><span>1</span></div>
  </section>

  <!-- SLIDE 2: OFFICIAL UPGRAD CORAL-RED AGENDA -->
  <section class="slide agenda-slide">
    <div class="agenda-top">
      <h2>Agenda</h2>
      <img class="agenda-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="agenda-body" style="margin: auto 0;">
      <div class="chevron-row">
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 1</div><div class="n-sub">Introduction</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 2</div><div class="n-sub">Literature<br>Review</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 3</div><div class="n-sub">Research<br>Methodology</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 4</div><div class="n-sub">Analysis</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 5</div><div class="n-sub">Results and<br>Discussions</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 6</div><div class="n-sub">Conclusions &amp;<br>References</div></div></div>
      </div>
    </div>
    <div class="agenda-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan</span><span>2</span></div>
  </section>

  <!-- SLIDE 3: CHAPTER 1 — INTRODUCTION & PROBLEM STATEMENT -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 1</span><h2>Introduction: Background &amp; Problem Statement</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box-accent">
          <h3>Problem Statement: Failures in Indian Edge Finance</h3>
          <div class="hr-list">
            <div class="hr-row"><strong>Parametric Abstention Collapse:</strong> Quantized 3B Small Language Models (<code>llama3.2:3b</code>) blend knowledge-cutoff caveats with invented TTM Revenue, Net Profit, NAV, and CAGR figures.</div>
            <div class="hr-row"><strong>Multi-Order Mega-Cap Scale Drift:</strong> Filings report INR Crore figures inside multi-table sequences (such as <code>1199033.0</code> vs.&nbsp;<code>11,99,033</code>), inducing 100&times;–1,000&times; decimal collapse in dense raw RAG.</div>
            <div class="hr-row"><strong>Unfiltered Entity Collisions:</strong> Conglomerate prefixes (<code>TATACAP</code>, <code>TATASTEEL</code>, <code>TATACONSUM</code>) and AMFI index-fund siblings collide under dense cosine similarity without ticker filters.</div>
          </div>
        </div>
        <div class="up-box-slate">
          <h3>Motivation, Privacy &amp; Indian Regulatory Context</h3>
          <div class="hr-list">
            <div class="hr-row"><strong>Retail Adoption &amp; Edge Privacy:</strong> Rising demat accounts (NSE India, 2024) and monthly SIP flows (AMFI, 2026) demand auditable slot-grounded summaries inside <code>~2.58 GB</code> local RSS with zero cloud API leakage.</div>
            <div class="hr-row"><strong>SEBI &amp; RBI Governance Boundaries:</strong> SEBI (2013; 2015; 2025) and RBI FREE-AI guidelines (RBI, 2025) prioritize source attribution, auditability, and explicit non-advice framing.</div>
            <div class="hr-row"><strong>Core Research Gaps:</strong> Prior U.S. USD suites overlook 2-2-3 lakh/anchor formatting, open-corpus NSE/AMFI collisions, negative-CAGR sign drops, and local disclaimer verification.</div>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>3</span></div>
  </section>

  <!-- SLIDE 4: CHAPTER 1 — AIM, OBJECTIVES, RQS & SCOPE -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 1</span><h2>Aim, Specific Objectives, Questions &amp; Scope</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-asym">
        <div class="up-box">
          <table class="up-tbl">
            <caption>Table 1.1: Specific Research Objectives Mapped to Research Questions</caption>
            <thead>
              <tr><th style="width:19%">Objective</th><th>Research Goal</th><th>Aligned Research Question</th></tr>
            </thead>
            <tbody>
              <tr><td><strong>Obj 1</strong><br>(Corpus)</td><td>Curate 140 benchmark assets (100 NSE equities + 40 AMFI funds; 519 claims) plus 35 unseen Midcap/AMFI holdouts.</td><td><strong>RQ1:</strong> Does RAG reduce factual hallucinations and abstention failures vs.&nbsp;prompt-only SLMs?</td></tr>
              <tr><td><strong>Obj 2</strong><br>(3-System)</td><td>Compare Prompt-Only (A), Vector RAG (B), and Hybrid Anchored Verify-Regenerate (C) plus factorial ablations.</td><td><strong>RQ2 &amp; RQ3:</strong> Does System&nbsp;C raise FFS significantly, and does failure differ across equity vs.&nbsp;MF formats?</td></tr>
              <tr><td><strong>Obj 3</strong><br>(Fusion)</td><td>Measure unfiltered retrieval (Dense vs.&nbsp;BM25 vs.&nbsp;Hybrid RRF sensitivity), 105-output audits, and exact significance.</td><td><strong>RQ4:</strong> Which numerical errors (scale shifts vs.&nbsp;sibling swaps) and governance omissions persist despite retrieval?</td></tr>
              <tr><td><strong>Obj 4</strong><br>(Control)</td><td>Isolate domain grounding from prompt-length confounders via matched distractors and padded clean+PNB controls.</td><td><strong>RQ5:</strong> Do fidelity gains stay strictly attributable to entity-matched evidence when token length is equalized?</td></tr>
            </tbody>
          </table>
        </div>
        <div class="up-box-accent">
          <h3>Overarching Aim &amp; Study Scope</h3>
          <p><strong>Aim:</strong> Evaluate whether retrieval, structured anchors, and deterministic chunk checks raise <em>Financial Faithfulness Score (FFS)</em> across retail summaries vs.&nbsp;prompt-only generation.</p>
          <ul>
            <li><strong>Two Investment Contexts:</strong> 100 NIFTY 100 equities (96 Consolidated, 4 Standalone), 40 AMFI funds (<code>2026-11-23</code>), plus 35 unseen holdout assets inside a 175-doc store.</li>
            <li><strong>Explicit Null Policy:</strong> Missing AMFI TER/Exit Load and negative-equity <code>IDEA</code> D/E remain <code>null</code> without synthetic imputation.</li>
            <li><strong>Local Reproducibility:</strong> Runs on local <code>llama3.2:3b</code> (<code>temp=0.0</code>, <code>~2.58 GB</code> RSS), verified by 12 automated <code>pytest</code> unit tests.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>4</span></div>
  </section>

  <!-- SLIDE 5: CHAPTER 2 — LITERATURE REVIEW & GAP MATRIX -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 2</span><h2>Literature Review &amp; Research Gap Positioning</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-3">
        <div class="up-box-slate tight-box">
          <h3>Hallucination &amp; Numeracy</h3>
          <p>Huang et&nbsp;al. (2025) separate factuality from faithfulness. Wallace et&nbsp;al. (2019), Spithourakis &amp; Riedel (2018), Nogueira et&nbsp;al. (2021) and Singh &amp; Strouse (2024) analyze scalar/BPE shifts; <em>SelfCheckGPT</em> (Manakul et&nbsp;al., 2023) fails at <code>t=0</code>.</p>
        </div>
        <div class="up-box-slate tight-box">
          <h3>Retrieval &amp; Verify Loops</h3>
          <p>Sparse-dense RRF (Karpukhin et&nbsp;al., 2020; Luan et&nbsp;al., 2021; Formal et&nbsp;al., 2021; Chen et&nbsp;al., 2024; Cormack et&nbsp;al., 2009) prevents ticker collisions. Deterministic chunk verification adapts <em>Self-Refine</em> (Madaan et&nbsp;al., 2023), distinct from web-fallback <em>CRAG</em> (Yan et&nbsp;al., 2024).</p>
        </div>
        <div class="up-box-accent tight-box">
          <h3>Financial QA &amp; Regulatory Gaps</h3>
          <p>Tabular/USD suites (Zhu et&nbsp;al., 2021; Chen et&nbsp;al., 2022; Wu et&nbsp;al., 2023; Islam et&nbsp;al., 2023; Ji et&nbsp;al., 2025) and grammar masks (Willard &amp; Louf, 2023) omit lakh anchors, minus guards, and SEBI/RBI disclosure checks.</p>
        </div>
      </div>
      <table class="up-tbl compact-tbl">
        <caption>Table 2.1: Comparative Positioning Against Representative Numeracy, Factuality and Financial QA Frameworks</caption>
        <thead>
          <tr><th>Framework / Authors</th><th>Domain &amp; Primary Task</th><th>Verification Mechanism</th><th>Gap Addressed by Current Study</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>FinQA / ConvFinQA / TAT-QA</strong> (Chen et&nbsp;al., 2021/22; Zhu et&nbsp;al., 2021)</td><td>S&amp;P 500 &amp; hybrid report numerical QA</td><td>Program execution / Sequence F1</td><td>USD/Western tables only; excludes Indian 2-2-3 commas, header anchors, and prose repair loops.</td></tr>
          <tr><td><strong>TRUE / ALCE</strong> (Honovich et&nbsp;al., 2022; Gao et&nbsp;al., 2023)</td><td>News, dialogue &amp; web citation consistency</td><td>Trained NLI / QG-QA entailment</td><td>Insensitive to 100&times;–1,000&times; Indian Crore shifts, &plusmn;0.5% tolerances, and look-alike ticker collisions.</td></tr>
          <tr><td><strong>FAVA / Self-RAG / Reflexion</strong> (Mishra et&nbsp;al., 2024; Asai et&nbsp;al., 2024; Shinn et&nbsp;al., 2023)</td><td>Span editing &amp; learned self-critique</td><td>Auxiliary critic LM / reflection tokens</td><td>Secondary critic overhead breaches 8&nbsp;GB single-3B ceiling (~2.58&nbsp;GB RSS) or lacks deterministic math audit.</td></tr>
          <tr><td><strong>Outlines / CRAG / Self-Refine / FAITH</strong> (Willard &amp; Louf, 2023; Yan et&nbsp;al., 2024; Zhang et&nbsp;al., 2025)</td><td>Grammar masks, web fallback &amp; table audits</td><td>FSM masking / retrieval critic / table check</td><td>Syntax masks omit scalar grounding; CRAG relies on web fallback; lacks Indian anchor/sign isolation locally.</td></tr>
          <tr><td><strong>FinanceBench / PHANTOM</strong> (Islam et&nbsp;al., 2023; Ji et&nbsp;al., 2025)</td><td>U.S. 10-K QA &amp; long-context checking</td><td>Expert &amp; LLM judge / Q-A-D triplets</td><td>Compact LLM judges show numeric/position bias and omit negative-CAGR guards and SEBI disclaimers.</td></tr>
          <tr><td><strong>Current Study (System C)</strong></td><td>NSE NIFTY 100, AMFI &amp; Midcap Holdout (140+35)</td><td>Chunk regex (&plusmn;0.5%), fixed |<em>G</em>| &amp; Pass-2</td><td>Combines Hybrid RRF, top normalized anchors, 2-2-3 commas, and deterministic chunk repair locally.</td></tr>
        </tbody>
      </table>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>5</span></div>
  </section>

  <!-- SLIDE 6: CHAPTER 3 — METHODOLOGY & ARCHITECTURES -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 3</span><h2>Research Methodology: Three-System Architecture &amp; Ablation</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-3">
        <div class="up-box">
          <h3>System A &amp; Deterministic Floor</h3>
          <p><strong>Zero external context &amp; template anchor.</strong></p>
          <ul>
            <li>System&nbsp;A instructs <code>llama3.2:3b</code> directly with an explicit abstention instruction (testing 2023 cutoff knowledge).</li>
            <li>Deterministic <code>template_baseline</code> renders identical four/three slots via f-string (100% FFS at 0.00&nbsp;s), isolating LLM prose utility.</li>
          </ul>
        </div>
        <div class="up-box-slate">
          <h3>System B &amp; Factorial Arms</h3>
          <p><strong>Symbol-filtered ChromaDB retrieval.</strong></p>
          <ul>
            <li>Oracle <code>where={{"symbol": sym}}</code> ChromaDB dense lookup with raw unformatted floats and single-pass prompt (no cite/disclaimer ask).</li>
            <li>Factorial arms test plain ints, Western commas, Indian 2-2-3 commas only, top raw anchor block, and Fair Hybrid Western baseline.</li>
          </ul>
        </div>
        <div class="up-box-accent">
          <h3>System C: Hybrid + Verify Loop</h3>
          <p><strong>Open-corpus RRF + Anchored Two-Pass Loop.</strong></p>
          <ul>
            <li>Fuses top-15 dense + top-15 Okapi BM25 via RRF (<code>k=60</code>) + <code>+0.03</code> header overlap boost (Algorithm&nbsp;1; swept <code>w=0.002..0.05</code>).</li>
            <li>Injects top <code>[NORMALIZED ANCHORS]</code> with 2-2-3 commas (Algorithm&nbsp;2) and repairs missing metrics, cites, or disclaimers in Pass&nbsp;2 (Algorithm&nbsp;3).</li>
          </ul>
        </div>
      </div>
      <div class="flow-bar">
        <div class="flow-step">1. Static Snapshot<br>NSE + AMFI Data</div>
        <div class="flow-step">2. Dual Index<br>ChromaDB + BM25</div>
        <div class="flow-step">3. Hybrid Fusion<br>RRF k=60 + Boost</div>
        <div class="flow-step">4. Anchor Header<br>2-2-3 + Source Tag</div>
        <div class="flow-step">5. Pass-1 Draft<br>llama3.2:3b t=0.0</div>
        <div class="flow-step">6. Chunk Verifier<br>Regex &amp; Discl.</div>
        <div class="flow-step">7. Pass-2 Verify<br>Repaired Output</div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>6</span></div>
  </section>

  <!-- SLIDE 7: CHAPTER 3 — END-TO-END ARCHITECTURE FLOWCHART -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 3</span><h2>Methodology: End-to-End Experimental Architecture &amp; Verify Loop</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight" style="justify-content:center;">
      <div class="fig-box" style="padding:4pt 8pt;">
        <img src="{f31}" alt="Figure 3.1" style="max-height:244pt;">
        <div class="fig-cap"><strong>Figure 3.1:</strong> Comparative methodology pipeline contrasting Prompt-Only (System&nbsp;A), Symbol-Filtered Vector RAG on raw floats (System&nbsp;B), and Unfiltered Hybrid RRF + Top Normalized Anchor Block + Deterministic Two-Pass Verify-Regenerate Repair (System&nbsp;C).</div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>7</span></div>
  </section>

  <!-- SLIDE 8: CHAPTER 3 — EVALUATION METRICS & STATISTICS -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 3</span><h2>Methodology: Evaluation Equations, Statistics &amp; Safeguards</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box-accent">
          <h3>Deterministic Parser &amp; Financial Faithfulness Score (FFS)</h3>
          <p>Inside <code>src/evaluation.py</code>, <code>strip_date_tokens</code> clears dates/years before slot matching, paired with strict <code>[Source:]</code>, explicit feed, and <code>null</code>-slot audits (<code>IDEA D/E</code>).</p>
          <div class="eq-pill">
            Verified(&#375;<sub>i</sub>, g<sub>i</sub>) = 1 if |&#375;<sub>i</sub> &minus; g<sub>i</sub>| / |g<sub>i</sub>| &le; 0.005 (or |&#375;<sub>i</sub>| &lt; 0.01 for g<sub>i</sub> = 0), else 0<br>
            FFS = ( &Sigma;<sub>i&isin;G</sub> Verified(&#375;<sub>i</sub>, g<sub>i</sub>) ) / |G|
          </div>
          <ul>
            <li><strong>Fixed Denominator |<em>G</em>|:</strong> Scores across all populated truth slots (4 equity, 3 fund), blocking abstention inflation; validated via 105-output (387-slot) manual audit.</li>
            <li><strong>Error &amp; Precision Boundaries:</strong> Ratios within &plusmn;2% of 10<sup><em>k</em></sup> &rarr; <em>Scale-Shift Drift</em>; sweep &epsilon;&isin;{{0.1%..2.0%}}. Noted limitation: FFS audits target slots, not unscored extra claims.</li>
          </ul>
        </div>
        <div class="up-box-slate">
          <h3>Exact Non-Parametric &amp; Paired Inference (Tables 3.2–3.4)</h3>
          <div class="hr-list">
            <div class="hr-row"><strong>Exact &amp; Dependent Tests:</strong> Reports exact one-sided Wilcoxon (Wilcoxon, 1945; finite-sample when non-zero <em>n</em>&le;25), exact binomial Sign test, non-tied rank-biserial <em>r</em><sub>rb</sub>, dependent Cochran's <em>Q</em> (<em>N</em>=519), claim-level exact McNemar, and Fisher's exact test.</div>
            <div class="hr-row"><strong>Exploratory vs. Confirmatory Split:</strong> Treats 140-asset C-vs.-B inference as exploratory; tests 35 unseen Midcap/AMFI assets inside a 175-doc index without retuning.</div>
            <div class="hr-row"><strong>Engineering Rigor:</strong> Runs locally inside <code>~2.58 GB</code> peak RSS (<code>llama3.2:3b</code> + <code>all-MiniLM-L6-v2</code>), verified by 12 passing <code>pytest</code> unit tests (Tables&nbsp;3.3–3.4).</div>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>8</span></div>
  </section>

  <!-- SLIDE 9: CHAPTER 4 — DATASET, SECTORS & UNIVARIATE PROFILE -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 4</span><h2>Analysis: Corpus Composition, Sectors &amp; Holdout Span</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box">
          <table class="up-tbl">
            <caption>Table 4.1: Verified Multi-Asset Benchmark (N=140) &amp; Unseen Holdout (N=35)</caption>
            <thead><tr><th>Cohort</th><th>Sub-Cohort</th><th class="num">Assets</th><th class="num">Slots</th><th>Audited Attributes</th></tr></thead>
            <tbody>
              <tr><td rowspan="2">NSE Equities<br>(<em>n</em>=100)</td><td>NIFTY 50</td><td class="num">50</td><td class="num">200</td><td>TTM Rev, PAT, D/E, Prom %</td></tr>
              <tr><td>NIFTY Next 50</td><td class="num">50</td><td class="num">199</td><td>Same 4 (<code>IDEA</code> D/E = <code>null</code>)</td></tr>
              <tr><td rowspan="2">AMFI Funds<br>(<em>n</em>=40)</td><td>Passive / Active</td><td class="num">31 + 9</td><td class="num">120</td><td>NAV, 1Y/3Y CAGR (<code>2026-11-23</code>)</td></tr>
              <tr><td><strong>Midcap + MF Holdout</strong></td><td class="num"><strong>25 + 10</strong></td><td class="num"><strong>130</strong></td><td>Disjoint 175-doc index check</td></tr>
              <tr class="tot-row"><th colspan="2">Benchmark / + Holdout</th><th class="num">140 / 175</th><th class="num">519 / 649</th><th>Zero synthetic imputation</th></tr>
            </tbody>
          </table>
          <p style="margin-top:6pt"><strong>Table 4.3 Stress Cases:</strong> Rev spans INR&nbsp;924–11,99,033&nbsp;Cr (Holdout Midcap: INR&nbsp;193–52,618&nbsp;Cr); PAT spans &minus;4,105 (<code>INDIGO</code>) to 95,625&nbsp;Cr; <strong>18 of 40 AMFI funds</strong> (and 6/10 holdout funds) hold negative 1Y CAGRs.</p>
        </div>
        <div style="display:flex; flex-direction:column; gap:8pt;">
          <div class="up-box">
            <table class="up-tbl">
              <caption>Table 4.2: NSE NIFTY 100 Sector Representation (96 Consol., 4 Standalone)</caption>
              <thead><tr><th>Sector Classification</th><th class="num">Count</th><th>Representative Symbols</th></tr></thead>
              <tbody>
                <tr><td>Financial Services (9 Banks)</td><td class="num">23</td><td><code>HDFCBANK</code>, <code>ICICIBANK</code>, <code>HDFCAMC</code></td></tr>
                <tr><td>Capital Goods &amp; Auto</td><td class="num">11 + 9</td><td><code>ABB</code>, <code>M&amp;M</code>, <code>TMPV</code></td></tr>
                <tr><td>Metals &amp; Healthcare</td><td class="num">8 + 8</td><td><code>TATASTEEL</code>, <code>VEDL</code>, <code>ADANIENT</code></td></tr>
                <tr><td>FMCG, Power, Oil/Gas, IT</td><td class="num">7+6+6+6</td><td><code>TATACONSUM</code>, <code>RELIANCE</code>, <code>INFY</code></td></tr>
                <tr><td>Diversified / Telecom</td><td class="num">16</td><td><code>GRASIM</code>, <code>IDEA</code></td></tr>
              </tbody>
            </table>
          </div>
          <div class="up-box-accent">
            <h3>Edge Hardware, Tools &amp; Test Verification</h3>
            <p>Apple M1 (<code>8 GB</code> RAM), Ollama (<code>llama3.2:3b</code>, <code>~2.58 GB</code> peak RSS), ChromaDB HNSW (<code>all-MiniLM-L6-v2</code>), <code>rank-bm25</code>, <code>scipy.stats</code>, and 12 <code>pytest</code> unit tests.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>9</span></div>
  </section>

  <!-- SLIDE 10: CHAPTER 4 — CORPUS DYNAMIC RANGE & BPE TOKENIZATION (DISTINCTION FIGURE 4.3) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 4</span><h2>Analysis: Corpus Dynamic Range &amp; Token Splits (Fig. 4.3)</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f43}" alt="Figure 4.3" style="max-height:224pt;">
          <div class="fig-cap"><strong>Figure 4.3:</strong> Verified log-scale dynamic range across all 140 Indian securities (Panel&nbsp;A, Table&nbsp;4.3) paired with <code>cl100k_base</code> BPE token segmentation across raw floats, 2-2-3 anchors, and signed NAV/CAGR figures (Panel&nbsp;B, Table&nbsp;4.4).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:6pt;">
          <div class="up-box-accent tight-box">
            <h3>Dense Multi-Table Layout vs. Splits</h3>
            <p><code>1199033.0</code> splits as <code>['119','903','3','.','0']</code> (5 tok), coinciding with System&nbsp;B's <code>&divide;1,000</code> shift, yet factorial isolation proves table clutter, not commas alone, triggers five mega-cap errors.</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Top Header Anchor + 2-2-3 Grouping</h3>
            <p>Surfacing targets inside top <code>[NORMALIZED ANCHORS]</code> fixes layout distraction (5/5 rescue), while <code>_format_indian_number</code> locks Lakh/Crore boundaries (<code>['11',',','99',',','033']</code>).</p>
          </div>
          <div class="up-box tight-box">
            <h3>Unary Minus: Prompt vs. Tokenization</h3>
            <p>Negative CAGRs tokenize identically in Systems B and C (<code>['-','1','.','27','%']</code>), yet System&nbsp;B had 0/40 sign errors, proving Pass-1 sign drops arose inside System&nbsp;C's Pass-1 prompt.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>10</span></div>
  </section>

  <!-- SLIDE 11: CHAPTER 4 — ROOT-CAUSE SCALE COLLAPSE PROOF -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 4</span><h2>Analysis: Empirical Scope of Mega-Cap Decimal Collapse</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f42}" alt="Figure 4.2" style="max-height:218pt;">
          <div class="fig-cap"><strong>Figure 4.2:</strong> Claim magnitude |<em>g<sub>i</sub></em>| vs.&nbsp;relative error across 519 claims under System&nbsp;B vs.&nbsp;System&nbsp;C (left) alongside System&nbsp;B failures vs.&nbsp;anchored header rescue (right).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:6pt;">
          <div class="up-box-accent tight-box">
            <h3>Five Affected NIFTY 50 Issuers</h3>
            <p>All <strong>10 System&nbsp;B failures</strong> occur in five mega-cap firms above 1.94&nbsp;lakh&nbsp;Cr revenue (<code>RELIANCE</code>, <code>GRASIM</code>, <code>ICICIBANK</code>, <code>M&amp;M</code>, <code>TMPV</code>), leaving 95/100 equities intact.</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Why Funds Hold Steady (RQ3)</h3>
            <p>Mutual-fund NAVs (<code>12.85–789.57</code>, e.g.&nbsp;<code>13.6163</code>, <code>124.45</code>) and 2-digit CAGRs live inside short single-line records without 5-year table distractors (<strong>100.00%</strong> System&nbsp;B FFS).</p>
          </div>
          <div class="up-box tight-box">
            <h3>Top Anchor + 2-2-3 Remediation</h3>
            <p>Isolating values inside a top-level header anchor block ahead of historical tables removes all 10 scale shifts (0/5 commas-only vs.&nbsp;<strong>5/5 top anchor</strong>).</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>11</span></div>
  </section>

  <!-- SLIDE 12: CHAPTER 4 — UNFILTERED RETRIEVAL ABLATION, SENSITIVITY & MISS TAXONOMY (TABLES 4.5-4.7) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 4</span><h2>Analysis: Unfiltered Retrieval, Sensitivity &amp; Collisions (Tables 4.5–4.7)</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="up-box tight-box">
        <table class="up-tbl">
          <caption>Table 4.5 &amp; 4.7: Unfiltered Retrieval &amp; Parameter Sensitivity (Canonical + Noisy Queries, N=140)</caption>
          <thead>
            <tr><th>Retriever / Query Regime (No Metadata Filter)</th><th class="num">R@1</th><th class="num">R@3</th><th class="num">MRR@5</th><th>Key Empirical Findings</th></tr>
          </thead>
          <tbody>
            <tr><td>Dense Vector Only (ChromaDB Built-in / Persisted)</td><td class="num">92.14% / 94.29%</td><td class="num">97.14% / 99.29%</td><td class="num">0.9482 / 0.9696</td><td>11 (clean) / 8 (persisted) dense misses on stems &amp; AMCs</td></tr>
            <tr><td>Sparse Okapi BM25 / Pure RRF (<em>w</em>=0.000)</td><td class="num">98.57% / 99.29%</td><td class="num">100.0% / 100.0%</td><td class="num">0.9929 / 0.9952</td><td>BM25 misses <code>VEDL</code>, <code>149868</code>; Pure RRF misses 1 (<code>ADANIENT</code>)</td></tr>
            <tr><td><strong>Hybrid RRF + Boost (<em>w</em>=0.002–0.050, <em>k</em>=20..100)</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>1.0000</strong></td><td>Zero misses across full sensitivity grid; persists without tuning</td></tr>
            <tr><td><strong>Stripped Noisy Queries (Exact ID: 15.7% | Alias: 90.7%)</strong></td><td class="num"><strong>90.0% Dense &rarr; 97.9% Hyb.</strong></td><td class="num"><strong>100.00%</strong></td><td class="num"><strong>0.9893</strong></td><td>14 Dense / 7 pure-RRF misses drop to 3 misses at R@1 (100% R@3)</td></tr>
          </tbody>
        </table>
      </div>
      <div class="cols-asym">
        <div class="up-box tight-box">
          <table class="up-tbl compact-tbl">
            <caption>Table 4.6: 11 Dense &amp; 2 BM25 Miss Clusters (Snapshot)</caption>
            <thead><tr><th>Cluster</th><th>Targets</th><th>False Top-1 Returned</th></tr></thead>
            <tbody>
              <tr><td>Conglomerate stem (<em>n</em>=5)</td><td><code>ADANIENT</code>, <code>HDFCAMC</code>, <code>TATA*</code></td><td><code>ADANIGREEN</code>, <code>HDFCBANK</code>, <code>TCS</code></td></tr>
              <tr><td>Ampersand &amp; sector (<em>n</em>=4)</td><td><code>M&amp;M</code>, <code>JIOFIN</code>, <code>KOTAKBANK</code>, <code>WIPRO</code></td><td><code>TECHM</code> (&times;2), <code>SBIN</code>, <code>LTM</code></td></tr>
              <tr><td>MF AMC prefix (<em>n</em>=2)</td><td><code>149832</code>, <code>140175</code> (Edel L&amp;M)</td><td><code>149447</code> (Navi), <code>118617</code></td></tr>
              <tr><td>BM25 homographs (<em>n</em>=2)</td><td><code>VEDL</code>, <code>149868</code> (HDFC N100)</td><td><code>VAML</code>, <code>149870</code> (Equal Wt)</td></tr>
            </tbody>
          </table>
        </div>
        <div class="up-box-accent tight-box">
          <h3>Entity Linking vs. Noisy Retrieval</h3>
          <ul>
            <li>Exact strings trivialize clean queries (<code>100%</code>), yet stripped queries yield 13 collisions on aliases (<code>15.7%</code> code/symbol lookup).</li>
            <li><code>[a-z0-9]+(?:&amp;[a-z0-9]+)?</code> keeps <code>M&amp;M</code> intact; line-1 overlap boost works reliably down to <code>w=0.002</code> (<code>6%</code> of top RRF).</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>12</span></div>
  </section>

  <!-- SLIDE 13: CHAPTER 5 — COHORT RESULTS & WILCOXON MATRIX -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Results: Three-System Financial Faithfulness &amp; Significance</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f1}" alt="Figure 5.1" style="max-height:216pt;">
          <div class="fig-cap"><strong>Figure 5.1:</strong> Three-System Mean Financial Faithfulness Score (FFS, &plusmn;0.5% tolerance) across Combined, Equity, and Mutual Fund cohorts on <code>llama3.2:3b</code> (temperature = 0.0).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:5pt;">
          <div class="up-box-accent tight-box">
            <div class="kpi-num kpi-slate">99.76% <span style="font-size:9.5pt;font-weight:400;">(SD 2.82%)</span></div>
            <p><strong>System C Mean FFS:</strong> 518 of 519 verified (100.00% eq.; 99.17% MF vs.&nbsp;100% B; 11.77&nbsp;s median latency; <code>~2.58 GB</code> peak RSS).</p>
          </div>
          <div class="up-box tight-box">
            <div class="kpi-num kpi-red">0.71% <span style="font-size:9.5pt;font-weight:400;">(SD 4.18%)</span></div>
            <p><strong>System A vs. B (98.21%, SD 9.31%):</strong> Sys A verified 4/519 (0.00% MF); Sys B incurred 846.63% mean error (0.00% median) from 10 scale shifts.</p>
          </div>
          <div class="up-box tight-box">
            <table class="up-tbl compact-tbl">
              <caption>Table 5.2: Exploratory Paired Exact Tests (N=140 / 519 Claims)</caption>
              <thead><tr><th>Comparison</th><th class="num">Delta / Stat</th><th class="num">Effect</th><th class="num">Exact <em>p</em></th></tr></thead>
              <tbody>
                <tr><td>Sys B &gt; A / C &gt; A (All)</td><td class="num">+97.5 / +99.1 pp</td><td class="num"><em>r</em><sub>rb</sub> = 1.000</td><td class="num">&le;2.02&times;10<sup>&minus;10</sup></td></tr>
                <tr><td><strong>Sys C &gt; B (All, 6 non-tied)</strong></td><td class="num"><strong><em>W</em>=20.0 (5W/1L)</strong></td><td class="num"><strong><em>r</em><sub>rb</sub>=0.905</strong></td><td class="num"><strong>Wilc 0.0313 / Sign 0.1094</strong></td></tr>
                <tr><td><strong>Sys C &gt; B (Equities, 5W/0L)</strong></td><td class="num"><strong><em>W</em>=15.0 (+2.50 pp)</strong></td><td class="num"><strong><em>r</em><sub>rb</sub>=1.000</strong></td><td class="num"><strong>Wilc &amp; Sign 0.0313</strong></td></tr>
                <tr><td><strong>Claim McNemar B vs. C (519)</strong></td><td class="num"><strong>10 C-win / 1 B-win</strong></td><td class="num"><strong><em>Q</em>=1,008.35</strong></td><td class="num"><strong>McNemar 0.0059</strong></td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>13</span></div>
  </section>

  <!-- SLIDE 14: CHAPTER 5 — ERROR TAXONOMY & GOVERNANCE -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Results: Claim Error Decomposition &amp; SEBI Governance</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f2}" alt="Figure 5.2" style="max-height:216pt;">
          <div class="fig-cap"><strong>Figure 5.2:</strong> Claim-level error breakdown across 519 auditable claims (left) and revised explicit/strict provenance &amp; non-advice disclaimer compliance across 140 assets (right, Table&nbsp;5.3).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:5.5pt;">
          <div class="up-box-accent tight-box">
            <h3>System A: Parametric Fabrication &amp; Asset Split</h3>
            <p>Across 519 claims, System&nbsp;A emitted <strong>332 Value Hallucinations</strong> (63.97%) and <strong>182 Abstentions</strong> (35.07%; 1 scale shift; 64.93% Completeness). Equity invention (324H/71A) diverged sharply from AMFI refusal (8H/111A; Fisher's <em>p</em>&nbsp;=&nbsp;5.88&times;10<sup>&minus;53</sup>).</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>System B: Scale Shifts &amp; Prompt Baseline Scope</h3>
            <p>Vector RAG drove invention to zero (100.0% Completeness) yet incurred <strong>10 Scale-Shift errors</strong> (1.93%). With citation regex fixed to reject casual code echoes, both A and B record <strong>0.00%</strong> explicit feed &amp; <strong>0.00%</strong> disclaimer rates (neither requested in prompt).</p>
          </div>
          <div class="up-box tight-box">
            <h3>System C: Verification &amp; Attribution Breakdown</h3>
            <p>Verified <strong>518/519 claims</strong> (99.81%), reached <strong>97.86%</strong> explicit attribution (137/140; omitted on <code>ETERNAL</code>, <code>PNB</code>, <code>TCS</code>), <strong>57.86%</strong> strict <code>[Source:...]</code> tags, and <strong>98.57%</strong> disclaimers (138/140). Cochran <em>Q</em>=1,008.35; Fisher B vs.&nbsp;C <em>p</em>=0.0113.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>14</span></div>
  </section>

  <!-- SLIDE 15: CHAPTER 5 — METRIC MATRIX & NEGATIVE CAGR RECOVERY (DISTINCTION FIGURE 5.6) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Results: Metric-Wise Audit &amp; Unary Minus Recovery (Fig. 5.6)</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f56}" alt="Figure 5.6" style="max-height:224pt;">
          <div class="fig-cap"><strong>Figure 5.6:</strong> Metric-wise verification heatmap across 7 indicators &amp; 519 claims (Panel&nbsp;A, Table&nbsp;5.4) paired with Pass-2 recovery and prompt-isolator resolution of all 10 negative 1-Year CAGR drops (Panel&nbsp;B).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:6pt;">
          <div class="up-box-accent tight-box">
            <h3>Asymmetric Metric Failures (Table 5.4)</h3>
            <p>System&nbsp;A invented <strong>90/100</strong> Revenue and <strong>90/100</strong> PAT entries yet abstained on <strong>40/40</strong> 1Y CAGRs. System&nbsp;B hit <strong>95/100</strong> on Revenue &amp; PAT (5 scale shifts each) and 100% elsewhere.</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>10 Negative-CAGR Prompt Regressions</h3>
            <p>Pass-1 dropped signs in 10/18 loss funds: <strong>6/10 minus drops</strong> (<code>150902</code>: &minus;1.27% &rarr; 1.27%) and <strong>4/10 integer-complement arithmetic slips</strong> (1&minus;|x|: <code>147666</code> &minus;0.67 &rarr; +0.33). Meanwhile System&nbsp;B emitted 40/40 cleanly.</p>
          </div>
          <div class="up-box tight-box">
            <h3>Pass-1 Isolator + Pass-2 Restoration</h3>
            <p>Isolating those 10 funds proves System&nbsp;C's uncalibrated Pass-1 prompt introduced the drops: explicit <code>'-'</code> retention yields <strong>10/10 (100%) on Pass&nbsp;1</strong>, while Pass-2 caught all 10 (91.67% &rarr; 100.0%).</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>15</span></div>
  </section>

  <!-- SLIDE 16: CHAPTER 5 — ABLATION, SENSITIVITY & DISTRACTOR CONTROLS -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Results: Open-Corpus Retrieval &amp; Distractor Controls (Tables 5.5–5.6)</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f3}" alt="Figure 5.3" style="max-height:220pt;">
          <div class="fig-cap"><strong>Figure 5.3:</strong> Open-corpus unfiltered retrieval comparison across 140 assets (left) paired with Objective&nbsp;4 distractor &amp; padded control FFS scores across 10-equity cohorts (right, Table&nbsp;5.5).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:7pt;">
          <div class="up-box-slate tight-box">
            <h3>Unfiltered Retrieval &amp; Sensitivity (<em>N</em> = 140)</h3>
            <ul>
              <li>Dense Vector missed 11/140 (92.14%; 8 in persisted store = 94.29%); Okapi BM25 scored 98.57% (2 misses).</li>
              <li>Hybrid RRF + Boost held <strong>100.0% R@1</strong> across weights <code>w=0.002..0.050</code> and improved stripped noisy queries from 90.0% Dense to <strong>97.86% R@1</strong> (100% R@3).</li>
            </ul>
          </div>
          <div class="up-box-accent tight-box">
            <h3>Distractor &amp; Padded Clean Controls (Tables 5.5–5.6)</h3>
            <p>With unrelated (+5 cyclic) distractors matched in token length, Prompt-A fell <strong>5.00% &rarr; 0.00%</strong> and leaked wrong firms (<code>ADANIENT</code> copied <code>M&amp;M</code> D/E 1.57; <code>HDFCBANK</code> copied <code>TCS</code> 71.77%). Note the selected B cohort (<code>75.00%</code>) included all five B-failure firms vs.&nbsp;95% population; under unrelated padding beside true evidence (<code>Padded Clean+PNB Control</code>), model accuracy held <strong>90.00%</strong> vs.&nbsp;System&nbsp;C <strong>100.00%</strong>.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>16</span></div>
  </section>

  <!-- SLIDE 17: CHAPTER 5 — FACTORIAL ABLATION, HOLDOUT & TOLERANCE SWEEP (FIG 5.7) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Results: Factorial Ablation, Unseen Holdout (N=35) &amp; Tolerance (Fig. 5.7)</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f57}" alt="Figure 5.7" style="max-height:216pt;">
          <div class="fig-cap"><strong>Figure 5.7:</strong> Controlled 15-equity factorial ablation isolating format vs.&nbsp;top normalized anchors (Panel&nbsp;A, Table&nbsp;5.10) &amp; unseen 35-asset NIFTY Midcap 150/AMFI holdout inside a 175-doc store (Panel&nbsp;B, Table&nbsp;5.11).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:5pt;">
          <div class="up-box-accent tight-box">
            <h3>Factorial Isolation (<em>N</em>=15, Table 5.10)</h3>
            <p>Stripping <code>.0</code>, Western commas, or 2-2-3 commas inside dense tables rescued <strong>0/5</strong> mega-caps (<strong>50.0%</strong>), whereas placing bare floats inside top <code>[NORMALIZED ANCHORS]</code> rescued <strong>5/5 (100.0%)</strong>. Deterministic template = 100% (0.0&nbsp;s).</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Unseen Holdout (<em>N</em>=35 in 175-Doc Store, Table 5.11)</h3>
            <p>Zero-retuning Hybrid RRF = <strong>100.0% R@1</strong> vs.&nbsp;Dense <strong>94.29%</strong> (missed <code>GODREJIND</code>, <code>UPL</code>). <code>c_two_pass_full</code> scored <strong>100.0% FFS, 100% explicit cite, 100% discl</strong> vs.&nbsp;Dense <strong>94.29%</strong> &amp; Fair Hybrid Western <strong>99.05%</strong> (100% prose truth; 82.86% discl; Wilcoxon <em>p</em>=0.25/0.50).</p>
          </div>
          <div class="up-box tight-box">
            <table class="up-tbl compact-tbl">
              <caption>Table 5.8: Tolerance Sweep (&epsilon; = &plusmn;0.1%–2.0%, N=140)</caption>
              <thead><tr><th>Tolerance (&epsilon;)</th><th class="num">Sys A</th><th class="num">Sys B</th><th class="num">Sys C</th></tr></thead>
              <tbody>
                <tr><td>&plusmn;0.1% / <strong>&plusmn;0.5%</strong></td><td class="num">0.36% / <strong>0.71%</strong></td><td class="num">98.21% (509)</td><td class="num">99.76% (518)</td></tr>
                <tr><td>&plusmn;1.0% / &plusmn;2.0%</td><td class="num">1.25% / 1.61%</td><td class="num">98.21% (509)</td><td class="num">100.00% (519)</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>17</span></div>
  </section>

  <!-- SLIDE 18: CHAPTER 5 — PASS-2 VERIFY-REGENERATE & EDGE COMPUTE ECONOMICS -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Results: Pass-2 Trigger Breakdown &amp; Measured Edge Memory</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f55}" alt="Figure 5.5" style="max-height:218pt;">
          <div class="fig-cap"><strong>Figure 5.5:</strong> Pass-1 to Pass-2 Verify-Regenerate completion across 11 numeric misses plus 140-query audit (left) and 8&nbsp;GB Apple&nbsp;M1 wall-clock latency distribution across cohorts (right).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:6pt;">
          <div class="up-box-accent tight-box">
            <h3>140-Query Pass-2 Trigger Split (Table 5.9)</h3>
            <ul>
              <li><strong>4 Single-Pass Clean (2.9%):</strong> <code>ETERNAL</code>, <code>PNB</code>, <code>TCS</code>, and fund <code>151160</code> passed Pass-1 intact.</li>
              <li><strong>11 Numeric Rescues (7.9%):</strong> <code>IDEA</code> (0.75 &rarr; 1.00) plus 10 Pass-1 negative-CAGR regressions (0.6667 &rarr; 1.00; prompt-fixable on Pass&nbsp;1).</li>
              <li><strong>125 Boilerplate Only (89.3%):</strong> Fired purely for missing suffixes (80 Eq cites + 16 Eq discl + 29 MF); deterministic suffixes cut Pass-2 ~90%.</li>
            </ul>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Measured 8 GB Edge Memory &amp; Latency</h3>
            <p>Peak RSS telemetry confirms <strong>2,643.55 MB (~2.58 GB)</strong> total resident RAM (<code>llama-server</code> 2.34&nbsp;GB + Python 238&nbsp;MB). Median latency is <strong>11.77&nbsp;s</strong> (mean 12.38 &plusmn; 2.74&nbsp;s; 1,008.6 mean tokens); corrupted-chunk probe hits 100% vs.&nbsp;chunk, 75% vs.&nbsp;GT (copy-bounded, expected for extractive verification).</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>18</span></div>
  </section>

  <!-- SLIDE 19: CHAPTER 5 — VERBATIM CASE EVIDENCE, EXTRACTOR AUDIT & DISCUSSION -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 5</span><h2>Discussions: Verbatim Trace, 105-Output Audit &amp; Boundaries</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="up-box-slate">
        <h3>Verbatim Case: Reliance Industries Ltd. (<code>RELIANCE</code> Truth: Rev ₹11,99,033 Cr | PAT ₹95,625 Cr | D/E 0.43 | Prom 50.44%)</h3>
        <div class="quote-box"><strong>System A (FFS 0.25):</strong> &ldquo;As of December 2023, Reliance Industries Ltd. reported a two-year trailing (TTM) revenue of ₹5,93,111 Crore and a TTM net profit of ₹1,23,111 Crore... debt-to-equity ratio is around 0.43 ... promoter holding of around 58.2%.&rdquo; <em>(Fabricated Rev, PAT &amp; Prom)</em></div>
        <div class="quote-box"><strong>System B (FFS 0.50):</strong> &ldquo;Reliance Industries Ltd. (RELIANCE) reported a Total Trailing Twelve Months (TTM) Revenue of ₹1199.33 Crore and a TTM Net Profit of ₹95.62 Crore. The company's Debt-to-Equity ratio stands at 0.43 ... Promoter Holding percentage is 50.44%.&rdquo; <em>(1,000&times; Table Scale Collapse)</em></div>
        <div class="quote-box" style="border-left:3pt solid #f5333f"><strong>System C (FFS 1.00):</strong> &ldquo;Reliance Industries Ltd. has reported ... TTM Revenue of INR 11,99,033 Crore, TTM Net Profit of INR 95,625 Crore, Debt-to-Equity ratio of 0.43, and Promoter Holding of 50.44%. ... market capitalization stands at INR 18,57,173 Crore [verified extra claim]. [Source: Screener.in/NSE (Consolidated), Sep 2026...]. Informational summary only; not personalized investment advice.&rdquo;</div>
      </div>
      <div class="cols-3">
        <div class="up-box tight-box">
          <h3>105-Output Extractor Audit</h3>
          <p>Manual audit across <strong>387 target slots</strong> yields <strong>100.0% binary PASS/FAIL agreement</strong> (zero false positives; 3 System&nbsp;A year/scalar glitches). Flagged 20 C / 2 B unscored extras (verified verbatim in chunks) plus sole retrieval swap <code>150677 &rarr; 151727</code>.</p>
        </div>
        <div class="up-box tight-box">
          <h3>Null-Slot &amp; Discl. Limits</h3>
          <p><code>IDEA</code> sets <code>D/E: null</code> (|<em>G</em>|=3), allowing fabricated prose ratios (A: 0.63, B: 0.0, C: 25.64%) without FFS penalty. Two equities (<code>ADANIENT</code>, <code>ADANIPOWER</code>) dropped disclaimers (98.57%). Slot fidelity is not an investor readability test.</p>
        </div>
        <div class="up-box tight-box">
          <h3>Context in Prior Literature</h3>
          <p>Refines <em>FinanceBench</em> (Islam et&nbsp;al., 2023), <em>FAITH</em> (Zhang et&nbsp;al., 2025), Singh &amp; Strouse (2024): structured anchor headers fix layout shifts, while Pass-2 aligns closer to chunk-grounded <em>Self-Refine</em> (Madaan et&nbsp;al., 2023) than web-fallback <em>CRAG</em> (Yan et&nbsp;al., 2024).</p>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>19</span></div>
  </section>

  <!-- SLIDE 20: CHAPTER 6 — CONCLUSIONS (ZERO CITATIONS PER THESIS & GUIDE) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Chapter 6</span><h2>Conclusions, Deployment Checklist &amp; Future Work</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="up-box tight-box">
        <table class="up-tbl compact-tbl">
          <caption>Table 6.1: Closure Matrix Across Research Questions (RQ1–RQ5) and Unseen Holdout</caption>
          <thead><tr><th style="width:18%">Question / Prediction</th><th>Implemented Control</th><th>Observed Result</th><th>Final Research Conclusion</th></tr></thead>
          <tbody>
            <tr><td><strong>RQ1 &amp; Pred 1</strong> (Hallucinations)</td><td>140-asset corpus + non-guessing prompt</td><td>Sys&nbsp;A: 0.71% (332H, 182A) &rarr; B: 98.21%, C: 99.76%</td><td>Confirmed: retrieval suppresses fabrication (Cochran <em>Q</em>=1,008.35, <em>p</em>=1.09&times;10<sup>&minus;219</sup>).</td></tr>
            <tr><td><strong>RQ2 &amp; Pred 2</strong> (Component isolation)</td><td>Hybrid RRF + top anchors + Pass-2 + Ablations</td><td>Exploratory 140: Wilc <em>p</em>=0.0313 / Sign 0.1094 / McNemar 0.0059; Holdout 35: 100%</td><td>Nuanced Confirmation: top anchor header fixes mega-caps (5/5 vs.&nbsp;0/5 commas-only); RRF fixes unseen collisions.</td></tr>
            <tr><td><strong>RQ3 &amp; Pred 3</strong> (Eq vs.&nbsp;MF)</td><td>4-slot equities vs.&nbsp;3-slot AMFI series</td><td>Sys&nbsp;A Eq 324H/71A vs.&nbsp;MF 8H/111A (<em>p</em>=5.88&times;10<sup>&minus;53</sup>)</td><td>Confirmed &amp; Refined: Sys&nbsp;C leads equities (100% vs.&nbsp;97.5%) and trails slightly on MF (99.17% vs.&nbsp;100%).</td></tr>
            <tr><td><strong>RQ4</strong> (Residual failures)</td><td>105-output audit + negative-CAGR isolator</td><td>1 swap (<code>150677</code>), 2 discl drops, 3 missing cites, <code>IDEA</code> null leaks</td><td>Isolated: Pass-1 explicit minus prevents 10/10 drops; deterministic tags cut ~90% Pass-2 calls.</td></tr>
            <tr><td><strong>RQ5</strong> (Token length)</td><td>Matched distractors &amp; Padded Clean+PNB</td><td>Distractor A: 0.0% vs.&nbsp;Padded Clean: 90.0% vs.&nbsp;Sys&nbsp;C: 100.0%</td><td>Confirmed: model accuracy relies on entity-matched text inside ~2.58&nbsp;GB local RAM.</td></tr>
          </tbody>
        </table>
      </div>
      <div class="cols-2">
        <div class="up-box-accent tight-box">
          <h3>4 Knowledge Contributions &amp; Operational Controls</h3>
          <ul>
            <li>140+35 verified Indian corpus preserving genuine <code>null</code> slots + 387-slot audit.</li>
            <li>Factorial separation of top normalized anchor blocks (5/5) from commas-only (0/5) inside dense tables.</li>
            <li>Open-corpus Hybrid RRF (100% Holdout R@1) + chunk-local verify loop inside ~2.58&nbsp;GB RSS.</li>
            <li><strong>Deployment Controls:</strong> Check header IDs pre-Pass-1, move static tags/disclaimers outside the LLM (~90% latency drop), audit <code>null</code> &amp; extra slots, and enforce explicit <code>'-'</code> retention.</li>
          </ul>
        </div>
        <div class="up-box-slate tight-box">
          <h3>Five Prioritized Future Recommendations</h3>
          <ul>
            <li><strong>1. Identifier Guard &amp; Cross-Encoder:</strong> Reject Pass-1 chunks whose header codes mismatch user target tickers/ISINs.</li>
            <li><strong>2. Deterministic Suffix &amp; Sign Harness:</strong> Emit static citations outside generation and enforce explicit minus rules natively on Pass&nbsp;1.</li>
            <li><strong>3. Null-Slot &amp; Precision Auditing:</strong> Assert zero numerical emission on declared <code>null</code> fields (<code>IDEA</code> D/E) and verify unscored extra claims.</li>
            <li><strong>4. Automated XBRL &amp; AMC PDF Ingestion:</strong> Parse live NSE XBRL filings and monthly AMC factsheets cleanly.</li>
            <li><strong>5. Controlled Investor Usability &amp; 7B–8B Tests:</strong> Run human readability studies alongside 7B–8B bilingual briefings.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>20</span></div>
  </section>

  <!-- SLIDE 21: REFERENCES PART 1 — CITED ACADEMIC & REGULATORY SOURCES (CLICKABLE URLS) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">References 1/2</span><h2>Cited Academic Literature, Software &amp; Regulatory Sources</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box ref-list">
          <h3>Academic Literature &amp; Benchmarks (A–M)</h3>
          <p>Asai, A. et&nbsp;al. (2024) &lsquo;Self-RAG&rsquo;, <em>ICLR 2024</em>. <a class="ppt-link" href="https://arxiv.org/abs/2310.11511">arXiv:2310.11511</a> &bull; Chen, J. et&nbsp;al. (2024) &lsquo;BGE-M3&rsquo;, <em>ACL Findings</em>. <a class="ppt-link" href="https://aclanthology.org/2024.findings-acl.137/">ACL 2024</a></p>
          <p>Chen, Z. et&nbsp;al. (2021) &lsquo;FinQA&rsquo;, <em>EMNLP</em>. <a class="ppt-link" href="https://arxiv.org/abs/2109.00122">arXiv:2109.00122</a> &bull; Chen, Z. et&nbsp;al. (2022) &lsquo;ConvFinQA&rsquo;, <em>EMNLP</em>. <a class="ppt-link" href="https://aclanthology.org/2022.emnlp-main.421/">ACL 2022</a></p>
          <p>Chroma (2024) <em>Chroma Vector Store</em>. <a class="ppt-link" href="https://github.com/chroma-core/chroma">github.com/chroma-core/chroma</a></p>
          <p>Cormack, G.V. et&nbsp;al. (2009) &lsquo;RRF&rsquo;, <em>SIGIR</em>. <a class="ppt-link" href="https://doi.org/10.1145/1571941.1572114">DOI:1572114</a> &bull; Es, S. et&nbsp;al. (2024) &lsquo;RAGAS&rsquo;, <em>EACL</em>. <a class="ppt-link" href="https://arxiv.org/abs/2309.15217">arXiv:2309.15217</a></p>
          <p>Formal, T. et&nbsp;al. (2021) &lsquo;SPLADE&rsquo;, <em>SIGIR</em>. <a class="ppt-link" href="https://doi.org/10.1145/3404835.3463098">DOI:3463098</a> &bull; Gao, T. et&nbsp;al. (2023) &lsquo;ALCE&rsquo;, <em>EMNLP</em>. <a class="ppt-link" href="https://aclanthology.org/2023.emnlp-main.398/">ACL 2023</a></p>
          <p>Gao, Y. et&nbsp;al. (2024) &lsquo;RAG survey&rsquo;, <em>arXiv</em>. <a class="ppt-link" href="https://arxiv.org/abs/2312.10997">arXiv:2312.10997</a> &bull; Honovich, O. et&nbsp;al. (2022) &lsquo;TRUE&rsquo;. <a class="ppt-link" href="https://aclanthology.org/2022.naacl-main.287/">NAACL 2022</a></p>
          <p>Huang, L. et&nbsp;al. (2025) &lsquo;Hallucination survey&rsquo;, <em>ACM TOIS</em>. <a class="ppt-link" href="https://doi.org/10.1145/3703155">DOI:3703155</a> &bull; Islam, P. et&nbsp;al. (2023) &lsquo;FinanceBench&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2311.11944">arXiv:2311.11944</a></p>
          <p>Ji, L. et&nbsp;al. (2025) &lsquo;PHANTOM&rsquo;, <em>NeurIPS</em>. <a class="ppt-link" href="https://openreview.net/forum?id=5YQAo0S3Hm">OpenReview</a> &bull; Ji, Z. et&nbsp;al. (2023) &lsquo;NLG Hallucination&rsquo;. <a class="ppt-link" href="https://doi.org/10.1145/3571730">DOI:3571730</a></p>
          <p>Karpukhin, V. et&nbsp;al. (2020) &lsquo;DPR&rsquo;. <a class="ppt-link" href="https://aclanthology.org/2020.emnlp-main.550/">EMNLP 2020</a> &bull; Lewis, P. et&nbsp;al. (2020) &lsquo;RAG&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2005.11401">arXiv:2005.11401</a></p>
          <p>Luan, Y. et&nbsp;al. (2021) &lsquo;Dual encoders&rsquo;, <em>TACL</em>. <a class="ppt-link" href="https://aclanthology.org/2021.tacl-1.20/">TACL 2021</a> &bull; Madaan, A. et&nbsp;al. (2023) &lsquo;Self-Refine&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2303.17651">arXiv:2303.17651</a></p>
          <p>Manakul, P. et&nbsp;al. (2023) &lsquo;SelfCheckGPT&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2303.08896">arXiv:2303.08896</a> &bull; Meta AI (2024) <em>Llama 3.2</em>. <a class="ppt-link" href="https://ai.meta.com/blog/llama-3-2-connect-2024-vision-edge-mobile-devices/">Meta AI Blog</a></p>
          <p>Min, S. et&nbsp;al. (2023) &lsquo;FActScore&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2305.14251">arXiv:2305.14251</a> &bull; Mishra, A. et&nbsp;al. (2024) &lsquo;FAVA&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2401.06855">arXiv:2401.06855</a></p>
        </div>
        <div class="up-box ref-list">
          <h3>Literature, Tooling &amp; Indian Regulators (N–Z)</h3>
          <p>Nogueira, R. et&nbsp;al. (2021) &lsquo;Arithmetic limitations&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2102.13019">arXiv:2102.13019</a> &bull; Ollama (2024) <a class="ppt-link" href="https://github.com/ollama/ollama">github.com/ollama/ollama</a></p>
          <p>OpenAI (2023) <em>tiktoken BPE</em>. <a class="ppt-link" href="https://github.com/openai/tiktoken">github.com/openai/tiktoken</a> &bull; RBI (2025) <em>FREE-AI Report</em>. <a class="ppt-link" href="https://www.rbi.org.in/">rbi.org.in</a></p>
          <p>Robertson, S. &amp; Zaragoza, H. (2009) &lsquo;BM25&rsquo;, <em>FnTIR</em>. <a class="ppt-link" href="https://doi.org/10.1561/1500000019">DOI:1500000019</a></p>
          <p>SEBI (2013) <em>Investment Advisers Regs</em>. <a class="ppt-link" href="https://www.sebi.gov.in/legal/regulations.html">sebi.gov.in/regulations</a> &bull; SEBI (2015) <em>LODR</em>. <a class="ppt-link" href="https://www.sebi.gov.in/legal/regulations/nov-2015/sebi-listing-obligations-and-disclosure-requirements-regulations-2015_36529.html">sebi.gov.in/lodr</a></p>
          <p>SEBI (2025) <em>AI/ML Consultation</em>. <a class="ppt-link" href="https://www.sebi.gov.in/sebiweb/publiccommentv2/PublicCommentAction.do?doPublicComments=yes">sebi.gov.in/publiccomment</a> &bull; Shinn, N. et&nbsp;al. (2023) &lsquo;Reflexion&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2303.11366">arXiv:2303.11366</a></p>
          <p>Singh, A.K. &amp; Strouse, D. (2024) &lsquo;Tokenization counts&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2402.14903">arXiv:2402.14903</a></p>
          <p>Spithourakis, G. &amp; Riedel, S. (2018) &lsquo;Numeracy in LMs&rsquo;, <em>ACL</em>. <a class="ppt-link" href="https://aclanthology.org/P18-1196/">ACL 2018</a></p>
          <p>Virtanen, P. et&nbsp;al. (2020) &lsquo;SciPy 1.0&rsquo;, <em>Nature Methods</em>. <a class="ppt-link" href="https://doi.org/10.1038/s41592-019-0686-2">DOI:s41592-019-0686-2</a></p>
          <p>Wallace, E. et&nbsp;al. (2019) &lsquo;NLP numeracy&rsquo;, <em>EMNLP</em>. <a class="ppt-link" href="https://aclanthology.org/D19-1534/">ACL 2019</a> &bull; Wilcoxon, F. (1945) <a class="ppt-link" href="https://doi.org/10.2307/3001968">DOI:3001968</a></p>
          <p>Willard, B.T. &amp; Louf, R. (2023) &lsquo;Outlines FSM&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2307.09702">arXiv:2307.09702</a> &bull; Wu, S. et&nbsp;al. (2023) &lsquo;BloombergGPT&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2303.17564">arXiv:2303.17564</a></p>
          <p>Yan, S.-Q. et&nbsp;al. (2024) &lsquo;CRAG&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2401.15884">arXiv:2401.15884</a> &bull; Zhang, Y. et&nbsp;al. (2025) &lsquo;FAITH&rsquo;. <a class="ppt-link" href="https://dl.acm.org/doi/10.1145/3677052.3698684">ACM WebConf</a></p>
          <p>Zheng, L. et&nbsp;al. (2023) &lsquo;LLM-as-a-Judge&rsquo;. <a class="ppt-link" href="https://arxiv.org/abs/2306.05685">arXiv:2306.05685</a> &bull; Zhu, F. et&nbsp;al. (2021) &lsquo;TAT-QA&rsquo;, <em>ACL</em>. <a class="ppt-link" href="https://aclanthology.org/2021.acl-long.254/">ACL 2021</a></p>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>21</span></div>
  </section>

  <!-- SLIDE 22: REFERENCES PART 2 — PRIMARY DATA FEEDS, BENCHMARK DATASETS & REPOSITORY LINKS -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">References 2/2</span><h2>Primary Data Portals, Benchmark Datasets &amp; Repository Links</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box-slate tight-box">
          <h3>Primary Market Portals &amp; External Benchmarks</h3>
          <ul>
            <li><strong>NSE India (2026) Corporate Filings:</strong> <a class="ppt-link" href="https://www.nseindia.com/companies-listing/corporate-filings-financial-results">nseindia.com/.../corporate-filings-financial-results</a></li>
            <li><strong>NSE India (2024) Demat Growth:</strong> <a class="ppt-link" href="https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf">nseindia.com/.../Monthly_Investor.pdf</a></li>
            <li><strong>Screener.in (2026) NIFTY 100 &amp; Midcap Statements:</strong> <a class="ppt-link" href="https://www.screener.in/">https://www.screener.in/</a></li>
            <li><strong>AMFI (2026) Scheme NAV Portal:</strong> <a class="ppt-link" href="https://www.amfiindia.com/net-asset-value">https://www.amfiindia.com/net-asset-value</a></li>
            <li><strong>MFapi.in (2026) AMFI Historical JSON API:</strong> <a class="ppt-link" href="https://api.mfapi.in/">https://api.mfapi.in/</a></li>
            <li><strong>Rao, R. (2021) NIFTY 50 Kaggle Dataset:</strong> <a class="ppt-link" href="https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data">kaggle.com/datasets/rohanrao/nifty50-stock-market-data</a></li>
            <li><strong>PHANTOM Benchmark (Ji et&nbsp;al., 2025):</strong> <a class="ppt-link" href="https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection">huggingface.co/datasets/seyled/Phantom_Hallucination_Detection</a></li>
          </ul>
        </div>
        <div class="up-box-accent tight-box">
          <h3>Study Codebase &amp; Published Datasets (Branch <code>main</code>)</h3>
          <ul>
            <li><strong>Public Code Repository:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance">github.com/Imkatyayan/thesis-rag-finance</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">data/processed</a></li>
            <li><strong>Benchmark Ground Truth &amp; 3-System Outputs (140 / 519):</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_verified.json">nifty100_verified.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/amfi_funds_verified.json">amfi_funds_verified.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_llm_eval.json">nifty100_llm_eval.json</a></li>
            <li><strong>Retrieval, Sensitivity &amp; Distractor Control:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_benchmark.json">retrieval_benchmark.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_sensitivity.json">retrieval_sensitivity.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/context_control_eval.json">context_control_eval.json</a></li>
            <li><strong>Ablations, 387-Slot Audit &amp; 35-Asset Holdout:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/ablation_eval.json">ablation_eval.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/extractor_audit.json">extractor_audit.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/midcap_holdout_verified.json">midcap_holdout_verified.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/holdout_eval.json">holdout_eval.json</a></li>
            <li><strong>Core Code &amp; Diagnostics:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/rag_system.py">rag_system.py</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/evaluation.py">evaluation.py</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_factorial_and_diagnostics.py">run_factorial_and_diagnostics.py</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/notebooks/run_holdout_eval.py">run_holdout_eval.py</a></li>
            <li><strong>Interactive Comparison Dashboard:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/docs/comparison_dashboard.html">docs/comparison_dashboard.html</a></li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>07-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29 &nbsp;|&nbsp; All thesis bibliography &amp; dataset URLs verified (Accessed: 6 Dec 2026)</span><span>22</span></div>
  </section>

  <!-- SLIDE 23: OFFICIAL UPGRAD CLOSING THANK YOU SLIDE -->
  <section class="slide thank-slide">
    <div class="thank-top">
      <img src="{logo_red_only}" alt="upGrad">
    </div>
    <div class="thank-center">
      <h1>Thank You !</h1>
      <div class="thank-info">
        <strong>Prakhar Katyayan</strong> &nbsp;&bull;&nbsp; MSc Thesis Defense (upGrad Cohort C29 / LJMU) &nbsp;&bull;&nbsp; Supervisor: <strong>Shubham K Gupta</strong><br>
        <strong>Code Repository:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance">https://github.com/Imkatyayan/thesis-rag-finance</a><br>
        <strong>Verified Dataset Directory:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed</a>
      </div>
    </div>
    <div class="cover-foot"><span>07-12-2026</span><span>23</span></div>
  </section>

</body>
</html>"""


def render_pdf(html_name: str, pdf_name: str, content: str, bypass: bool = False) -> None:
    html_path = os.path.join(HTML_DIR, html_name)
    pdf_path = os.path.join(BASE_DIR, pdf_name)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(content)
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
    print("Rendered:", pdf_path, os.path.getsize(pdf_path), "bytes")


if __name__ == "__main__":
    render_pdf("03_supervisor.html", "03_Supervisor_Email_Acknowledgement_Template.pdf", build_supervisor_html())
    render_pdf("04_ai_use.html", "04_AI_Use_Declaration.pdf", build_ai_use_html())
    render_pdf("05_presentation.html", "05_Final_Presentation.pdf", build_presentation_html())
    render_pdf("06_external_links.html", "06_External_Links_Document.pdf", build_external_links_html())
