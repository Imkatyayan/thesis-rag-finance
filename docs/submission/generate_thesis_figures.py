"""Generate publication-quality 300-DPI charts from verified thesis JSON deliverables."""

from collections import Counter
import json
import os
import statistics
import sys

REPO_ROOT = "/Users/prakharkatyayan/Desktop/thesis-rag-finance"
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np


OUT_DIR = os.path.join(REPO_ROOT, "docs/submission/figures")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def load_all():
    ev = json.load(open("data/processed/nifty100_llm_eval.json"))
    ret = json.load(open("data/processed/retrieval_benchmark.json"))
    ctrl = json.load(open("data/processed/context_control_eval.json"))
    return ev, ret, ctrl


def plot_fig3_1_architecture():
    fig, ax = plt.subplots(figsize=(11.5, 6.1))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 64)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#f8fafc", ec="#475569", lw=1.3, title_color="#0f172a", fs_t=8.5, fs_b=7.3):
        p = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.32,rounding_size=0.85",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3,
        )
        ax.add_patch(p)
        ax.text(x + w / 2, y + h - 1.2, title, ha="center", va="top",
                fontsize=fs_t, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + (h - 2.1) / 2, body, ha="center", va="center",
                fontsize=fs_b, color="#1e293b", linespacing=1.26, zorder=4)

    def arrow(x1, y1, x2, y2, color="#334155", rad=0.0, lw=1.3):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.3",
                            color=color, lw=lw, connectionstyle=f"arc3,rad={rad}"),
            zorder=5,
        )

    ax.text(
        50, 62.6,
        "Figure 3.1: Experimental Pipeline & Deterministic Two-Pass Verification Architecture (llama3.2:3b, temp = 0.0)",
        ha="center", va="top", fontsize=11.5, fontweight="bold", color="#0f172a",
    )

    # Left column: Data & Dual Indexes
    box(
        1.5, 38.2, 19.5, 19.3,
        "Verified Disclosures",
        "NSE / Screener.in (n=100)\n96 Consol. | 4 Standalone\n(TTM Rev, PAT, D/E, Prom%)\n\nAMFI NAV API (n=40)\n31 Passive | 9 Active MF\nPinned 2026-11-23\n(519 non-null slots; nulls kept)",
        fc="#f1f5f9", ec="#334155", lw=1.4,
    )
    box(
        1.5, 6.5, 19.5, 25.0,
        "Ingestion & Dual Index",
        "src/data_pipeline.py\nHTML/XBRL/PDF + 4Q TTM\n\nChromaDB HNSW (5.4 MB)\nall-MiniLM-L6-v2 Cosine\n\nOkapi BM25 (k1=1.5, b=0.75)\nRegex [a-z0-9]+(?:&...)\npreserves M&M & codes",
        fc="#f1f5f9", ec="#334155", lw=1.4,
    )
    arrow(11.2, 38.0, 11.2, 32.1, "#334155")

    # Swimlane A
    lane_a = FancyBboxPatch((23.5, 47.0), 75.0, 11.2, boxstyle="round,pad=0.3,rounding_size=0.8",
                            facecolor="#fef2f2", edgecolor="#dc2626", linewidth=1.2, zorder=1)
    ax.add_patch(lane_a)
    ax.text(24.7, 57.2, "System A: Prompt-Only Baseline (Zero Context)", fontsize=8.4, fontweight="bold", color="#991b1b")
    box(25.2, 48.1, 22.5, 7.2, "Non-Guessing Prompt", "No external documents;\ninstructed to abstain if unsure", fc="#ffffff", ec="#ef4444", fs_t=8.0, fs_b=7.1)
    box(52.0, 48.1, 18.0, 7.2, "Ollama llama3.2:3b", "Zero-shot parametric recall\n(temp = 0.0, 8 GB M1)", fc="#ffffff", ec="#ef4444", fs_t=8.0, fs_b=7.1)
    box(74.5, 48.1, 22.5, 7.2, "Target Output", "1-Paragraph Summary\nNo External Docs / Tools\nFixed-Slot FFS Audit", fc="#fee2e2", ec="#b91c1c", title_color="#991b1b", fs_t=8.0, fs_b=7.1)
    arrow(48.1, 51.7, 51.6, 51.7, "#dc2626")
    arrow(70.4, 51.7, 74.1, 51.7, "#dc2626")

    # Swimlane B
    lane_b = FancyBboxPatch((23.5, 32.8), 75.0, 12.2, boxstyle="round,pad=0.3,rounding_size=0.8",
                            facecolor="#fffbeb", edgecolor="#d97706", linewidth=1.2, zorder=1)
    ax.add_patch(lane_b)
    ax.text(24.7, 44.0, "System B: Conventional Vector RAG Baseline (Symbol-Filtered)", fontsize=8.4, fontweight="bold", color="#92400e")
    box(25.2, 33.9, 22.5, 8.2, "Oracle Dense Retrieval", "where={'symbol': sym}\nRaw floats fed unformatted\n(e.g., INR 1199033.0 Cr)", fc="#ffffff", ec="#f59e0b", fs_t=8.0, fs_b=7.0)
    box(52.0, 33.9, 18.0, 8.2, "Single-Pass LLM", "Quantized 3B decoder\nwithout numeric anchors", fc="#ffffff", ec="#f59e0b", fs_t=8.0, fs_b=7.0)
    box(74.5, 33.9, 22.5, 8.2, "Target Output", "Single-Pass Grounded Text\nRaw Chunk Floats Only\nNo Citation / Advice Rules", fc="#fef3c7", ec="#b45309", title_color="#92400e", fs_t=8.0, fs_b=7.0)
    arrow(21.4, 25.0, 24.8, 37.8, "#d97706", rad=-0.12)
    arrow(48.1, 38.0, 51.6, 38.0, "#d97706")
    arrow(70.4, 38.0, 74.1, 38.0, "#d97706")

    # Swimlane C
    lane_c = FancyBboxPatch((23.5, 1.5), 75.0, 29.2, boxstyle="round,pad=0.3,rounding_size=0.8",
                            facecolor="#eff6ff", edgecolor="#0284c7", linewidth=1.5, zorder=1)
    ax.add_patch(lane_c)
    ax.text(24.7, 29.7, "System C: Unfiltered Hybrid RRF + Normalized Anchors + Two-Pass Verification Loop", fontsize=8.4, fontweight="bold", color="#075985")

    # Upper row inside C (y = 17.6..27.4) -> 5.0-unit open corridor below (12.4..17.6)
    box(25.0, 17.6, 16.5, 9.8, "1. Hybrid RRF", "15 Dense + 15 BM25\nRRF (k=60) + Header\nOverlap (w=0.03)\nNo Symbol Filter", fc="#ffffff", ec="#0284c7", fs_t=7.8, fs_b=6.9)
    box(43.8, 17.6, 17.2, 9.8, "2. Anchor Prep", "2-2-3 Comma Grouping\n+ [NORMALIZED ANCHOR]\nHeader Block & Tag", fc="#ffffff", ec="#0284c7", fs_t=7.8, fs_b=6.9)
    box(63.3, 17.6, 14.5, 9.8, "3. Pass-1 LLM", "llama3.2:3b (T=0.0)\nGrounded Prose +\n[Source:] & Disclaimer", fc="#ffffff", ec="#0284c7", fs_t=7.8, fs_b=6.9)
    box(80.2, 17.6, 17.0, 9.8, "4. Regex Audit", "Deterministic Check vs\nTop-1 Chunk Only\n(Values + Attribution\n+ Non-Advice Suffix)", fc="#e0f2fe", ec="#0369a1", title_color="#075985", fs_t=7.8, fs_b=6.9)

    arrow(21.4, 19.0, 24.6, 22.5, "#0284c7")
    arrow(41.9, 22.5, 43.4, 22.5, "#0284c7")
    arrow(61.4, 22.5, 62.9, 22.5, "#0284c7")
    arrow(78.2, 22.5, 79.8, 22.5, "#0284c7")

    # Lower row inside C (y = 2.7..11.8)
    box(43.8, 2.7, 24.5, 9.0, "5. Pass-2 Regenerate", "Triggered If Draft Fails\nChunk Slots, Source Tag,\nor Disclaimer Presence", fc="#ffffff", ec="#0284c7", fs_t=7.8, fs_b=6.9)
    box(72.5, 2.7, 24.7, 9.0, "6. Verified Output", "Slot-Grounded Summary +\nInline Feed Attribution +\nInformational Disclaimer", fc="#dbeafe", ec="#0369a1", title_color="#075985", fs_t=7.8, fs_b=6.9)

    # Clean corridor arrows with padded labels
    arrow(83.5, 17.3, 57.5, 12.1, "#0284c7", rad=0.06)
    ax.text(72.5, 14.9, "Fail Chunk Audit", fontsize=7.0, fontweight="bold", color="#0369a1", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#eff6ff", edgecolor="none"), zorder=6)

    arrow(93.0, 17.3, 93.0, 12.1, "#059669")
    ax.text(93.0, 14.9, "Pass Audit", fontsize=7.0, fontweight="bold", color="#047857", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#eff6ff", edgecolor="none"), zorder=6)

    arrow(68.7, 7.2, 72.1, 7.2, "#0284c7")

    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig3_1_architecture_pipeline.png"), dpi=300)
    plt.close()


def plot_fig4_1_corpus_composition(ev):
    inds = Counter(r["industry"] for r in ev["results"])
    major = [
        ("Financial Services (9 Banks)", inds["Financial Services"]),
        ("Capital Goods", inds["Capital Goods"]),
        ("Automobile & Auto", inds["Automobile and Auto Components"]),
        ("Metals & Mining", inds["Metals & Mining"]),
        ("Healthcare", inds["Healthcare"]),
        ("FMCG", inds["Fast Moving Consumer Goods"]),
        ("Power", inds["Power"]),
        ("Oil, Gas & Fuels", inds["Oil Gas & Consumable Fuels"]),
        ("Information Tech.", inds["Information Technology"]),
    ]
    major_names = {
        "Financial Services", "Capital Goods", "Automobile and Auto Components",
        "Metals & Mining", "Healthcare", "Fast Moving Consumer Goods",
        "Power", "Oil Gas & Consumable Fuels", "Information Technology",
    }
    other_cnt = sum(v for k, v in inds.items() if k not in major_names)
    major.append(("Other Sectors (8 Industries)", other_cnt))
    major_rev = list(reversed(major))

    labels_l = [m[0] for m in major_rev]
    vals_l = [m[1] for m in major_rev]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.8))

    y = np.arange(len(labels_l))
    bar_colors = ["#94a3b8"] + ["#0284c7"] * 8 + ["#0369a1"]
    bars = ax1.barh(y, vals_l, 0.66, color=bar_colors, alpha=0.92)
    for bar, v in zip(bars, vals_l):
        ax1.text(v + 0.4, bar.get_y() + bar.get_height() / 2, f"{v}", va="center", ha="left", fontsize=8.2, fontweight="bold")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels_l, fontsize=8.3)
    ax1.set_xlim(0, 27)
    ax1.set_xlabel("Equity Constituents (Total n = 100)")
    ax1.set_title("NSE NIFTY 100 Industry Classification")
    ax1.grid(axis="x", linestyle="--", alpha=0.3)

    cohorts = ["NIFTY 50\nEquities", "NIFTY Next 50\nEquities", "Passive Index\nMF (AMFI)", "Active Equity\nMF (AMFI)"]
    assets_cnt = [50, 50, 31, 9]
    claims_cnt = [200, 199, 93, 27]
    cx = np.arange(len(cohorts))
    cw = 0.34
    b_a = ax2.bar(cx - cw / 2, assets_cnt, cw, label="Assets (N = 140)", color="#64748b")
    b_c = ax2.bar(cx + cw / 2, claims_cnt, cw, label="Auditable Claim Slots |G| (Total = 519)", color="#059669")
    for bars in (b_a, b_c):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{int(h)}", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.set_xticks(cx)
    ax2.set_xticklabels(cohorts, fontsize=8.3)
    ax2.set_ylim(0, 255)
    ax2.set_ylabel("Count (Assets & Ground-Truth Slots)")
    ax2.set_title("Benchmark Slots & Provenance Scope")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True)
    ax2.text(
        0.48, 0.61,
        "96 Consolidated | 4 Standalone\n(POWERINDIA, IRFC, SBILIFE, ENRIN)\nIDEA D/E & Fund TER kept null",
        transform=ax2.transAxes, fontsize=7.5, color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8fafc", edgecolor="#cbd5e1"),
    )

    plt.suptitle("Figure 4.1: Multi-Asset Corpus Composition, Sectoral Coverage & Verifiable Slots (N = 140)", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig4_1_corpus_composition.png"), dpi=300)
    plt.close()


def plot_fig4_2_root_cause_scale_collapse(ev):
    b_ok_x, b_ok_y = [], []
    b_fail_pts = []
    c_ok_x, c_ok_y = [], []
    c_fail_pts = []

    for grp in (ev["results"], ev["fund_results"]):
        for row in grp:
            sym = row.get("symbol") or str(row.get("scheme_code"))
            for sys_key, ok_x, ok_y, fail_list in [
                ("system_b", b_ok_x, b_ok_y, b_fail_pts),
                ("system_c", c_ok_x, c_ok_y, c_fail_pts),
            ]:
                for k, d in row[sys_key]["details"].items():
                    gt = d.get("ground_truth")
                    if gt is None:
                        continue
                    mag = max(abs(float(gt)), 0.01)
                    err = float(d.get("error_pct") or 0.0)
                    if d.get("error_type") == "verified":
                        ok_x.append(mag)
                        ok_y.append(err)
                    else:
                        fail_list.append((mag, err, sym, k, d.get("error_type"), gt, d.get("extracted")))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 5.0), gridspec_kw={"width_ratios": [1.38, 1.0]})

    ax1.axhspan(-0.08, 0.5, color="#dcfce7", alpha=0.6, zorder=0, label="Verified Band (|error| <= 0.5%)")
    ax1.axvspan(10000, 2800000, color="#fff7ed", alpha=0.55, zorder=0)
    ax1.axvline(10000, color="#ea580c", linestyle=":", linewidth=1.1, zorder=1)

    ax1.scatter(b_ok_x, b_ok_y, s=16, color="#94a3b8", alpha=0.45, zorder=2, label="System B Verified (509/519)")
    ax1.scatter(c_ok_x, c_ok_y, s=12, marker="^", color="#0284c7", alpha=0.55, zorder=3, label="System C Verified (518/519)")

    fx_b = [p[0] for p in b_fail_pts]
    fy_b = [p[1] for p in b_fail_pts]
    ax1.scatter(fx_b, fy_b, s=55, marker="D", color="#dc2626", edgecolor="#7f1d1d", linewidth=0.8, zorder=5,
                label="System B Scale Collapses (10/519)")

    fx_c = [p[0] for p in c_fail_pts]
    fy_c = [p[1] for p in c_fail_pts]
    ax1.scatter(fx_c, fy_c, s=68, marker="*", color="#0284c7", edgecolor="#0f172a", linewidth=0.6, zorder=6,
                label="System C Residual (AMFI 150677)")

    # Clean non-overlapping callouts pointing to cluster centers / extremes
    ax1.annotate("PAT x1,000 Collapses:\nTMPV, GRASIM, M&M, ICICIBANK\n(99,900% error)",
                 xy=(2197, 99900), xytext=(90, 12000),
                 fontsize=6.9, color="#7f1d1d", fontweight="bold",
                 arrowprops=dict(arrowstyle="-|>,head_length=0.4", color="#dc2626", lw=0.8))

    ax1.annotate("Rev x100 Collapses:\nGRASIM, ICICIBANK,\nM&M, TMPV (~9,900%)",
                 xy=(194234, 9900), xytext=(90, 820),
                 fontsize=6.9, color="#7f1d1d", fontweight="bold",
                 arrowprops=dict(arrowstyle="-|>,head_length=0.4", color="#dc2626", lw=0.8))

    ax1.annotate("RELIANCE div 1,000:\nRev 1,199.33 & PAT 95.62 Cr\n(99.9% loss)",
                 xy=(95625, 99.9), xytext=(90, 26),
                 fontsize=6.9, color="#7f1d1d", fontweight="bold",
                 arrowprops=dict(arrowstyle="-|>,head_length=0.4", color="#dc2626", lw=0.8))

    for mag, err, sym, k, _et, _gt, _ex in c_fail_pts:
        ax1.annotate(f"AMFI {sym} (0.54%)", xy=(mag, err), xytext=(22, 4.2),
                     fontsize=7.0, color="#075985", fontweight="bold",
                     arrowprops=dict(arrowstyle="-|>,head_length=0.4", color="#0284c7", lw=0.8))

    ax1.text(28000, 1300, "High-Magnitude INR Crore Zone\n(Raw floats fracture in BPE)",
             fontsize=7.1, color="#9a3412", fontweight="bold", va="center")
    ax1.text(0.015, 380, "MF NAVs (<800) &\nRatios: 0 Sys B\nScale Collapses",
             fontsize=7.1, color="#334155")

    ax1.set_xscale("log")
    ax1.set_yscale("symlog", linthresh=1.0)
    ax1.set_xlim(0.007, 3200000)
    ax1.set_ylim(-0.08, 420000)
    ax1.set_xlabel("Ground-Truth Absolute Magnitude |g_i| (Log Scale)")
    ax1.set_ylabel("Claim Relative Error (%) [Symlog]")
    ax1.set_title("Magnitude vs. Relative Error Across All 519 Claims")
    ax1.grid(True, which="major", linestyle="--", alpha=0.28)
    ax1.legend(loc="upper left", fontsize=6.9, frameon=True)

    # Right panel: Mechanism card
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 10)
    ax2.axis("off")
    ax2.set_title("Root Cause & Canonical 2-2-3 Fix Mechanics")

    cards = [
        (6.90, 2.70, "#f8fafc", "#64748b", "#334155",
         "1. Why Mutual Funds Never Scale-Shifted (RQ3)",
         "NAV scalars (12.85–789.57) & CAGRs (e.g., 5.52%)\nfit short BPE digit tokens cleanly.\nResult: System B Mutual Funds = 100.00% FFS"),
        (3.55, 2.90, "#fef2f2", "#dc2626", "#991b1b",
         "2. Why System B Mega-Cap Equities Collapsed",
         "Raw ungrouped floats inside Vector RAG:\nRELIANCE: 1199033.0  ->  1,199.33 Cr  (div 1,000)\nGRASIM:   194234.0   ->  19,423,400 Cr (x100)\nTMPV PAT: -2197.0    ->  -2,197,000 Cr (x1,000)"),
        (0.20, 2.85, "#eff6ff", "#0284c7", "#075985",
         "3. Candidate Representation: Anchors + 2-2-3 Commas",
         "_format_indian_number formats 1199033.0 -> 11,99,033\nwhile System C also surfaces top [NORMALIZED ANCHORS].\nCausal role of format vs. anchors isolated in Ch. 5."),
    ]
    for cy, ch, fc, ec, tc, hdr, txt in cards:
        p = FancyBboxPatch((0.2, cy), 9.6, ch, boxstyle="round,pad=0.14,rounding_size=0.35",
                           facecolor=fc, edgecolor=ec, linewidth=1.3)
        ax2.add_patch(p)
        ax2.text(0.55, cy + ch - 0.35, hdr, fontsize=8.2, fontweight="bold", color=tc, va="top")
        ax2.text(0.55, cy + (ch - 0.85) / 2, txt, fontsize=7.5, color="#1e293b", va="center",
                 family="DejaVu Sans", linespacing=1.32)

    plt.suptitle("Figure 4.2: Empirical Magnitude Error Distribution & Tokenization Hypothesis Across 519 Claims", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig4_2_root_cause_scale_collapse.png"), dpi=300)
    plt.close()


def plot_fig1_three_system_ffs(ev):
    n50 = [r for r in ev["results"] if r.get("index_bucket") == "NIFTY 50"]
    nn50 = [r for r in ev["results"] if r.get("index_bucket") == "NIFTY Next 50"]
    pass_mf = [r for r in ev["fund_results"] if r.get("strategy_bucket") == "Passive Index Fund"]
    act_mf = [r for r in ev["fund_results"] if r.get("strategy_bucket") == "Active Equity Fund"]
    all_rows = ev["results"] + ev["fund_results"]

    cohorts = [
        ("Combined\n(N=140)", all_rows),
        ("NIFTY 50\n(n=50)", n50),
        ("NIFTY Next 50\n(n=50)", nn50),
        ("Passive MF\n(n=31)", pass_mf),
        ("Active MF\n(n=9)", act_mf),
    ]

    labels = [c[0] for c in cohorts]
    a_vals = [statistics.mean(x["system_a"]["ffs"] * 100 for x in grp) for _, grp in cohorts]
    b_vals = [statistics.mean(x["system_b"]["ffs"] * 100 for x in grp) for _, grp in cohorts]
    c_vals = [statistics.mean(x["system_c"]["ffs"] * 100 for x in grp) for _, grp in cohorts]

    x = np.arange(len(labels))
    w = 0.25
    fig, ax = plt.subplots(figsize=(10.5, 5.1))
    r1 = ax.bar(x - w, a_vals, w, label="System A: Prompt-Only", color="#dc2626", alpha=0.88)
    r2 = ax.bar(x, b_vals, w, label="System B: Conventional Vector RAG", color="#059669", alpha=0.88)
    r3 = ax.bar(x + w, c_vals, w, label="System C: Hybrid + Anchors + 2-Pass Verify", color="#0284c7", alpha=0.92)

    for bars in (r1, r2, r3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.8)

    ax.set_ylabel("Mean Financial Faithfulness Score (FFS %)")
    ax.set_title("Figure 5.1: Three-System Mean FFS Across Indian Equity & Mutual Fund Cohorts (llama3.2:3b, eps=0.5%)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 114)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False)
    fig.text(
        0.5, 0.01,
        "Wilcoxon Exact One-Sided (N=140): B>A (p=4.68e-31) | C>A (p=1.35e-31) | C>B (W=20.0, exact p=0.0313; Sign p=0.1094)",
        ha="center", fontsize=8.4, style="italic", color="#334155"
    )
    plt.tight_layout(rect=[0, 0.06, 1, 1])
    plt.savefig(os.path.join(OUT_DIR, "fig1_three_system_ffs.png"), dpi=300)
    plt.close()


def plot_fig2_error_taxonomy(ev):
    from src.evaluation import check_citation_and_guardrail
    stats = ev["system_stats"]
    systems = ["System A\n(Prompt-Only)", "System B\n(Vector RAG)", "System C\n(Hybrid+Verify)"]
    keys = ["system_a", "system_b", "system_c"]
    all_rows = ev["results"] + ev["fund_results"]
    cit_exp = [
        round(sum(1 for r in all_rows if check_citation_and_guardrail(r[k]["text"])["citation_present"]) / len(all_rows) * 100.0, 2)
        for k in keys
    ]
    cit_strict = [
        round(sum(1 for r in all_rows if check_citation_and_guardrail(r[k]["text"])["citation_strict_tag"]) / len(all_rows) * 100.0, 2)
        for k in keys
    ]

    verified = [stats[k]["verified_claims"] for k in keys]
    scale = [stats[k]["scale_shift_drift_claims"] for k in keys]
    val_hal = [stats[k]["value_hallucination_claims"] for k in keys]
    abstained = [stats[k]["abstained_claims"] for k in keys]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.9))
    x1 = np.arange(3)
    w = 0.48
    b1 = np.array(verified)
    b2 = np.array(scale)
    b3 = np.array(val_hal)
    b4 = np.array(abstained)

    ax1.bar(x1, b1, w, label="Verified (within +/-0.5%)", color="#10b981")
    ax1.bar(x1, b2, w, bottom=b1, label="Scale / Decimal Shift (10^k x)", color="#f59e0b")
    ax1.bar(x1, b3, w, bottom=b1 + b2, label="Value Hallucination", color="#ef4444")
    ax1.bar(x1, b4, w, bottom=b1 + b2 + b3, label="Abstained / Not Available", color="#64748b")
    for idx in range(3):
        ax1.text(idx, 528, f"Verified:\n{verified[idx]}/519", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(systems)
    ax1.set_ylabel("Claim Count (Total = 519 Claims)")
    ax1.set_ylim(0, 760)
    ax1.set_title("Claim-Level Error Taxonomy (519 Claims)")
    ax1.grid(axis="y", linestyle="--", alpha=0.3)
    ax1.legend(loc="upper center", ncol=2, fontsize=7.6, frameon=True)

    compl = [stats[k]["mean_completeness_pct"] for k in keys]
    cit = cit_exp
    adv = [stats[k]["non_advice_rate_pct"] for k in keys]
    x2 = np.arange(3) * 1.25
    w2 = 0.23
    r1 = ax2.bar(x2 - 1.5 * w2, compl, w2, label="Completeness %", color="#3b82f6")
    r2 = ax2.bar(x2 - 0.5 * w2, cit, w2, label="Explicit Source Feed %", color="#8b5cf6")
    r3 = ax2.bar(x2 + 0.5 * w2, cit_strict, w2, label="Strict [Source:] Tag %", color="#c084fc")
    r4 = ax2.bar(x2 + 1.5 * w2, adv, w2, label="Non-Advice Disclaimer %", color="#0ea5e9")
    for idx_b, bars in enumerate((r1, r2, r3, r4)):
        for bar in bars:
            h = bar.get_height()
            dy = 9.5 if idx_b == 0 and h > 95 else (2.0 if idx_b == 1 and h > 95 else 2.5)
            dx = -4 if idx_b == 0 and h > 95 else (3 if idx_b == 3 and h > 95 else 0)
            ax2.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(dx, dy), textcoords="offset points", ha="center", va="bottom", fontsize=6.4, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(systems)
    ax2.set_xlim(-0.65, x2[-1] + 0.65)
    ax2.set_ylabel("Compliance / Coverage (%)")
    ax2.set_ylim(0, 126)
    ax2.set_title("Completeness, Attribution & Disclaimer Presence")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)
    ax2.legend(loc="upper left", fontsize=7.2, frameon=True, ncol=2)

    plt.suptitle("Figure 5.2: Claim-Level Error Decomposition and Responsible-AI Governance Metrics", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig2_error_taxonomy.png"), dpi=300)
    plt.close()


def plot_fig3_retrieval_and_control(ret, ctrl):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.3, 4.7))

    methods = ["Dense Vector\n(Unfiltered)", "BM25 Sparse\n(Okapi)", "Hybrid RRF +\nHeader Rerank"]
    m_keys = ["dense_unfiltered", "bm25_sparse", "hybrid_rrf_rerank"]
    r1 = [ret[k]["metrics"]["overall"]["recall_at_1_pct"] for k in m_keys]
    r3 = [ret[k]["metrics"]["overall"]["recall_at_3_pct"] for k in m_keys]
    mrr = [ret[k]["metrics"]["overall"]["mrr_at_5"] * 100.0 for k in m_keys]

    x = np.arange(3)
    w = 0.25
    b1 = ax1.bar(x - w, r1, w, label="Recall@1 (%)", color="#ef4444")
    b2 = ax1.bar(x, r3, w, label="Recall@3 (%)", color="#f59e0b")
    b3 = ax1.bar(x + w, mrr, w, label="MRR@5 (x100)", color="#10b981")
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax1.annotate(f"{h:.1f}", xy=(bar.get_x() + bar.get_width() / 2, h),
                         xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=7.6)
    ax1.set_xticks(x)
    ax1.set_xticklabels(methods)
    ax1.set_ylim(85, 111.5)
    ax1.set_ylabel("Retrieval Score (%)")
    ax1.set_title("Open-Corpus Unfiltered Retrieval (N=140)")
    ax1.grid(axis="y", linestyle="--", alpha=0.3)
    ax1.legend(loc="upper left", ncol=3, fontsize=7.6, frameon=True)

    s = ctrl["summary"]
    ctrl_labels = ["Short\nPrompt-A", "Wrong-Chunk\nDistractor-A", "Vector RAG\n(System B)", "Hybrid+Verify\n(System C)"]
    ctrl_vals = [
        s["mean_short_prompt_a_pct"],
        s["mean_distractor_matched_len_pct"],
        s["mean_system_b_rag_pct"],
        s["mean_system_c_crag_pct"],
    ]
    colors = ["#ef4444", "#94a3b8", "#059669", "#0284c7"]
    bars = ax2.bar(np.arange(4), ctrl_vals, 0.5, color=colors)
    for bar in bars:
        h = bar.get_height()
        ax2.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=8.4, fontweight="bold")
    ax2.set_xticks(np.arange(4))
    ax2.set_xticklabels(ctrl_labels)
    ax2.set_ylim(0, 114)
    ax2.set_ylabel("Mean FFS (%)")
    ax2.set_title("Objective 4 Prompt-Length Distractor Control (N=10)")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)

    plt.suptitle("Figure 5.3: Open-Corpus Hybrid Retrieval Gain & Prompt-Length Confounder Control", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig3_retrieval_ablation.png"), dpi=300)
    plt.close()


def plot_fig4_megacap_rescue(ev):
    targets = ["GRASIM", "ICICIBANK", "M&M", "RELIANCE", "TMPV", "IDEA"]
    by_sym = {r["symbol"]: r for r in ev["results"]}
    a_v = [by_sym[s]["system_a"]["ffs"] * 100 for s in targets]
    b_v = [by_sym[s]["system_b"]["ffs"] * 100 for s in targets]
    c_p1 = [by_sym[s]["system_c"]["pass1_ffs_vs_chunk"] * 100 for s in targets]
    c_fin = [by_sym[s]["system_c"]["ffs"] * 100 for s in targets]

    x = np.arange(len(targets)) * 1.18
    w = 0.22
    fig, ax = plt.subplots(figsize=(10.8, 4.7))
    bars_a = ax.bar(x - 1.5 * w, a_v, w, label="System A (Prompt-Only)", color="#dc2626")
    bars_b = ax.bar(x - 0.5 * w, b_v, w, label="System B (Vector RAG)", color="#f59e0b")
    bars_p1 = ax.bar(x + 0.5 * w, c_p1, w, label="System C Pass-1 (Indian-Comma Norm.)", color="#38bdf8")
    bars_cf = ax.bar(x + 1.5 * w, c_fin, w, label="System C Final (After Pass-2 Verify)", color="#0284c7")

    for idx_b, bars in enumerate((bars_a, bars_b, bars_p1, bars_cf)):
        for bar in bars:
            h = bar.get_height()
            dy = 7.5 if idx_b == 2 and h >= 99 else 2.0
            ax.annotate(f"{h:.0f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, dy), textcoords="offset points", ha="center", va="bottom", fontsize=7.0, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(targets)
    ax.set_ylabel("Asset FFS (%)")
    ax.set_ylim(0, 118)
    ax.set_title("Figure 5.4: Mega-Cap Scale-Shift Elimination & Pass-2 Repair (GRASIM..TMPV & IDEA)")
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig4_megacap_rescue_and_crag.png"), dpi=300)
    plt.close()


def plot_fig5_5_crag_and_compute(ev):
    eq_rows = ev["results"]
    mf_rows = ev["fund_results"]
    all_rows = eq_rows + mf_rows

    rescued = []
    for row in all_rows:
        sc = row["system_c"]
        if sc.get("repair_triggered") and sc.get("pass1_ffs_vs_chunk", 1.0) < 1.0:
            sym = row.get("symbol") or str(row.get("scheme_code"))
            rescued.append((sym, sc["pass1_ffs_vs_chunk"] * 100.0, sc["ffs"] * 100.0))

    eq_lat = [r["system_c"]["latency_sec"] for r in eq_rows]
    mf_lat = [r["system_c"]["latency_sec"] for r in mf_rows]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.9), gridspec_kw={"width_ratios": [1.35, 1.0]})

    r_labels = [x[0] for x in rescued]
    p1_vals = [x[1] for x in rescued]
    p2_vals = [x[2] for x in rescued]
    rx = np.arange(len(r_labels))
    rw = 0.36
    b_p1 = ax1.bar(rx - rw / 2, p1_vals, rw, label="Pass-1 Chunk Alignment (%)", color="#f59e0b")
    b_p2 = ax1.bar(rx + rw / 2, p2_vals, rw, label="Pass-2 Repaired Final FFS (%)", color="#0284c7")
    for bar in b_p1:
        h = bar.get_height()
        ax1.annotate(f"{h:.0f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                     xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=6.5, fontweight="bold")
    ax1.axhline(100, color="#059669", linestyle=":", linewidth=0.9, alpha=0.7)
    ax1.set_xticks(rx)
    ax1.set_xticklabels(r_labels, rotation=32, ha="right", fontsize=7.8)
    ax1.set_ylim(0, 146)
    ax1.set_ylabel("Faithfulness Score (%)")
    ax1.set_title("Pass-2 Rescues Across 11 Flagged Pass-1 Drafts")
    ax1.grid(axis="y", linestyle="--", alpha=0.3)
    ax1.legend(loc="upper left", fontsize=7.5, frameon=True)
    ax1.text(
        0.50, 0.77,
        "140 Pass-1 Audits (136 Triggered):\n• 4 Clean single-pass\n• 10 Neg-CAGR + 1 Clause Fix (IDEA)\n• 125 Citation/Disclaimer only",
        transform=ax1.transAxes, fontsize=7.0, color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#eff6ff", edgecolor="#93c5fd"),
    )

    bp = ax2.boxplot([eq_lat, mf_lat], widths=0.42, patch_artist=True,
                     medianprops=dict(color="#0f172a", linewidth=1.8),
                     boxprops=dict(linewidth=1.2), whiskerprops=dict(linewidth=1.1))
    bp["boxes"][0].set_facecolor("#bfdbfe")
    bp["boxes"][0].set_edgecolor("#0284c7")
    bp["boxes"][1].set_facecolor("#a7f3d0")
    bp["boxes"][1].set_edgecolor("#059669")

    rng = np.random.default_rng(42)
    ax2.scatter(1 + rng.uniform(-0.12, 0.12, len(eq_lat)), eq_lat, s=11, color="#0369a1", alpha=0.45, zorder=3)
    ax2.scatter(2 + rng.uniform(-0.12, 0.12, len(mf_lat)), mf_lat, s=11, color="#047857", alpha=0.45, zorder=3)

    ax2.set_xticks([1, 2])
    ax2.set_xticklabels(["NSE Equities (n=100)\nMean: 13.20s | 1,119.6 tok", "AMFI Funds (n=40)\nMean: 10.33s | 731.0 tok"], fontsize=8.0)
    ax2.set_ylim(4.0, 29.0)
    ax2.set_ylabel("Wall-Clock Runtime per Asset (s)")
    ax2.set_title("8 GB Apple M1 Compute & Latency Profile")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)
    ax2.text(
        0.04, 0.80,
        "Combined Mean: 12.38 s (1,008.6 tokens)\n91.9% of triggers (125/136; 89.3% of calls)\navoidable via deterministic suffix",
        transform=ax2.transAxes, fontsize=7.0, color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#f8fafc", edgecolor="#cbd5e1"),
    )

    plt.suptitle("Figure 5.5: Pass-2 Verify-Regenerate Rescues, Trigger Audit & Local Compute Profile", fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, "fig5_5_crag_and_compute_profile.png"), dpi=300)
    plt.close()


def main():
    ev, ret, ctrl = load_all()
    plot_fig3_1_architecture()
    plot_fig4_1_corpus_composition(ev)
    plot_fig4_2_root_cause_scale_collapse(ev)
    plot_fig1_three_system_ffs(ev)
    plot_fig2_error_taxonomy(ev)
    plot_fig3_retrieval_and_control(ret, ctrl)
    plot_fig4_megacap_rescue(ev)
    plot_fig5_5_crag_and_compute(ev)
    print("Generated all 8 thesis figures cleanly in", OUT_DIR)


if __name__ == "__main__":
    main()
