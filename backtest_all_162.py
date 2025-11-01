"""
Comprehensive Backtesting for ALL 162 Technical Indicators
Automatically generates appropriate trading rules for each indicator
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from backtest_indicators import (
    load_and_prepare_data,
    add_all_indicators,
    Backtest,
    INITIAL_CAPITAL,
    OUTPUT_DIR
)

DATA_PATH = r'd:\indicators\data\tatamotors_15m_60d.csv'


def create_generic_strategy(indicator_name, df):
    """
    Create appropriate trading strategy based on indicator type
    """
    
    # Oscillator indicators (bounded, mean-reverting)
    oscillators = ['RSI', 'SRSI', 'MFI', 'WR', 'CMO', 'CCI', 'UO', 'STOCH']
    
    # Momentum indicators (unbounded, trend-following)
    momentum = ['MACD', 'PPO', 'APO', 'ROC', 'MOM', 'TSI', 'AO', 'ROCP', 'ROCR']
    
    # Moving averages
    moving_avg = ['SMA', 'EMA', 'WMA', 'DEMA', 'TEMA', 'TRIMA', 'T3', 'KAMA', 'MIDPOINT', 'MIDPRICE']
    
    # Volume indicators
    volume = ['OBV', 'AD', 'ADOSC', 'CMF', 'VPT', 'PVO', 'NVI']
    
    # Volatility indicators
    volatility = ['ATR', 'NATR', 'TRANGE', 'STDDEV', 'VAR', 'UI']
    
    # Directional indicators
    directional = ['ADX', 'DI', 'DM', 'DX', 'ADXR', 'VI', 'AROON']
    
    # Cycle indicators
    cycle = ['HT_']
    
    # Pattern recognition
    pattern = ['CDL']
    
    # Price transforms
    price_transform = ['AVGPRICE', 'MEDPRICE', 'TYPPRICE', 'WCLPRICE']
    
    # Statistical
    statistical = ['BETA', 'CORREL', 'LINEARREG', 'TSF']
    
    # Determine indicator type and create strategy
    ind = indicator_name
    
    # OSCILLATORS - Mean reversion strategy
    if any(osc in ind for osc in oscillators):
        if 'RSI' in ind or 'MFI' in ind:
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
        else:
            return lambda df: np.where(df[ind] < df[ind].quantile(0.3), 1, 
                   np.where(df[ind] > df[ind].quantile(0.7), -1, 0))
    
    # MOMENTUM - Zero-line crossover
    elif any(mom in ind for mom in momentum):
        if 'MACD' in ind and 'Signal' not in ind and 'Hist' not in ind:
            signal_col = ind.replace('MACD', 'MACD_Signal').replace('_12_26', '_Signal_9')
            if signal_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > df[signal_col]) & (df[ind].shift(1) <= df[signal_col].shift(1)), 1,
                    np.where((df[ind] < df[signal_col]) & (df[ind].shift(1) >= df[signal_col].shift(1)), -1, 0)
                )
        elif 'PPO' in ind and 'Signal' not in ind:
            signal_col = 'PPO_Signal_9'
            if signal_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > df[signal_col]) & (df[ind].shift(1) <= df[signal_col].shift(1)), 1,
                    np.where((df[ind] < df[signal_col]) & (df[ind].shift(1) >= df[signal_col].shift(1)), -1, 0)
                )
        elif 'TSI' in ind and 'SIGNAL' not in ind:
            signal_col = 'TSI_SIGNAL_13'
            if signal_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > df[signal_col]) & (df[ind].shift(1) <= df[signal_col].shift(1)), 1,
                    np.where((df[ind] < df[signal_col]) & (df[ind].shift(1) >= df[signal_col].shift(1)), -1, 0)
                )
        else:
            return lambda df: np.where(
                (df[ind] > 0) & (df[ind].shift(1) <= 0), 1,
                np.where((df[ind] < 0) & (df[ind].shift(1) >= 0), -1, 0)
            )
    
    # MOVING AVERAGES - Price crossover
    elif any(ma in ind for ma in moving_avg):
        return lambda df: np.where(
            (df['Close'] > df[ind]) & (df['Close'].shift(1) <= df[ind].shift(1)), 1,
            np.where((df['Close'] < df[ind]) & (df['Close'].shift(1) >= df[ind].shift(1)), -1, 0)
        )
    
    # VOLUME - Trend following
    elif any(vol in ind for vol in volume):
        if 'CMF' in ind:
            return lambda df: np.where(df[ind] > 0.05, 1, np.where(df[ind] < -0.05, -1, 0))
        elif 'ADOSC' in ind:
            return lambda df: np.where(
                (df[ind] > 0) & (df[ind].shift(1) <= 0), 1,
                np.where((df[ind] < 0) & (df[ind].shift(1) >= 0), -1, 0)
            )
        else:
            return lambda df: np.sign(df[ind].diff(3))
    
    # VOLATILITY - Expansion/contraction
    elif any(vol in ind for vol in volatility):
        if 'UI' in ind:
            return lambda df: np.where(df[ind] < df[ind].shift(3), 1, 
                   np.where(df[ind] > df[ind].shift(3), -1, 0))
        else:
            return lambda df: np.where(df[ind] > df[ind].shift(3) * 1.2, 1,
                   np.where(df[ind] < df[ind].shift(3) * 0.8, -1, 0))
    
    # DIRECTIONAL - Trend strength
    elif any(dir in ind for dir in directional):
        if 'PLUS_DI' in ind:
            minus_col = ind.replace('PLUS_DI', 'MINUS_DI')
            if minus_col in df.columns:
                return lambda df: np.where(df[ind] > df[minus_col], 1, 
                       np.where(df[ind] < df[minus_col], -1, 0))
        elif 'AROON_UP' in ind:
            down_col = ind.replace('UP', 'DOWN')
            if down_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > 70) & (df[down_col] < 30), 1,
                    np.where((df[ind] < 30) & (df[down_col] > 70), -1, 0)
                )
        elif 'VI_PLUS' in ind:
            minus_col = ind.replace('PLUS', 'MINUS')
            if minus_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > df[minus_col]) & (df[ind].shift(1) <= df[minus_col].shift(1)), 1,
                    np.where((df[ind] < df[minus_col]) & (df[ind].shift(1) >= df[minus_col].shift(1)), -1, 0)
                )
        else:
            return lambda df: np.where(df[ind] > 25, 1, np.where(df[ind] < 20, -1, 0))
    
    # CYCLE - Hilbert Transform
    elif any(cyc in ind for cyc in cycle):
        if 'HT_TRENDMODE' in ind:
            return lambda df: np.where(
                (df[ind] == 1) & (df[ind].shift(1) == 0), 1,
                np.where((df[ind] == 0) & (df[ind].shift(1) == 1), -1, 0)
            )
        elif 'HT_SINE' in ind and 'LEAD' not in ind:
            lead_col = 'HT_LEADSINE'
            if lead_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > df[lead_col]) & (df[ind].shift(1) <= df[lead_col].shift(1)), 1,
                    np.where((df[ind] < df[lead_col]) & (df[ind].shift(1) >= df[lead_col].shift(1)), -1, 0)
                )
        else:
            return lambda df: np.sign(df[ind].diff())
    
    # PATTERN RECOGNITION - Direct signals
    elif any(pat in ind for pat in pattern):
        return lambda df: np.where(df[ind] == 100, 1, np.where(df[ind] == -100, -1, 0))
    
    # PRICE TRANSFORMS - Momentum
    elif any(pt in ind for pt in price_transform):
        return lambda df: np.where(
            (df[ind] > df[ind].rolling(20).mean()) & (df[ind].shift(1) <= df[ind].rolling(20).mean().shift(1)), 1,
            np.where((df[ind] < df[ind].rolling(20).mean()) & (df[ind].shift(1) >= df[ind].rolling(20).mean().shift(1)), -1, 0)
        )
    
    # STATISTICAL - Trend direction
    elif any(stat in ind for stat in statistical):
        if 'SLOPE' in ind:
            return lambda df: np.where(df[ind] > 0, 1, np.where(df[ind] < 0, -1, 0))
        elif 'CORREL' in ind or 'BETA' in ind:
            return lambda df: np.where(df[ind] > 0.5, 1, np.where(df[ind] < -0.5, -1, 0))
        else:
            return lambda df: np.where(
                (df[ind] > df[ind].shift(1)) & (df[ind].shift(1) <= df[ind].shift(2)), 1,
                np.where((df[ind] < df[ind].shift(1)) & (df[ind].shift(1) >= df[ind].shift(2)), -1, 0)
            )
    
    # BANDS - Breakout strategy
    elif 'BB_' in ind or 'KC_' in ind or 'DC_' in ind:
        if 'Lower' in ind:
            return lambda df: np.where(
                (df['Close'] > df[ind]) & (df['Close'].shift(1) <= df[ind].shift(1)), 1, 0
            )
        elif 'Upper' in ind:
            return lambda df: np.where(
                (df['Close'] < df[ind]) & (df['Close'].shift(1) >= df[ind].shift(1)), -1, 0
            )
        else:
            return lambda df: np.where(
                (df['Close'] > df[ind]) & (df['Close'].shift(1) <= df[ind].shift(1)), 1,
                np.where((df['Close'] < df[ind]) & (df['Close'].shift(1) >= df[ind].shift(1)), -1, 0)
            )
    
    # ICHIMOKU components
    elif 'ICH_' in ind:
        if 'Tenkan' in ind:
            kijun_col = 'ICH_Kijun'
            if kijun_col in df.columns:
                return lambda df: np.where(
                    (df[ind] > df[kijun_col]) & (df[ind].shift(1) <= df[kijun_col].shift(1)), 1,
                    np.where((df[ind] < df[kijun_col]) & (df[ind].shift(1) >= df[kijun_col].shift(1)), -1, 0)
                )
        else:
            return lambda df: np.where(
                (df['Close'] > df[ind]) & (df['Close'].shift(1) <= df[ind].shift(1)), 1,
                np.where((df['Close'] < df[ind]) & (df['Close'].shift(1) >= df[ind].shift(1)), -1, 0)
            )
    
    # PSAR
    elif 'PSAR' in ind:
        return lambda df: np.where(
            (df['Close'] > df[ind]) & (df['Close'].shift(1) <= df[ind].shift(1)), 1,
            np.where((df['Close'] < df[ind]) & (df['Close'].shift(1) >= df[ind].shift(1)), -1, 0)
        )
    
    # KST
    elif 'KST' in ind and 'SIGNAL' not in ind:
        signal_col = 'KST_SIGNAL'
        if signal_col in df.columns:
            return lambda df: np.where(
                (df[ind] > df[signal_col]) & (df[ind].shift(1) <= df[signal_col].shift(1)), 1,
                np.where((df[ind] < df[signal_col]) & (df[ind].shift(1) >= df[signal_col].shift(1)), -1, 0)
            )
    
    # DEFAULT - Momentum strategy
    else:
        return lambda df: np.where(
            df[ind] > df[ind].shift(3), 1,
            np.where(df[ind] < df[ind].shift(3), -1, 0)
        )


def main():
    print("="*80)
    print("COMPREHENSIVE BACKTEST - ALL 162 TECHNICAL INDICATORS")
    print("="*80)
    print()
    
    # Load data
    print("Step 1: Loading data...")
    df = load_and_prepare_data(DATA_PATH)
    print(f"✓ Loaded {len(df)} rows")
    print()
    
    # Add all indicators
    print("Step 2: Computing all 162 indicators...")
    df = add_all_indicators(df)
    print(f"✓ Data now has {len(df.columns)} columns")
    print()
    
    # Get indicator columns
    base_cols = ['Open', 'High', 'Low', 'Close', 'Volume', 'Symbol']
    indicator_cols = [col for col in df.columns if col not in base_cols]
    
    # Filter out helper columns (Signal, Hist, Middle, Upper, Lower that are not primary)
    primary_indicators = []
    skip_patterns = ['_Signal', '_Hist', 'MACD_Hist', 'PPO_HIST', 'PVO_HIST']
    
    for col in indicator_cols:
        # Skip signal and histogram columns
        if any(skip in col for skip in skip_patterns):
            continue
        # Skip middle/upper/lower bands (keep only one representative)
        if 'Middle' in col or ('Upper' in col and col.replace('Upper', 'Lower') in indicator_cols):
            continue
        # Skip duplicate directional indicators
        if 'MINUS_DI' in col or 'MINUS_DM' in col or 'AROON_DOWN' in col or 'VI_MINUS' in col:
            continue
        # Skip LEADSINE (use only SINE)
        if 'LEADSINE' in col or 'QUADRATURE' in col:
            continue
        # Skip STOCH_D (use only K)
        if '_D_' in col and '_K_' in col.replace('_D_', '_K_'):
            continue
            
        primary_indicators.append(col)
    
    print(f"Step 3: Testing {len(primary_indicators)} primary indicators...")
    print()
    
    # Run backtests
    results = []
    failed = []
    
    for i, indicator in enumerate(primary_indicators, 1):
        try:
            # Create strategy
            strategy_func = create_generic_strategy(indicator, df)
            
            # Determine strategy description
            if 'RSI' in indicator or 'MFI' in indicator:
                strategy_desc = "Mean reversion (oversold/overbought)"
            elif 'MACD' in indicator or 'PPO' in indicator:
                strategy_desc = "Signal line crossover"
            elif any(ma in indicator for ma in ['SMA', 'EMA', 'WMA', 'DEMA', 'TEMA', 'KAMA']):
                strategy_desc = "Price crossover"
            elif 'CDL' in indicator:
                strategy_desc = "Pattern recognition signals"
            elif 'OBV' in indicator or 'AD' in indicator:
                strategy_desc = "Volume trend following"
            else:
                strategy_desc = "Momentum/trend strategy"
            
            # Run backtest
            print(f"[{i}/{len(primary_indicators)}] Testing {indicator}...", end=' ')
            backtest = Backtest(df, indicator, strategy_desc, strategy_func)
            result = backtest.run()
            results.append(result)
            print(f"✓ Return: {result['Total Return (%)']:.2f}%, Sharpe: {result['Sharpe Ratio']:.2f}")
            
        except Exception as e:
            print(f"✗ Failed: {str(e)[:50]}")
            failed.append((indicator, str(e)))
            continue
    
    print()
    print("="*80)
    print(f"BACKTEST COMPLETE: {len(results)} successful, {len(failed)} failed")
    print("="*80)
    print()
    
    # Create results dataframe
    results_df = pd.DataFrame(results)
    results_df = results_df.drop('Equity Curve', axis=1)
    
    # Sort by Total Return
    results_df = results_df.sort_values('Total Return (%)', ascending=False)
    
    # Save results
    output_file = os.path.join(OUTPUT_DIR, 'ALL_162_indicators_backtest.csv')
    results_df.to_csv(output_file, index=False)
    print(f"✓ Results saved to: {output_file}")
    print()
    
    # Display top performers
    print("="*80)
    print("TOP 20 INDICATORS BY TOTAL RETURN")
    print("="*80)
    top20_return = results_df.head(20)[['Indicator', 'Strategy', 'Total Return (%)', 'Sharpe Ratio', 'Max Drawdown (%)', 'Win Rate (%)', 'Number of Trades']]
    print(top20_return.to_string(index=False))
    print()
    
    print("="*80)
    print("TOP 20 INDICATORS BY SHARPE RATIO")
    print("="*80)
    top20_sharpe = results_df.nlargest(20, 'Sharpe Ratio')[['Indicator', 'Strategy', 'Total Return (%)', 'Sharpe Ratio', 'Max Drawdown (%)', 'Win Rate (%)', 'Number of Trades']]
    print(top20_sharpe.to_string(index=False))
    print()
    
    # Show failed indicators
    if failed:
        print("="*80)
        print(f"FAILED INDICATORS ({len(failed)})")
        print("="*80)
        for ind, error in failed[:10]:  # Show first 10
            print(f"- {ind}: {error[:60]}")
        print()
    
    # Create visualizations
    print("Creating visualizations...")
    
    # Top 10 by return
    plt.figure(figsize=(14, 8))
    top10 = results_df.head(10)
    plt.barh(range(len(top10)), top10['Total Return (%)'])
    plt.yticks(range(len(top10)), top10['Indicator'])
    plt.xlabel('Total Return (%)')
    plt.title('Top 10 Indicators by Total Return')
    plt.grid(axis='x', alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'top10_all_indicators_return.png'), dpi=300)
    plt.close()
    
    # Top 10 by Sharpe
    plt.figure(figsize=(14, 8))
    top10_sharpe = results_df.nlargest(10, 'Sharpe Ratio')
    plt.barh(range(len(top10_sharpe)), top10_sharpe['Sharpe Ratio'])
    plt.yticks(range(len(top10_sharpe)), top10_sharpe['Indicator'])
    plt.xlabel('Sharpe Ratio')
    plt.title('Top 10 Indicators by Sharpe Ratio (Risk-Adjusted Return)')
    plt.grid(axis='x', alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, 'top10_all_indicators_sharpe.png'), dpi=300)
    plt.close()
    
    print("✓ Visualizations saved")
    print()
    
    print("="*80)
    print("SUMMARY STATISTICS")
    print("="*80)
    print(f"Total Indicators Tested: {len(results)}")
    print(f"Positive Returns: {len(results_df[results_df['Total Return (%)'] > 0])}")
    print(f"Negative Returns: {len(results_df[results_df['Total Return (%)'] < 0])}")
    print(f"Zero Returns: {len(results_df[results_df['Total Return (%)'] == 0])}")
    print(f"Average Return: {results_df['Total Return (%)'].mean():.2f}%")
    print(f"Average Sharpe: {results_df['Sharpe Ratio'].mean():.2f}")
    print(f"Best Return: {results_df['Total Return (%)'].max():.2f}% ({results_df.iloc[0]['Indicator']})")
    print(f"Best Sharpe: {results_df['Sharpe Ratio'].max():.2f} ({results_df.nlargest(1, 'Sharpe Ratio').iloc[0]['Indicator']})")
    print("="*80)


if __name__ == "__main__":
    main()
