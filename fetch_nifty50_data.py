"""
NIFTY 50 Data Fetcher and Multi-Stock Backtesting System
Fetches 1-year 15-minute data for all NIFTY 50 stocks and runs comprehensive backtests
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import time
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

# Complete NIFTY 50 stocks list (as of 2024)
NIFTY50_STOCKS = [
    'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'INFY.NS',
    'HINDUNILVR.NS', 'ITC.NS', 'KOTAKBANK.NS', 'LT.NS', 'AXISBANK.NS',
    'BAJFINANCE.NS', 'BHARTIARTL.NS', 'HCLTECH.NS', 'MARUTI.NS', 'TITAN.NS',
    'SUNPHARMA.NS', 'ASIANPAINT.NS', 'ULTRACEMCO.NS', 'WIPRO.NS', 'NESTLEIND.NS',
    'JSWSTEEL.NS', 'POWERGRID.NS', 'NTPC.NS', 'TATASTEEL.NS', 'GRASIM.NS',
    'M&M.NS', 'ADANIPORTS.NS', 'DABUR.NS', 'PIDILITIND.NS', 'GODREJCP.NS',
    'HAVELLS.NS', 'MARICO.NS', 'COLPAL.NS', 'BERGEPAINT.NS', 'INDIGO.NS',
    'CHOLAFIN.NS', 'LUPIN.NS', 'AUBANK.NS', 'ICICIPRULI.NS', 'VEDL.NS',
    'AMBUJACEM.NS', 'BOSCHLTD.NS', 'SIEMENS.NS', 'SHREECEM.NS', 'TATACONSUM.NS',
    'DLF.NS', 'SBIN.NS', 'BPCL.NS', 'IOC.NS', 'GAIL.NS'
]

class NIFTY50DataFetcher:
    """Fetches 2-month 15-minute data for all NIFTY 50 stocks"""

    def __init__(self, data_dir='data/nifty50_2months_15min/'):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.end_date = datetime.now()
        self.start_date = self.end_date - timedelta(days=60)  # 2 months instead of 1 year

    def fetch_single_stock(self, symbol):
        """Fetch 15-minute data for a single stock"""
        try:
            print(f"📈 Fetching {symbol}...")
            stock = yf.Ticker(symbol)

            # Fetch 15-minute data for 2 months
            df = stock.history(
                start=self.start_date,
                end=self.end_date,
                interval='15m'
            )

            if df.empty:
                print(f"❌ No data for {symbol}")
                return None

            # Clean and format data
            df = df.reset_index()
            df['DateTime'] = df['Datetime']
            df = df[['DateTime', 'Open', 'High', 'Low', 'Close', 'Volume']]

            # Rename columns to standard format
            df.columns = ['DateTime', 'Open', 'High', 'Low', 'Close', 'Volume']

            # Add symbol column
            df['Symbol'] = symbol.replace('.NS', '')

            # Save to CSV
            filename = f"{self.data_dir}{symbol.replace('.NS', '')}_15m_2months.csv"
            df.to_csv(filename, index=False)

            print(f"✅ {symbol}: {len(df)} rows saved")
            return symbol

        except Exception as e:
            print(f"❌ Error fetching {symbol}: {e}")
            return None

    def fetch_all_stocks(self, max_workers=5):
        """Fetch data for all NIFTY 50 stocks"""
        print(f"🚀 Starting data fetch for {len(NIFTY50_STOCKS)} NIFTY 50 stocks...")
        print(f"📅 Period: {self.start_date.date()} to {self.end_date.date()}")
        print(f"⏰ Timeframe: 15 minutes")
        print("-" * 60)

        successful = []
        failed = []

        # Use ThreadPoolExecutor for parallel fetching
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_symbol = {
                executor.submit(self.fetch_single_stock, symbol): symbol
                for symbol in NIFTY50_STOCKS
            }

            # Process completed tasks
            for future in as_completed(future_to_symbol):
                symbol = future_to_symbol[future]
                try:
                    result = future.result()
                    if result:
                        successful.append(result)
                    else:
                        failed.append(symbol)
                except Exception as e:
                    print(f"❌ Exception for {symbol}: {e}")
                    failed.append(symbol)

                # Progress update
                completed = len(successful) + len(failed)
                print(f"📊 Progress: {completed}/{len(NIFTY50_STOCKS)} ({completed*100/len(NIFTY50_STOCKS):.1f}%)")

        print("-" * 60)
        print(f"✅ Successful: {len(successful)} stocks")
        print(f"❌ Failed: {len(failed)} stocks")

        if failed:
            print("Failed stocks:", failed)

        return successful

    def combine_all_data(self):
        """Combine all individual stock data into a single file"""
        all_data = []

        for symbol in NIFTY50_STOCKS:
            stock_symbol = symbol.replace('.NS', '')
            filename = f"{self.data_dir}{stock_symbol}_15m_2months.csv"

            if os.path.exists(filename):
                df = pd.read_csv(filename)
                all_data.append(df)
                print(f"📊 Added {stock_symbol}: {len(df)} rows")

        if all_data:
            combined_df = pd.concat(all_data, ignore_index=True)
            combined_df = combined_df.sort_values(['Symbol', 'DateTime'])

            # Save combined data
            combined_file = f"{self.data_dir}nifty50_combined_15m_2months.csv"
            combined_df.to_csv(combined_file, index=False)

            print(f"💾 Combined data saved: {combined_file}")
            print(f"📊 Total rows: {len(combined_df)}")
            print(f"🏢 Total stocks: {combined_df['Symbol'].nunique()}")

            return combined_file

        return None

def fetch_nifty50_data():
    """Main function to fetch all NIFTY 50 data"""
    fetcher = NIFTY50DataFetcher()
    successful_stocks = fetcher.fetch_all_stocks()
    combined_file = fetcher.combine_all_data()

    return successful_stocks, combined_file

if __name__ == "__main__":
    print("🚀 NIFTY 50 Data Fetcher Starting...")
    successful, combined = fetch_nifty50_data()
    print(f"✅ Complete! Fetched {len(successful)} stocks successfully.")
