"""Build the streamlined 18-slide Video Presentation PDF (`05b_Video_Presentation.pdf`)
sized cleanly for a 15-20 minute recorded defense (face visible throughout), plus an
editable Word link-upload template (`07_Video_Recording_Link_Template.docx`) per the
submission guidelines (>50 MB video fallback).
"""

import base64
import os
import subprocess
import zipfile
from lxml import etree

BASE_DIR = "/Users/prakharkatyayan/Desktop/thesis-rag-finance/docs/submission"
HTML_DIR = os.path.join(BASE_DIR, "html")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(HTML_DIR, exist_ok=True)


def b64_img(filename: str) -> str:
    path = os.path.join(FIG_DIR, filename)
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def build_video_presentation_html() -> str:
    f41 = b64_img("fig4_1_corpus_composition.png")
    f31 = b64_img("fig3_1_architecture_pipeline.png")
    f51 = b64_img("fig1_three_system_ffs.png")
    f52 = b64_img("fig2_error_taxonomy.png")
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

/* ---- SLIDE 1: OFFICIAL UPGRAD COVER ---- */
.cover-slide {
    background: #ffffff;
    justify-content: space-between;
    padding: 0;
}
.cover-top { position: relative; height: 110pt; width: 100%; }
.cover-logo { position: absolute; left: 38pt; top: 28pt; width: 142pt; height: auto; }
.cover-badge { position: absolute; right: 20pt; top: 0; width: 92pt; height: auto; }
.cover-center { padding: 0 50pt; text-align: center; margin-top: -10pt; }
.cover-center h1 {
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 21pt;
    line-height: 1.24;
    font-weight: 700;
    color: #000000;
    margin: 0 0 10pt 0;
}
.cover-sub {
    font-size: 11.2pt;
    line-height: 1.42;
    color: #374151;
    max-width: 580pt;
    margin: 0 auto 13pt auto;
    text-align: center;
}
.cover-by { font-size: 13pt; font-weight: 700; color: #000000; margin-bottom: 10pt; }
.cover-meta-box {
    display: inline-grid;
    grid-template-columns: repeat(3, auto);
    gap: 18pt;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-top: 2.5pt solid #f5333f;
    border-radius: 5pt;
    padding: 8pt 16pt;
    font-size: 9pt;
    line-height: 1.42;
    text-align: left;
    color: #1f2937;
}
.cover-foot {
    padding: 0 42pt 16pt 42pt;
    display: flex;
    justify-content: space-between;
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
    font-size: 26pt;
    font-weight: 400;
    color: #ffffff;
    margin: 0;
}
.agenda-logo { width: 66pt; height: auto; margin-top: -4pt; }
.agenda-body { padding: 0 24pt; display: flex; flex-direction: column; gap: 14pt; }
.chevron-row { display: flex; justify-content: center; align-items: center; gap: 4pt; }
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
.node-inner .n-title { font-size: 9pt; font-weight: 700; line-height: 1.2; }
.node-inner .n-sub { font-size: 7.8pt; color: #374151; margin-top: 3pt; }
.node-arrow { color: #3d4e63; font-size: 13pt; font-weight: 800; margin: 0 -2pt; }
.agenda-rubric-bar {
    background: rgba(255,255,255,0.95);
    color: #111827;
    border-radius: 6pt;
    padding: 8pt 14pt;
    font-size: 8.8pt;
    line-height: 1.42;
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
    height: 46pt;
    width: 100%;
    background: #f5333f;
    padding: 0 26pt 0 28pt;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-shrink: 0;
}
.up-banner-left { display: flex; align-items: center; gap: 9pt; min-width: 0; }
.ch-badge {
    background: rgba(255,255,255,0.2);
    border: 1px solid rgba(255,255,255,0.55);
    color: #ffffff;
    font-size: 7.6pt;
    font-weight: 700;
    padding: 2pt 6.5pt;
    border-radius: 3pt;
    letter-spacing: 0.3px;
    text-transform: uppercase;
    white-space: nowrap;
}
.up-banner h2 {
    margin: 0;
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 16pt;
    font-weight: 400;
    color: #ffffff;
    white-space: nowrap;
}
.up-banner-logo { width: 60pt; height: auto; flex-shrink: 0; }
.s-body {
    flex: 1;
    min-height: 0;
    padding: 10pt 30pt 5pt 30pt;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 8pt;
}
.s-body-tight { padding: 7pt 28pt 3pt 28pt; gap: 6pt; }
.up-foot {
    height: 22pt;
    padding: 0 42pt 7pt 42pt;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 8.5pt;
    color: #6b7280;
    flex-shrink: 0;
}

/* ---- VISUAL CARDS & GRIDS ---- */
.cols-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14pt; align-items: stretch; }
.cols-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12pt; align-items: stretch; }
.cols-wide-img { display: grid; grid-template-columns: 1.44fr 0.86fr; gap: 14pt; align-items: center; }

.up-box {
    background: #ffffff;
    border: 1.2pt solid #8c8c8c;
    border-radius: 6pt;
    padding: 9pt 12pt;
}
.up-box-accent {
    background: #f9fafb;
    border: 1.2pt solid #9ca3af;
    border-top: 3pt solid #f5333f;
    border-radius: 6pt;
    padding: 9pt 12pt;
}
.up-box-slate {
    background: #f9fafb;
    border: 1.2pt solid #9ca3af;
    border-top: 3pt solid #3d4e63;
    border-radius: 6pt;
    padding: 9pt 12pt;
}
.up-box h3, .up-box-accent h3, .up-box-slate h3 {
    margin: 0 0 5pt 0;
    font-family: "Tahoma", "Calibri", "Arial", sans-serif;
    font-size: 10.8pt;
    font-weight: 700;
    color: #111827;
}
p, li {
    font-size: 9.8pt;
    line-height: 1.38;
    margin: 2.5pt 0;
    text-align: left;
}
ul { margin: 3pt 0 3pt 14pt; padding: 0; }
li { margin-bottom: 3.5pt; }

.kpi-num { font-family: "Tahoma", "Calibri", sans-serif; font-size: 20pt; font-weight: 700; line-height: 1.05; margin: 1pt 0 3pt 0; }
.kpi-red { color: #e12633; }
.kpi-slate { color: #3d4e63; }

.hr-list { display: flex; flex-direction: column; width: 100%; border-top: 1px solid #9ca3af; }
.hr-row {
    border-bottom: 1px solid #9ca3af;
    padding: 6.5pt 4pt;
    font-size: 9.8pt;
    line-height: 1.36;
    text-align: left;
}

.fig-box {
    display: flex;
    flex-direction: column;
    align-items: center;
    background: #ffffff;
    border: 1.2pt solid #8c8c8c;
    border-radius: 6pt;
    padding: 5pt 8pt;
}
.fig-box img { max-width: 100%; max-height: 222pt; width: auto; height: auto; }
.fig-cap {
    margin-top: 4pt;
    font-size: 8.2pt;
    line-height: 1.3;
    color: #1f2937;
    text-align: left;
    width: 100%;
    border-top: 1px solid #d1d5db;
    padding-top: 3pt;
}

table.up-tbl { width: 100%; border-collapse: collapse; font-size: 8.7pt; line-height: 1.3; }
table.up-tbl caption {
    caption-side: top;
    text-align: left;
    font-family: "Tahoma", "Calibri", sans-serif;
    font-weight: 700;
    font-size: 9pt;
    color: #000000;
    margin-bottom: 4pt;
}
table.up-tbl thead th {
    background: #000000;
    color: #ffffff;
    font-weight: 700;
    padding: 4.5pt 6pt;
    border: 0.8pt solid #ffffff;
    text-align: left;
}
table.up-tbl tbody td {
    padding: 4.2pt 6pt;
    border: 0.8pt solid #ffffff;
    color: #111827;
    vertical-align: top;
    text-align: left;
}
table.up-tbl tbody tr:nth-child(odd) td { background: #e2e8f0; }
table.up-tbl tbody tr:nth-child(even) td { background: #f1f5f9; }
table.up-tbl th.num, table.up-tbl td.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }

.eq-pill {
    font-family: "Times New Roman", Times, serif;
    background: #f3f4f6;
    border: 1px solid #8c8c8c;
    border-left: 3pt solid #f5333f;
    border-radius: 4pt;
    padding: 6pt 10pt;
    margin: 4pt 0;
    font-size: 9.4pt;
    line-height: 1.4;
    color: #000000;
}

.quote-box {
    font-family: "Times New Roman", Times, serif;
    font-size: 8.9pt;
    line-height: 1.3;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 4pt;
    padding: 5pt 8pt;
    margin-top: 4pt;
    text-align: left;
}

.tight-box { padding: 7pt 10pt !important; }
.tight-box h3 { font-size: 10pt !important; margin-bottom: 3pt !important; }
.tight-box p, .tight-box li { font-size: 8.9pt !important; line-height: 1.29 !important; margin: 2pt 0 !important; }

code {
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    background: #e5e7eb;
    padding: 0.5pt 3pt;
    border-radius: 2.5pt;
    font-size: 8.4pt;
}

.thank-slide { background: #ffffff; justify-content: space-between; }
.thank-top { padding: 30pt 0 0 38pt; }
.thank-top img { width: 140pt; height: auto; }
.thank-center { text-align: center; padding: 0 48pt; margin-top: -12pt; }
.thank-center h1 {
    font-family: "Tahoma", "Calibri", sans-serif;
    font-size: 34pt;
    font-weight: 400;
    color: #f5333f;
    margin: 0 0 12pt 0;
}
.thank-info {
    display: inline-block;
    border: 1.2pt solid #8c8c8c;
    border-top: 3pt solid #f5333f;
    border-radius: 6pt;
    background: #f9fafb;
    padding: 11pt 22pt;
    font-size: 9.8pt;
    line-height: 1.58;
    color: #111827;
}
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Video Presentation Deck: Prakhar Katyayan</title>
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

  <!-- SLIDE 2: OFFICIAL UPGRAD AGENDA -->
  <section class="slide agenda-slide">
    <div class="agenda-top">
      <h2>Agenda</h2>
      <img class="agenda-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="agenda-body" style="margin: auto 0;">
      <div class="chevron-row">
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 1</div><div class="n-sub">Introduction &amp;<br>Background</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 1–2</div><div class="n-sub">Problem Statement<br>&amp; Objectives</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 2</div><div class="n-sub">Literature<br>Review</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 3</div><div class="n-sub">Research<br>Methodology</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapters 4–5</div><div class="n-sub">Analysis, Results<br>&amp; Discussions</div></div></div>
        <span class="node-arrow">&#9654;</span>
        <div class="node-wrap"><div class="node-inner"><div class="n-title">Chapter 6</div><div class="n-sub">Conclusions &amp;<br>References</div></div></div>
      </div>
    </div>
    <div class="agenda-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan</span><span>2</span></div>
  </section>

  <!-- SLIDE 3: INTRODUCTION & BACKGROUND -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Introduction</span><h2>Background: Indian Retail Finance &amp; Local Edge AI</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box-accent">
          <h3>Why Grounded Summaries Matter in India</h3>
          <div class="hr-list">
            <div class="hr-row"><strong>Retail Surge:</strong> Rapid growth in domestic demat accounts (NSE India, 2024) and monthly SIP flows (AMFI, 2026) increases retail reliance on quick financial briefings.</div>
            <div class="hr-row"><strong>Indian Scale &amp; Format:</strong> Corporate results report Revenue and Profit in <strong>INR Crore</strong> with 2-2-3 lakh separators (e.g.&nbsp;<code>11,99,033</code>).</div>
            <div class="hr-row"><strong>Local Privacy Ceiling:</strong> Retail devices require offline Small Language Models (<code>llama3.2:3b</code> inside <code>~2.58 GB</code> resident RAM) without leaking queries to cloud APIs.</div>
          </div>
        </div>
        <div class="up-box-slate">
          <h3>Regulatory &amp; Factual Mandates</h3>
          <div class="hr-list">
            <div class="hr-row"><strong>SEBI Disclosure Boundaries:</strong> SEBI (2013; 2015; 2025) separates factual informational summaries from unregistered investment advice.</div>
            <div class="hr-row"><strong>RBI FREE-AI Framework:</strong> RBI (2025) emphasizes verifiable provenance tags, accountability, and transparent error controls.</div>
            <div class="hr-row"><strong>Research Motivation:</strong> Most existing financial AI benchmarks focus only on U.S. USD filings using large cloud models, leaving Indian edge RAG untested.</div>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>3</span></div>
  </section>

  <!-- SLIDE 4: RESEARCH SCOPE & CORPUS (FIGURE 4.1) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Introduction</span><h2>Verified Multi-Asset Corpus &amp; Study Scope</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f41}" alt="Figure 4.1" style="max-height:224pt;">
          <div class="fig-cap"><strong>Figure 4.1:</strong> Industry composition of the 100 NIFTY 100 equities (left) and verifiable ground-truth slots across the 140 benchmark assets = 519 claims (right).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:7pt;">
          <div class="up-box-accent tight-box">
            <h3>Primary Benchmark (<em>N</em> = 140)</h3>
            <ul>
              <li><strong>100 NSE Equities:</strong> 50 NIFTY 50 + 50 Next 50 (TTM Rev, PAT, D/E, Prom %; 96 Consol., 4 Standalone).</li>
              <li><strong>40 AMFI Direct Funds:</strong> 31 Passive + 9 Active (NAV, 1Y/3Y CAGRs pinned to <code>2026-11-23</code>).</li>
            </ul>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Out-of-Sample Holdout (+35 Assets)</h3>
            <p>Disjoint <strong>25 NIFTY Midcap 150 equities + 10 unseen AMFI funds</strong> (<code>130</code> claims) tested inside a unified <code>175</code>-doc store.</p>
          </div>
          <div class="up-box tight-box">
            <h3>Strict Null &amp; Hardware Policy</h3>
            <p>Missing slots (<code>IDEA</code> D/E, AMFI TER) stay <code>null</code> without synthetic imputation; all inference runs on Apple M1 (<code>8 GB</code> RAM).</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>4</span></div>
  </section>

  <!-- SLIDE 5: PROBLEM STATEMENT -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Problem Statement</span><h2>Why Unmodified Local 3B Models Fail Financial Summaries</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-3">
        <div class="up-box-accent">
          <div class="kpi-num kpi-red">0.71% FFS</div>
          <h3>1. Parametric Fabrication</h3>
          <ul>
            <li>Without retrieval, quantized <code>llama3.2:3b</code> cannot reliably know post-2023 filings.</li>
            <li>On <code>N=140</code> assets, System&nbsp;A emitted <strong>332 hallucinated numbers</strong> alongside <strong>182 abstentions</strong>.</li>
            <li>Fluent prose masks stale or invented financial claims.</li>
          </ul>
        </div>
        <div class="up-box-slate">
          <div class="kpi-num kpi-slate">1,000&times; Shift</div>
          <h3>2. Dense Table Scale Collapse</h3>
          <ul>
            <li>Feeding raw bare floats (<code>1199033.0</code>) inside dense multi-year tables breaks numeric attention.</li>
            <li>Five mega-cap NIFTY 50 issuers collapsed by 100&times;–1,000&times; (e.g.&nbsp;<code>₹1199.33 Cr</code> for Reliance), driving <strong>846.6% mean claim error</strong> in System&nbsp;B.</li>
          </ul>
        </div>
        <div class="up-box">
          <div class="kpi-num kpi-slate">11 / 140</div>
          <h3>3. Entity Swaps &amp; Sign Drops</h3>
          <ul>
            <li>Without symbol filters, dense vectors confuse conglomerate stems (<code>TATA*</code>, <code>M&amp;M</code>, <code>ADANI*</code>) and sibling funds.</li>
            <li>In System&nbsp;C Pass 1, uncalibrated prompt rules caused <strong>10 negative 1Y CAGR sign erasures</strong> (<code>-1.27% &rarr; 1.27%</code>) plus missing source tags.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>5</span></div>
  </section>

  <!-- SLIDE 6: AIM, OBJECTIVES & RESEARCH QUESTIONS -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Problem Statement</span><h2>Research Aim, Four Objectives &amp; Research Questions</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="up-box-accent">
        <p style="margin:0;"><strong>Overarching Aim:</strong> Design, isolate, and evaluate an offline retrieval, structured-anchor, and deterministic verification pipeline that maximizes numerical fidelity (<em>FFS</em>) and attribution/disclaimer compliance on local 3B models without oracle ticker filters.</p>
      </div>
      <div class="up-box">
        <table class="up-tbl">
          <thead>
            <tr><th style="width:16%">Objective</th><th style="width:42%">Operational Implementation</th><th>Aligned Research Questions (RQ1–RQ5)</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Obj 1: Corpus</strong></td><td>Curate 140 benchmark assets (519 claims) + 35 unseen Midcap/AMFI holdout assets with explicit <code>null</code> tracking.</td><td><strong>RQ1:</strong> Does RAG suppress parametric hallucinations &amp; abstentions vs.&nbsp;prompt-only generation?</td></tr>
            <tr><td><strong>Obj 2: Systems</strong></td><td>Compare Prompt-Only (A), Vector RAG (B), Hybrid Verify (C), fair Western baselines, and factorial component ablations.</td><td><strong>RQ2 &amp; RQ3:</strong> Which components drive FFS gains, and do errors differ across equities vs.&nbsp;mutual funds?</td></tr>
            <tr><td><strong>Obj 3: Forensics</strong></td><td>Benchmark Dense vs.&nbsp;BM25 vs.&nbsp;Hybrid RRF sensitivity, inspect 105 outputs (387 slots), and apply exact paired statistics.</td><td><strong>RQ4:</strong> What residual errors (retrieval swaps, null-slot leaks, omitted suffixes) survive Pass 1 &amp; Pass 2?</td></tr>
            <tr><td><strong>Obj 4: Controls</strong></td><td>Equalize prompt token lengths using unrelated firm chunks plus a padded clean-evidence control (<em>N</em>=10).</td><td><strong>RQ5:</strong> Are accuracy gains driven strictly by entity-matched context rather than prompt length?</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>6</span></div>
  </section>

  <!-- SLIDE 7: LITERATURE REVIEW (SYNTHESIS) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Literature Review</span><h2>Critical Synthesis Across Three Research Threads</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-3">
        <div class="up-box-slate">
          <h3>Hallucination &amp; Numeracy</h3>
          <ul>
            <li><strong>Factuality vs. Faithfulness:</strong> Huang et&nbsp;al. (2025) &amp; Ji et&nbsp;al. (2023) distinguish memory falsehoods from context contradiction.</li>
            <li><strong>Sub-word Numeracy:</strong> Spithourakis &amp; Riedel (2018), Wallace et&nbsp;al. (2019), Nogueira et&nbsp;al. (2021), &amp; Singh &amp; Strouse (2024) show digit splitting hurts magnitude fidelity.</li>
            <li><strong>Sampling Limits:</strong> <em>SelfCheckGPT</em> (Manakul et&nbsp;al., 2023) cannot operate at deterministic <code>t = 0.0</code>.</li>
          </ul>
        </div>
        <div class="up-box-slate">
          <h3>Hybrid Fusion &amp; Verification</h3>
          <ul>
            <li><strong>Sparse-Dense RRF:</strong> Dense RAG (Karpukhin et&nbsp;al., 2020; Lewis et&nbsp;al., 2020) hits entity capacity limits (Luan et&nbsp;al., 2021); BM25 + RRF (Robertson &amp; Zaragoza, 2009; Cormack et&nbsp;al., 2009; Formal et&nbsp;al., 2021; Chen et&nbsp;al., 2024) preserves exact IDs.</li>
            <li><strong>Corrective Loops:</strong> <em>CRAG</em> (Yan et&nbsp;al., 2024) adds web fallback, whereas deterministic local checking adapts externally grounded <em>Self-Refine</em> (Madaan et&nbsp;al., 2023).</li>
          </ul>
        </div>
        <div class="up-box-accent">
          <h3>Financial QA &amp; Regulations</h3>
          <ul>
            <li><strong>USD Financial QA:</strong> <em>FinQA</em> (Chen et&nbsp;al., 2021), <em>TAT-QA</em> (Zhu et&nbsp;al., 2021), <em>ConvFinQA</em> (2022), <em>FinanceBench</em> (Islam et&nbsp;al., 2023), <em>PHANTOM</em> (Ji et&nbsp;al., 2025), &amp; <em>FAITH</em> (Zhang et&nbsp;al., 2025).</li>
            <li><strong>Unaddressed Indian Gaps:</strong> Grammar masks (Willard &amp; Louf, 2023) omit numeric truth checks; SEBI (2013; 2015; 2025) &amp; RBI FREE-AI (2025) require transparent source attribution locally.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>7</span></div>
  </section>

  <!-- SLIDE 8: LITERATURE REVIEW (GAP TABLE) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Literature Review</span><h2>Benchmark Gap Matrix &amp; Positioning of System C</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="up-box">
        <table class="up-tbl">
          <caption>Table 2.1 (Summary): Why Prior Academic Frameworks Leave Open Edge-Finance Gaps</caption>
          <thead>
            <tr><th>Study / Framework</th><th>Primary Mechanism</th><th>Critical Limitation on Indian 3B Edge Summarization</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>FinQA / ConvFinQA / TAT-QA</strong> (2021–2022)</td><td>USD SEC table &amp; prose numeric QA</td><td>No Indian 2-2-3 Crore grouping, ticker collisions, or prose verify-repair loops.</td></tr>
            <tr><td><strong>TRUE / ALCE / RAGAS</strong> (2022–2024)</td><td>NLI entailment &amp; LLM-as-a-judge</td><td>Misses 100&times;–1,000&times; scalar shifts and suffers arithmetic fragility on compact judges.</td></tr>
            <tr><td><strong>Self-RAG / FAVA / Reflexion</strong> (2023–2024)</td><td>Fine-tuned reflection or auxiliary critic LM</td><td>Extra critic weights exceed consumer single-3B hardware budgets (~2.58&nbsp;GB RSS).</td></tr>
            <tr><td><strong>Outlines / CRAG / FAITH</strong> (2023–2025)</td><td>FSM syntax masks, web fallback, table audits</td><td>Syntax masks ignore scalar correctness; web fallback breaks offline privacy; zero factorial isolation.</td></tr>
            <tr><td><strong>This Study (System C + Ablations)</strong></td><td>Unfiltered Hybrid RRF + Top Anchors + Chunk Verify</td><td>Isolates layout anchors vs.&nbsp;commas cleanly, preserves negative CAGRs, and runs fully offline.</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>8</span></div>
  </section>

  <!-- SLIDE 9: METHODOLOGY (1/2 ARCHITECTURE - FIG 3.1) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Methodology</span><h2>System Architecture: Three Pipelines &amp; Two-Pass Verification</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight" style="justify-content:center;">
      <div class="fig-box" style="padding:4pt 8pt;">
        <img src="{f31}" alt="Figure 3.1" style="max-height:212pt;">
        <div class="fig-cap"><strong>Figure 3.1:</strong> Experimental design contrasting Prompt-Only (System&nbsp;A), Symbol-Filtered Vector RAG on raw floats (System&nbsp;B), and Unfiltered Hybrid RRF + Top Normalized Anchor Block + Pass-2 Chunk Verify-Regenerate (System&nbsp;C).</div>
      </div>
      <div class="cols-3" style="gap:9pt;">
        <div class="up-box tight-box"><strong>1. Unfiltered Hybrid RRF:</strong> Fuses top-15 ChromaDB dense + top-15 Okapi BM25 (<code>k=60</code>) + <code>+0.03</code> line-1 header boost.</div>
        <div class="up-box-slate tight-box"><strong>2. Structured Top Anchors:</strong> Places key slots with 2-2-3 commas &amp; verified <code>[Source:]</code> tags ahead of 5-year tables.</div>
        <div class="up-box-accent tight-box"><strong>3. Chunk-Only Pass-2 Loop:</strong> Zero-oracle checker verifies copied slots, <code>-</code> signs, cites &amp; disclaimer before Pass&nbsp;2.</div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>9</span></div>
  </section>

  <!-- SLIDE 10: METHODOLOGY (2/2 METRICS, ABLATIONS & STATS) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Methodology</span><h2>Deterministic Scoring, Ablation Design &amp; Exact Statistics</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box-accent">
          <h3>Fixed-Denominator FFS &amp; Hygiene Audits</h3>
          <div class="eq-pill">
            Verified(&#375;<sub>i</sub>, g<sub>i</sub>) = 1 if |&#375;<sub>i</sub> &minus; g<sub>i</sub>| / |g<sub>i</sub>| &le; 0.005 (or |&#375;<sub>i</sub>| &lt; 0.01 for g<sub>i</sub> = 0)<br>
            FFS = &Sigma;<sub>i&isin;G</sub> Verified(&#375;<sub>i</sub>, g<sub>i</sub>) / |G| &nbsp;(4 Equity, 3 Fund slots)
          </div>
          <ul>
            <li><strong>Blocks Selective Abstention:</strong> Fixing <code>|G|</code> scores skipped hard slots as <code>0</code> instead of inflating precision.</li>
            <li><strong>Governance &amp; Null Audits:</strong> Tracks strict <code>[Source:...]</code> tags vs.&nbsp;explicit feed mentions, non-advice disclaimers, and spurious claims on <code>null</code> slots (<code>IDEA</code> D/E).</li>
            <li><strong>12 <code>pytest</code> Tests + Manual Audit:</strong> Validated parser, stats, and <code>387</code> manually inspected slots.</li>
          </ul>
        </div>
        <div class="up-box-slate">
          <h3>Causal Isolation &amp; Statistical Rigor</h3>
          <ul>
            <li><strong>Exploratory vs. Confirmatory:</strong> Treats 140-asset C-vs.-B inference as exploratory; validates zero-tuning generalization on <strong>35 unseen Midcap 150 / AMFI holdout assets</strong> inside a <code>175</code>-doc store.</li>
            <li><strong>Exact Finite-Sample Inference:</strong> Reports <strong>exact Wilcoxon</strong> (<em>n</em>&le;25 non-tied), <strong>exact Sign test</strong>, <strong>Cochran's <em>Q</em></strong>, <strong>claim-level exact McNemar</strong>, and non-tied rank-biserial <em>r</em><sub>rb</sub>.</li>
            <li><strong>Factorial &amp; Fair Baselines:</strong> Separates deterministic template floor (<code>0.0 s</code>), bare-float tables, commas-only, top anchor header, and fair Hybrid Western RAG.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>10</span></div>
  </section>

  <!-- SLIDE 11: RESULTS (1/5 OVERALL BENCHMARK - FIG 5.1) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Results</span><h2>Benchmark Faithfulness Across 140 Assets &amp; 519 Claims</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f51}" alt="Figure 5.1" style="max-height:224pt;">
          <div class="fig-cap"><strong>Figure 5.1:</strong> Three-system mean FFS (&plusmn;0.5% tolerance) across Combined, NIFTY 50, NIFTY Next 50, Passive MF, and Active MF cohorts (<code>llama3.2:3b</code>, <code>temp = 0.0</code>).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:7pt;">
          <div class="up-box-accent tight-box">
            <div class="kpi-num kpi-slate">99.76% FFS</div>
            <p><strong>System C (518/519 claims):</strong> <strong>100.00%</strong> across 100 equities; <strong>99.17%</strong> on funds (vs.&nbsp;100.00% in B via single <code>150677</code> swap).</p>
          </div>
          <div class="up-box tight-box">
            <div class="kpi-num kpi-red">0.71% &rarr; 98.21%</div>
            <p><strong>System A vs. B:</strong> RAG eliminated memory fabrication (0/519 invented in B) yet incurred 846.63% mean claim error from 10 mega-cap shifts.</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Exploratory Exact Tests (Table 5.2)</h3>
            <ul>
              <li><strong>C &gt; B Combined (6 non-tied):</strong> Exact Wilcoxon <strong><em>p</em>=0.0313</strong> (<em>r</em><sub>rb</sub>=0.905); Sign <em>p</em>=0.1094.</li>
              <li><strong>Claim McNemar B vs. C (519):</strong> <strong><em>p</em>=0.0059</strong> (Cochran <em>Q</em>=1,008.35).</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>11</span></div>
  </section>

  <!-- SLIDE 12: RESULTS (2/5 ERROR DECOMPOSITION & GOVERNANCE - FIG 5.2) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Results</span><h2>Error Decomposition, Attribution &amp; Tolerance Invariance</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f52}" alt="Figure 5.2" style="max-height:222pt;">
          <div class="fig-cap"><strong>Figure 5.2:</strong> Claim outcome breakdown across 519 claims (left) beside Completeness, Explicit Attribution, Strict <code>[Source:...]</code> Tags, and Non-Advice Disclaimers (right).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:6pt;">
          <div class="up-box-accent tight-box">
            <h3>System A Split by Asset Class</h3>
            <p>Equities triggered <strong>324 hallucinations / 71 abstentions</strong> vs.&nbsp;mutual funds <strong>8 / 111</strong> (40/40 refused on 1Y CAGR; Fisher <em>p</em>=5.88&times;10<sup>&minus;53</sup>).</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Revised Governance Attribution</h3>
            <p>With citation regex fixed to reject casual code echoes, System&nbsp;A &amp; B score <strong>0.00%</strong> explicit feed &amp; disclaimer (omitted from prompts), whereas System&nbsp;C achieves <strong>97.86%</strong> explicit attribution, <strong>57.86%</strong> strict <code>[Source:...]</code> tags, and <strong>98.57%</strong> disclaimers.</p>
          </div>
          <div class="up-box tight-box">
            <h3>Tolerance Sweep (&plusmn;0.1%..&plusmn;2.0%)</h3>
            <p>System&nbsp;B stays frozen at <strong>98.21% (509/519)</strong> even at &plusmn;2.0%, proving structural 100&times;–1,000&times; scale shifts rather than rounding noise.</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>12</span></div>
  </section>

  <!-- SLIDE 13: RESULTS (3/5 FACTORIAL ABLATION & 35-ASSET HOLDOUT - FIG 5.7) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Results</span><h2>Factorial Isolation &amp; Unseen 35-Asset Holdout (Figure 5.7)</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f57}" alt="Figure 5.7" style="max-height:224pt;">
          <div class="fig-cap"><strong>Figure 5.7:</strong> 15-equity factorial ablation isolating comma formatting vs.&nbsp;top normalized anchors (Panel&nbsp;A) and unseen 35-asset NIFTY Midcap 150 / AMFI holdout inside a 175-doc index (Panel&nbsp;B).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:7pt;">
          <div class="up-box-accent tight-box">
            <h3>True Causal Driver (Panel A, Table 5.10)</h3>
            <ul>
              <li>Stripping <code>.0</code>, Western commas, or 2-2-3 commas inside dense multi-year tables rescued <strong>0/5</strong> mega-caps (<strong>50.0%</strong>).</li>
              <li>Surfacing bare floats inside top <code>[NORMALIZED ANCHORS]</code> rescued <strong>5/5 (100.0%)</strong> on Pass&nbsp;1; template floor = 100% (0.0&nbsp;s).</li>
            </ul>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Zero-Tuning Holdout (Panel B, Table 5.11)</h3>
            <ul>
              <li><strong>Retrieval (35/175):</strong> Hybrid RRF <strong>100.0% R@1</strong> vs.&nbsp;Dense <strong>94.29%</strong> (<code>GODREJIND</code>, <code>UPL</code> misses).</li>
              <li><strong>Generation:</strong> <code>c_two_pass_full</code> scored <strong>100% FFS/cite/discl</strong> vs.&nbsp;Dense <strong>94.29%</strong> &amp; Fair Hybrid Western <strong>99.05%</strong> (100% prose; 82.86% discl).</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>13</span></div>
  </section>

  <!-- SLIDE 14: RESULTS (4/5 NEGATIVE CAGR ISOLATOR & PASS-2 REPAIR - FIG 5.6) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Results</span><h2>Pass-1 Negative-CAGR Regression &amp; Verify Loop Economics</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="cols-wide-img">
        <div class="fig-box">
          <img src="{f56}" alt="Figure 5.6" style="max-height:224pt;">
          <div class="fig-cap"><strong>Figure 5.6:</strong> Metric-level heatmap across 519 claims (Panel&nbsp;A) paired with Pass-2 repair and prompt-isolator resolution across all 10 negative 1-Year CAGR regressions (Panel&nbsp;B).</div>
        </div>
        <div style="display:flex; flex-direction:column; gap:6pt;">
          <div class="up-box-accent tight-box">
            <h3>Prompt Rule vs. Tokenization</h3>
            <p>Pass-1 dropped signs on 10 of 18 loss funds (<code>6</code> pure minus drops + <code>4</code> <code>1&minus;|x|</code> slips such as <code>&minus;0.67 &rarr; +0.33</code>), whereas System&nbsp;B emitted all 40 funds cleanly on identical tokens.</p>
          </div>
          <div class="up-box-slate tight-box">
            <h3>Negative-CAGR Isolator Proof</h3>
            <p>Adding one explicit <code>'-'</code> preservation rule inside System&nbsp;C's Pass-1 prompt restores <strong>10/10 (100.0%) on Pass&nbsp;1</strong> without needing Pass&nbsp;2.</p>
          </div>
          <div class="up-box tight-box">
            <h3>Efficiency &amp; Memory Profile</h3>
            <p>Of 136 Pass-2 triggers (140 total runs), <strong>125 (91.9% of triggers)</strong> repaired missing tags/disclaimers only. Generating suffixes outside the LLM avoids ~90% of Pass-2 calls inside <strong>~2.58 GB</strong> peak RSS (11.77&nbsp;s median).</p>
          </div>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>14</span></div>
  </section>

  <!-- SLIDE 15: DISCUSSION (CASE TRACE, CONTROLS & AUDIT) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Discussion</span><h2>Verbatim Trace, Distractor Controls &amp; 105-Output Manual Audit</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="up-box-slate tight-box">
        <h3>Case Trace: Reliance Industries Ltd. (<code>RELIANCE</code> Truth: Rev ₹11,99,033 Cr | PAT ₹95,625 Cr | D/E 0.43 | Prom 50.44%)</h3>
        <div class="quote-box"><strong>Sys A (FFS 0.25):</strong> &ldquo;...TTM revenue of ₹5,93,111 Crore and a TTM net profit of ₹1,23,111 Crore...&rdquo; <em>(Fabricated)</em> &nbsp;|&nbsp; <strong>Sys B (FFS 0.50):</strong> &ldquo;...Revenue of ₹1199.33 Crore and a TTM Net Profit of ₹95.62 Crore...&rdquo; <em>(1,000&times; collapse)</em></div>
        <div class="quote-box" style="border-left:3pt solid #f5333f"><strong>Sys C (FFS 1.00):</strong> &ldquo;...TTM Revenue of INR 11,99,033 Crore, TTM Net Profit of INR 95,625 Crore, D/E 0.43, Promoter 50.44%... [Source: Screener.in/NSE (Consolidated), Sep 2026...]. Informational summary only; not personalized investment advice.&rdquo;</div>
      </div>
      <div class="cols-3">
        <div class="up-box tight-box">
          <h3>105-Output Manual Audit</h3>
          <p>Inspection across <strong>387 target slots</strong> confirmed <strong>100.0% binary PASS/FAIL agreement</strong> (zero false positives; 3 minor System&nbsp;A year/scalar parse artifacts). Also logged 20 C / 2 B verified extra claims (e.g.&nbsp;Market Cap).</p>
        </div>
        <div class="up-box-accent tight-box">
          <h3>Controls &amp; Noisy Retrieval</h3>
          <p>Unrelated distractors dropped Prompt-A from <strong>5% &rarr; 0%</strong> (B selected=75%, Padded Clean+PNB=<strong>90%</strong>, C=<strong>100%</strong>). Stripped noisy queries reached <strong>97.86% Hybrid R@1</strong> vs.&nbsp;<code>15.7%</code> exact ID lookup.</p>
        </div>
        <div class="up-box tight-box">
          <h3>Residual Failure Boundaries</h3>
          <p><strong>1 live swap:</strong> <code>150677</code> matched sibling <code>151727</code> (1Y CAGR 5.55% vs 5.52%; flagged in source tag). <strong>Null gap:</strong> <code>IDEA</code> <code>D/E: null</code> left echoed ratios (25.64%) unpenalized; 2 firms dropped disclaimers.</p>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>15</span></div>
  </section>

  <!-- SLIDE 16: CONCLUSION & FUTURE WORK (STRICT ZERO CITATIONS PER CH. 6) -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">Conclusions</span><h2>Research Closure &amp; Five Future Engineering Recommendations</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body s-body-tight">
      <div class="up-box tight-box">
        <table class="up-tbl">
          <caption>Table 6.1 (Summary): Research Question Verdict Across Benchmark (N=140) &amp; Holdout (N=35)</caption>
          <thead><tr><th style="width:18%">Question</th><th>Core Evidence Summary</th><th>Verdict</th></tr></thead>
          <tbody>
            <tr><td><strong>RQ1</strong> (Hallucinations)</td><td>Prompt-Only 0.71% (332 invented) &rarr; Vector RAG 98.21% &amp; Hybrid Verify 99.76% (<em>Q</em>=1,008.35).</td><td><strong>Confirmed</strong></td></tr>
            <tr><td><strong>RQ2</strong> (Components)</td><td>Exploratory exact Wilcoxon <em>p</em>=0.0313 (Sign 0.1094, Claim McNemar 0.0059); Holdout 100% vs.&nbsp;94.29% Dense.</td><td><strong>Top Anchors + RRF</strong></td></tr>
            <tr><td><strong>RQ3</strong> (Eq. vs.&nbsp;MF)</td><td>Dense tables trigger 10 mega-cap shifts; Sys&nbsp;C leads equities (100% vs.&nbsp;97.5%) &amp; trails slightly on MF (99.17%).</td><td><strong>Asset-Split Proven</strong></td></tr>
            <tr><td><strong>RQ4 &amp; RQ5</strong> (Limits)</td><td>150677 swap, <code>IDEA</code> null gap, Pass-1 explicit minus fixes 10/10 drops; Padded Clean 90% vs.&nbsp;Distractor A 0%.</td><td><strong>Isolated Locally</strong></td></tr>
          </tbody>
        </table>
      </div>
      <div class="cols-2">
        <div class="up-box-accent tight-box">
          <h3>Four Core Contributions</h3>
          <ul>
            <li>140+35 verified Indian corpus with honest <code>null</code> policies &amp; 387-slot audit.</li>
            <li>Factorial separation of top normalized anchors (5/5) from commas-only (0/5).</li>
            <li>Zero-tuning Hybrid RRF (100% holdout R@1) runnable inside ~2.58&nbsp;GB RSS.</li>
            <li>Prompt-level minus retention + ~90% deterministic suffix acceleration.</li>
          </ul>
        </div>
        <div class="up-box-slate tight-box">
          <h3>Five Prioritized Future Recommendations</h3>
          <ul>
            <li><strong>1. Entity-ID Pre-Guard:</strong> Block Pass-1 chunks whose header codes mismatch requested tickers.</li>
            <li><strong>2. Deterministic Boilerplate &amp; Minus Rule:</strong> Emit static disclaimers in Python; test Pass-1 sign rules.</li>
            <li><strong>3. Null &amp; Precision Auditing:</strong> Penalize fabricated ratios on <code>null</code> slots and check unscored extra claims.</li>
            <li><strong>4. Automated Live XBRL &amp; AMC PDFs:</strong> Replace static HTML scrapes with direct exchange filings.</li>
            <li><strong>5. Investor Readability &amp; 7B–8B Tests:</strong> Evaluate human comprehension and Hindi/regional briefings.</li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>16</span></div>
  </section>

  <!-- SLIDE 17: KEY REFERENCES, DATASETS & SUBMISSION LINKS -->
  <section class="slide">
    <div class="up-banner">
      <div class="up-banner-left"><span class="ch-badge">References &amp; Assets</span><h2>Key Literature, Public Repository &amp; Reproducibility Datasets</h2></div>
      <img class="up-banner-logo" src="{logo_banner_white}" alt="upGrad">
    </div>
    <div class="s-body">
      <div class="cols-2">
        <div class="up-box-slate tight-box">
          <h3>Key Cited Literature &amp; Regulators</h3>
          <ul>
            <li><strong>Numeracy &amp; Tokenization:</strong> Spithourakis &amp; Riedel (2018); Wallace et&nbsp;al. (2019); Nogueira et&nbsp;al. (2021); Singh &amp; Strouse (2024).</li>
            <li><strong>Retrieval &amp; Verify Loops:</strong> Karpukhin et&nbsp;al. (2020); Cormack et&nbsp;al. (2009); Luan et&nbsp;al. (2021); Formal et&nbsp;al. (2021); Chen et&nbsp;al. (2024); Madaan et&nbsp;al. (2023); Yan et&nbsp;al. (2024).</li>
            <li><strong>Financial QA &amp; Evaluation:</strong> Zhu et&nbsp;al. (2021); Chen et&nbsp;al. (2021/2022); Islam et&nbsp;al. (2023); Huang et&nbsp;al. (2025); Ji et&nbsp;al. (2025); Zhang et&nbsp;al. (2025); Wilcoxon (1945).</li>
            <li><strong>Indian Data &amp; Governance:</strong> SEBI (2013; 2015; 2025); RBI FREE-AI (2025); Screener.in (2026); NSE India (2024; 2026); AMFI / MFapi.in (2026).</li>
          </ul>
        </div>
        <div class="up-box-accent tight-box">
          <h3>Live Source Code &amp; Published Datasets</h3>
          <ul>
            <li><strong>GitHub Repo:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance">https://github.com/Imkatyayan/thesis-rag-finance</a></li>
            <li><strong>Processed Datasets:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">github.com/.../data/processed</a></li>
            <li><strong>Core Modules:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/rag_system.py">rag_system.py</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/src/evaluation.py">evaluation.py</a></li>
            <li><strong>Primary Benchmark (N=140):</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/nifty100_llm_eval.json">nifty100_llm_eval.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/retrieval_benchmark.json">retrieval_benchmark.json</a></li>
            <li><strong>Ablation, Audit &amp; Holdout (N=35):</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/ablation_eval.json">ablation_eval.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/extractor_audit.json">extractor_audit.json</a> &bull; <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/data/processed/holdout_eval.json">holdout_eval.json</a></li>
            <li><strong>HTML Explorer:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/blob/main/docs/comparison_dashboard.html">docs/comparison_dashboard.html</a></li>
          </ul>
        </div>
      </div>
    </div>
    <div class="up-foot"><span>09-12-2026 &nbsp;|&nbsp; Prakhar Katyayan &bull; Cohort C29</span><span>17</span></div>
  </section>

  <!-- SLIDE 18: THANK YOU & Q&A -->
  <section class="slide thank-slide">
    <div class="thank-top">
      <img src="{logo_red_only}" alt="upGrad">
    </div>
    <div class="thank-center">
      <h1>Thank You !</h1>
      <div class="thank-info">
        <strong>Prakhar Katyayan</strong> &nbsp;&bull;&nbsp; MSc Thesis Defense (upGrad Cohort C29 / LJMU) &nbsp;&bull;&nbsp; Supervisor: <strong>Shubham K Gupta</strong><br>
        <strong>Code Repository:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance">https://github.com/Imkatyayan/thesis-rag-finance</a><br>
        <strong>Verified Dataset Directory:</strong> <a class="ppt-link" href="https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed">https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed</a><br>
        <em>All experimental artifacts and 12 automated tests are publicly reproducible offline inside 8 GB RAM.</em>
      </div>
    </div>
    <div class="cover-foot"><span>09-12-2026</span><span>18</span></div>
  </section>

</body>
</html>"""


def render_pdf(html_name: str, pdf_name: str, content: str) -> None:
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


def build_video_link_docx() -> None:
    """Create an editable Word document (`07_Video_Recording_Link_Template.docx`)
    containing the public Google Drive video link, all-PDFs archive folder, and GitHub links.
    """
    out_docx = os.path.join(BASE_DIR, "07_Video_Recording_Link_Template.docx")
    w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    w = f"{{{w_ns}}}"
    r_attr = f"{{{r_ns}}}"
    doc = etree.Element(f"{w}document", nsmap={"w": w_ns, "r": r_ns})
    body = etree.SubElement(doc, f"{w}body")

    ext_links = [
        ("rId10", "https://drive.google.com/file/d/1KXNGztDbnw9eBV9Lcru3RItBVxAEktD9/view?usp=sharing"),
        ("rId11", "https://drive.google.com/drive/folders/1MVbNwg_4BoUdkTO0VbAT9PEqwSucD9R8?usp=sharing"),
        ("rId12", "https://github.com/Imkatyayan/thesis-rag-finance"),
        ("rId13", "https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed"),
        ("rId14", "https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/raw"),
        ("rId15", "https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection"),
        ("rId16", "https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data"),
        ("rId17", "https://www.screener.in/"),
        ("rId18", "https://www.amfiindia.com/net-asset-value"),
        ("rId19", "https://api.mfapi.in/"),
        ("rId20", "https://www.nseindia.com/companies-listing/corporate-filings-financial-results"),
        ("rId21", "https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf"),
    ]

    entries = [
        ("Video Presentation & External Submission Links (MSc Thesis Defense)", True, 28, "000000", None),
        ("", False, 20, "000000", None),
        ("Student Name: Prakhar Katyayan", False, 22, "111827", None),
        ("Programme / Cohort: MSc Data Science - upGrad Cohort C29 (Liverpool John Moores University)", False, 22, "111827", None),
        ("Thesis Supervisor: Shubham K Gupta", False, 22, "111827", None),
        ("Thesis Title: Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors", False, 22, "111827", None),
        ("Presentation Used: 05_Final_Presentation.pdf (23 Slides, 15-20 Minutes)", False, 22, "111827", None),
        ("", False, 20, "000000", None),
        ("1. Recorded Video Presentation Link (Google Drive - Public View):", True, 24, "C92A35", None),
        ("https://drive.google.com/file/d/1KXNGztDbnw9eBV9Lcru3RItBVxAEktD9/view?usp=sharing", True, 22, "0563C1", "rId10"),
        ("", False, 20, "000000", None),
        ("2. All Submission PDFs Folder Link (Google Drive):", True, 24, "0F172A", None),
        ("https://drive.google.com/drive/folders/1MVbNwg_4BoUdkTO0VbAT9PEqwSucD9R8?usp=sharing", False, 22, "0563C1", "rId11"),
        ("", False, 20, "000000", None),
        ("3. Source Code & Repository Datasets (GitHub Public Main Branch):", True, 24, "0F172A", None),
        ("Code Repository: https://github.com/Imkatyayan/thesis-rag-finance", False, 22, "0563C1", "rId12"),
        ("Processed Datasets (data/processed/): https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/processed", False, 22, "0563C1", "rId13"),
        ("Raw Data & Indices (data/raw/): https://github.com/Imkatyayan/thesis-rag-finance/tree/main/data/raw", False, 22, "0563C1", "rId14"),
        ("", False, 20, "000000", None),
        ("4. External Public Market Data Portals & Benchmark Datasets:", True, 24, "0F172A", None),
        ("PHANTOM Dataset (Hugging Face): https://huggingface.co/datasets/seyled/Phantom_Hallucination_Detection", False, 22, "0563C1", "rId15"),
        ("NIFTY 50 Data (Kaggle): https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data", False, 22, "0563C1", "rId16"),
        ("Screener.in Equity Financials: https://www.screener.in/", False, 22, "0563C1", "rId17"),
        ("AMFI NAV Portal: https://www.amfiindia.com/net-asset-value", False, 22, "0563C1", "rId18"),
        ("MFapi.in Historical NAV API: https://api.mfapi.in/", False, 22, "0563C1", "rId19"),
        ("NSE Corporate Filings: https://www.nseindia.com/companies-listing/corporate-filings-financial-results", False, 22, "0563C1", "rId20"),
        ("NSE Monthly Investor Data: https://www.nseindia.com/invest/resources/download/Monthly_Investor.pdf", False, 22, "0563C1", "rId21"),
        ("", False, 20, "000000", None),
        ("Verification Confirmation:", True, 22, "111827", None),
        ("- Camera kept ON with face clearly visible throughout the entire recorded presentation.", False, 20, "374151", None),
        ("- Google Drive links configured for viewing with link without login barriers.", False, 20, "374151", None),
    ]
    for text, bold, sz, color, rid in entries:
        p = etree.SubElement(body, f"{w}p")
        pPr = etree.SubElement(p, f"{w}pPr")
        etree.SubElement(pPr, f"{w}spacing", {f"{w}after": "120", f"{w}line": "360", f"{w}lineRule": "auto"})
        if text:
            container = p
            if rid:
                container = etree.SubElement(p, f"{w}hyperlink", {f"{r_attr}id": rid, f"{w}history": "1"})
            r = etree.SubElement(container, f"{w}r")
            rPr = etree.SubElement(r, f"{w}rPr")
            etree.SubElement(rPr, f"{w}rFonts", {f"{w}ascii": "Times New Roman", f"{w}hAnsi": "Times New Roman", f"{w}cs": "Times New Roman", f"{w}eastAsia": "Times New Roman"})
            if bold:
                etree.SubElement(rPr, f"{w}b")
            etree.SubElement(rPr, f"{w}color", {f"{w}val": "0563C1" if rid else "000000"})
            etree.SubElement(rPr, f"{w}sz", {f"{w}val": "24"})
            etree.SubElement(rPr, f"{w}szCs", {f"{w}val": "24"})
            if rid:
                etree.SubElement(rPr, f"{w}u", {f"{w}val": "single"})
            t = etree.SubElement(r, f"{w}t")
            t.text = text

    sect = etree.SubElement(body, f"{w}sectPr")
    etree.SubElement(sect, f"{w}pgSz", {f"{w}w": "11906", f"{w}h": "16838"})
    etree.SubElement(sect, f"{w}pgMar", {f"{w}top": "1417", f"{w}bottom": "1417", f"{w}left": "1701", f"{w}right": "1134", f"{w}header": "708", f"{w}footer": "708"})

    ct_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    types = etree.Element(f"{{{ct_ns}}}Types")
    etree.SubElement(types, f"{{{ct_ns}}}Default", {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"})
    etree.SubElement(types, f"{{{ct_ns}}}Default", {"Extension": "xml", "ContentType": "application/xml"})
    etree.SubElement(types, f"{{{ct_ns}}}Override", {"PartName": "/word/document.xml", "ContentType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"})

    rels = etree.Element(f"{{{rel_ns}}}Relationships")
    etree.SubElement(rels, f"{{{rel_ns}}}Relationship", {
        "Id": "rId1",
        "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
        "Target": "word/document.xml",
    })

    doc_rels = etree.Element(f"{{{rel_ns}}}Relationships")
    hl_type = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
    for rid, url in ext_links:
        etree.SubElement(doc_rels, f"{{{rel_ns}}}Relationship", {
            "Id": rid,
            "Type": hl_type,
            "Target": url,
            "TargetMode": "External",
        })

    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", etree.tostring(types, xml_declaration=True, encoding="UTF-8", standalone=True))
        zf.writestr("_rels/.rels", etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True))
        zf.writestr("word/document.xml", etree.tostring(doc, xml_declaration=True, encoding="UTF-8", standalone=True))
        zf.writestr("word/_rels/document.xml.rels", etree.tostring(doc_rels, xml_declaration=True, encoding="UTF-8", standalone=True))
    print("Created Word link doc:", out_docx, os.path.getsize(out_docx), "bytes")


if __name__ == "__main__":
    render_pdf("05b_video_presentation.html", "05b_Video_Presentation.pdf", build_video_presentation_html())
    build_video_link_docx()
