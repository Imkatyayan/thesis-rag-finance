# Video Presentation Speaker Script (18 Slides | ~17 Minutes Target)

**Deck to Use:** `docs/submission/05b_Video_Presentation.pdf`  
**Target Pace:** ~130–140 words/minute (~17–18 minutes total, comfortably within the 15–20 minute rule)  
**Recording Rule:** Keep your webcam active with your **face clearly visible throughout the entire recording**. Pause briefly (`1–2 seconds`) cleanly when advancing slides.

---

### Slide 1 — Cover (`0:00 – 0:45` | ~45 sec)
*[Visual cue: Stay centered on webcam, smile, maintain eye contact with the lens.]*

> "Hello everyone, and thank you for watching my MSc thesis video defense. My name is Prakhar Katyayan, from upGrad Cohort C29 in partnership with Liverpool John Moores University, supervised by Shubham K Gupta. Today I am presenting my research titled *Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors*. In this 17-minute walkthrough, I will show how compact open-source language models running completely offline on consumer hardware can misreport Indian corporate numbers, why naive Retrieval-Augmented Generation still fails on large Indian mega-caps, and how controlled ablations helped isolate the true architectural fixes across 140 benchmark assets and 35 unseen holdout securities."

---

### Slide 2 — Agenda (`0:45 – 1:25` | ~40 sec)
*[Visual cue: Gesture cleanly across the six time-boxed agenda nodes from left to right.]*

> "To structure the talk cleanly, I have organized it into six parts matching the core components of the thesis: First, Introduction and Background on Indian retail finance and local hardware constraints. Second, the three specific numerical failure modes in our Problem Statement alongside our Objectives and Research Questions. Third, a critical synthesis of Literature across numeracy, hybrid retrieval, and Indian governance. Fourth, our Experimental Methodology, evaluation equations, and statistical design. Fifth, our Empirical Results, controlled factorial ablations, 35-asset unseen holdout validation, and Discussion. Finally, I will close with our Research Conclusions, five practical engineering recommendations, and public reproducibility links."

---

### Slide 3 — Background: Indian Retail Finance & Local Edge AI (`1:25 – 2:30` | ~1 min 5 sec)
*[Visual cue: Refer to left card ("Why Grounded Summaries Matter in India") first, then right card ("Regulatory & Factual Mandates").]*

> "Starting with the background on Slide 3: India has experienced a huge surge in retail equity participation through domestic demat accounts and monthly mutual-fund SIP inflows. Naturally, retail investors are turning to AI assistants for quick financial briefings. However, the Indian financial domain introduces two specific technical challenges. First, corporate income statements report numbers in Indian Rupees per Crore using the 2-2-3 lakh grouping convention, such as `11,99,033` Crore rather than Western million-billion notation. Second, financial privacy and zero-cost deployment mean many users and fintech prototypes want local Small Language Models running directly on everyday hardware—in our case, quantized `llama3.2:3b` inside roughly `2.58 GB` of measured resident RAM on an Apple M1—without leaking queries to paid cloud APIs. At the same time, SEBI regulations and RBI FREE-AI guidelines distinguish factual summarization from unregistered investment advice and emphasize traceable provenance and explicit error guardrails. Yet most published financial NLP benchmarks evaluate only U.S. dollar SEC filings using massive cloud models, leaving Indian edge RAG largely untested."

---

### Slide 4 — Verified Multi-Asset Corpus & Study Scope (`2:30 – 3:35` | ~1 min 5 sec)
*[Visual cue: Point toward Figure 4.1 on the left, then highlight the right-side holdout and null-policy cards.]*

> "Slide 4 shows the multi-asset dataset we built to test this rigorously. As illustrated in Figure 4.1, our primary benchmark spans 140 Indian securities: all 100 NSE NIFTY 100 equities—split evenly between 50 NIFTY 50 and 50 Next 50 companies across 96 consolidated and 4 standalone disclosures—paired with 40 AMFI Direct Growth equity mutual funds, comprising 31 passive index schemes and 9 active equity schemes pinned to the exact snapshot date of November 23, 2026. That yields 519 auditable non-null numerical claims across four equity metrics—TTM Revenue, TTM Net Profit, Debt-to-Equity, and Promoter Holding—and three mutual fund metrics—Latest NAV, 1-Year CAGR, and 3-Year CAGR. Crucially, to avoid selection-leakage criticism on our final system, we also curated a strictly unseen holdout set of 25 NIFTY Midcap 150 stocks and 10 additional AMFI funds—130 extra claims—tested inside a unified 175-document store. Everywhere across the corpus, missing metrics like Vodafone Idea's negative-equity Debt-to-Equity remain strictly `null` with zero synthetic imputation."

---

### Slide 5 — Problem Statement (`3:35 – 4:40` | ~1 min 5 sec)
*[Visual cue: Walk left-to-right across the three red/slate failure cards (`0.71% FFS`, `1,000x Shift`, `11/140`).]*

> "Slide 5 summarizes why unmodified local 3B models break down across three distinct failure modes. First is Parametric Fabrication under Prompt-Only prompting, which we call System A: without external context, `llama3.2:3b` achieved only `0.71%` Financial Faithfulness Score across 140 assets, mixing `182` abstentions with `332` invented figures disguised inside confident prose. Second is Dense Table Scale Collapse under naive Vector RAG, our System B baseline: even when given the right retrieved chunk containing raw bare floats like `1199033.0`, dense multi-year financial tables caused `100x` to `1,000x` decimal collapses on five mega-cap NIFTY 50 companies—for instance turning Reliance's `11,99,033` Crore revenue into `₹1199.33` Crore and driving an `846.6%` mean relative error across System B claims. Third are Unfiltered Entity Swaps and Sign Drops: without ticker pre-filters, dense embeddings collide across Indian conglomerate families like `TATA*` and `ADANI*`, missing 11 of 140 assets, while uncalibrated prompts in System C Pass 1 caused 10 negative 1-Year CAGR sign drops such as turning `-1.27%` into `1.27%`."

---

### Slide 6 — Aim, Objectives & Research Questions (`4:40 – 5:35` | ~55 sec)
*[Visual cue: Summarize the Overarching Aim box cleanly, then scan down Objectives 1 through 4.]*

> "This leads directly to our Overarching Aim and four Research Objectives on Slide 6. We set out to design, isolate, and evaluate an offline retrieval, structured-anchor, and deterministic verification pipeline maximizing numeric accuracy and disclaimer adherence on a local 3B model without relying on oracle ticker filters. Objective 1 builds our 140-asset plus 35-holdout benchmark to answer RQ1 on whether RAG suppresses fabrication compared to zero-context prompting. Objective 2 compares Prompt-Only System A, Vector RAG System B, Hybrid Verify System C, and controlled factorial arms to answer RQ2 and RQ3—identifying what drives accuracy and how errors differ across equities versus mutual funds. Objective 3 evaluates unfiltered retrieval sensitivity, conducts a 105-output manual extractor audit, and applies exact non-parametric inference for RQ4's residual errors. Finally, Objective 4 adds matched-length unrelated distractors and padded clean-context controls across 10 NIFTY 50 stocks to test RQ5—proving that improvements come from entity-matched grounding rather than prompt token length."

---

### Slide 7 — Literature Review Synthesis (`5:35 – 6:40` | ~1 min 5 sec)
*[Visual cue: Scan across the three literature threads cleanly without reading every author aloud.]*

> "Before designing the architecture, Slide 7 synthesizes three converging streams of literature. In hallucination and numeracy research, Huang et al. (2025) and Ji et al. (2023) formalize intrinsic versus extrinsic grounding errors, while Spithourakis & Riedel (2018), Wallace et al. (2019), Nogueira et al. (2021), and Singh & Strouse (2024) establish that byte-pair sub-word tokenization destabilizes multi-digit numbers. Meanwhile, black-box consistency checks like *SelfCheckGPT* cannot operate when decoding deterministically at temperature zero. In hybrid retrieval and verification, Dense Passage Retrieval faces capacity bottlenecks on exact entity stems identified by Luan et al. (2021), which sparse Okapi BM25 combined through Reciprocal Rank Fusion cleanly resolves. On the repair side, Yan et al.'s (2024) *CRAG* relies on a trained evaluator with web-search fallback, whereas local offline verification without external search aligns more closely with externally grounded *Self-Refine* by Madaan et al. (2023). Finally, financial QA datasets such as *TAT-QA*, *FinQA*, *ConvFinQA*, *FinanceBench*, *PHANTOM*, and *FAITH*, alongside grammar constraints like *Outlines*, all focus on USD tables or syntax validity rather than Indian 2-2-3 formatting and SEBI non-advice checks."

---

### Slide 8 — Literature Gap Matrix (`6:40 – 7:30` | ~50 sec)
*[Visual cue: Walk briefly down Table 2.1 highlighting the bottom row ("This Study (System C + Ablations)").]*

> "Slide 8 distills that gap analysis into a compact comparison matrix. Classic USD table QA suites exclude Indian Crore grouping and corrective loops; trained NLI and LLM-as-a-judge evaluators like TRUE, ALCE, and RAGAS miss multi-order scale collapses or struggle with compact judge arithmetic; fine-tuned reflection approaches such as Self-RAG and FAVA exceed single-3B edge memory budgets; and syntax-only FSM decoding validates structure rather than factual truth. Our study bridges these gaps locally inside ~2.58 GB of RAM, and crucially adds factorial component ablations so we do not conflate layout isolation with comma formatting."

---

### Slide 9 — Methodology: Three Pipelines & Pass-2 Loop (`7:30 – 8:50` | ~1 min 20 sec)
*[Visual cue: Point through Figure 3.1 from left to right along the three color tracks (Red System A, Amber System B, Blue System C).]*

> "Turning to Methodology on Slide 9, Figure 3.1 maps all three implemented systems fed from one unified ingestion snapshot. System A in red gives `llama3.2:3b` zero retrieved passages with an explicit instruction to state it is unsure rather than guessing. System B in amber represents conventional single-pass RAG using symbol-filtered ChromaDB `all-MiniLM-L6-v2` retrieval over unformatted bare floats, intentionally omitting comma anchors, source tags, and disclaimers to observe baseline behavior. System C in blue implements our three-stage unfiltered pipeline: First, open-corpus Hybrid RRF fuses top-15 dense and top-15 pure-Python Okapi BM25 rankings using `k = 60` plus a `+0.03` line-one header-token boost after stripping boilerplate words. Second, structured top-level anchors extract the target slots using canonical 2-2-3 Indian commas and an explicit verified `[Source: ...]` tag right ahead of five-year dense historical tables. Third, a zero-oracle Pass-1 chunk checker inspects the candidate draft strictly against values parsed from the retrieved top-1 chunk itself—triggering a single corrective Pass-2 regeneration if any number, unary minus sign, attribution tag, or non-advice disclaimer is missing."

---

### Slide 10 — Methodology: Metrics, Controls & Exact Statistics (`8:50 – 10:05` | ~1 min 15 sec)
*[Visual cue: Point to the FFS equation pill on the left, then the exploratory vs. confirmatory split on the right.]*

> "Slide 10 explains how we evaluate these outputs deterministically without brittle LLM judges. After stripping dates and fiscal strings like `FY2025-26`, we extract numeric slots and score Financial Faithfulness against a fixed denominator `|G|`—4 slots for equities, 3 for funds—within a `±0.5%` relative tolerance. Keeping `|G|` fixed ensures that skipped difficult metrics score zero rather than artificially boosting precision through abstention. Beyond slot accuracy, our updated evaluation harness tracks strict bracketed `[Source: ...]` formatting separately from explicit feed mentions, checks non-advice disclaimers, logs unpenalized hallucinations on `IDEA`'s `null` Debt-to-Equity slot, and passes 12 automated `pytest` unit tests alongside a 387-slot manual audit. Statistically, because System C evolved iteratively while diagnosing System B on the 140-asset set, we treat those 140-asset C-versus-B comparisons transparently as exploratory, reporting exact finite-sample Wilcoxon signed-rank `p`-values, exact binomial Sign tests, dependent Cochran's `Q`, and claim-level exact McNemar tests. We then pair that with causal factorial isolation across 15 equities, a deterministic template floor at `0.0` seconds, a fair Hybrid Western-comma baseline, and zero-tuning holdout validation on 35 unseen assets."

---

### Slide 11 — Results (1/5): Benchmark Faithfulness & Significance (`10:05 – 11:15` | ~1 min 10 sec)
*[Visual cue: Gesture toward Figure 5.1 bars across cohorts, then highlight the KPI numbers and exploratory p-values on the right.]*

> "Now looking at the empirical results on Slide 11 and Figure 5.1: System A collapsed to `0.71%` mean FFS—matching only 4 of 519 claims (`0.00%` across all 40 mutual funds). Vector RAG System B climbed to `98.21%` overall and `100.00%` across mutual funds, but slipped to `95.00%` on NIFTY 50 equities due to 10 scale collapses across five mega-caps. System C eliminated every equity collapse—reaching `100.00%` across all 100 equities and **`99.76%` overall per-asset FFS** (`518` of `519` verified claims, `99.81%` micro accuracy)—while trailing System B slightly on funds (`99.17%` vs `100.0%`) due to a single live retrieval swap on scheme `150677`. Statistically, both RAG pipelines outperform System A cleanly (`p <= 2.02e-10`, rank-biserial `1.000`). Between System C and B, 134 of 140 assets tie at `1.00`, leaving 5 equity wins and 1 fund loss: exact Wilcoxon yields `p = 0.0313` (rank-biserial `0.905`), the exact binomial Sign test gives `p = 0.1094`—reflecting that small non-tied count—while across all 519 paired claim slots, Cochran's `Q` reaches `1,008.35` and exact paired McNemar gives **`p = 0.0059`**."

---

### Slide 12 — Results (2/5): Error Decomposition, Governance & Sweep (`11:15 – 12:15` | ~1 min)
*[Visual cue: Reference the stacked bars on Figure 5.2 left, then attribution/disclaimer bars on Figure 5.2 right.]*

> "Slide 12 unpacks claim-level errors and governance checks in Figure 5.2. In System A, equity failure was predominantly fabrication (`324` hallucinations vs `71` abstentions), whereas unknown mutual funds triggered calibration refusal (`8` hallucinations vs `111` abstentions, Fisher's `p = 5.88e-53`). On the right panel, after fixing our legacy regex so casual code mentions no longer count as citations, Systems A and B both show `0.00%` explicit attribution and disclaimer presence—matching what their prompts asked for—while System C delivers **`97.86%` explicit source attribution** (`137` of `140`), `57.86%` strict `[Source: ...]` bracket tags, and **`98.57%` non-advice disclaimers** (`138` of `140`). Crucially, across tolerance thresholds from `±0.1%` out to `±2.0%`, System B stays completely frozen at `98.21%` (`509/519`), proving its 10 misses are true structural magnitude jumps, not rounding noise."

---

### Slide 13 — Results (3/5): Factorial Isolation & 35-Asset Holdout (`12:15 – 13:35` | ~1 min 20 sec)
*[Visual cue: Emphasize Figure 5.7 Panel A first ("0/5 vs 5/5"), then Panel B on the unseen 35-asset holdout.]*

> "Slide 13 presents one of the most revealing updates in the study—Figure 5.7—where we separate System C's bundled changes cleanly. In Panel A's 15-equity factorial ablation, stripping `.0`, injecting Western three-digit commas, or injecting Indian 2-2-3 commas directly inside the dense multi-year table rescued **zero of the five** failing mega-caps—staying at `50.0%` on that cohort. In contrast, placing those exact unformatted bare floats inside a prominent top `[NORMALIZED ANCHORS]` header block rescued **all five mega-caps (`100.0%`)** on the very first pass. So while Indian 2-2-3 commas localize Crore readability, structural isolation ahead of dense historical tables is the causal fix for magnitude collapse—and a deterministic f-string template already hits `100%` at `0.0` seconds, clarifying that LLMs contribute natural narrative framing rather than arithmetic extraction. Panel B confirms out-of-sample generalization with zero retuning across 35 unseen NIFTY Midcap 150 and AMFI assets inside a 175-document store: Hybrid RRF scored **`100.0% Recall@1`** against `94.29%` for Dense RAG (fixing misses on `GODREJIND` and `UPL`), while System C reached **`100.0%` across FFS, explicit citations, and disclaimers**, outperforming unfiltered Dense (`94.29%`) and recovering `17%` missing disclaimers over a fair Western-comma Hybrid baseline (`99.05%` automated / `100%` prose truth, `82.86%` disclaimers)."

---

### Slide 14 — Results (4/5): Negative-CAGR Isolator & Pass-2 Loop (`13:35 – 14:40` | ~1 min 5 sec)
*[Visual cue: Point to the orange/purple lollipop shifts on Figure 5.6 Panel B, then read the isolator proof.]*

> "Slide 14 examines Pass-1 negative-CAGR behavior in Figure 5.6. On mutual funds, Pass 1 of System C slipped to `91.67%` chunk alignment across 10 negative 1-Year CAGR funds—six dropped the minus sign directly, and four drifted via `1 - |x|` complement arithmetic such as `-0.67%` becoming `+0.33%`. However, System B emitted all 40 mutual funds cleanly with **zero sign errors** under identical BPE tokens, proving the regression originated inside System C's Pass-1 instruction phrasing rather than tokenization. Our negative-CAGR prompt isolator confirmed this directly: adding one explicit instruction requiring `-` signs to be retained fixes **all 10 funds (`100.0%`) on Pass 1** without Pass 2. On efficiency, 125 of System C's 136 Pass-2 triggers (`91.9%`) fired purely for omitted citations or disclaimers—so attaching static suffixes deterministically outside the LLM cuts roughly 90% of Pass-2 calls inside our measured `~2.58 GB` peak memory footprint (`11.77 s` median latency)."

---

### Slide 15 — Discussion: Case Trace, Distractor Controls & Audit (`14:40 – 15:50` | ~1 min 10 sec)
*[Visual cue: Point briefly down the Reliance comparison, then summarize the three bottom cards honestly.]*

> "Slide 15 shows this end-to-end on Reliance Industries alongside our validation audits and honest failure boundaries. System A fabricates revenue and profit (`0.25` FFS), System B collapses `11,99,033` Crore by 1,000x to `₹1199.33` Crore (`0.50`), and System C outputs the exact figures, inline `[Source:]` tag, and non-advice disclaimer (`1.00`). Across our stratified **105-output, 387-slot manual audit**, binary PASS/FAIL agreement between automated scoring and human labels was **`100.0%`**, with 3 minor scalar parse glitches only inside already-failed System A outputs and 20 C / 2 B verified extra claims like Market Cap. Under equalized-length distractor controls, Prompt-A dropped from `5%` to `0%`, while our padded clean-context control (`90%`) vs. System C (`100%`) confirmed grounding comes from matching evidence. On noisy short-form queries without full suffixes, Hybrid RRF maintained **`97.86% Recall@1`** against `15.7%` exact ticker matching. Finally, we report three transparent limits: the single live sibling-fund swap (`150677` matching `151727`, flagged clearly by the source tag), unpenalized Debt-to-Equity ratio hallucinations when `IDEA` had `null` ground truth (`25.64%`), and two omitted closing disclaimers."

---

### Slide 16 — Conclusion & Future Work (`15:50 – 16:50` | ~1 min)
*[Visual cue: Scan down Table 6.1, then summarize the five prioritized engineering recommendations on the bottom right.]*

> "To conclude on Slide 16, Table 6.1 closes all five research questions cleanly: RAG eliminates memory hallucinations (RQ1), top normalized header anchors drive mega-cap rescue while Hybrid RRF solves unseen retrieval misses (RQ2), asset structure drives distinct failure patterns across equities and funds (RQ3), and residual errors plus length confounders are fully isolated (RQ4 and RQ5). Based on our empirical findings, I propose five prioritized recommendations for production deployment: First, reject Pass-1 chunks whose header identifiers mismatch user tickers to prevent swaps like `150677`. Second, move static citations and disclaimers outside the model alongside explicit Pass-1 minus-sign rules to remove ~90% of Pass-2 retries. Third, enforce negative assertions on declared `null` slots and precision auditing on extra claims. Fourth, ingest live NSE XBRL and monthly AMC PDF factsheets. And fifth, conduct human investor readability studies alongside 7B–8B multilingual testing."

---

### Slide 17 — Key Literature, Repository & Datasets (`16:50 – 17:15` | ~25 sec)
*[Visual cue: Gesture cleanly to the clickable GitHub repository and dataset links on the right.]*

> "Slide 17 summarizes the key literature and provides direct clickable links to the entire open-source repository, `rag_system.py`, `evaluation.py`, our interactive HTML dashboard explorer, and all verified JSON outputs spanning the 140 benchmark assets, factorial ablations, 105-output audit, and 35 unseen holdout securities."

---

### Slide 18 — Thank You (`17:15 – 17:35` | ~20 sec)
*[Visual cue: Look directly at the camera, smile, pause clearly before stopping recording.]*

> "Everything presented today—all benchmark scripts, processed JSON datasets, and 12 automated tests—is publicly reproducible offline inside 8 GB of RAM. Thank you once again to my supervisor Shubham K Gupta and the assessment team for your time and review."
