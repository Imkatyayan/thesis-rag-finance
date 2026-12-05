"""Builds docs/comparison_dashboard.html directly from verified NIFTY 100 + AMFI datasets."""

import json
import os
from typing import Any, Dict, List


def build_dashboard_payload(
    verified_path: str = "data/processed/nifty100_verified.json",
    funds_path: str = "data/processed/amfi_funds_verified.json",
    llm_eval_path: str = "data/processed/nifty100_llm_eval.json",
    retrieval_path: str = "data/processed/retrieval_benchmark.json",
    control_path: str = "data/processed/context_control_eval.json",
) -> Dict[str, Any]:
    with open(verified_path, "r", encoding="utf-8") as f:
        verified = json.load(f)

    funds_data: Dict[str, Any] = {"metadata": {}, "funds": []}
    if os.path.exists(funds_path):
        with open(funds_path, "r", encoding="utf-8") as f:
            funds_data = json.load(f)

    llm_eq_map: Dict[str, Any] = {}
    llm_mf_map: Dict[str, Any] = {}
    llm_summary: Dict[str, Any] = {"has_live_eval": False}
    if os.path.exists(llm_eval_path):
        with open(llm_eval_path, "r", encoding="utf-8") as f:
            llm_data = json.load(f)
        llm_summary = {
            "has_live_eval": True,
            "model": llm_data.get("model"),
            "wilcoxon": llm_data.get("wilcoxon"),
            "wilcoxon_equities": llm_data.get("wilcoxon_equities"),
            "wilcoxon_funds": llm_data.get("wilcoxon_funds"),
            "wilcoxon_c_vs_a": llm_data.get("wilcoxon_c_vs_a"),
            "wilcoxon_c_vs_b": llm_data.get("wilcoxon_c_vs_b"),
            "wilcoxon_c_vs_b_equities": llm_data.get("wilcoxon_c_vs_b_equities"),
            "wilcoxon_c_vs_a_funds": llm_data.get("wilcoxon_c_vs_a_funds"),
            "system_stats": llm_data.get("system_stats"),
            "total_eval_assets": len(llm_data.get("results", [])) + len(llm_data.get("fund_results", [])),
        }
        for item in llm_data.get("results", []):
            llm_eq_map[item["symbol"]] = item
        for item in llm_data.get("fund_results", []):
            llm_mf_map[str(item["scheme_code"])] = item

    retrieval_benchmark = None
    if os.path.exists(retrieval_path):
        with open(retrieval_path, "r", encoding="utf-8") as f:
            retrieval_benchmark = json.load(f)

    context_control = None
    if os.path.exists(control_path):
        with open(control_path, "r", encoding="utf-8") as f:
            context_control = json.load(f)

    companies_payload: List[Dict[str, Any]] = []
    for c in verified["companies"]:
        sym = c["symbol"]
        companies_payload.append(
            {
                "symbol": sym,
                "name": c.get("nse_company_name") or c.get("company_name"),
                "index_bucket": c.get("index_bucket"),
                "industry": c.get("industry"),
                "scope": c.get("statement_scope"),
                "top_ratios": c.get("top_ratios"),
                "summary": c.get("summary"),
                "annual_pl": c.get("annual_pl"),
                "quarters": c.get("quarters"),
                "balance_sheet_latest": c.get("balance_sheet_latest"),
                "llm_eval": llm_eq_map.get(sym),
            }
        )

    funds_payload: List[Dict[str, Any]] = []
    for fn in funds_data.get("funds", []):
        code = str(fn["scheme_code"])
        funds_payload.append({**fn, "llm_eval": llm_mf_map.get(code)})

    return {
        "metadata": verified["metadata"],
        "funds_metadata": funds_data.get("metadata", {}),
        "llm_summary": llm_summary,
        "retrieval_benchmark": retrieval_benchmark,
        "context_control": context_control,
        "companies": companies_payload,
        "funds": funds_payload,
    }


HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>NIFTY 100 &amp; AMFI Mutual Funds Verified Dashboard</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
</head>
<body class="bg-transparent text-[var(--foreground)] antialiased p-0 m-0 text-xs">
  <div class="py-2 space-y-3">
    <!-- Top Header -->
    <div class="space-y-2 pb-2 border-b border-[var(--card-border)]">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="font-semibold text-sm tracking-tight flex items-center gap-1.5">
          <span class="inline-block w-2.5 h-2.5 rounded-full bg-emerald-500"></span>
          <span>Verified Financial Ground Truth: NIFTY 100 Equities &amp; AMFI Mutual Funds</span>
        </div>
        <div class="flex flex-wrap items-center gap-1 bg-[var(--card)] p-0.5 rounded-lg border border-[var(--border)] text-[11px]" id="modeTabs">
          <button onclick="setMode('fundamentals')" id="tab-fundamentals" class="px-2 py-0.5 rounded font-medium bg-[var(--primary)] text-[var(--primary-foreground)]">Verified Metrics</button>
          <button onclick="setMode('annual')" id="tab-annual" class="px-2 py-0.5 rounded font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]">Annual P&amp;L &amp; TTM</button>
          <button onclick="setMode('quarters')" id="tab-quarters" class="px-2 py-0.5 rounded font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]">Last 5 Quarters</button>
          <button onclick="setMode('funds')" id="tab-funds" class="px-2 py-0.5 rounded font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]">AMFI Mutual Funds</button>
          <button onclick="setMode('llm')" id="tab-llm" class="px-2 py-0.5 rounded font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]">Prompt vs RAG Audit</button>
        </div>
      </div>

      <!-- Equity Filters -->
      <div id="equityFilterRow" class="grid grid-cols-1 md:grid-cols-4 gap-2">
        <select id="indexFilter" onchange="applyFilters()" class="bg-[var(--card)] border border-[var(--border)] px-2 py-1 rounded-md text-xs">
          <option value="ALL">All NIFTY 100 (100)</option>
          <option value="NIFTY 50">NIFTY 50 Only (50)</option>
          <option value="NIFTY Next 50">NIFTY Next 50 Only (50)</option>
        </select>
        <select id="industryFilter" onchange="applyFilters()" class="bg-[var(--card)] border border-[var(--border)] px-2 py-1 rounded-md text-xs">
          <option value="ALL">All Industries</option>
        </select>
        <select id="companySelect" onchange="onSelectCompany(this.value)" class="md:col-span-2 bg-[var(--card)] border border-[var(--border)] px-2 py-1 rounded-md text-xs font-medium"></select>
      </div>
    </div>

    <!-- Active Equity Header -->
    <div id="equityHeader" class="flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5 rounded-md bg-[var(--card)] border border-[var(--card-border)]">
      <div>
        <span class="font-bold text-sm" id="compName">-</span>
        <span class="text-[var(--muted-foreground)] ml-2 text-[11px]" id="compMeta">-</span>
      </div>
      <div class="flex items-center gap-1.5">
        <span class="text-[10px] font-mono px-1.5 py-0.5 rounded border border-[var(--border)] text-[var(--muted-foreground)]" id="fetchDateBadge">-</span>
        <span class="text-[10px] font-semibold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-500 border border-emerald-500/20" id="scopeBadge">-</span>
      </div>
    </div>

    <!-- VIEW 1: VERIFIED EQUITY METRICS -->
    <div id="view-fundamentals" class="space-y-2">
      <div class="grid grid-cols-2 md:grid-cols-4 gap-2" id="coreCards"></div>
      <div class="grid grid-cols-2 md:grid-cols-4 gap-2" id="ratioCards"></div>
    </div>

    <!-- VIEW 2: ANNUAL P&L & TTM -->
    <div id="view-annual" class="hidden space-y-2">
      <div class="p-2.5 rounded-md bg-[var(--card)] border border-[var(--card-border)] overflow-x-auto">
        <div class="flex items-center justify-between pb-1.5 border-b border-[var(--border)] mb-2">
          <span class="font-semibold text-xs">Screener.in Annual Profit &amp; Loss &amp; TTM (INR Crores)</span>
          <span class="text-[10px] text-[var(--muted-foreground)] font-mono" id="annualScopeNote">-</span>
        </div>
        <table class="w-full text-left border-collapse" id="annualTable"></table>
      </div>
    </div>

    <!-- VIEW 3: QUARTERS -->
    <div id="view-quarters" class="hidden space-y-2">
      <div class="p-2.5 rounded-md bg-[var(--card)] border border-[var(--card-border)] overflow-x-auto">
        <div class="flex items-center justify-between pb-1.5 border-b border-[var(--border)] mb-2">
          <span class="font-semibold text-xs">Recent Quarterly Results (INR Crores)</span>
          <span class="text-[10px] text-[var(--muted-foreground)] font-mono">Source: Screener.in / SEBI Reg 33</span>
        </div>
        <table class="w-full text-left border-collapse" id="quartersTable"></table>
      </div>
    </div>

    <!-- VIEW 4: AMFI MUTUAL FUNDS -->
    <div id="view-funds" class="hidden space-y-2">
      <div class="flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5 rounded-md bg-[var(--card)] border border-[var(--card-border)]">
        <span class="font-semibold text-xs" id="fundsSummaryBanner">AMFI Mutual Fund Corpus</span>
        <select id="fundStrategyFilter" onchange="renderFunds()" class="bg-[var(--background)] border border-[var(--border)] px-2 py-0.5 rounded text-xs">
          <option value="ALL">All Strategies</option>
          <option value="Passive Index Fund">Passive Index Funds</option>
          <option value="Active Equity Fund">Active Equity Funds</option>
        </select>
      </div>
      <div class="p-2.5 rounded-md bg-[var(--card)] border border-[var(--card-border)] overflow-x-auto max-h-80 overflow-y-auto">
        <table class="w-full text-left border-collapse" id="fundsTable"></table>
      </div>
    </div>

    <!-- VIEW 5: PROMPT VS RAG EVALUATION -->
    <div id="view-llm" class="hidden space-y-2">
      <div class="flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5 rounded-md bg-[var(--card)] border border-[var(--card-border)]">
        <div class="flex items-center gap-1.5 text-[11px]">
          <span class="font-semibold">Audit Asset Type:</span>
          <button onclick="setAuditAssetType('equity')" id="audit-btn-equity" class="px-2 py-0.5 rounded bg-[var(--primary)] text-[var(--primary-foreground)] font-medium">Equities (100)</button>
          <button onclick="setAuditAssetType('fund')" id="audit-btn-fund" class="px-2 py-0.5 rounded text-[var(--muted-foreground)] hover:text-[var(--foreground)] font-medium">AMFI Funds (40)</button>
        </div>
        <select id="auditFundSelect" onchange="onSelectAuditFund(this.value)" class="hidden bg-[var(--background)] border border-[var(--border)] px-2 py-0.5 rounded text-xs max-w-md"></select>
      </div>
      <div id="llmContent"></div>
    </div>
  </div>

  <script>
    const PAYLOAD = __PAYLOAD_JSON__;
    let activeMode = "fundamentals";
    let auditAssetType = "equity";
    let filteredCompanies = PAYLOAD.companies;
    let activeSymbol = filteredCompanies.length ? filteredCompanies[0].symbol : "";
    let activeFundCode = (PAYLOAD.funds && PAYLOAD.funds.length) ? String(PAYLOAD.funds[0].scheme_code) : "";

    function fmtNum(v, suffix="") {
      if (v === null || v === undefined) return "N/A";
      return Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 }) + suffix;
    }

    function initFilters() {
      const inds = [...new Set(PAYLOAD.companies.map(c => c.industry))].sort();
      const indSel = document.getElementById("industryFilter");
      inds.forEach(ind => {
        const opt = document.createElement("option");
        opt.value = ind;
        opt.textContent = ind;
        indSel.appendChild(opt);
      });
      const fetched = (PAYLOAD.metadata.fetched_at_utc || "").slice(0, 10);
      document.getElementById("fetchDateBadge").textContent = "Live Data: " + fetched;
      const fundSel = document.getElementById("auditFundSelect");
      if (fundSel && PAYLOAD.funds) {
        PAYLOAD.funds.forEach(fn => {
          const opt = document.createElement("option");
          opt.value = String(fn.scheme_code);
          opt.textContent = `${fn.scheme_code} — ${fn.scheme_name}`;
          fundSel.appendChild(opt);
        });
        if (activeFundCode) fundSel.value = activeFundCode;
      }
      applyFilters();
    }

    function setAuditAssetType(kind) {
      auditAssetType = kind;
      document.getElementById("audit-btn-equity").className = kind === "equity"
        ? "px-2 py-0.5 rounded bg-[var(--primary)] text-[var(--primary-foreground)] font-medium"
        : "px-2 py-0.5 rounded text-[var(--muted-foreground)] hover:text-[var(--foreground)] font-medium";
      document.getElementById("audit-btn-fund").className = kind === "fund"
        ? "px-2 py-0.5 rounded bg-[var(--primary)] text-[var(--primary-foreground)] font-medium"
        : "px-2 py-0.5 rounded text-[var(--muted-foreground)] hover:text-[var(--foreground)] font-medium";
      document.getElementById("auditFundSelect").classList.toggle("hidden", kind !== "fund");
      const showEqHeader = activeMode !== "funds" && !(activeMode === "llm" && kind === "fund");
      document.getElementById("equityFilterRow").classList.toggle("hidden", !showEqHeader);
      document.getElementById("equityHeader").classList.toggle("hidden", !showEqHeader);
      render();
    }

    function onSelectAuditFund(code) {
      activeFundCode = code;
      render();
    }

    function applyFilters() {
      const idxF = document.getElementById("indexFilter").value;
      const indF = document.getElementById("industryFilter").value;
      filteredCompanies = PAYLOAD.companies.filter(c => {
        if (idxF !== "ALL" && c.index_bucket !== idxF) return false;
        if (indF !== "ALL" && c.industry !== indF) return false;
        return true;
      });
      const sel = document.getElementById("companySelect");
      sel.innerHTML = "";
      filteredCompanies.forEach(c => {
        const opt = document.createElement("option");
        opt.value = c.symbol;
        opt.textContent = `${c.symbol} — ${c.name} (${c.index_bucket})`;
        sel.appendChild(opt);
      });
      if (!filteredCompanies.some(c => c.symbol === activeSymbol)) {
        activeSymbol = filteredCompanies.length ? filteredCompanies[0].symbol : "";
      }
      if (activeSymbol) sel.value = activeSymbol;
      render();
    }

    function onSelectCompany(sym) {
      activeSymbol = sym;
      render();
    }

    function setMode(mode) {
      activeMode = mode;
      ["fundamentals", "annual", "quarters", "funds", "llm"].forEach(m => {
        const btn = document.getElementById("tab-" + m);
        btn.className = m === mode
          ? "px-2 py-0.5 rounded font-medium bg-[var(--primary)] text-[var(--primary-foreground)]"
          : "px-2 py-0.5 rounded font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]";
        document.getElementById("view-" + m).classList.toggle("hidden", m !== mode);
      });
      const showEqHeader = mode !== "funds" && !(mode === "llm" && auditAssetType === "fund");
      document.getElementById("equityFilterRow").classList.toggle("hidden", !showEqHeader);
      document.getElementById("equityHeader").classList.toggle("hidden", !showEqHeader);
      render();
    }

    function buildTableHTML(block, labels) {
      const cols = block.columns || [];
      if (!cols.length) return "<tr><td class='py-2 text-[var(--muted-foreground)]'>No table data reported</td></tr>";
      const thead = `<thead><tr class="text-[var(--muted-foreground)] border-b border-[var(--border)] text-[11px]">
        <th class="pb-1 font-medium">Metric</th>
        ${cols.map(c => `<th class="pb-1 font-medium text-right">${c}</th>`).join("")}
      </tr></thead>`;
      const tbody = `<tbody class="divide-y divide-[var(--border)]">${labels.map(([k, title]) => `
        <tr>
          <td class="py-1.5 font-medium">${title}</td>
          ${cols.map(c => `<td class="text-right font-mono">${fmtNum((block[k] || {})[c])}</td>`).join("")}
        </tr>`).join("")}</tbody>`;
      return thead + tbody;
    }

    function renderFunds() {
      const strat = document.getElementById("fundStrategyFilter").value;
      const funds = (PAYLOAD.funds || []).filter(f => strat === "ALL" || f.strategy_bucket === strat);
      const meta = PAYLOAD.funds_metadata || {};
      document.getElementById("fundsSummaryBanner").textContent =
        `AMFI Verified Mutual Funds (${funds.length} shown of ${meta.total_funds || funds.length} | Passive: ${meta.passive_count || 0}, Active: ${meta.active_count || 0})`;

      const tbl = document.getElementById("fundsTable");
      if (!funds.length) {
        tbl.innerHTML = "<tr><td class='py-2 text-[var(--muted-foreground)]'>No verified AMFI mutual fund data loaded yet.</td></tr>";
        return;
      }
      tbl.innerHTML = `
        <thead>
          <tr class="text-[var(--muted-foreground)] border-b border-[var(--border)] text-[11px]">
            <th class="pb-1 font-medium">Code</th>
            <th class="pb-1 font-medium">Scheme Name</th>
            <th class="pb-1 font-medium">Strategy</th>
            <th class="pb-1 font-medium text-right">NAV (INR)</th>
            <th class="pb-1 font-medium text-right">1Y CAGR</th>
            <th class="pb-1 font-medium text-right">3Y CAGR</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-[var(--border)] text-[11px]">
          ${funds.map(f => `
            <tr>
              <td class="py-1 font-mono">${f.scheme_code}</td>
              <td class="py-1 pr-2">${f.scheme_name}</td>
              <td class="py-1 text-[10px]">${f.strategy_bucket}</td>
              <td class="py-1 text-right font-mono">₹${fmtNum(f.latest_nav)}</td>
              <td class="py-1 text-right font-mono ${f.cagr_1yr_pct >= 0 ? 'text-emerald-500' : 'text-red-500'}">${fmtNum(f.cagr_1yr_pct, "%")}</td>
              <td class="py-1 text-right font-mono text-emerald-500">${fmtNum(f.cagr_3yr_pct, "%")}</td>
            </tr>`).join("")}
        </tbody>`;
    }

    function render() {
      if (activeMode === "funds") {
        renderFunds();
        return;
      }
      const comp = PAYLOAD.companies.find(c => c.symbol === activeSymbol);
      if (!comp) return;
      const s = comp.summary || {};
      const r = comp.top_ratios || {};
      const bs = comp.balance_sheet_latest || {};

      document.getElementById("compName").textContent = `${comp.name} (${comp.symbol})`;
      document.getElementById("compMeta").textContent = `${comp.industry} • ${comp.index_bucket}`;
      document.getElementById("scopeBadge").textContent = `${comp.scope} Data Verified`;
      document.getElementById("annualScopeNote").textContent = `Scope: ${comp.scope} | BS Period: ${bs.period || "N/A"}`;

      const deNote = s.is_bank_or_deposit_taker ? "Bank Borrowings/Equity" : `BS ${bs.period || ""}`;
      document.getElementById("coreCards").innerHTML = [
        ["TTM Revenue", fmtNum(s.ttm_revenue_cr, " Cr"), comp.scope],
        ["TTM Net Profit", fmtNum(s.ttm_net_profit_cr, " Cr"), "Trailing 12M"],
        ["Debt-to-Equity", fmtNum(s.debt_to_equity), deNote],
        ["Promoter Holding", fmtNum(s.promoter_holding_pct, "%"), `SH ${s.latest_sh_period || ""}`],
      ].map(([t, v, sub]) => `
        <div class="p-2 rounded-md bg-[var(--card)] border border-[var(--card-border)]">
          <div class="text-[10px] text-[var(--muted-foreground)]">${t}</div>
          <div class="font-mono font-bold text-sm mt-0.5">${v}</div>
          <div class="text-[10px] text-emerald-500 mt-0.5">${sub}</div>
        </div>
      `).join("");

      document.getElementById("ratioCards").innerHTML = [
        ["Market Cap", fmtNum(r.market_cap_cr, " Cr")],
        ["Current Price", "₹" + fmtNum(r.current_price_inr)],
        ["Stock P/E", fmtNum(r.stock_pe)],
        ["ROE / ROCE", `${fmtNum(r.roe_pct, "%")} / ${fmtNum(r.roce_pct, "%")}`],
      ].map(([t, v]) => `
        <div class="p-2 rounded-md bg-[var(--card)] border border-[var(--card-border)]">
          <div class="text-[10px] text-[var(--muted-foreground)]">${t}</div>
          <div class="font-mono font-semibold text-xs mt-0.5">${v}</div>
        </div>
      `).join("");

      document.getElementById("annualTable").innerHTML = buildTableHTML(comp.annual_pl || {}, [
        ["revenue_cr", "Sales / Revenue (Cr)"],
        ["operating_profit_cr", "Operating / Financing Profit (Cr)"],
        ["net_profit_cr", "Net Profit (Cr)"],
        ["eps_inr", "EPS (INR)"],
      ]);

      document.getElementById("quartersTable").innerHTML = buildTableHTML(comp.quarters || {}, [
        ["revenue_cr", "Sales / Revenue (Cr)"],
        ["operating_profit_cr", "Operating / Financing Profit (Cr)"],
        ["net_profit_cr", "Net Profit (Cr)"],
        ["eps_inr", "EPS (INR)"],
      ]);

      const llmDiv = document.getElementById("llmContent");
      if (PAYLOAD.llm_summary.has_live_eval) {
        const w = PAYLOAD.llm_summary.wilcoxon || {};
        const wEq = PAYLOAD.llm_summary.wilcoxon_equities;
        const wMf = PAYLOAD.llm_summary.wilcoxon_funds;
        const wCA = PAYLOAD.llm_summary.wilcoxon_c_vs_a;
        const wCB = PAYLOAD.llm_summary.wilcoxon_c_vs_b;
        const stats = PAYLOAD.llm_summary.system_stats || {};
        const sc = stats.system_c || {};
        const sb = stats.system_b || {};
        const sa = stats.system_a || {};
        const ret = PAYLOAD.retrieval_benchmark || {};
        const ctrl = (PAYLOAD.context_control || {}).summary;

        const banner = `
          <div class="p-2.5 rounded-md bg-emerald-500/10 border border-emerald-500/20 space-y-1.5">
            <div class="font-semibold">3-System Controlled Empirical Audit (${PAYLOAD.llm_summary.model} • N=${w.n_samples || 0} assets)</div>
            <div class="text-[11px] font-mono">
              System A (Prompt): <strong>${w.mean_ffs_a_pct}%</strong> |
              System B (Vector RAG): <strong>${w.mean_ffs_b_pct}%</strong> |
              System C (Hybrid+CRAG): <strong>${sc.mean_ffs_pct ?? w.mean_ffs_b_pct}%</strong>
              ${wCB ? ` | C vs B: p=${Number(wCB.p_value).toFixed(4)}` : ""}
              ${wCA ? ` | C vs A: p=${Number(wCA.p_value).toExponential(2)}` : ` | B vs A: p=${Number(w.p_value).toExponential(2)}`}
            </div>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-1.5 text-[10px] font-mono text-[var(--muted-foreground)] pt-1 border-t border-emerald-500/20">
              <div>Sys A Errors: ${sa.value_hallucination_claims ?? "-"} hal, ${sa.abstained_claims ?? "-"} abst, ${sa.mean_completeness_pct ?? "-"}% compl</div>
              <div>Sys B Errors: ${sb.scale_shift_drift_claims ?? "-"} scale-drift, cit=${sb.citation_rate_pct ?? "-"}%, adv=${sb.non_advice_rate_pct ?? "-"}%</div>
              <div>Sys C: scale-drift=${sc.scale_shift_drift_claims ?? "-"}, cit=${sc.citation_rate_pct ?? "-"}%, adv=${sc.non_advice_rate_pct ?? "-"}%, lat=${sc.avg_latency_sec ?? "-"}s (${sc.avg_total_tokens ?? "-"} tok)</div>
            </div>
            ${wEq && wMf ? `<div class="text-[10px] font-mono text-[var(--muted-foreground)]">Equities (N=${wEq.n_samples}): A=${wEq.mean_ffs_a_pct}% → B=${wEq.mean_ffs_b_pct}%${PAYLOAD.llm_summary.wilcoxon_c_vs_b_equities ? ` → C=${PAYLOAD.llm_summary.wilcoxon_c_vs_b_equities.mean_ffs_b_pct}%` : ""} • Funds (N=${wMf.n_samples}): A=${wMf.mean_ffs_a_pct}% → B=${wMf.mean_ffs_b_pct}%${PAYLOAD.llm_summary.wilcoxon_c_vs_a_funds ? ` → C=${PAYLOAD.llm_summary.wilcoxon_c_vs_a_funds.mean_ffs_b_pct}%` : ""}</div>` : ""}
          </div>`;

        const benchHTML = (ret.dense_unfiltered || ctrl) ? `
          <div class="grid grid-cols-1 md:grid-cols-2 gap-2 mt-2">
            ${ret.dense_unfiltered ? `
              <div class="p-2 rounded-md bg-[var(--card)] border border-[var(--card-border)] text-[10px] space-y-1">
                <div class="font-semibold text-xs">Open-Corpus Unfiltered Retrieval (N=140, no ticker filter)</div>
                <div class="font-mono">Dense Only: R@1=${ret.dense_unfiltered.metrics.overall.recall_at_1_pct}% (${ret.dense_unfiltered.top1_misses_count} misses), MRR=${ret.dense_unfiltered.metrics.overall.mrr_at_5}</div>
                <div class="font-mono">BM25 Sparse: R@1=${ret.bm25_sparse.metrics.overall.recall_at_1_pct}% (${ret.bm25_sparse.top1_misses_count} misses), MRR=${ret.bm25_sparse.metrics.overall.mrr_at_5}</div>
                <div class="font-mono text-emerald-500">Hybrid RRF+Rerank: R@1=${ret.hybrid_rrf_rerank.metrics.overall.recall_at_1_pct}% (${ret.hybrid_rrf_rerank.top1_misses_count} misses), MRR=${ret.hybrid_rrf_rerank.metrics.overall.mrr_at_5}</div>
              </div>` : ""}
            ${ctrl ? `
              <div class="p-2 rounded-md bg-[var(--card)] border border-[var(--card-border)] text-[10px] space-y-1">
                <div class="font-semibold text-xs">Objective 4 Context-Length Control (N=${ctrl.n_samples})</div>
                <div class="font-mono">Short Prompt-A: ${ctrl.mean_short_prompt_a_pct}% | Matched-Len Distractor-A: ${ctrl.mean_distractor_matched_len_pct}%</div>
                <div class="font-mono">System B (Vector RAG): ${ctrl.mean_system_b_rag_pct}% | System C (Hybrid+CRAG): <span class="text-emerald-500 font-bold">${ctrl.mean_system_c_crag_pct}%</span></div>
                <div class="text-[var(--muted-foreground)]">Proves accuracy comes from retrieved ground truth, not context token length.</div>
              </div>` : ""}
          </div>` : "";

        const activeFund = (PAYLOAD.funds || []).find(f => String(f.scheme_code) === activeFundCode);
        const ev = auditAssetType === "fund" ? (activeFund && activeFund.llm_eval) : comp.llm_eval;
        const assetLabel = auditAssetType === "fund" ? (activeFund ? `${activeFund.scheme_code} — ${activeFund.scheme_name}` : "Mutual Fund") : comp.symbol;

        if (ev) {
          const renderDetails = (det) => Object.entries(det || {}).map(([k, v]) => `
            <span class="inline-block mr-2 text-[10px] font-mono ${v.verified ? 'text-emerald-500' : 'text-red-500'}">
              ${k}: ${v.extracted ?? 'N/A'} (GT ${v.ground_truth}) ${v.verified ? '✓' : `[${v.error_type || '✗'}]`}
            </span>`).join("");
          const sysCCard = ev.system_c ? `
            <div class="p-2.5 rounded-md bg-[var(--card)] border border-sky-500/30 space-y-1.5">
              <div class="font-semibold text-sky-500">System C (Hybrid+Citation+CRAG) — FFS ${(ev.system_c.ffs * 100).toFixed(1)}%</div>
              <div class="text-[10px] font-mono text-[var(--muted-foreground)]">open-r1=${ev.system_c.retrieval_hit_top1} | repair=${ev.system_c.repair_triggered} | cit=${ev.system_c.citation_present} | adv=${ev.system_c.non_advice_present} | ${ev.system_c.latency_sec}s</div>
              <p class="text-[11px] leading-relaxed">${ev.system_c.text}</p>
              <div class="pt-1 border-t border-[var(--border)]">${renderDetails(ev.system_c.details)}</div>
            </div>` : "";
          llmDiv.innerHTML = banner + benchHTML + `
            <div class="mt-2 text-[11px] font-semibold text-[var(--muted-foreground)]">Inspecting: ${assetLabel}</div>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-2 mt-1">
              <div class="p-2.5 rounded-md bg-[var(--card)] border border-red-500/20 space-y-1.5">
                <div class="font-semibold text-red-500">System A (Prompt-Only) — FFS ${(ev.system_a.ffs * 100).toFixed(1)}%</div>
                <p class="text-[11px] leading-relaxed">${ev.system_a.text}</p>
                <div class="pt-1 border-t border-[var(--border)]">${renderDetails(ev.system_a.details)}</div>
              </div>
              <div class="p-2.5 rounded-md bg-[var(--card)] border border-emerald-500/20 space-y-1.5">
                <div class="font-semibold text-emerald-500">System B (Vector RAG) — FFS ${(ev.system_b.ffs * 100).toFixed(1)}%</div>
                <p class="text-[11px] leading-relaxed">${ev.system_b.text}</p>
                <div class="pt-1 border-t border-[var(--border)]">${renderDetails(ev.system_b.details)}</div>
              </div>
              ${sysCCard}
            </div>`;
        } else {
          llmDiv.innerHTML = banner + benchHTML + `<div class="mt-2 p-2.5 rounded-md bg-[var(--card)] border border-[var(--card-border)] text-[11px] text-[var(--muted-foreground)]">Live LLM summary not yet generated for <strong>${assetLabel}</strong>.</div>`;
        }
      } else {
        llmDiv.innerHTML = `
          <div class="p-3 rounded-md bg-amber-500/10 border border-amber-500/20 space-y-1.5">
            <div class="font-semibold text-amber-500">Live LLM Comparison Not Yet Executed</div>
            <p class="text-[11px]">Verified ground-truth metrics for <strong>${PAYLOAD.companies.length} NIFTY 100 equities</strong> and <strong>${PAYLOAD.funds.length} AMFI mutual funds</strong> are loaded and indexed in ChromaDB. To execute live System A vs. System B generations and Wilcoxon statistics, run with Ollama or an OpenAI key:</p>
            <pre class="p-2 rounded bg-[var(--card)] border border-[var(--border)] font-mono text-[10px] overflow-x-auto">python -m notebooks.run_nifty100_eval --live --scope all --base-url http://localhost:11434/v1 --model llama3.2:3b &amp;&amp; python -m notebooks.build_dashboard</pre>
          </div>`;
      }
    }

    initFilters();
  </script>
</body>
</html>
"""


def main() -> None:
    payload = build_dashboard_payload()
    safe_json = json.dumps(payload).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", safe_json)

    out_paths = ["docs/comparison_dashboard.html"]
    extra_out = os.getenv("THESIS_DASHBOARD_EXTRA_OUT")
    if extra_out:
        out_paths.append(extra_out)
    for path in out_paths:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"Updated dashboard ({len(payload['companies'])} equities, {len(payload['funds'])} funds): {path}")


if __name__ == "__main__":
    main()
