# Easy-to-Deliver 23-Slide Speaker Script (~17–18 Minutes)

**Presentation File:** `docs/submission/05_Final_Presentation.pdf` (`23` Slides)  
**Target Runtime:** **`15–20 minutes`** (~`16.5–18 minutes` at a comfortable ~130 words/min pace, including slide transitions)  
**Delivery Tips:** Keep your webcam on so your **face stays clearly visible**. Speak naturally — short everyday sentences, brief 1-second pause on each slide change.

---

### Slide 1 — Title Cover (`0:00 – 0:30` | ~30 sec)
*[Action: Smile at the camera, speak clearly and steadily.]*

> "Hello everyone, and thank you for watching my thesis presentation. My name is Prakhar Katyayan, presenting *Grounding the Explanation: A Retrieval-Augmented Approach to Reducing Factual Hallucination in AI-Generated Investment Summaries for Indian Retail Investors*. In plain terms, this project explains why small offline AI models make major number errors on Indian stocks and mutual funds, and how we engineered and tested a reliable local fix."

---

### Slide 2 — Agenda (`0:30 – 1:05` | ~35 sec)
*[Action: Glance smoothly across the six chapter circles.]*

> "Slide 2 outlines our talk following the six thesis chapters: Chapter 1 introduces the problem and goals. Chapter 2 reviews existing research gaps. Chapter 3 explains the three AI pipelines we built and how we test them. Chapter 4 analyses our Indian dataset and why errors occur. Chapter 5 walks through our benchmark results, ablations, holdout tests, and manual audit. Chapter 6 closes with conclusions, practical next steps, and links."

---

### Slide 3 — Background & Problem Statement (`1:05 – 1:55` | ~50 sec)
*[Action: Point to the left problem box, then the right privacy/regulatory box.]*

> "Starting Chapter 1 on Slide 3: Millions of Indian retail investors use apps and SIPs and want fast financial summaries. To protect privacy and eliminate cloud costs, we want a compact 3-billion-parameter model running completely offline on a normal laptop under 3 GB of memory.
>
> However, unmodified offline AI fails in three ways here. First, without source documents, the model guesses outdated figures. Second, Indian filings report numbers in INR Crore using lakh commas — like `11,99,033` Crore — and dense financial tables cause small AI models to misplace decimals by 100x or 1,000x. Third, Indian groups share similar names like multiple `TATA` companies or index funds, causing basic search to pick the wrong fund. Meanwhile, SEBI and the RBI expect clear source citations and non-advice disclaimers."

---

### Slide 4 — Aim, Objectives & Scope (`1:55 – 2:45` | ~50 sec)
*[Action: Gesture toward Table 1.1 on left, Scope box on right.]*

> "Slide 4 maps our main goal and four objectives across Table 1.1. Our aim is to test whether verified documents, cleaner formatting, and a simple self-check loop stop number hallucinations offline.
>
> Objective 1 builds our benchmark of 140 Indian assets — 100 NIFTY 100 stocks plus 40 AMFI mutual funds pinned to November 2026 — giving 519 real target numbers, plus 35 unseen mid-cap stocks and funds kept completely separate for holdout validation. Objective 2 tests three AI pipelines plus extra ablation variants. Objective 3 checks unfiltered search reliability and runs manual audits. Objective 4 tests whether irrelevant padding changes accuracy. Missing numbers, like Vodafone Idea's Debt-to-Equity ratio, stay honestly `null`."

---

### Slide 5 — Literature Review & Research Gap (`2:45 – 3:40` | ~55 sec)
*[Action: Scan across top three boxes, then bottom row of Table 2.1.]*

> "Chapter 2 on Slide 5 reviews three research gaps. First, studies show AI struggles with large numbers because text tokenizers chop digits inconsistently, while black-box consistency checks like SelfCheckGPT do not work when randomness is turned off at temperature zero. Second, basic semantic search often confuses look-alike names and ticker symbols, which hybrid vector-plus-keyword search fixes. Third, frameworks like CRAG use extra web search — breaking offline privacy — while critic-model approaches like FAVA or Self-RAG need too much memory for an 8 GB laptop.
>
> As Table 2.1 shows, U.S. finance benchmarks like FinQA, FinanceBench, and FAITH focus on dollar tables rather than Indian Crore scales, negative return signs, or SEBI disclaimers. Our System C addresses all of those gaps locally."

---

### Slide 6 — Methodology: Three AI Systems (`3:40 – 4:30` | ~50 sec)
*[Action: Point across System A, B, C, and the 7 bottom steps.]*

> "Chapter 3 on Slide 6 compares three systems using the exact same local `llama3.2:3b` model at zero temperature so every output is repeatable.
>
> System A uses Prompt-Only memory and tells the model to admit if it is unsure. We also built a simple Python template baseline — getting 100% accuracy in zero seconds — to isolate what the AI actually adds in writing natural text. System B simulates basic Vector RAG: we pre-filter by ticker and pass raw unformatted tables without asking for source tags or disclaimers. System C removes cheat filters and follows the seven steps below: it combines vector plus keyword search, puts clean summary numbers right at the top ahead of tables, writes a draft, and checks that draft against the retrieved chunk before fixing mistakes in Pass 2."

---

### Slide 7 — End-to-End Architecture Flowchart (`4:30 – 5:05` | ~35 sec)
*[Action: Follow the arrows in Figure 3.1 from left to right.]*

> "Slide 7 visualizes the complete flow in Figure 3.1. Screener.in stock disclosures and AMFI fund records feed one unified dual index combining ChromaDB vectors and Okapi BM25 keyword search, including custom token rules keeping tickers like `M&M` intact. Unlike Systems A and B, System C checks its own Pass-1 draft strictly against the retrieved top-1 chunk — never touching the test answer key — and fixes any missing numbers, signs, source tags, or disclaimers in Pass 2."

---

### Slide 8 — How We Score & Test Results (`5:05 – 5:55` | ~50 sec)
*[Action: Point to FFS equation box on left, testing notes on right.]*

> "Slide 8 shows how we grade outputs deterministically. Our scorer strips out dates like `2025` so years are never misread as revenue, extracts each target metric, and checks whether it matches truth within `±0.5%`. Crucially, we divide by the full fixed count of expected facts (`|G|`) so the AI cannot boost its score by skipping hard numbers.
>
> We also score strict `[Source: ...]` tags separately from general source mentions, log invented numbers on `null` fields, and verify the pipeline with 12 automated tests plus a manual audit of 105 outputs. Because we refined System C after studying System B on the 140 assets, we report those main tests transparently as exploratory using exact paired tests, alongside a clean 35-asset unseen holdout inside roughly 2.58 GB RAM."

---

### Slide 9 — Dataset Composition & Edge Cases (`5:55 – 6:35` | ~40 sec)
*[Action: Glance across Tables 4.1, 4.2, and hardware box.]*

> "Chapter 4 on Slide 9 describes our data. Table 4.1 covers 140 benchmark assets with 519 target claims, plus 35 unseen Midcap and AMFI holdout assets inside a 175-document store. Table 4.2 shows broad sector coverage across 23 financial firms, autos, manufacturing, healthcare, metals, and IT. Table 4.3 highlights realistic difficulty: revenue spans under 1,000 Crore to nearly 12 lakh Crore at Reliance, IndiGo reported negative profit of minus 4,105 Crore, and 18 of 40 mutual funds had negative 1-year returns."

---

### Slide 10 — Number Splitting & Sign Error Insight (`6:35 – 7:20` | ~45 sec)
*[Action: Point to Figure 4.3 Panel A vs Panel B and bottom-right card.]*

> "Slide 10 examines why formatting affects small models in Figure 4.3. Without commas, seven-digit numbers like `1199033.0` split awkwardly into five irregular token pieces, losing clear lakh-crore boundaries, whereas Indian 2-2-3 commas keep place values structured.
>
> Look closely at the mutual-fund return `-1.27%` at the bottom right: it splits into the exact same tokens in both System B and System C. Yet System B made zero minus-sign errors across all 40 funds! That immediately told us System C's Pass-1 sign drops came from its Pass-1 prompt instructions, not tokenization."

---

### Slide 11 — Where Mega-Cap Scale Errors Happened (`7:20 – 7:55` | ~35 sec)
*[Action: Point to the five red/orange spikes in Figure 4.2.]*

> "Figure 4.2 on Slide 11 shows where System B failed. Out of 100 companies, 95 passed cleanly — including HDFC Bank. All 10 scale collapses clustered inside just five giant firms above `1.94 lakh` Crore revenue: Reliance, Grasim, ICICI Bank, Mahindra & Mahindra, and Tata Motors Passenger Vehicles. Mutual funds have short single-line records without huge five-year tables, so System B scored 100% on funds."

---

### Slide 12 — Search Accuracy & Noisy Investor Queries (`7:55 – 8:40` | ~45 sec)
*[Action: Reference top table (Tables 4.5 & 4.7) and bottom miss clusters (Table 4.6).]*

> "Slide 12 tests unfiltered search across all 140 documents without ticker cheat filters. Dense vector search missed 11 queries (8 on the persisted store), confusing similar prefixes like `TATA*` and `M&M`. Keyword BM25 fixed most stems, missing just two homographs. Combining them with Hybrid RRF achieved **100.0% top-1 accuracy** across every boost weight down to `0.002`. Even on stripped messy queries — where exact ticker matching drops to `15.7%` — Hybrid RRF hit **`97.86%` top-1 accuracy** and `100%` within the top 3."

---

### Slide 13 — Main Benchmark Results (`8:40 – 9:30` | ~50 sec)
*[Action: Point to Figure 5.1 bars, KPI boxes, and Table 5.2.]*

> "Entering Chapter 5 Results on Slide 13 and Figure 5.1: Without documents, Prompt-Only System A achieved only **`0.71%` faithfulness** — matching just 4 out of 519 claims (`0%` on funds). Vector RAG System B jumped to **`98.21%` overall** and `100%` on funds, but fell to `95%` on NIFTY 50 stocks (`846.63%` mean claim error).
>
> System C achieved **`100.00%` across all 100 equities** and **`99.76%` overall** (`518/519` claims), trailing B slightly on funds (`99.17% vs 100%`) due to one fund swap (`150677`). In Table 5.2, 134 assets tied at 100%, leaving 5 wins for C and 1 loss: exact Wilcoxon gives `p = 0.0313`, the Sign test gives `p = 0.1094`, while claim-level exact McNemar gives **`p = 0.0059`**."

---

### Slide 14 — Error Types & Attribution Checks (`9:30 – 10:15` | ~45 sec)
*[Action: Point to Figure 5.2 error bars on left, governance bars on right.]*

> "Slide 14 shows error breakdown and provenance checks in Figure 5.2. On stocks, System A invented `324` values (`71` refusals), whereas on unfamiliar funds it refused `111` times (`40/40` on 1-year returns). On the right, after fixing our regex so casual ticker echoes no longer count, Systems A and B show `0%` attribution and disclaimers since their prompts never asked for them. System C hit **`97.86%` explicit source attribution** (`137/140`), `57.86%` strict `[Source: ...]` tags, and **`98.57%` disclaimers**."

---

### Slide 15 — Negative-CAGR Sign Bug & Prompt Fix (`10:15 – 10:55` | ~40 sec)
*[Action: Trace Figure 5.6 Panel B lollipop lines.]*

> "Slide 15 highlights a key Pass-1 insight in Figure 5.6. System C misreported 10 of 18 loss-making funds on Pass 1: six dropped the minus sign (`-1.27% -> 1.27%`), and four flipped via `1 minus x` arithmetic like turning `-0.67%` into `+0.33%`. Since System B got all 40 funds right, our isolated prompt experiment proved that adding one explicit rule to preserve `-` signs recovers **10 out of 10 (`100%`) right on Pass 1**."

---

### Slide 16 — Distractor & Length Controls (`10:55 – 11:35` | ~40 sec)
*[Action: Gesture toward Figure 5.3 right panel bars.]*

> "Slide 16 checks Objective 4: does longer context alone explain better scores? Feeding Prompt-A equal-length padding from unrelated companies dropped accuracy from `5%` to `0%`, causing it to copy wrong-company numbers like Mahindra's debt ratio onto Adani Enterprises. Because our initial 10-firm test included all 5 mega-cap failures (`75%` for B vs `95%` population), our neutral `Padded Clean+PNB Control` confirmed `90%` accuracy vs `100%` for System C — proving grounding relies on matching evidence."

---

### Slide 17 — Factorial Experiment & Unseen 35-Asset Holdout (`11:35 – 12:40` | ~1 min 5 sec)
*[Action: Emphasize Figure 5.7 Panel A (`0/5` vs `5/5`) and Panel B (Holdout), plus Table 5.8.]*

> "Slide 17 presents our centerpiece factorial ablation and unseen holdout test in Figure 5.7. Because System C changed retrieval, formatting, anchors, and Pass 2 together, Panel A tests each piece independently across 15 equities. Formatting numbers inside dense multi-year tables with stripped `.0`, Western commas, or Indian 2-2-3 commas rescued **zero of five (`50%`)** mega-cap failures. In contrast, lifting bare unformatted numbers into a top `[NORMALIZED ANCHORS]` header rescued **all five (`100%`)**. That proves clean layout ahead of dense tables is the real fix, while commas preserve local readability — and our `0.0 s` template hitting `100%` shows the AI adds fluent prose rather than math.
>
> In Panel B, testing 35 brand-new Midcap and AMFI assets inside a 175-doc index without retuning achieved **`100%` Hybrid R@1** vs `94.29%` Dense (`GODREJIND`, `UPL` misses), and **`100%` System C** across accuracy, attribution, and disclaimers vs `94.29%` Dense and `99.05%` (`82.86%` disclaimer) Fair Hybrid. Table 5.8 shows System B stays frozen at `98.21%` even at `±2%` tolerance — proving big scale jumps, not rounding."

---

### Slide 18 — Pass-2 Retries & Memory Footprint (`12:40 – 13:20` | ~40 sec)
*[Action: Point to Figure 5.5 trigger bars and latency boxplots.]*

> "Slide 18 reviews compute cost and retries in Figure 5.5. Across 140 benchmark runs, 4 passed on Pass 1, 11 fixed numeric issues (`IDEA` plus the 10 prompt-fixable negative CAGRs), and **125 out of 136 retries (`91.9%`)** fired just because the AI omitted the closing citation or disclaimer. Appending static tags in Python eliminates nearly 90% of retries. Peak memory measured just **`2.58 GB`** total (`11.77 s` median), and a corrupted-chunk test hit `100%` against the chunk (`75%` vs truth), confirming Pass 2 is strictly a copy-verifier."

---

### Slide 19 — Real Example, Manual Audit & Honest Limits (`13:20 – 14:20` | ~1 min)
*[Action: Glance across the Reliance trace, then cover the three bottom audit boxes.]*

> "Slide 19 shows a real Reliance example beside our validation audit and limitations. System A invents numbers (`0.25`), System B collapses `11,99,033` Crore by 1,000x to `₹1199.33` (`0.50`), and System C reports every target plus `[Source:]` and disclaimer (`1.00`), along with verified Market Cap.
>
> Across **105 outputs (387 slots)** checked by hand, automated scoring matched human labels **`100.0%`** on binary pass/fail (with 3 small parsing artifacts inside already-failed System A drafts). We also highlight three limits: one live sibling swap (`150677` retrieved `151727`, exposed clearly by its source tag); unpenalized fabricated ratios when `IDEA`'s `D/E` is `null` plus two dropped disclaimers; and slot accuracy does not measure human readability — framing Pass 2 as chunk-grounded Self-Refine rather than web CRAG."

---

### Slide 20 — Conclusions & Five Recommendations (`14:20 – 15:20` | ~1 min)
*[Action: Scan Table 6.1, 4 Key Contributions, and Recommendations 1–5.]*

> "Chapter 6 on Slide 20 closes all five research questions: RAG removes memory invention (RQ1), top header anchors solve mega-cap scaling while Hybrid RRF prevents retrieval misses (RQ2), asset layout splits equity collapses from fund sign drops (RQ3), and residual bounds plus length controls are explained (RQ4 and RQ5).
>
> For deployment, I suggest five clear next steps: First, verify ticker IDs in chunk headers before Pass 1 to block swaps like `150677`. Second, attach static tags outside the AI and keep explicit Pass-1 minus rules to cut ~90% of retries. Third, check for hallucinated text on `null` fields like `IDEA` and verify extra claims. Fourth, ingest live NSE XBRL and monthly AMC PDFs. Fifth, test real investor readability alongside larger 7B–8B multilingual models."

---

### Slides 21 & 22 — References, Code & Published Datasets (`15:20 – 15:50` | ~30 sec)
*[Action: Spend ~15s showing Slide 21 references, ~15s on Slide 22 clickable GitHub links.]*

> "Slides 21 and 22 list all 54 cited academic, software, and Indian regulatory sources alongside clickable links to Screener.in, AMFI, NSE, our public GitHub repository, `rag_system.py`, `evaluation.py`, our interactive HTML dashboard, and all ten published JSON datasets spanning the 140 benchmark assets, ablations, 105-output audit, and 35 unseen holdouts."

---

### Slide 23 — Closing Thank You (`15:50 – 16:10` | ~20 sec)
*[Action: Look at the webcam, smile warmly, hold for 2 seconds before stopping recording.]*

> "Everything shown today — all scripts, raw logs, and 12 automated tests — runs reproducibly offline inside 8 GB of RAM. Thank you very much to my supervisor Shubham K Gupta and the evaluation team for watching. Thank you."
