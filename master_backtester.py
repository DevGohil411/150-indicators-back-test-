"""
MASTER BACKTESTING SYSTEM FOR NIFTY 50
Enhanced version that supports both single stock and multi-stock backtesting
"""

import os
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Import our custom modules
try:
    import indicators
    import indicators_extended
    from backtest_indicators import Backtest
except ImportError as e:
    print(f"❌ Import Error: {e}")
    print("💡 Make sure all indicator modules are in the same directory")

class MasterBacktester:
    """Master backtesting system that can handle both single and multi-stock testing"""

    def __init__(self, mode='single', data_path=None):
        self.mode = mode  # 'single' or 'multi'
        self.data_path = data_path
        self.output_dir = 'output/'

        if mode == 'single':
            if not data_path or not os.path.exists(data_path):
                raise ValueError(f"Data file not found: {data_path}")
        elif mode == 'multi':
            self.data_dir = 'data/nifty50_2months_15min/'
            if not os.path.exists(self.data_dir):
                print(f"⚠️  Multi-stock data directory not found: {self.data_dir}")
                print("💡 Run fetch_nifty50_data.py first to download data")

    def run_single_stock_backtest(self):
        """Run backtest for single stock (existing functionality)"""
        print("📊 Running Single Stock Backtest...")
        print(f"📁 Data: {self.data_path}")

        try:
            # Load data
            df = pd.read_csv(self.data_path)
            df['DateTime'] = pd.to_datetime(df['DateTime'])
            df = df.set_index('DateTime').sort_index()

            print(f"✅ Loaded {len(df)} rows of data")

            # Add all indicators
            print("🔧 Adding indicators...")
            df = indicators.add_all_indicators(df)
            print(f"✅ Added {len(df.columns)} columns")

            # Run backtest using existing system
            backtester = Backtest(df, capital=100000)

            # Test all indicators
            results = backtester.test_all_indicators()

            print("✅ Single stock backtest completed!")
            return results

        except Exception as e:
            print(f"❌ Error in single stock backtest: {e}")
            return None

    def run_multi_stock_backtest(self):
        """Run backtest for all NIFTY 50 stocks"""
        print("🏢 Running NIFTY 50 Multi-Stock Backtest...")

        try:
            from nifty50_backtest import NIFTY50Backtester

            backtester = NIFTY50Backtester()
            combined_results, summary = backtester.run_backtest_all_stocks()

            if combined_results is not None:
                backtester.create_visualizations(summary)

                print("✅ Multi-stock backtest completed!")
                print(f"📊 Total stocks tested: {len(backtester.get_available_stocks())}")
                print(f"💹 Total trades: {len(combined_results)}")
                print(f"📈 Overall win rate: {summary['Overall']['Win Rate (%)']:.2f}%")

                return combined_results, summary
            else:
                print("❌ Multi-stock backtest failed!")
                return None, None

        except ImportError:
            print("❌ NIFTY 50 backtester not found!")
            print("💡 Run fetch_nifty50_data.py first, then use nifty50_backtest.py")
            return None, None
        except Exception as e:
            print(f"❌ Error in multi-stock backtest: {e}")
            return None, None

    def run_complete_analysis(self):
        """Run complete analysis based on mode"""
        print("🚀 Starting Complete Backtesting Analysis...")
        print("=" * 60)

        if self.mode == 'single':
            results = self.run_single_stock_backtest()
            return results

        elif self.mode == 'multi':
            results, summary = self.run_multi_stock_backtest()
            return results, summary

        else:
            print(f"❌ Unknown mode: {self.mode}")
            return None

def main():
    """Main function with menu system"""
    print("🎯 MASTER BACKTESTING SYSTEM")
    print("=" * 40)
    print("Choose backtesting mode:")
    print("1. Single Stock (Tata Motors)")
    print("2. Multi-Stock (NIFTY 50)")

    while True:
        try:
            choice = input("\nEnter your choice (1 or 2): ").strip()

            if choice == '1':
                print("\n📊 Selected: Single Stock Backtest")
                backtester = MasterBacktester(mode='single', data_path=r'd:\indicators\data\tatamotors_15m_60d.csv')
                results = backtester.run_complete_analysis()
                break

            elif choice == '2':
                print("\n🏢 Selected: NIFTY 50 Multi-Stock Backtest")
                backtester = MasterBacktester(mode='multi')
                results, summary = backtester.run_complete_analysis()
                break

            else:
                print("❌ Invalid choice! Please enter 1 or 2")

        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            return
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
