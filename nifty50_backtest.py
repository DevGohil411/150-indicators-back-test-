"""
NIFTY 50 Multi-Stock Backtesting System
Comprehensive backtesting for all 50 NIFTY stocks with 15-minute data
"""

import pandas as pd
import numpy as np
import os
import warnings
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import time
from tqdm import tqdm

# Import our indicators modules
import indicators
import indicators_extended

warnings.filterwarnings('ignore')

class NIFTY50Backtester:
    """Comprehensive backtesting system for NIFTY 50 stocks"""

    def __init__(self, data_dir='data/nifty50_2months_15min/', output_dir='output/nifty50_backtest/'):
        self.data_dir = data_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # Backtesting parameters
        self.initial_capital = 100000  # ₹1,00,000 per stock
        self.target_profit = 0.02     # 2% target
        self.stop_loss = 0.01         # 1% stop loss
        self.transaction_cost = 0.001  # 0.1% transaction cost

    def load_stock_data(self, symbol):
        """Load 15-minute data for a specific stock"""
        filename = f"{self.data_dir}{symbol}_15m_2months.csv"
        if os.path.exists(filename):
            df = pd.read_csv(filename)
            df['DateTime'] = pd.to_datetime(df['DateTime'])
            df = df.set_index('DateTime').sort_index()
            return df
        return None

    def add_all_indicators(self, df):
        """Add all technical indicators to the dataframe"""
        try:
            # Add core indicators
            df = indicators.add_volume_indicators(df)
            df = indicators.add_volatility_indicators(df)
            df = indicators.add_trend_indicators(df)
            df = indicators.add_momentum_indicators(df)
            df = indicators.add_pattern_recognition_indicators(df)

            # Add extended indicators
            df = indicators_extended.add_all_extended_indicators(df)

            return df
        except Exception as e:
            print(f"❌ Error adding indicators: {e}")
            return None

    def generate_signals(self, df):
        """Generate buy/sell signals from all indicators"""
        signals = pd.DataFrame(index=df.index)
        signals['Close'] = df['Close']

        # Get all indicator columns (exclude OHLCV and DateTime)
        exclude_cols = ['Open', 'High', 'Low', 'Close', 'Volume', 'Symbol']
        indicator_cols = [col for col in df.columns if col not in exclude_cols]

        # Generate signals for each indicator
        for col in indicator_cols:
            try:
                if col.startswith(('CDL', 'HT_')):  # Candlestick patterns and Hilbert
                    signals[f'{col}_signal'] = df[col].apply(
                        lambda x: 1 if x > 50 else (-1 if x < -50 else 0)
                    )
                else:  # Technical indicators
                    # Use crossover logic for oscillators and moving averages
                    if col in df.columns:
                        # Simple signal generation: positive = buy, negative = sell
                        signals[f'{col}_signal'] = df[col].apply(
                            lambda x: 1 if x > df[col].shift(1) else (-1 if x < df[col].shift(1) else 0)
                        )
            except:
                continue

        return signals

    def backtest_single_stock(self, symbol, df):
        """Backtest a single stock with all indicators"""
        print(f"📈 Backtesting {symbol}...")

        # Add indicators
        df_with_indicators = self.add_all_indicators(df)
        if df_with_indicators is None:
            return None

        # Generate signals
        signals = self.generate_signals(df_with_indicators)

        # Backtesting logic
        results = []
        position = 0
        entry_price = 0
        capital = self.initial_capital

        for i in range(1, len(signals)):
            current_price = signals.iloc[i]['Close']
            current_signals = signals.iloc[i]

            # Check for buy signals
            buy_signals = [sig for sig in current_signals.index if sig.endswith('_signal') and current_signals[sig] == 1]
            sell_signals = [sig for sig in current_signals.index if sig.endswith('_signal') and current_signals[sig] == -1]

            # Execute trades
            if position == 0 and buy_signals:  # No position, looking to buy
                position = 1
                entry_price = current_price
                entry_time = signals.index[i]
                capital -= capital * self.transaction_cost  # Transaction cost

            elif position == 1:  # Have position, check exit conditions
                # Check stop loss
                if current_price <= entry_price * (1 - self.stop_loss):
                    position = 0
                    exit_price = current_price
                    pnl = (exit_price - entry_price) / entry_price
                    results.append({
                        'Symbol': symbol,
                        'Entry Time': entry_time,
                        'Exit Time': signals.index[i],
                        'Entry Price': entry_price,
                        'Exit Price': exit_price,
                        'PnL': pnl,
                        'Type': 'Stop Loss',
                        'Holding Period': (signals.index[i] - entry_time).days
                    })
                    capital *= (1 + pnl)
                    capital -= capital * self.transaction_cost

                # Check target
                elif current_price >= entry_price * (1 + self.target_profit):
                    position = 0
                    exit_price = current_price
                    pnl = (exit_price - entry_price) / entry_price
                    results.append({
                        'Symbol': symbol,
                        'Entry Time': entry_time,
                        'Exit Time': signals.index[i],
                        'Entry Price': entry_price,
                        'Exit Price': exit_price,
                        'PnL': pnl,
                        'Type': 'Target',
                        'Holding Period': (signals.index[i] - entry_time).days
                    })
                    capital *= (1 + pnl)
                    capital -= capital * self.transaction_cost

                # Check sell signals
                elif sell_signals:
                    position = 0
                    exit_price = current_price
                    pnl = (exit_price - entry_price) / entry_price
                    results.append({
                        'Symbol': symbol,
                        'Entry Time': entry_time,
                        'Exit Time': signals.index[i],
                        'Entry Price': entry_price,
                        'Exit Price': exit_price,
                        'PnL': pnl,
                        'Type': 'Signal',
                        'Holding Period': (signals.index[i] - entry_time).days
                    })
                    capital *= (1 + pnl)
                    capital -= capital * self.transaction_cost

        # Close any remaining position at the end
        if position == 1:
            final_price = signals.iloc[-1]['Close']
            pnl = (final_price - entry_price) / entry_price
            results.append({
                'Symbol': symbol,
                'Entry Time': entry_time,
                'Exit Time': signals.index[-1],
                'Entry Price': entry_price,
                'Exit Price': final_price,
                'PnL': pnl,
                'Type': 'End of Period',
                'Holding Period': (signals.index[-1] - entry_time).days
            })
            capital *= (1 + pnl)

        # Convert results to DataFrame
        if results:
            results_df = pd.DataFrame(results)
            results_df['Final Capital'] = capital
            return results_df

        return None

    def run_backtest_all_stocks(self):
        """Run backtest for all NIFTY 50 stocks"""
        print("🚀 Starting NIFTY 50 Multi-Stock Backtest...")
        print(f"📊 Stocks: {len(self.get_available_stocks())}")
        print(f"💰 Initial Capital per stock: ₹{self.initial_capital:,.0f}")
        print(f"🎯 Target: {self.target_profit*100:.1f}%")
        print(f"🛑 Stop Loss: {self.stop_loss*100:.1f}%")
        print("-" * 80)

        all_results = []
        stock_results = {}

        available_stocks = self.get_available_stocks()

        for symbol in tqdm(available_stocks, desc="Backtesting Stocks"):
            df = self.load_stock_data(symbol)
            if df is not None and len(df) > 100:  # Minimum data requirement
                results = self.backtest_single_stock(symbol, df)
                if results is not None:
                    all_results.append(results)
                    stock_results[symbol] = results
                    print(f"✅ {symbol}: {len(results)} trades, Final Capital: ₹{results.iloc[-1]['Final Capital']:,.0f}")

        # Combine all results
        if all_results:
            combined_results = pd.concat(all_results, ignore_index=True)

            # Save detailed results
            combined_results.to_csv(f"{self.output_dir}nifty50_detailed_trades.csv", index=False)

            # Generate summary statistics
            summary = self.generate_summary_statistics(combined_results, stock_results)

            return combined_results, summary

        return None, None

    def get_available_stocks(self):
        """Get list of available stock data files"""
        files = os.listdir(self.data_dir)
        stocks = []

        for file in files:
            if file.endswith('_15m_1year.csv'):
                symbol = file.replace('_15m_1year.csv', '')
                stocks.append(symbol)

        return sorted(stocks)

    def generate_summary_statistics(self, combined_results, stock_results):
        """Generate comprehensive summary statistics"""
        print("📊 Generating summary statistics...")

        summary = {}

        # Overall statistics
        total_trades = len(combined_results)
        winning_trades = len(combined_results[combined_results['PnL'] > 0])
        losing_trades = len(combined_results[combined_results['PnL'] < 0])

        summary['Overall'] = {
            'Total Trades': total_trades,
            'Winning Trades': winning_trades,
            'Losing Trades': losing_trades,
            'Win Rate (%)': (winning_trades / total_trades * 100) if total_trades > 0 else 0,
            'Total P&L (₹)': combined_results['PnL'].sum() * self.initial_capital,
            'Average P&L per Trade (₹)': combined_results['PnL'].mean() * self.initial_capital,
            'Best Trade (₹)': combined_results['PnL'].max() * self.initial_capital,
            'Worst Trade (₹)': combined_results['PnL'].min() * self.initial_capital,
        }

        # Stock-wise statistics
        stock_summary = []
        for symbol, results in stock_results.items():
            stock_stats = {
                'Symbol': symbol,
                'Total Trades': len(results),
                'Win Rate (%)': (len(results[results['PnL'] > 0]) / len(results) * 100) if len(results) > 0 else 0,
                'Net P&L (₹)': results['PnL'].sum() * self.initial_capital,
                'Final Capital (₹)': results.iloc[-1]['Final Capital'] if len(results) > 0 else self.initial_capital,
                'Best Trade (₹)': results['PnL'].max() * self.initial_capital,
                'Worst Trade (₹)': results['PnL'].min() * self.initial_capital,
                'Avg Holding Period (days)': results['Holding Period'].mean(),
            }
            stock_summary.append(stock_stats)

        summary['Stock Summary'] = pd.DataFrame(stock_summary)

        # Save summary
        summary['Stock Summary'].to_csv(f"{self.output_dir}nifty50_stock_summary.csv", index=False)

        # Print top performers
        top_performers = summary['Stock Summary'].nlargest(10, 'Net P&L (₹)')
        print("\n🏆 TOP 10 PERFORMING STOCKS:")
        print(top_performers[['Symbol', 'Net P&L (₹)', 'Win Rate (%)', 'Total Trades']].to_string(index=False))

        return summary

    def create_visualizations(self, summary):
        """Create performance visualizations"""
        print("📈 Creating visualizations...")

        stock_summary = summary['Stock Summary']

        # Top 10 by P&L
        plt.figure(figsize=(12, 8))
        top10_pnl = stock_summary.nlargest(10, 'Net P&L (₹)')
        plt.bar(range(len(top10_pnl)), top10_pnl['Net P&L (₹)'], color='green', alpha=0.7)
        plt.xticks(range(len(top10_pnl)), top10_pnl['Symbol'], rotation=45)
        plt.title('Top 10 Stocks by Net P&L')
        plt.ylabel('Net P&L (₹)')
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}top10_by_pnl.png", dpi=300, bbox_inches='tight')

        # Top 10 by Win Rate
        plt.figure(figsize=(12, 8))
        top10_wr = stock_summary[stock_summary['Total Trades'] >= 5].nlargest(10, 'Win Rate (%)')
        plt.bar(range(len(top10_wr)), top10_wr['Win Rate (%)'], color='blue', alpha=0.7)
        plt.xticks(range(len(top10_wr)), top10_wr['Symbol'], rotation=45)
        plt.title('Top 10 Stocks by Win Rate (Min 5 trades)')
        plt.ylabel('Win Rate (%)')
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}top10_by_winrate.png", dpi=300, bbox_inches='tight')

        # P&L Distribution
        plt.figure(figsize=(10, 6))
        plt.hist(stock_summary['Net P&L (₹)'], bins=20, edgecolor='black', alpha=0.7)
        plt.title('Distribution of Stock P&L')
        plt.xlabel('Net P&L (₹)')
        plt.ylabel('Number of Stocks')
        plt.savefig(f"{self.output_dir}pnl_distribution.png", dpi=300, bbox_inches='tight')

        print(f"✅ Visualizations saved to {self.output_dir}")

def main():
    """Main function to run NIFTY 50 backtest"""
    print("🚀 NIFTY 50 Multi-Stock Backtesting System")
    print("=" * 60)

    # Initialize backtester
    backtester = NIFTY50Backtester()

    # Check available data
    available_stocks = backtester.get_available_stocks()
    print(f"📊 Available stocks: {len(available_stocks)}")

    if len(available_stocks) == 0:
        print("❌ No stock data found!")
        print("💡 Run fetch_nifty50_data.py first to download data")
        return

    # Run backtest
    start_time = time.time()
    combined_results, summary = backtester.run_backtest_all_stocks()
    end_time = time.time()

    if combined_results is not None:
        # Create visualizations
        backtester.create_visualizations(summary)

        print("\n" + "=" * 60)
        print("🎉 BACKTEST COMPLETE!")
        print("=" * 60)
        print(f"⏱️  Total time: {end_time - start_time:.2f} seconds")
        print(f"📊 Total stocks tested: {len(available_stocks)}")
        print(f"💹 Total trades: {len(combined_results)}")
        print(f"📈 Overall win rate: {summary['Overall']['Win Rate (%)']:.2f}%")
        print(f"💰 Total P&L: ₹{summary['Overall']['Total P&L (₹)']:,.0f}")
        print(f"🏆 Best stock: {summary['Stock Summary'].loc[summary['Stock Summary']['Net P&L (₹)'].idxmax(), 'Symbol']}")
        print(f"📁 Results saved to: {backtester.output_dir}")
    else:
        print("❌ Backtest failed!")

if __name__ == "__main__":
    main()
