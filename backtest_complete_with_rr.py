"""
COMPLETE BACKTESTING SYSTEM
- ALL 162 Indicators + 61 Candlestick Patterns
- Risk-Reward Ratio: 1:1
- Capital: ₹1,00,000
- Tracks: Total Profit, Total Loss, Targets Hit, Stop Loss Hit, Win Rate
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from backtest_indicators import load_and_prepare_data, add_all_indicators, OUTPUT_DIR

# CONFIGURATION
INITIAL_CAPITAL = 100000  # ₹1 Lakh
RISK_REWARD_RATIO = 1.0   # 1:1 RR
RISK_PER_TRADE_PCT = 2.0  # Risk 2% per trade
TRANSACTION_COST_PCT = 0.001  # 0.1% per trade
DATA_PATH = r'd:\indicators\data\tatamotors_15m_60d.csv'


class RiskRewardBacktest:
    """
    Backtesting with proper Stop Loss and Target tracking
    """
    def __init__(self, df, indicator_name, signal_func, risk_reward=1.0):
        self.df = df.copy()
        self.indicator_name = indicator_name
        self.signal_func = signal_func
        self.risk_reward = risk_reward
        self.initial_capital = INITIAL_CAPITAL
        self.risk_per_trade = INITIAL_CAPITAL * (RISK_PER_TRADE_PCT / 100)
        
    def run(self):
        """Run backtest with SL/Target tracking"""
        # Generate signals
        self.df['signal'] = self.signal_func(self.df)
        self.df['signal'] = self.df['signal'].fillna(0)
        
        # Initialize tracking
        capital = self.initial_capital
        position = None
        entry_price = 0
        stop_loss = 0
        target = 0
        
        trades = []
        total_profit = 0
        total_loss = 0
        target_hits = 0
        sl_hits = 0
        
        for i in range(1, len(self.df)):
            current_price = self.df['Close'].iloc[i]
            current_high = self.df['High'].iloc[i]
            current_low = self.df['Low'].iloc[i]
            signal = self.df['signal'].iloc[i]
            
            # Check if we have an open position
            if position is not None:
                # Check Stop Loss
                if position == 'LONG':
                    if current_low <= stop_loss:
                        # Stop Loss Hit
                        loss = entry_price - stop_loss
                        pnl = -self.risk_per_trade
                        pnl_pct = (stop_loss / entry_price - 1) * 100
                        
                        trades.append({
                            'entry': entry_price,
                            'exit': stop_loss,
                            'type': 'LONG',
                            'result': 'SL_HIT',
                            'pnl': pnl,
                            'pnl_pct': pnl_pct
                        })
                        
                        capital += pnl
                        total_loss += abs(pnl)
                        sl_hits += 1
                        position = None
                        continue
                    
                    # Check Target
                    if current_high >= target:
                        # Target Hit
                        profit = target - entry_price
                        pnl = self.risk_per_trade * self.risk_reward
                        pnl_pct = (target / entry_price - 1) * 100
                        
                        trades.append({
                            'entry': entry_price,
                            'exit': target,
                            'type': 'LONG',
                            'result': 'TARGET_HIT',
                            'pnl': pnl,
                            'pnl_pct': pnl_pct
                        })
                        
                        capital += pnl
                        total_profit += pnl
                        target_hits += 1
                        position = None
                        continue
                
                elif position == 'SHORT':
                    if current_high >= stop_loss:
                        # Stop Loss Hit
                        loss = stop_loss - entry_price
                        pnl = -self.risk_per_trade
                        pnl_pct = (entry_price / stop_loss - 1) * 100
                        
                        trades.append({
                            'entry': entry_price,
                            'exit': stop_loss,
                            'type': 'SHORT',
                            'result': 'SL_HIT',
                            'pnl': pnl,
                            'pnl_pct': pnl_pct
                        })
                        
                        capital += pnl
                        total_loss += abs(pnl)
                        sl_hits += 1
                        position = None
                        continue
                    
                    # Check Target
                    if current_low <= target:
                        # Target Hit
                        profit = entry_price - target
                        pnl = self.risk_per_trade * self.risk_reward
                        pnl_pct = (entry_price / target - 1) * 100
                        
                        trades.append({
                            'entry': entry_price,
                            'exit': target,
                            'type': 'SHORT',
                            'result': 'TARGET_HIT',
                            'pnl': pnl,
                            'pnl_pct': pnl_pct
                        })
                        
                        capital += pnl
                        total_profit += pnl
                        target_hits += 1
                        position = None
                        continue
            
            # New signal
            if position is None and signal != 0:
                entry_price = current_price
                
                if signal == 1:  # LONG
                    position = 'LONG'
                    # Calculate SL and Target based on ATR or fixed percentage
                    atr = self.df['Close'].iloc[max(0, i-14):i].std() * 2
                    if atr == 0 or np.isnan(atr):
                        atr = entry_price * 0.01  # 1% default
                    
                    stop_loss = entry_price - atr
                    target = entry_price + (atr * self.risk_reward)
                
                elif signal == -1:  # SHORT
                    position = 'SHORT'
                    atr = self.df['Close'].iloc[max(0, i-14):i].std() * 2
                    if atr == 0 or np.isnan(atr):
                        atr = entry_price * 0.01
                    
                    stop_loss = entry_price + atr
                    target = entry_price - (atr * self.risk_reward)
        
        # Calculate metrics
        num_trades = len(trades)
        if num_trades == 0:
            return {
                'Indicator': self.indicator_name,
                'Total Trades': 0,
                'Target Hits': 0,
                'SL Hits': 0,
                'Win Rate (%)': 0,
                'Total Profit (₹)': 0,
                'Total Loss (₹)': 0,
                'Net P&L (₹)': 0,
                'Net P&L (%)': 0,
                'Final Capital (₹)': self.initial_capital,
                'Avg Win (₹)': 0,
                'Avg Loss (₹)': 0,
                'Profit Factor': 0
            }
        
        net_pnl = capital - self.initial_capital
        net_pnl_pct = (net_pnl / self.initial_capital) * 100
        win_rate = (target_hits / num_trades) * 100 if num_trades > 0 else 0
        
        avg_win = total_profit / target_hits if target_hits > 0 else 0
        avg_loss = total_loss / sl_hits if sl_hits > 0 else 0
        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
        
        return {
            'Indicator': self.indicator_name,
            'Total Trades': num_trades,
            'Target Hits': target_hits,
            'SL Hits': sl_hits,
            'Win Rate (%)': win_rate,
            'Total Profit (₹)': total_profit,
            'Total Loss (₹)': total_loss,
            'Net P&L (₹)': net_pnl,
            'Net P&L (%)': net_pnl_pct,
            'Final Capital (₹)': capital,
            'Avg Win (₹)': avg_win,
            'Avg Loss (₹)': avg_loss,
            'Profit Factor': profit_factor if profit_factor != float('inf') else 0
        }


def create_strategy_for_indicator(indicator_name, df):
    """Create appropriate strategy for each indicator/pattern"""
    
    ind = indicator_name
    
    # CANDLESTICK PATTERNS - Direct signals
    if 'CDL' in ind:
        return lambda df: np.where(df[ind] == 100, 1, np.where(df[ind] == -100, -1, 0))
    
    # OSCILLATORS
    elif 'RSI' in ind or 'MFI' in ind:
        return lambda df: np.where(df[ind] < 30, 1, np.where(df[ind] > 70, -1, 0))
    elif 'WR' in ind:
        return lambda df: np.where(df[ind] < -80, 1, np.where(df[ind] > -20, -1, 0))
    elif 'CCI' in ind:
        return lambda df: np.where(df[ind] < -100, 1, np.where(df[ind] > 100, -1, 0))
    elif 'CMO' in ind:
        return lambda df: np.where(df[ind] < -50, 1, np.where(df[ind] > 50, -1, 0))
    elif 'UO' in ind:
        return lambda df: np.where(df[ind] < 30, 1, np.where(df[ind] > 70, -1, 0))
    elif 'STOCH' in ind and '_K' in ind:
        d_col = ind.replace('_K', '_D')
        if d_col in df.columns:
            return lambda df: np.where(
                (df[ind] > df[d_col]) & (df[ind].shift(1) <= df[d_col].shift(1)), 1,
                np.where((df[ind] < df[d_col]) & (df[ind].shift(1) >= df[d_col].shift(1)), -1, 0)
            )
    
    # MOMENTUM - Zero crossover
    elif any(x in ind for x in ['MACD', 'PPO', 'ROC', 'MOM', 'AO', 'TRIX']):
        if 'MACD' in ind and 'Signal' not in ind:
            return lambda df: np.where(
                (df[ind] > df['MACD_Signal_9']) & (df[ind].shift(1) <= df['MACD_Signal_9'].shift(1)), 1,
                np.where((df[ind] < df['MACD_Signal_9']) & (df[ind].shift(1) >= df['MACD_Signal_9'].shift(1)), -1, 0)
            )
        else:
            return lambda df: np.where(
                (df[ind] > 0) & (df[ind].shift(1) <= 0), 1,
                np.where((df[ind] < 0) & (df[ind].shift(1) >= 0), -1, 0)
            )
    
    # MOVING AVERAGES
    elif any(x in ind for x in ['SMA', 'EMA', 'WMA', 'DEMA', 'TEMA', 'KAMA', 'TRIMA', 'T3']):
        return lambda df: np.where(
            (df['Close'] > df[ind]) & (df['Close'].shift(1) <= df[ind].shift(1)), 1,
            np.where((df['Close'] < df[ind]) & (df['Close'].shift(1) >= df[ind].shift(1)), -1, 0)
        )
    
    # VOLUME
    elif any(x in ind for x in ['OBV', 'AD', 'VPT']):
        return lambda df: np.sign(df[ind].diff(3))
    elif 'CMF' in ind:
        return lambda df: np.where(df[ind] > 0.05, 1, np.where(df[ind] < -0.05, -1, 0))
    elif 'ADOSC' in ind:
        return lambda df: np.where(
            (df[ind] > 0) & (df[ind].shift(1) <= 0), 1,
            np.where((df[ind] < 0) & (df[ind].shift(1) >= 0), -1, 0)
        )
    
    # DIRECTIONAL
    elif 'PLUS_DI' in ind:
        return lambda df: np.where(df[ind] > df['MINUS_DI_14'], 1, 
               np.where(df[ind] < df['MINUS_DI_14'], -1, 0))
    elif 'AROON_UP' in ind:
        return lambda df: np.where(
            (df[ind] > 70) & (df['AROON_DOWN_25'] < 30), 1,
            np.where((df[ind] < 30) & (df['AROON_DOWN_25'] > 70), -1, 0)
        )
    elif 'VI_PLUS' in ind:
        return lambda df: np.where(
            (df[ind] > df['VI_MINUS_14']) & (df[ind].shift(1) <= df['VI_MINUS_14'].shift(1)), 1,
            np.where((df[ind] < df['VI_MINUS_14']) & (df[ind].shift(1) >= df['VI_MINUS_14'].shift(1)), -1, 0)
        )
    
    # DEFAULT
    else:
        return lambda df: np.where(
            df[ind] > df[ind].shift(3), 1,
            np.where(df[ind] < df[ind].shift(3), -1, 0)
        )


def main():
    print("="*100)
    print("COMPLETE BACKTESTING SYSTEM - ALL 162 INDICATORS + 61 CANDLESTICK PATTERNS")
    print("="*100)
    print(f"Initial Capital: ₹{INITIAL_CAPITAL:,}")
    print(f"Risk-Reward Ratio: {RISK_REWARD_RATIO}:1")
    print(f"Risk Per Trade: {RISK_PER_TRADE_PCT}% (₹{INITIAL_CAPITAL * RISK_PER_TRADE_PCT / 100:,.0f})")
    print("="*100)
    print()
    
    # Load and prepare data
    print("Loading data...")
    df = load_and_prepare_data(DATA_PATH)
    print(f"✓ Loaded {len(df)} rows")
    print()
    
    # Add all indicators
    print("Computing all indicators and patterns...")
    df = add_all_indicators(df)
    print(f"✓ Computed {len(df.columns)} columns")
    print()
    
    # Get all indicator columns
    base_cols = ['Open', 'High', 'Low', 'Close', 'Volume', 'Symbol']
    all_indicators = [col for col in df.columns if col not in base_cols]
    
    # Filter to get primary indicators and ALL candlestick patterns
    test_indicators = []
    skip_patterns = ['_Signal', '_Hist', 'MACD_Hist', 'PPO_HIST', 'PVO_HIST']
    
    for col in all_indicators:
        # ALWAYS include candlestick patterns
        if 'CDL' in col:
            test_indicators.append(col)
            continue
        
        # Skip helper columns for other indicators
        if any(skip in col for skip in skip_patterns):
            continue
        if 'Middle' in col or ('Upper' in col and col.replace('Upper', 'Lower') in all_indicators):
            continue
        if 'MINUS_DI' in col or 'MINUS_DM' in col or 'AROON_DOWN' in col or 'VI_MINUS' in col:
            continue
        if 'LEADSINE' in col or 'QUADRATURE' in col:
            continue
        if '_D_' in col and col.replace('_D_', '_K_') in all_indicators:
            continue
        
        test_indicators.append(col)
    
    # Count patterns
    pattern_count = len([x for x in test_indicators if 'CDL' in x])
    indicator_count = len(test_indicators) - pattern_count
    
    print(f"Testing {len(test_indicators)} total:")
    print(f"  - {indicator_count} Technical Indicators")
    print(f"  - {pattern_count} Candlestick Patterns")
    print()
    print("="*100)
    print()
    
    # Run backtests
    results = []
    failed = []
    
    for i, indicator in enumerate(test_indicators, 1):
        try:
            strategy_func = create_strategy_for_indicator(indicator, df)
            
            print(f"[{i}/{len(test_indicators)}] {indicator}...", end=' ')
            
            backtest = RiskRewardBacktest(df, indicator, strategy_func, RISK_REWARD_RATIO)
            result = backtest.run()
            results.append(result)
            
            if result['Total Trades'] > 0:
                print(f"✓ Trades: {result['Total Trades']}, Win Rate: {result['Win Rate (%)']:.1f}%, P&L: ₹{result['Net P&L (₹)']:,.0f}")
            else:
                print("⊘ No trades")
            
        except Exception as e:
            print(f"✗ Error: {str(e)[:40]}")
            failed.append((indicator, str(e)))
    
    print()
    print("="*100)
    print(f"BACKTEST COMPLETE: {len(results)} tested, {len(failed)} failed")
    print("="*100)
    print()
    
    # Create results DataFrame
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values('Net P&L (₹)', ascending=False)
    
    # Save complete results
    output_file = os.path.join(OUTPUT_DIR, 'COMPLETE_BACKTEST_WITH_RR.csv')
    results_df.to_csv(output_file, index=False)
    print(f"✓ Complete results saved to: {output_file}")
    print()
    
    # Separate patterns and indicators
    patterns_df = results_df[results_df['Indicator'].str.contains('CDL')].copy()
    indicators_df = results_df[~results_df['Indicator'].str.contains('CDL')].copy()
    
    # Save separate files
    patterns_df.to_csv(os.path.join(OUTPUT_DIR, 'CANDLESTICK_PATTERNS_RESULTS.csv'), index=False)
    indicators_df.to_csv(os.path.join(OUTPUT_DIR, 'TECHNICAL_INDICATORS_RESULTS.csv'), index=False)
    
    # Display TOP PERFORMERS
    print("="*100)
    print("TOP 20 OVERALL PERFORMERS (By Net P&L)")
    print("="*100)
    top20 = results_df.head(20)[['Indicator', 'Total Trades', 'Target Hits', 'SL Hits', 'Win Rate (%)', 'Net P&L (₹)', 'Net P&L (%)', 'Profit Factor']]
    print(top20.to_string(index=False))
    print()
    
    print("="*100)
    print("TOP 10 CANDLESTICK PATTERNS")
    print("="*100)
    if len(patterns_df) > 0:
        top_patterns = patterns_df.head(10)[['Indicator', 'Total Trades', 'Target Hits', 'SL Hits', 'Win Rate (%)', 'Net P&L (₹)', 'Profit Factor']]
        print(top_patterns.to_string(index=False))
    else:
        print("No candlestick pattern trades")
    print()
    
    print("="*100)
    print("TOP 10 TECHNICAL INDICATORS")
    print("="*100)
    if len(indicators_df) > 0:
        top_indicators = indicators_df.head(10)[['Indicator', 'Total Trades', 'Target Hits', 'SL Hits', 'Win Rate (%)', 'Net P&L (₹)', 'Profit Factor']]
        print(top_indicators.to_string(index=False))
    print()
    
    # SUMMARY STATISTICS
    print("="*100)
    print("OVERALL SUMMARY STATISTICS")
    print("="*100)
    
    traded = results_df[results_df['Total Trades'] > 0]
    
    print(f"Total Tested: {len(results_df)}")
    print(f"  - Candlestick Patterns: {len(patterns_df)}")
    print(f"  - Technical Indicators: {len(indicators_df)}")
    print()
    print(f"Generated Trades: {len(traded)}")
    print(f"No Trades: {len(results_df) - len(traded)}")
    print()
    print(f"Total Trades Executed: {traded['Total Trades'].sum()}")
    print(f"Total Target Hits: {traded['Target Hits'].sum()}")
    print(f"Total SL Hits: {traded['SL Hits'].sum()}")
    print(f"Overall Win Rate: {(traded['Target Hits'].sum() / traded['Total Trades'].sum() * 100) if traded['Total Trades'].sum() > 0 else 0:.2f}%")
    print()
    print(f"Total Profit: ₹{traded['Total Profit (₹)'].sum():,.2f}")
    print(f"Total Loss: ₹{traded['Total Loss (₹)'].sum():,.2f}")
    print(f"Net P&L: ₹{traded['Net P&L (₹)'].sum():,.2f}")
    print()
    print(f"Profitable Strategies: {len(traded[traded['Net P&L (₹)'] > 0])}")
    print(f"Loss-Making Strategies: {len(traded[traded['Net P&L (₹)'] < 0])}")
    print(f"Breakeven Strategies: {len(traded[traded['Net P&L (₹)'] == 0])}")
    print()
    print(f"Best Performer: {results_df.iloc[0]['Indicator']} (₹{results_df.iloc[0]['Net P&L (₹)']:,.0f})")
    print(f"Worst Performer: {results_df.iloc[-1]['Indicator']} (₹{results_df.iloc[-1]['Net P&L (₹)']:,.0f})")
    print(f"Highest Win Rate: {traded.nlargest(1, 'Win Rate (%)').iloc[0]['Indicator']} ({traded['Win Rate (%)'].max():.1f}%)")
    print("="*100)
    
    # Create visualizations
    print()
    print("Creating visualizations...")
    
    # Top 15 by P&L
    plt.figure(figsize=(16, 10))
    top15 = results_df.head(15)
    colors = ['green' if x > 0 else 'red' for x in top15['Net P&L (₹)']]
    plt.barh(range(len(top15)), top15['Net P&L (₹)'], color=colors)
    plt.yticks(range(len(top15)), top15['Indicator'], fontsize=10)
    plt.xlabel('Net P&L (₹)', fontsize=12)
    plt.title('Top 15 Performers by Net P&L (1:1 Risk-Reward)', fontsize=14, fontweight='bold')
    plt.grid(axis='x', alpha=0.3)
    plt.axvline(x=0, color='black', linestyle='-', linewidth=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'top15_by_pnl_rr.png'), dpi=300, bbox_inches='tight')
    plt.close()
    
    # Top 15 by Win Rate
    plt.figure(figsize=(16, 10))
    top15_wr = traded.nlargest(15, 'Win Rate (%)')[traded['Total Trades'] >= 10]  # At least 10 trades
    if len(top15_wr) > 0:
        plt.barh(range(len(top15_wr)), top15_wr['Win Rate (%)'], color='steelblue')
        plt.yticks(range(len(top15_wr)), top15_wr['Indicator'], fontsize=10)
        plt.xlabel('Win Rate (%)', fontsize=12)
        plt.title('Top 15 by Win Rate (Min 10 Trades)', fontsize=14, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, 'top15_by_winrate_rr.png'), dpi=300, bbox_inches='tight')
        plt.close()
    
    print("✓ Visualizations saved")
    print()
    print("="*100)
    print("ANALYSIS COMPLETE!")
    print("="*100)


if __name__ == "__main__":
    main()
