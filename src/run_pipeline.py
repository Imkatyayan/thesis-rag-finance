import os
import json
import glob
from src.data_pipeline import NSEParser, AMFIParser

def process_all_files():
    # Paths
    stocks_raw_dir = "data/raw/stocks"
    funds_raw_dir = "data/raw/funds"
    processed_dir = "data/processed"
    
    os.makedirs(processed_dir, exist_ok=True)
    
    print("=== FINANCIAL DATA PIPELINE EXECUTION ===")
    
    # 1. Process Stocks (XBRL XML files)
    stock_files = glob.glob(os.path.join(stocks_raw_dir, "*.xml"))
    print(f"\nFound {len(stock_files)} stock XBRL files to process.")
    
    parsed_stocks = []
    for fpath in stock_files:
        fname = os.path.basename(fpath)
        print(f"Parsing stock filing: {fname}...")
        parsed = NSEParser.parse_xbrl(fpath)
        parsed["file_name"] = fname
        parsed_stocks.append(parsed)
        
    # Write stocks processed results
    stocks_output = os.path.join(processed_dir, "processed_stocks.json")
    with open(stocks_output, "w") as f:
        json.dump(parsed_stocks, f, indent=4)
    print(f"Saved processed stock metrics to: {stocks_output}")
    
    # 2. Process Mutual Funds (PDF factsheets)
    fund_files = glob.glob(os.path.join(funds_raw_dir, "*.pdf"))
    print(f"\nFound {len(fund_files)} mutual fund factsheet PDFs to process.")
    
    parsed_funds = []
    for fpath in fund_files:
        fname = os.path.basename(fpath)
        print(f"Parsing fund factsheet: {fname}...")
        parsed = AMFIParser.parse_pdf(fpath)
        parsed["file_name"] = fname
        parsed_funds.append(parsed)
        
    # Write funds processed results
    funds_output = os.path.join(processed_dir, "processed_funds.json")
    with open(funds_output, "w") as f:
        json.dump(parsed_funds, f, indent=4)
    print(f"Saved processed fund metrics to: {funds_output}")
    
    print("\n=========================================")
    print("Pipeline execution complete.")

if __name__ == "__main__":
    process_all_files()
