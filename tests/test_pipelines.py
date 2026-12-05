import os
import tempfile
from unittest.mock import patch, MagicMock
from src.data_pipeline import NSEParser, AMFIParser

def test_nse_parser_valid_xbrl():
    # Construct a simple mock XBRL XML string
    mock_xbrl = """<?xml version="1.0" encoding="utf-8"?>
    <xbrl xmlns:in-gaap="http://www.mca.gov.in/XBRL/2012/in-gaap">
        <Symbol>TCS</Symbol>
        <NameOfTheCompany>Tata Consultancy Services Limited</NameOfTheCompany>
        <RevenueFromOperations contextRef="CurrentQuarter">5620000000.00</RevenueFromOperations>
        <ProfitLossForPeriod contextRef="CurrentQuarter">1130000000.00</ProfitLossForPeriod>
        <BasicEarningsLossPerShareOfContinuingAndDiscontinuedOperations contextRef="CurrentQuarter">32.50</BasicEarningsLossPerShareOfContinuingAndDiscontinuedOperations>
        <LongTermBorrowings contextRef="AsOfDate">150000000.00</LongTermBorrowings>
        <ShortTermBorrowings contextRef="AsOfDate">50000000.00</ShortTermBorrowings>
        <EquityShareCapital contextRef="AsOfDate">1000000000.00</EquityShareCapital>
        <PromoterHoldingPercentage contextRef="ShareholdingPattern">72.30</PromoterHoldingPercentage>
    </xbrl>
    """
    
    with tempfile.NamedTemporaryFile(suffix=".xml", delete=False, mode="w") as f:
        f.write(mock_xbrl)
        temp_path = f.name
        
    try:
        results = NSEParser.parse_xbrl(temp_path)
        assert results["symbol"] == "TCS"
        assert results["revenue"] == 5620000000.0
        assert results["net_profit"] == 1130000000.0
        assert results["eps"] == 32.50
        # Debt = 150M (long) + 50M (short) = 200M. Equity = 1000M. D/E = 200/1000 = 0.2
        assert results["debt_to_equity"] == 0.2
        assert results["promoter_holding"] == 72.30
    finally:
        os.remove(temp_path)

def test_amfi_parser_pdf_mocking():
    mock_pdf_text = """
    SBI Bluechip Fund - Direct Growth
    NAV (Rs.): 84.75
    Total Expense Ratio: 0.95%
    Performance Figures:
    1 Year CAGR Returns: 19.45%
    3 Years CAGR Returns: 14.80%
    Exit Load: 1.00% if redeemed within 1 year, Nil thereafter.
    """
    
    # Mocking pdfplumber.open
    with patch("pdfplumber.open") as mock_open:
        mock_pdf = MagicMock()
        mock_page = MagicMock()
        mock_page.extract_text.return_value = mock_pdf_text
        mock_pdf.pages = [mock_page]
        mock_open.return_value.__enter__.return_value = mock_pdf
        
        results = AMFIParser.parse_pdf("dummy_factsheet.pdf")
        
        assert "SBI Bluechip Fund" in results["scheme_name"]
        assert results["nav"] == 84.75
        assert results["expense_ratio"] == 0.95
        assert results["cagr_1yr"] == 19.45
        assert results["cagr_3yr"] == 14.80
        assert results["exit_load"] == "1.00% if redeemed within 1 year, Nil thereafter."
