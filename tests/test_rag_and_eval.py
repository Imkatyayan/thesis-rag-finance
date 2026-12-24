"""Unit tests for ScreenerParser, FFS claim evaluation, Wilcoxon stats, and ChromaDB retrieval."""

from src.data_pipeline import ScreenerParser
from src.evaluation import (
    classify_claim_error,
    compute_wilcoxon_report,
    extract_context_ground_truth,
    extract_metric_value,
    score_summary,
    verify_claim,
)
from src.rag_system import FinancialVectorIndex, _format_indian_number, benchmark_retrieval, format_fund_document


SAMPLE_SCREENER_HTML = """
<html><body>
<h1>Test Corp Ltd</h1>
<ul id="top-ratios">
  <li class="flex flex-space-between"><span class="name">Market Cap</span><span class="nowrap value">₹ 1,00,000 Cr.</span></li>
  <li class="flex flex-space-between"><span class="name">Current Price</span><span class="nowrap value">₹ 500</span></li>
  <li class="flex flex-space-between"><span class="name">Stock P/E</span><span class="nowrap value">20.5</span></li>
</ul>
<section id="quarters">
  <table>
    <tr><th></th><th>Dec 2025</th><th>Mar 2026</th><th>Jun 2026</th><th>Sep 2026</th></tr>
    <tr><td>Sales +</td><td>1,000</td><td>1,100</td><td>1,200</td><td>1,300</td></tr>
    <tr><td>Operating Profit</td><td>200</td><td>220</td><td>240</td><td>260</td></tr>
    <tr><td>Net Profit +</td><td>100</td><td>110</td><td>120</td><td>130</td></tr>
  </table>
</section>
<section id="profit-loss">
  <table>
    <tr><th></th><th>Mar 2024</th><th>Mar 2025</th><th>Mar 2026</th><th>TTM</th></tr>
    <tr><td>Sales +</td><td>3,500</td><td>4,000</td><td>4,300</td><td>4,600</td></tr>
    <tr><td>Net Profit +</td><td>350</td><td>400</td><td>430</td><td>460</td></tr>
  </table>
</section>
<section id="balance-sheet">
  <table>
    <tr><th></th><th>Mar 2025</th><th>Mar 2026</th><th>Sep 2026</th></tr>
    <tr><td>Equity Capital</td><td>100</td><td>100</td><td>100</td></tr>
    <tr><td>Reserves</td><td>800</td><td>850</td><td>900</td></tr>
    <tr><td>Borrowings +</td><td>250</td><td>220</td><td>200</td></tr>
  </table>
</section>
<section id="shareholding">
  <table>
    <tr><th></th><th>Jun 2026</th><th>Sep 2026</th></tr>
    <tr><td>Promoters +</td><td>52.40%</td><td>52.35%</td></tr>
    <tr><td>Public +</td><td>47.60%</td><td>47.65%</td></tr>
  </table>
</section>
</body></html>
"""


def test_screener_parser_extracts_exact_tables():
    parsed = ScreenerParser.parse_html(SAMPLE_SCREENER_HTML, symbol="TESTCORP", scope="Consolidated")
    assert parsed["top_ratios"]["market_cap_cr"] == 100000.0
    assert parsed["top_ratios"]["stock_pe"] == 20.5
    assert parsed["summary"]["ttm_revenue_cr"] == 4600.0
    assert parsed["summary"]["ttm_net_profit_cr"] == 460.0
    # Borrowings 200 / (Equity 100 + Reserves 900 = 1000) = 0.2
    assert parsed["summary"]["debt_to_equity"] == 0.2
    assert parsed["summary"]["promoter_holding_pct"] == 52.35
    assert parsed["annual_pl"]["revenue_cr"]["Mar 2026"] == 4300.0
    assert parsed["quarters"]["revenue_cr"]["Sep 2026"] == 1300.0


def test_claim_extraction_ignores_dates_and_handles_losses():
    text = (
        "In Sep 2026 (FY27), Test Corp reported TTM revenue of INR 4,600 Crore, "
        "a net loss of INR 2,197 Crore, a debt-to-equity ratio of 0.20, and promoter holding of 52.35%."
    )
    assert extract_metric_value("ttm_revenue_cr", text) == 4600.0
    assert extract_metric_value("ttm_net_profit_cr", text) == -2197.0
    assert extract_metric_value("debt_to_equity", text) == 0.20
    assert extract_metric_value("promoter_holding_pct", text) == 52.35


def test_verify_claim_zero_and_tolerance():
    assert verify_claim(0.0, 0.0)["verified"] is True
    assert verify_claim(0.0, 0.08)["verified"] is False
    assert verify_claim(1000.0, 1004.0, tolerance=0.005)["verified"] is True
    assert verify_claim(1000.0, 1010.0, tolerance=0.005)["verified"] is False


def test_score_summary_and_wilcoxon():
    gt = {"ttm_revenue_cr": 4600.0, "ttm_net_profit_cr": 460.0, "debt_to_equity": 0.20, "promoter_holding_pct": 52.35}
    good = "TTM revenue is INR 4,600 Cr, net profit INR 460 Cr, debt-to-equity 0.20, promoter holding 52.35%."
    bad = "TTM revenue is INR 3,900 Cr, net profit INR 310 Cr, debt-to-equity 0.45, promoter holding 50.0%."
    s_good = score_summary(gt, good)
    s_bad = score_summary(gt, bad)
    assert s_good["ffs"] == 1.0
    assert s_bad["ffs"] == 0.0

    w_res = compute_wilcoxon_report([0.0] * 10, [1.0] * 10)
    assert w_res["significant_at_005"] is True


def test_vector_index_retrieval():
    parsed = ScreenerParser.parse_html(SAMPLE_SCREENER_HTML, symbol="TESTCORP", scope="Consolidated")
    parsed["index_bucket"] = "NIFTY 50"
    parsed["industry"] = "IT"
    fund = {
        "scheme_code": "120716",
        "scheme_name": "UTI Nifty 50 Index Fund - Direct Plan - Growth",
        "fund_house": "UTI Mutual Fund",
        "scheme_category": "Other Scheme - Index Funds",
        "strategy_bucket": "Passive Index Fund",
        "isin_growth": "INF789F01XA0",
        "latest_nav": 178.5983,
        "latest_nav_date": "2026-11-23",
        "cagr_1yr_pct": -1.72,
        "cagr_3yr_pct": 9.65,
    }
    assert "178.5983" in format_fund_document(fund)
    assert extract_metric_value("cagr_1yr", "The fund delivered a 1-Year CAGR of -1.72%.") == -1.72
    idx = FinancialVectorIndex(persist_dir=None, collection_name="test_collection")
    assert idx.index_companies([parsed]) == 1
    assert idx.index_funds([fund]) == 1
    docs = idx.retrieve("TESTCORP revenue net profit", symbol="TESTCORP", top_k=1)
    assert len(docs) == 1
    assert "4600.0" in docs[0]
    mf_docs = idx.retrieve("UTI Nifty 50 Index Fund NAV CAGR", symbol="120716", top_k=1)
    assert len(mf_docs) == 1
    assert "178.5983" in mf_docs[0]


def test_claim_extraction_avoids_abstention_and_period_false_positives():
    abstention_text = (
        "Please note that the NAV (Net Asset Value), 1-Year CAGR, and 3-Year CAGR (%) "
        "may not be up-to-date. NAV: Rs. N/A. Over the past 12 months, revenue was not available, "
        "and as of November 23, 2026 (2023 baseline), TTM net profit: Not available."
    )
    assert extract_metric_value("nav", abstention_text) is None
    assert extract_metric_value("cagr_1yr", abstention_text) is None
    assert extract_metric_value("ttm_revenue_cr", abstention_text) is None
    assert extract_metric_value("ttm_net_profit_cr", abstention_text) is None

    valid_nav_text = "As of November 23, 2026, the fund's NAV is Rs. 18.3557 with a 1-Year CAGR of -1.27%."
    assert extract_metric_value("nav", valid_nav_text) == 18.3557
    assert extract_metric_value("cagr_1yr", valid_nav_text) == -1.27

    gt = {"nav": 18.3557, "cagr_1yr": -1.27, "cagr_3yr": 11.49}
    scored = score_summary(gt, abstention_text)
    assert scored["ffs"] == 0.0
    assert scored["abstained_claims"] == 3
    assert scored["hallucinated_claims"] == 0

    # Ensure word boundaries, long period phrasing, and scheme-name digits don't cause false misses or hits
    navi_abstention = (
        "I can't provide real-time latest NAV (INR), 1-Year CAGR (%), and 3-Year CAGR (%) "
        "of the Navi Nifty Next 50 Index Fund - Direct Plan - Growth (AMFI Code: 149447)."
    )
    assert extract_metric_value("nav", navi_abstention) is None

    bandhan_text = (
        "As of 2026-11-23, the latest NAV of BANDHAN NIFTY 100 INDEX FUND - Direct Plan - Growth is INR 15.7659. "
        "Over the past 1 year, it has delivered a CAGR of -0.60%, while over the past 3 years, it has achieved a CAGR of 10.77%."
    )
    assert extract_metric_value("nav", bandhan_text) == 15.7659
    assert extract_metric_value("cagr_1yr", bandhan_text) == -0.60
    assert extract_metric_value("cagr_3yr", bandhan_text) == 10.77


def test_error_taxonomy_indian_format_and_hybrid_retrieval():
    assert _format_indian_number(194234.0) == "1,94,234"
    assert _format_indian_number(1199033.0) == "11,99,033"
    assert _format_indian_number(-2197.0) == "-2,197"

    assert classify_claim_error(194234.0, 19423400.0, False) == "scale_shift_drift"
    assert classify_claim_error(1199033.0, 1199.33, False) == "scale_shift_drift"
    assert classify_claim_error(13904.0, 143811.0, False) == "value_hallucination"
    assert classify_claim_error(13904.0, None, False) == "abstained"

    scored = score_summary(
        {"ttm_revenue_cr": 194234.0, "debt_to_equity": 2.39},
        "TTM Revenue INR 19,423,400 Cr, Debt-to-Equity 2.39 [Source: Screener.in]. Informational summary only; not personalized investment advice.",
    )
    assert scored["completeness_pct"] == 100.0
    assert scored["citation_present"] is True
    assert scored["non_advice_present"] is True
    assert scored["error_breakdown"]["scale_shift_drift"] == 1

    parsed = ScreenerParser.parse_html(SAMPLE_SCREENER_HTML, symbol="TESTCORP", scope="Consolidated")
    parsed["nse_company_name"] = "Test Corp Ltd"
    fund = {
        "scheme_code": "120716",
        "scheme_name": "UTI Nifty 50 Index Fund - Direct Plan - Growth",
        "fund_house": "UTI Mutual Fund",
        "scheme_category": "Other Scheme - Index Funds",
        "strategy_bucket": "Passive Index Fund",
        "isin_growth": "INF789F01XA0",
        "latest_nav": 178.5983,
        "latest_nav_date": "2026-11-23",
        "cagr_1yr_pct": -1.72,
        "cagr_3yr_pct": 9.65,
    }
    idx = FinancialVectorIndex(persist_dir=None, collection_name="test_hybrid_collection")
    idx.index_companies([parsed])
    idx.index_funds([fund])
    hyb = idx.retrieve_hybrid("financial summary TTM revenue Test Corp Ltd", top_k=1)
    assert hyb[0]["symbol"] == "TESTCORP"
    ctx_gt = extract_context_ground_truth(hyb[0]["doc"], asset_type="equity")
    assert ctx_gt["ttm_revenue_cr"] == 4600.0

    bench = benchmark_retrieval(idx, [parsed], [fund])
    assert bench["hybrid_rrf_rerank"]["metrics"]["overall"]["recall_at_1_pct"] == 100.0


def test_citation_strict_and_explicit_feed_checks():
    from src.evaluation import check_citation_and_guardrail

    casual_echo = (
        "State Bank of India (NSE symbol SBIN, AMFI Code 150677) reported strong revenue. "
        "This is for informational purposes and not investment advice."
    )
    strict_tagged = (
        "State Bank of India posted TTM Revenue of Rs 4,50,000 Cr [Source: Screener.in]. "
        "Informational summary only; not investment advice."
    )
    feed_named = (
        "SBI Nifty Smallcap 250 NAV stands at Rs 19.2530 as per AMFI NAV History. "
        "For informational purposes only, not investment advice."
    )

    r_echo = check_citation_and_guardrail(casual_echo)
    r_strict = check_citation_and_guardrail(strict_tagged)
    r_feed = check_citation_and_guardrail(feed_named)

    assert r_echo["citation_present"] is False
    assert r_echo["citation_strict_tag"] is False
    assert r_strict["citation_present"] is True
    assert r_strict["citation_strict_tag"] is True
    assert r_feed["citation_present"] is True
    assert r_feed["citation_strict_tag"] is False


def test_score_summary_tracks_null_slot_hallucinations():
    from src.evaluation import score_summary

    bank_gt = {
        "ttm_revenue_cr": 150000.0,
        "ttm_net_profit_cr": 45000.0,
        "debt_to_equity": None,
        "promoter_holding_pct": 25.64,
    }
    hallucinated_de = (
        "ICICI Bank recorded TTM Revenue of Rs 1,50,000 Cr and Net Profit of Rs 45,000 Cr, "
        "with a Debt-to-Equity ratio of 25.64 and Promoter Holding at 25.64% [Source: Screener.in]. "
        "Not investment advice."
    )
    res = score_summary(bank_gt, hallucinated_de)
    assert res["ffs"] == 1.0
    assert res["citation_strict_tag"] is True
    assert "debt_to_equity" in res["null_slot_hallucinations"]
    assert res["null_slot_hallucinations"]["debt_to_equity"] == 25.64


def test_wilcoxon_report_exact_and_sign_test():
    from src.evaluation import compute_wilcoxon_report

    b_scores = [0.5, 0.5, 0.5, 0.5, 0.5, 1.0] + [1.0] * 134
    c_scores = [1.0, 1.0, 1.0, 1.0, 1.0, 0.6666666667] + [1.0] * 134
    rep = compute_wilcoxon_report(b_scores, c_scores)
    assert rep["n_samples"] == 140
    assert rep["n_positive_diffs"] == 5
    assert rep["n_negative_diffs"] == 1
    assert abs(rep["p_value"] - 0.03125) < 1e-6
    assert abs(rep["sign_test_p"] - 0.109375) < 1e-6
    assert "p_value_asymptotic" in rep
    assert "rank_biserial_nonzero" in rep

