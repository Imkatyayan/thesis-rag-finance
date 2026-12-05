import os
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
import requests
import pdfplumber
from typing import Dict, Any, List, Optional

class DataPipeline:
    """Utility class to download and manage files for the thesis pipelines."""
    
    @staticmethod
    def download_file(url: str, output_path: str, headers: Optional[Dict[str, str]] = None) -> bool:
        """
        Downloads a file programmatically with browser headers and session persistence.
        """
        if headers is None:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "*/*",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://www.nseindia.com/"
            }
        
        session = requests.Session()
        session.headers.update(headers)
        
        try:
            # Hit base page first to set cookies if target is NSE
            if "nseindia.com" in url:
                session.get("https://www.nseindia.com/")
            
            response = session.get(url, timeout=15)
            if response.status_code == 200:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                with open(output_path, "wb") as f:
                    f.write(response.content)
                return True
            else:
                print(f"Failed to download: Status Code {response.status_code}")
                return False
        except Exception as e:
            print(f"Error downloading URL {url}: {e}")
            return False

class NSEParser:
    """Parses Indian quarterly results and shareholding pattern XBRL files."""
    
    @staticmethod
    def strip_ns(tag: str) -> str:
        """Strips namespaces from XML tags for easier querying."""
        if '}' in tag:
            return tag.split('}', 1)[1]
        return tag

    @classmethod
    def parse_xbrl(cls, file_path: str) -> Dict[str, Any]:
        """
        Parses an XBRL/XML filing and extracts target stock metrics:
        - Revenue
        - Net Profit (ProfitAfterTax / ProfitLossForPeriod)
        - Debt-to-Equity
        - Promoter Holding %
        - Earnings YoY Growth (extracted by comparing periods if available)
        """
        results = {
            "symbol": None,
            "revenue": None,
            "net_profit": None,
            "debt_to_equity": None,
            "promoter_holding": None,
            "eps": None
        }
        
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
        except Exception as e:
            print(f"Error reading XML file {file_path}: {e}")
            return results
        
        # We will collect facts by checking stripped tag names
        facts = {}
        for elem in root.iter():
            tag = cls.strip_ns(elem.tag)
            text = (elem.text or "").strip()
            if not text:
                continue
            
            # Save context ref if available
            context = elem.attrib.get('contextRef', '')
            
            # Map tags to simplified metrics
            # 1. Symbol/Company Name
            if tag == "Symbol":
                results["symbol"] = text
            elif tag in ["NameOfTheCompany", "CompanyName"] and not results["symbol"]:
                results["symbol"] = text
            
            # Save all numerical facts under their stripped tag name for calculation
            try:
                val = float(text)
                if tag not in facts:
                    facts[tag] = []
                facts[tag].append({"value": val, "context": context})
            except ValueError:
                pass
        
        # 2. Extract Revenue
        revenue_tags = ["RevenueFromOperations", "Income", "TotalRevenue", "Revenue"]
        for r_tag in revenue_tags:
            if r_tag in facts:
                # Target the latest context (often the longest/latest duration or specific code)
                # For simplicity, we grab the largest value or first available
                results["revenue"] = facts[r_tag][0]["value"]
                break
        
        # 3. Extract Net Profit
        profit_tags = ["ProfitLossForPeriod", "ProfitAfterTax", "NetProfitLossAfterTax", "NetProfit"]
        for p_tag in profit_tags:
            if p_tag in facts:
                results["net_profit"] = facts[p_tag][0]["value"]
                break

        # 4. Extract EPS
        eps_tags = ["BasicEarningsLossPerShareOfContinuingAndDiscontinuedOperations", "BasicEarningsPerShare", "EPS"]
        for e_tag in eps_tags:
            if e_tag in facts:
                results["eps"] = facts[e_tag][0]["value"]
                break

        # 5. Extract Debt-to-Equity
        # Total Debt = Long Term Borrowings + Short Term Borrowings
        long_term = 0.0
        short_term = 0.0
        equity = 0.0
        
        # Check Long Term Borrowings
        lt_tags = ["LongTermBorrowings", "NonCurrentBorrowings"]
        for lt_tag in lt_tags:
            if lt_tag in facts:
                long_term = facts[lt_tag][0]["value"]
                break
                
        # Check Short Term Borrowings
        st_tags = ["ShortTermBorrowings", "CurrentBorrowings"]
        for st_tag in st_tags:
            if st_tag in facts:
                short_term = facts[st_tag][0]["value"]
                break

        # Check Equity (Share Capital + Reserves/Other Equity if reported)
        eq_tags = ["EquityShareCapital", "TotalEquity", "ShareCapital"]
        for eq_tag in eq_tags:
            if eq_tag in facts:
                equity = facts[eq_tag][0]["value"]
                break

        reserves_tags = ["ReservesAndSurplus", "OtherEquity"]
        for res_tag in reserves_tags:
            if res_tag in facts:
                equity += facts[res_tag][0]["value"]
                break
        
        if equity > 0:
            results["debt_to_equity"] = round((long_term + short_term) / equity, 4)

        # 6. Extract Promoter Holding %
        ph_tags = ["PromoterHoldingPercentage", "PercentageOfShareholdingOfPromoterAndPromoterGroup", "PromoterHolding"]
        for ph_tag in ph_tags:
            if ph_tag in facts:
                results["promoter_holding"] = facts[ph_tag][0]["value"]
                break
                
        return results

class AMFIParser:
    """Parses Mutual Fund Factsheet PDFs and extracts target fund metrics."""
    
    @staticmethod
    def parse_pdf(file_path: str) -> Dict[str, Any]:
        """
        Parses a factsheet PDF and extracts target mutual fund metrics:
        - NAV (Net Asset Value)
        - Expense Ratio (%)
        - CAGR 1-Year (%)
        - CAGR 3-Year (%)
        - Exit Load (%)
        """
        results = {
            "scheme_name": None,
            "nav": None,
            "expense_ratio": None,
            "cagr_1yr": None,
            "cagr_3yr": None,
            "exit_load": None
        }
        
        try:
            with pdfplumber.open(file_path) as pdf:
                full_text = ""
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
        except Exception as e:
            print(f"Error reading PDF file {file_path}: {e}")
            return results
        
        # 1. Scheme Name (Usually at the top or in the headers)
        lines = [line.strip() for line in full_text.split("\n") if line.strip()]
        if lines:
            results["scheme_name"] = lines[0][:100]  # Take first line as tentative scheme name

        # 2. Extract NAV
        # Match NAV patterns like "NAV (Rs.): 54.32", "NAV - 123.45", "NAV: Rs. 99.8"
        nav_match = re.search(r'(?:NAV|Net Asset Value).*?(\d+\.\d+)', full_text, re.IGNORECASE)
        if nav_match:
            results["nav"] = float(nav_match.group(1))
        
        # 3. Extract Expense Ratio
        # Match "Expense Ratio: 1.25%", "TER: 0.85%", "Total Expense Ratio - 1.2%"
        expense_match = re.search(r'(?:Expense Ratio|Total Expense Ratio|TER).*?(\d+\.\d+)\s*%', full_text, re.IGNORECASE)
        if expense_match:
            results["expense_ratio"] = float(expense_match.group(1))
            
        # 4. Extract CAGR (1Yr and 3Yr)
        # Match e.g. "1 Year CAGR: 12.5%", "3 Year CAGR: 14.2%"
        cagr_1yr_match = re.search(r'(?:1\s*Year|1\s*Yr|12\s*Months).*?(\d+\.\d+)\s*%', full_text, re.IGNORECASE)
        if cagr_1yr_match:
            results["cagr_1yr"] = float(cagr_1yr_match.group(1))

        cagr_3yr_match = re.search(r'(?:3\s*Years|3\s*Yr|36\s*Months).*?(\d+\.\d+)\s*%', full_text, re.IGNORECASE)
        if cagr_3yr_match:
            results["cagr_3yr"] = float(cagr_3yr_match.group(1))
            
        # 5. Extract Exit Load
        # Exit loads are complex strings: "1.00% if redeemed within 1 year", "Nil", "No exit load"
        # We search for the phrase "Exit Load" and capture the block of text after it.
        exit_load_match = re.search(r'(?:Exit Load)(?:\s*[:\-\s]\s*)([^\n]+)', full_text, re.IGNORECASE)
        if exit_load_match:
            results["exit_load"] = exit_load_match.group(1).strip()
            
        return results


class _TableParser(HTMLParser):
    """Lightweight stdlib HTML table parser returning rows of cell strings."""

    def __init__(self) -> None:
        super().__init__()
        self.in_table = False
        self.in_row = False
        self.in_cell = False
        self.tables: List[List[List[str]]] = []
        self._curr_table: List[List[str]] = []
        self._curr_row: List[str] = []
        self._curr_cell: List[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "table":
            self.in_table = True
            self._curr_table = []
        elif tag == "tr" and self.in_table:
            self.in_row = True
            self._curr_row = []
        elif tag in ("th", "td") and self.in_row:
            self.in_cell = True
            self._curr_cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("th", "td") and self.in_cell:
            self.in_cell = False
            text = " ".join("".join(self._curr_cell).replace("\xa0", " ").split())
            self._curr_row.append(text)
        elif tag == "tr" and self.in_row:
            self.in_row = False
            if any(self._curr_row):
                self._curr_table.append(self._curr_row)
        elif tag == "table" and self.in_table:
            self.in_table = False
            if self._curr_table:
                self.tables.append(self._curr_table)

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self._curr_cell.append(data)


class ScreenerParser:
    """Fetches and parses public financial statements from Screener.in."""

    BASE_URL = "https://www.screener.in/company/{symbol}/{scope}"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }

    @staticmethod
    def _clean_number(val: str) -> Optional[float]:
        if not val:
            return None
        cleaned = val.replace(",", "").replace("%", "").replace("₹", "").strip()
        m = re.search(r"[-+]?\d+(?:\.\d+)?", cleaned)
        return float(m.group(0)) if m else None

    @staticmethod
    def _extract_section_tables(html: str, section_id: str) -> List[List[List[str]]]:
        m = re.search(rf'<section[^>]*id="{re.escape(section_id)}"[^>]*>(.*?)</section>', html, re.S)
        if not m:
            return []
        parser = _TableParser()
        parser.feed(m.group(1))
        return parser.tables

    @classmethod
    def _table_to_series(cls, table: List[List[str]]) -> Dict[str, Any]:
        """Converts an HTML table into {columns: [...], rows: {label: {col: float}}}."""
        if not table or len(table) < 2:
            return {"columns": [], "rows": {}}
        headers = [h.strip() for h in table[0][1:]]
        rows: Dict[str, Dict[str, Optional[float]]] = {}
        for row in table[1:]:
            if not row:
                continue
            label = re.sub(r"\s*\+$", "", row[0]).strip()
            vals = row[1:]
            if len(vals) != len(headers):
                continue
            rows[label] = {col: cls._clean_number(val) for col, val in zip(headers, vals)}
        return {"columns": headers, "rows": rows}

    @classmethod
    def _find_row(cls, rows: Dict[str, Dict[str, Optional[float]]], candidates: List[str]) -> Optional[Dict[str, Optional[float]]]:
        for key in candidates:
            if key in rows:
                return rows[key]
        for row_name, row_vals in rows.items():
            low = row_name.lower()
            for key in candidates:
                if key.lower() in low:
                    return row_vals
        return None

    @classmethod
    def parse_html(cls, html: str, symbol: str, scope: str = "Consolidated") -> Dict[str, Any]:
        """Parses Screener.in company HTML into structured ground-truth financial metrics."""
        title_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        company_name = " ".join(re.sub(r"<[^>]+>", "", title_m.group(1)).split()) if title_m else symbol

        top_ratios: Dict[str, Optional[float]] = {}
        for m in re.finditer(r'<li class="flex flex-space-between"[^>]*>(.*?)</li>', html, re.S):
            block = m.group(1)
            nm = re.search(r'<span class="name">\s*(.*?)\s*</span>', block, re.S)
            vm = re.search(r'<span class="nowrap value">(.*?)</span>', block, re.S)
            if nm and vm:
                k = " ".join(re.sub(r"<[^>]+>", "", nm.group(1)).split())
                v_raw = " ".join(re.sub(r"<[^>]+>", "", vm.group(1)).split())
                top_ratios[k] = cls._clean_number(v_raw)

        q_tables = cls._extract_section_tables(html, "quarters")
        pl_tables = cls._extract_section_tables(html, "profit-loss")
        bs_tables = cls._extract_section_tables(html, "balance-sheet")
        sh_tables = cls._extract_section_tables(html, "shareholding")

        quarters = cls._table_to_series(q_tables[0]) if q_tables else {"columns": [], "rows": {}}
        profit_loss = cls._table_to_series(pl_tables[0]) if pl_tables else {"columns": [], "rows": {}}
        balance_sheet = cls._table_to_series(bs_tables[0]) if bs_tables else {"columns": [], "rows": {}}
        shareholding = cls._table_to_series(sh_tables[0]) if sh_tables else {"columns": [], "rows": {}}

        q_rev = cls._find_row(quarters["rows"], ["Sales", "Revenue"]) or {}
        q_pat = cls._find_row(quarters["rows"], ["Net Profit", "Profit after tax"]) or {}
        q_op = cls._find_row(quarters["rows"], ["Operating Profit", "Financing Profit"]) or {}
        q_eps = cls._find_row(quarters["rows"], ["EPS in Rs", "EPS"]) or {}

        pl_rev = cls._find_row(profit_loss["rows"], ["Sales", "Revenue"]) or {}
        pl_pat = cls._find_row(profit_loss["rows"], ["Net Profit", "Profit after tax"]) or {}
        pl_op = cls._find_row(profit_loss["rows"], ["Operating Profit", "Financing Profit"]) or {}
        pl_eps = cls._find_row(profit_loss["rows"], ["EPS in Rs", "EPS"]) or {}

        # Compute TTM if omitted from Profit & Loss (e.g. standalone insurance filings)
        ttm_rev = pl_rev.get("TTM")
        ttm_pat = pl_pat.get("TTM")
        q_cols = [c for c in quarters["columns"] if c][-4:]
        if ttm_rev is None and len(q_cols) == 4:
            vals = [q_rev.get(c) for c in q_cols]
            if all(v is not None for v in vals):
                ttm_rev = round(sum(vals), 2)
        if ttm_pat is None and len(q_cols) == 4:
            vals = [q_pat.get(c) for c in q_cols]
            if all(v is not None for v in vals):
                ttm_pat = round(sum(vals), 2)

        # Balance Sheet latest column Debt-to-Equity = Borrowings / (Equity Capital + Reserves)
        bs_cols = balance_sheet["columns"]
        latest_bs_col = bs_cols[-1] if bs_cols else None
        eq_cap_row = cls._find_row(balance_sheet["rows"], ["Equity Capital"]) or {}
        reserves_row = cls._find_row(balance_sheet["rows"], ["Reserves"]) or {}
        borrow_row = cls._find_row(balance_sheet["rows"], ["Borrowings", "Borrowing"]) or {}
        deposits_row = cls._find_row(balance_sheet["rows"], ["Deposits"]) or {}

        debt_to_equity = None
        eq_cap = eq_cap_row.get(latest_bs_col) if latest_bs_col else None
        reserves = reserves_row.get(latest_bs_col) if latest_bs_col else None
        borrowings = borrow_row.get(latest_bs_col) if latest_bs_col else None
        total_equity = None
        if eq_cap is not None or reserves is not None:
            total_equity = (eq_cap or 0.0) + (reserves or 0.0)
        if borrowings is not None and total_equity and total_equity > 0:
            debt_to_equity = round(borrowings / total_equity, 2)

        # Shareholding: latest column Promoters % (0.0 if absent while institutional/public exist)
        sh_cols = shareholding["columns"]
        latest_sh_col = sh_cols[-1] if sh_cols else None
        prom_row = cls._find_row(shareholding["rows"], ["Promoters"])
        promoter_holding = None
        if latest_sh_col:
            if prom_row is not None:
                promoter_holding = prom_row.get(latest_sh_col)
            elif shareholding["rows"]:
                promoter_holding = 0.0

        return {
            "symbol": symbol,
            "company_name": company_name,
            "statement_scope": scope,
            "top_ratios": {
                "market_cap_cr": top_ratios.get("Market Cap"),
                "current_price_inr": top_ratios.get("Current Price"),
                "stock_pe": top_ratios.get("Stock P/E"),
                "book_value_inr": top_ratios.get("Book Value"),
                "dividend_yield_pct": top_ratios.get("Dividend Yield"),
                "roce_pct": top_ratios.get("ROCE"),
                "roe_pct": top_ratios.get("ROE"),
            },
            "summary": {
                "ttm_revenue_cr": ttm_rev,
                "ttm_net_profit_cr": ttm_pat,
                "debt_to_equity": debt_to_equity,
                "promoter_holding_pct": promoter_holding,
                "latest_bs_period": latest_bs_col,
                "latest_sh_period": latest_sh_col,
                "is_bank_or_deposit_taker": bool(deposits_row),
            },
            "annual_pl": {
                "columns": [c for c in profit_loss["columns"] if c][-5:],
                "revenue_cr": {c: pl_rev.get(c) for c in profit_loss["columns"][-5:]},
                "operating_profit_cr": {c: pl_op.get(c) for c in profit_loss["columns"][-5:]},
                "net_profit_cr": {c: pl_pat.get(c) for c in profit_loss["columns"][-5:]},
                "eps_inr": {c: pl_eps.get(c) for c in profit_loss["columns"][-5:]},
            },
            "quarters": {
                "columns": [c for c in quarters["columns"] if c][-5:],
                "revenue_cr": {c: q_rev.get(c) for c in quarters["columns"][-5:]},
                "operating_profit_cr": {c: q_op.get(c) for c in quarters["columns"][-5:]},
                "net_profit_cr": {c: q_pat.get(c) for c in quarters["columns"][-5:]},
                "eps_inr": {c: q_eps.get(c) for c in quarters["columns"][-5:]},
            },
            "balance_sheet_latest": {
                "period": latest_bs_col,
                "equity_capital_cr": eq_cap,
                "reserves_cr": reserves,
                "borrowings_cr": borrowings,
                "deposits_cr": deposits_row.get(latest_bs_col) if (deposits_row and latest_bs_col) else None,
            },
        }

    @classmethod
    def fetch_and_parse(
        cls,
        symbol: str,
        cache_dir: str = "data/raw/screener",
        delay_sec: float = 1.5,
        session: Optional[requests.Session] = None,
    ) -> Dict[str, Any]:
        """Fetches Screener.in consolidated page (falling back to standalone) with caching and 429 backoff."""
        os.makedirs(cache_dir, exist_ok=True)
        safe_name = symbol.replace("&", "_AND_")
        sess = session or requests.Session()
        encoded_sym = urllib.parse.quote(symbol, safe="-")

        for scope, suffix in [("Consolidated", "consolidated/"), ("Standalone", "")]:
            cache_path = os.path.join(cache_dir, f"{safe_name}_{scope.lower()}.html")
            html = None
            if os.path.exists(cache_path) and os.path.getsize(cache_path) > 10000:
                with open(cache_path, "r", encoding="utf-8") as f:
                    html = f.read()
            else:
                url = cls.BASE_URL.format(symbol=encoded_sym, scope=suffix)
                for attempt in range(4):
                    time.sleep(delay_sec * (2 ** attempt if attempt > 0 else 1))
                    resp = sess.get(url, headers=cls.HEADERS, timeout=20)
                    if resp.status_code == 200 and len(resp.text) > 10000:
                        html = resp.text
                        with open(cache_path, "w", encoding="utf-8") as f:
                            f.write(html)
                        break
                    elif resp.status_code == 429:
                        wait_s = int(resp.headers.get("Retry-After", 15 * (attempt + 1)))
                        print(f"[{symbol}] HTTP 429 rate-limited; backing off {wait_s}s...")
                        time.sleep(wait_s)
                    elif resp.status_code == 404:
                        break
            if html:
                parsed = cls.parse_html(html, symbol=symbol, scope=scope)
                has_tables = bool(parsed["quarters"]["columns"] or parsed["annual_pl"]["columns"])
                has_ratios = parsed["top_ratios"]["market_cap_cr"] is not None
                if scope == "Consolidated":
                    # Some standalone-only firms (e.g. insurers) leave consolidated top ratios blank
                    if has_tables and has_ratios:
                        return parsed
                elif has_tables:
                    return parsed
        raise RuntimeError(f"Unable to fetch valid Screener.in statements for {symbol}")


if __name__ == "__main__":
    print("Data Pipeline module loaded successfully.")
