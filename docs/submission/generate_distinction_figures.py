"""
Generate Distinction-grade Chapter 4 (Figure 4.3) and Chapter 5 (Figure 5.6) charts
at 300 DPI directly from verified JSON datasets and tiktoken cl100k_base tokenization.
"""

import json
import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

FIG_DIR = "/Users/prakharkatyayan/Desktop/thesis-rag-finance/docs/submission/figures"
BASE = "/Users/prakharkatyayan/Desktop/thesis-rag-finance"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.5,
    "axes.titlesize": 12.2,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 8.8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#475569",
    "axes.linewidth": 0.9,
})


def build_fig4_3():
    with open(f"{BASE}/data/processed/nifty100_verified.json") as f:
        n100 = json.load(f)
    with open(f"{BASE}/data/processed/amfi_funds_verified.json") as f:
        amfi = json.load(f)

    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(13.8, 5.8), gridspec_kw={"width_ratios": [1.05, 1.15]})

    eq = n100["companies"]
    fd = amfi["funds"]
    span_specs = [
        ("Market Cap\n(INR Cr, n=100)", [c["top_ratios"]["market_cap_cr"] for c in eq if c["top_ratios"].get("market_cap_cr")]),
        ("TTM Revenue\n(INR Cr, n=100)", [c["summary"]["ttm_revenue_cr"] for c in eq]),
        ("TTM PAT > 0\n(INR Cr, n=98*)", [c["summary"]["ttm_net_profit_cr"] for c in eq if c["summary"]["ttm_net_profit_cr"] > 0]),
        ("AMFI NAV\n(INR, n=40)", [x["latest_nav"] for x in fd]),
        ("Promoter %\n(n=94 positive**)", [c["summary"]["promoter_holding_pct"] for c in eq if c["summary"]["promoter_holding_pct"] > 0]),
        ("3Y CAGR %\n(n=40)", [x["cagr_3yr_pct"] for x in fd]),
        ("1Y CAGR > 0\n(n=22 positive***)", [x["cagr_1yr_pct"] for x in fd if x["cagr_1yr_pct"] > 0]),
        ("Debt / Equity\n(n=99 positive****)", [max(c["summary"]["debt_to_equity"], 0.01) for c in eq if c["summary"]["debt_to_equity"] is not None]),
    ]

    y_pos = np.arange(len(span_specs))[::-1]
    colors_l = ["#1B365D", "#1E40AF", "#0F766E", "#0D9488", "#2563EB", "#475569", "#D97706", "#7C3AED"]

    for idx, (label, vals) in enumerate(span_specs):
        y = y_pos[idx]
        arr = np.array(vals, dtype=float)
        vmin, q1, med, q3, vmax = np.min(arr), np.percentile(arr, 25), np.median(arr), np.percentile(arr, 75), np.max(arr)
        ax_l.plot([vmin, vmax], [y, y], color="#94A3B8", lw=2.2, zorder=2)
        ax_l.plot([q1, q3], [y, y], color=colors_l[idx], lw=7.5, solid_capstyle="butt", alpha=0.85, zorder=3)
        ax_l.scatter([med], [y], color="white", edgecolor=colors_l[idx], s=55, linewidth=2.0, zorder=4)
        ax_l.scatter([vmin, vmax], [y, y], color="#475569", s=24, zorder=3)
        lbl_str = f"med {med:,.1f} (max {vmax:,.0f})" if vmax >= 100 else f"med {med:.2f} (max {vmax:.1f})"
        ax_l.text(vmax * 1.35, y, lbl_str, va="center", fontsize=8.0, color="#1E293B")

    ax_l.set_xscale("log")
    ax_l.set_xlim(0.006, 8.0e8)
    ax_l.set_yticks(y_pos)
    ax_l.set_yticklabels([s[0] for s in span_specs], fontsize=8.5)
    ax_l.grid(axis="x", linestyle="--", alpha=0.35)
    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)
    ax_l.set_xlabel("Verified Scalar Magnitude Range (Log Scale: Min, IQR Bar, Median Dot, Max)")
    ax_l.set_title("A. Corpus Dynamic Range Across 140 Indian Securities")

    note_txt = (
        "*Excludes 2 loss-making equities: INDIGO (-4,105 Cr), TMPV (-2,197 Cr)\n"
        "**Excludes 6 zero-promoter equities (0.0%: BSE, ETERNAL, HDFC/ICICI Bank, ITC, L&T)\n"
        "***Excludes 18 funds with negative 1Y CAGR (-3.14% to -0.60%)\n"
        "****1 equity omitted: IDEA D/E=None (negative net worth); 16 firms at 0.00 plotted at 0.01"
    )
    ax_l.text(0.0, -0.22, note_txt, transform=ax_l.transAxes, fontsize=7.6, color="#334155",
              va="top", bbox=dict(boxstyle="round,pad=0.38", facecolor="#F8FAFC", edgecolor="#CBD5E1"))

    # RIGHT PANEL: Empirical cl100k_base BPE Tokenization Anatomy
    examples = [
        ("RELIANCE Rev (Raw Float -> Sys B Div-1,000)", "1199033.0", "1,199.33 Cr", "#B91C1C", "#FEE2E2"),
        ("RELIANCE Rev (2-2-3 Anchor -> Sys C Verified)", "11,99,033", "11,99,033 Cr", "#0F766E", "#CCFBF1"),
        ("TMPV PAT (Negative Float -> Sys B x1,000)", "-2197.0", "-2,197,000 Cr", "#B91C1C", "#FEE2E2"),
        ("TMPV PAT (2-2-3 Signed Anchor -> Sys C Verified)", "-2,197", "-2,197 Cr", "#0F766E", "#CCFBF1"),
        ("AMFI 150902 1Y CAGR (Negative Float -> Pass-1 Drop)", "-1.27%", "+1.27% (Pass-1)", "#D97706", "#FEF3C7"),
    ]

    ax_r.set_xlim(0, 10.2)
    ax_r.set_ylim(-1.15, len(examples) - 0.1)
    ax_r.axis("off")
    ax_r.set_title("B. Empirical BPE Tokenization (cl100k_base) vs. 2-2-3 Anchors")

    for i, (heading, s_val, outcome, fg, bg) in enumerate(examples):
        y_base = len(examples) - 1 - i - 0.05
        toks = [enc.decode([t]) for t in enc.encode(s_val)]
        ax_r.text(0.1, y_base + 0.36, heading, fontsize=9.1, fontweight="bold", color="#0F172A")
        x_cur = 0.15
        for tok in toks:
            w = max(0.56, 0.28 * len(tok) + 0.35)
            rect = patches.FancyBboxPatch(
                (x_cur, y_base - 0.08), w, 0.34,
                boxstyle="round,pad=0.04,rounding_size=0.06",
                facecolor=bg, edgecolor=fg, linewidth=1.2
            )
            ax_r.add_patch(rect)
            ax_r.text(x_cur + w / 2, y_base + 0.09, repr(tok), ha="center", va="center",
                      fontsize=8.9, fontfamily="monospace", fontweight="bold", color=fg)
            x_cur += w + 0.14
        ax_r.text(6.35, y_base + 0.09, f"({len(toks)} tok) -> {outcome}",
                  va="center", fontsize=8.5, fontweight="bold", color=fg)

    ax_r.text(
        0.1, -0.78,
        "Takeaway: Ungrouped floats pack digits LTR (119|903|3|.0), though Ch. 5 ablation isolates top anchors.\n"
        "Indian 2-2-3 commas localize Crore readability; isolated '-' drops in Pass-1 without sign rules.",
        fontsize=8.0, color="#1E293B", va="center",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#EFF6FF", edgecolor="#93C5FD")
    )

    fig.suptitle("Figure 4.3: Corpus Dynamic Range & BPE Sub-Word Fragmentation Mechanics",
                 fontsize=13.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    out_path = os.path.join(FIG_DIR, "fig4_3_bpe_tokenization_and_corpus_eda.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out_path}")


def build_fig5_6():
    with open(f"{BASE}/data/processed/nifty100_llm_eval.json") as f:
        ev = json.load(f)

    rows = ev["results"] + ev["fund_results"]
    metrics = [
        ("ttm_revenue_cr", "TTM Revenue\n(n=100)"),
        ("ttm_net_profit_cr", "TTM Net Profit\n(n=100)"),
        ("debt_to_equity", "Debt-to-Equity\n(n=99)"),
        ("promoter_holding_pct", "Promoter Hold %\n(n=100)"),
        ("nav", "AMFI NAV\n(n=40)"),
        ("cagr_1yr", "1-Yr CAGR %\n(n=40)"),
        ("cagr_3yr", "3-Yr CAGR %\n(n=40)"),
    ]

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(13.8, 5.5), gridspec_kw={"width_ratios": [1.02, 1.15]})

    sys_names = ["system_a", "system_b", "system_c"]
    sys_labels = ["System A\n(Zero-Context)", "System B\n(Vector RAG)", "System C\n(Hybrid Verify)"]
    mat = np.zeros((len(metrics), 3))
    annots = []

    for r_i, (mkey, _) in enumerate(metrics):
        row_ann = []
        for c_i, sname in enumerate(sys_names):
            tot = ver = hall = abst = sc = 0
            for row in rows:
                if mkey in row[sname]["details"]:
                    tot += 1
                    et = row[sname]["details"][mkey]["error_type"]
                    if et == "verified":
                        ver += 1
                    elif et == "value_hallucination":
                        hall += 1
                    elif et == "abstained":
                        abst += 1
                    elif et == "scale_shift_drift":
                        sc += 1
            pct = (ver / tot * 100.0) if tot else 0.0
            mat[r_i, c_i] = pct
            if pct == 100.0:
                row_ann.append(f"100%\n({ver}/{tot})")
            elif sname == "system_a":
                if sc > 0:
                    row_ann.append(f"{pct:.1f}%\n({hall}H/{sc}S/{abst}A)")
                else:
                    row_ann.append(f"{pct:.1f}%\n({hall}H/{abst}A)")
            elif sc > 0:
                row_ann.append(f"{pct:.0f}%\n({sc} Scale)")
            else:
                row_ann.append(f"{pct:.1f}%\n({hall} Swap)")
        annots.append(row_ann)

    ax_l.imshow(mat, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    ax_l.set_xticks(np.arange(3))
    ax_l.set_xticklabels(sys_labels, fontsize=9.5, fontweight="bold")
    ax_l.set_yticks(np.arange(len(metrics)))
    ax_l.set_yticklabels([m[1] for m in metrics], fontsize=9.2)
    ax_l.set_title("A. Metric-Wise Verification Rate (%) Across 519 Claims")

    for r_i in range(len(metrics)):
        for c_i in range(3):
            val = mat[r_i, c_i]
            txt_color = "white" if (val < 20 or val > 85) else "#0F172A"
            if 85 <= val <= 99:
                txt_color = "#0F172A"
            ax_l.text(c_i, r_i, annots[r_i][c_i], ha="center", va="center",
                      fontsize=8.2, fontweight="bold", color=txt_color)

    ax_l.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax_l.set_yticks(np.arange(-0.5, len(metrics), 1), minor=True)
    ax_l.grid(which="minor", color="white", linestyle="-", linewidth=2.2)
    ax_l.tick_params(which="minor", bottom=False, left=False)

    # RIGHT PANEL: All 10 AMFI Negative 1Y CAGR Sign Erasures (Pass-1 -> Pass-2)
    from src.evaluation import extract_metric_value
    rescued = []
    for row in ev["fund_results"]:
        if (row["system_c"].get("pass1_ffs_vs_chunk") or 1.0) < 1.0:
            code = row["scheme_code"]
            gt_1y = row["ground_truth"]["cagr_1yr"]
            p1_val = extract_metric_value("cagr_1yr", row["system_c"]["pass1_text"])
            p2_val = row["system_c"]["details"]["cagr_1yr"]["extracted"]
            mode = "Sign Drop" if abs(abs(p1_val) - abs(gt_1y)) < 0.05 else "Sign + Digit Drift"
            rescued.append((code, gt_1y, p1_val, p2_val, mode))

    rescued.sort(key=lambda x: x[1])
    y_idx = np.arange(len(rescued))

    ax_r.axvline(0.0, color="#334155", linestyle="-", linewidth=1.2, zorder=1)
    for i, (code, gt_v, p1_v, p2_v, mode) in enumerate(rescued):
        c_arrow = "#D97706" if mode == "Sign Drop" else "#7C3AED"
        ax_r.plot([gt_v, p1_v], [i, i], color="#CBD5E1", lw=2.5, zorder=2)
        ax_r.scatter([p1_v], [i], color=c_arrow, s=75, marker="X", zorder=4)
        ax_r.scatter([gt_v], [i], color="#0F766E", edgecolor="white", s=80, marker="o", linewidth=1.0, zorder=5)
        ax_r.text(p1_v + 0.16, i, f"+{p1_v:.2f}% ({mode})", va="center", ha="left",
                  fontsize=8.0, color=c_arrow, fontweight="bold")
        ax_r.text(gt_v - 0.16, i, f"{gt_v:.2f}%", va="center", ha="right",
                  fontsize=8.0, color="#0F766E", fontweight="bold")

    ax_r.set_yticks(y_idx)
    ax_r.set_yticklabels([r[0] for r in rescued], fontsize=9.0, fontfamily="monospace")
    ax_r.set_xlim(-4.65, 5.45)
    ax_r.set_ylim(-0.7, len(rescued) + 1.15)
    ax_r.set_xlabel("1-Year CAGR Value (%)")
    ax_r.set_title("B. Pass-1 Sign-Erasure Bugs Repaired on Pass 2 (All 10 Funds)")
    ax_r.grid(axis="x", linestyle="--", alpha=0.35)
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)

    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#0F766E", markersize=8, label="GT & Pass-2 Repaired"),
        plt.Line2D([0], [0], marker="X", color="w", markerfacecolor="#D97706", markersize=8, label="Pass-1 Sign Drop (6/10)"),
        plt.Line2D([0], [0], marker="X", color="w", markerfacecolor="#7C3AED", markersize=8, label="Pass-1 Sign + Digit Drift (4/10)"),
    ]
    ax_r.legend(handles=handles, loc="upper center", ncol=2, frameon=True, framealpha=0.96, fontsize=8.0)

    fig.suptitle("Figure 5.6: Metric-Wise Audit Matrix & Pass-2 Repair of Negative 1-Year CAGR Sign Erasures",
                 fontsize=13.2, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.02, 1, 0.94])
    out_path = os.path.join(FIG_DIR, "fig5_6_metric_matrix_and_sign_erasure.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out_path}")


def build_fig5_7():
    with open(f"{BASE}/data/processed/ablation_eval.json") as f:
        ab = json.load(f)
    with open(f"{BASE}/data/processed/holdout_eval.json") as f:
        hd = json.load(f)

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14.0, 5.4), gridspec_kw={"width_ratios": [1.12, 1.0]})

    # LEFT PANEL: Factorial Component Ablation
    sm = ab["factorial_equity_ablation"]["summary"]
    arms = [
        ("b_unfiltered_dense", "B + Dense\n(No Filter)"),
        ("b_raw_float_oracle", "B + Raw\n(Oracle)"),
        ("b_plain_int", "B + Plain\nInt (No .0)"),
        ("b_western_comma", "B + Western\nCommas"),
        ("b_indian_only", "B + Indian\nCommas Only"),
        ("b_anchor_only", "B + Top Anchors\n(Raw Floats)"),
        ("c_single_pass", "C Pass-1\n(Full Prompt)"),
        ("c_two_pass_full", "C Final\n(2-Pass)"),
        ("template_baseline", "Deterministic\nTemplate"),
    ]
    labels_l = [a[1] for a in arms]
    fail_vals = [sm[a[0]]["failure_cohort_ffs_pct"] for a in arms]
    all_vals = [sm[a[0]]["mean_ffs_pct"] for a in arms]
    x = np.arange(len(arms)) * 1.15
    w = 0.40
    b1 = ax_l.bar(x - w / 2, fail_vals, w, label="Scale-Shift Cohort (n=5)", color="#DC2626", alpha=0.86)
    b2 = ax_l.bar(x + w / 2, all_vals, w, label="Controlled Equity Cohort (n=15)", color="#0284C7", alpha=0.90)
    for b_idx, bars in enumerate((b1, b2)):
        for bar in bars:
            h = bar.get_height()
            dy = 2.5 if (b_idx == 0 or h < 99) else 10.0
            ax_l.annotate(f"{h:.0f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                          xytext=(0, dy), textcoords="offset points", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    ax_l.set_xticks(x)
    ax_l.set_xticklabels(labels_l, fontsize=7.6, rotation=24, ha="right")
    ax_l.set_ylim(0, 128)
    ax_l.set_ylabel("Mean Financial Faithfulness Score (%)")
    ax_l.set_title("A. Factorial Component Ablation (Isolating Format vs. Anchors)")
    ax_l.grid(axis="y", linestyle="--", alpha=0.35)
    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)
    ax_l.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2, fontsize=8.0, frameon=False)
    ax_l.text(
        0.02, 0.97,
        "Commas alone rescue 0/5 failures;\ntop anchor block rescues 5/5 (100%)",
        transform=ax_l.transAxes, va="top", fontsize=7.8, color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FEF3C7", edgecolor="#F59E0B"),
    )

    # RIGHT PANEL: Out-of-Sample Holdout (N=35 unseen assets in 175-doc index)
    hs = hd["generation_summary"]["overall"]
    h_arms = [
        ("b_unfiltered_dense_raw", "B Dense Raw\n(Unfiltered)"),
        ("b_fair_hybrid_western", "B Fair Hybrid\n(Western 1-Pass)"),
        ("c_single_pass", "C Pass-1\n(Holdout)"),
        ("c_two_pass_full", "C 2-Pass\n(Holdout)"),
        ("template_baseline", "Deterministic\nTemplate"),
    ]
    labels_r = [a[1] for a in h_arms]
    ffs_h = [hs[a[0]]["mean_ffs_pct"] for a in h_arms]
    adv_h = [hs[a[0]]["non_advice_pct"] for a in h_arms]
    xr = np.arange(len(h_arms)) * 1.15
    wr = 0.38
    hb1 = ax_r.bar(xr - wr / 2, ffs_h, wr, label="Mean FFS (%)", color="#0F766E", alpha=0.90)
    hb2 = ax_r.bar(xr + wr / 2, adv_h, wr, label="Non-Advice Disclaimer (%)", color="#6366F1", alpha=0.86)
    for b_idx, bars in enumerate((hb1, hb2)):
        for bar in bars:
            h = bar.get_height()
            dy = 2.5 if (b_idx == 0 or h < 99) else 10.0
            ax_r.annotate(f"{h:.2f}%" if abs(h - 99.05) < 0.05 else f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                          xytext=(0, dy), textcoords="offset points", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    ax_r.set_xticks(xr)
    ax_r.set_xticklabels(labels_r, fontsize=8.0, rotation=18, ha="right")
    ax_r.set_ylim(0, 128)
    ax_r.set_ylabel("Holdout Score / Compliance (%)")
    ax_r.set_title("B. Out-of-Sample Holdout (25 Midcap 150 + 10 MFs, 175-Doc Store)")
    ax_r.grid(axis="y", linestyle="--", alpha=0.35)
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(False)
    ax_r.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2, fontsize=8.0, frameon=False)
    ax_r.text(
        0.02, 0.97,
        "Holdout Retrieval R@1: Hybrid 100.0% (35/35)\nvs Dense 94.3% (missed GODREJIND & UPL)",
        transform=ax_r.transAxes, va="top", fontsize=7.8, color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#EFF6FF", edgecolor="#93C5FD"),
    )

    fig.suptitle("Figure 5.7: Controlled Factorial Ablation & Unseen Midcap/AMFI Holdout Generalization",
                 fontsize=13.2, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    out_path = os.path.join(FIG_DIR, "fig5_7_ablation_and_holdout.png")
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    sys.path.insert(0, BASE)
    build_fig4_3()
    build_fig5_6()
    build_fig5_7()
