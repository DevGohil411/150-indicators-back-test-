# NSE Stock Market Backtesting System

A production-ready backtesting system for Indian NSE stocks with 162 technical indicators including comprehensive candlestick pattern detection.

## Features

- **162 Indicators**: 40 trend, 45 momentum, 25 volatility, 20 volume, and 32 candlestick patterns
- **Robust Data Validation**: Auto-detects and validates CSV files with detailed error reporting
- **Risk Management**: Fixed 1% risk per trade with 1:2 risk-reward ratio
- **Position Sizing**: Dynamic position sizing based on ATR-based stop losses
- **Comprehensive Reporting**: Excel workbooks with multiple analysis sheets and PNG visualizations
- **Multiprocessing**: Parallel execution for faster backtesting
- **Production-Ready**: Proper error handling, logging, and data integrity checks

## Installation

### Requirements

```bash
pip install pandas numpy pandas-ta ta matplotlib seaborn openpyxl tqdm
```

### Package Versions (Recommended)

```
pandas>=2.0.0
numpy>=1.24.0
pandas-ta>=0.3.14b
ta>=0.11.0
matplotlib>=3.7.0
seaborn>=0.12.0
openpyxl>=3.1.0
tqdm>=4.65.0
```

## Quick Start

### 1. Basic Usage

```bash
python backtest_engine.py
```

This will:
- Scan the `v1/` folder for CSV files
- Validate all data files
- Run backtests on all valid stocks with all 162 indicators
- Generate comprehensive Excel reports and charts in `results/` folder

### 2. Configuration

Edit `config.json` to customize parameters:

```json
{
  "data_path": "v1",                    // Path to CSV files
  "output_path": "results",             // Output directory
  "initial_capital": 100000,            // Starting capital (₹)
  "risk_pct": 0.01,                     // Risk per trade (1%)
  "rr_ratio": 2.0,                      // Risk:Reward ratio (1:2)
  "slippage_pct": 0.0005,              // Slippage (0.05%)
  "max_workers": 4,                     // CPU cores for parallel processing
  "min_trades_for_analysis": 5,        // Minimum trades for valid results
  "candlestick_pattern_penetration": 0.5,  // Pattern penetration threshold
  "candlestick_max_hold_bars": 5,      // Max holding period for patterns
  "atr_multiplier_for_sl": 2.0,        // ATR multiplier for stop loss
  "trailing_stop": false,               // Enable trailing stop loss
  "timeframe": "1D",                    // Data timeframe
  "min_data_rows": 100,                 // Minimum rows required
  "max_nan_percentage": 10              // Max allowed NaN percentage
}
```

## Data Format

### Required CSV Columns

Your CSV files must contain these columns:
- `Date` or `Datetime`: Timestamp (any format pandas can parse)
- `Open`: Opening price
- `High`: High price
- `Low`: Low price
- `Close`: Closing price
- `Volume`: Trading volume

### Example CSV Format

```csv
Date,Open,High,Low,Close,Volume
2018-10-08 00:00:00+05:30,750.0,787.0,710.05,774.35,3534258
2018-10-09 00:00:00+05:30,762.0,785.0,731.0,767.70,293295
```

### Data Validation

The system automatically:
- Validates column presence
- Checks for sufficient data (minimum 100 rows)
- Detects and reports excessive NaN values (>10%)
- Normalizes datetime formats
- Removes timezone information
- Generates a validation report (`file_report_TIMESTAMP.csv`)

## Indicator Categories

### 1. Trend Indicators (40)

**Moving Averages (15)**
- SMA: 5, 10, 20, 50, 100, 200 periods
- EMA: 5, 10, 20, 50, 100, 200 periods
- WMA, HMA, DEMA (20 period)

**Directional Indicators**
- Supertrend (3 variations: 2x, 3x, 4x multipliers)
- VWAP
- Parabolic SAR
- ADX with DI+ and DI-
- Aroon Up/Down
- Ichimoku Cloud (Conversion, Base, Span A/B)
- KST (Know Sure Thing)

**Entry Rule**: Price crosses above indicator AND indicator slope is positive
**Exit Rule**: Price crosses below indicator OR TP/SL hit

### 2. Momentum Indicators (45)

**Oscillators**
- RSI: 7, 14, 21, 28, 50 periods
- Stochastic: 14, 21, 28 periods (K and D lines)
- MACD: 4 variations (12-26-9, 8-17-9, 5-35-5, 19-39-9)
- CCI: 14, 20, 30 periods
- Williams %R: 14, 21, 28 periods
- Ultimate Oscillator
- Awesome Oscillator
- PPO (Percentage Price Oscillator)
- Momentum: 10, 20, 30 periods
- TSI (True Strength Index)

**ROC (Rate of Change)**: 9, 12, 21, 30 periods

**Entry Rule**: 
- Threshold-based: Enter on oversold (RSI<30), exit on overbought (RSI>70)
- Crossover-based: MACD crosses above signal line
- Zero-cross: Indicator crosses above zero

**Exit Rule**: Opposite signal OR TP/SL hit

### 3. Volatility Indicators (25)

**ATR (Average True Range)**: 7, 14, 21, 28 periods

**Bands**
- Bollinger Bands: 4 variations (20-2, 20-3, 50-2, 10-1.5)
- Keltner Channels: 20, 50 periods
- Donchian Channels: 20, 50 periods

**Historical Volatility**: 20, 50 periods

**Entry Rule**: Breakout above upper band
**Exit Rule**: Price closes back inside band OR TP/SL hit

### 4. Volume Indicators (20)

- OBV (On-Balance Volume)
- MFI (Money Flow Index): 14, 20, 30 periods
- AD (Accumulation/Distribution)
- CMF (Chaikin Money Flow): 20, 30 periods
- Force Index: 13, 21 periods
- EOM (Ease of Movement): 14, 20 periods
- Volume SMA: 20, 50, 100 periods
- VWMA: 20, 50 periods
- PVT (Price Volume Trend)
- NVI (Negative Volume Index)

**Entry Rule**: Price move confirmed by volume indicator (e.g., rising OBV, volume spike)
**Exit Rule**: Confirmation invalidated OR TP/SL hit

### 5. Candlestick Patterns (32)

**Reversal Patterns**
- Bullish: Hammer, Inverted Hammer, Bullish Engulfing, Bullish Harami, Morning Star, Piercing Line, Tweezer Bottom, Three White Soldiers
- Bearish: Shooting Star, Hanging Man, Bearish Engulfing, Bearish Harami, Evening Star, Dark Cloud Cover, Tweezer Top, Three Black Crows

**Indecision Patterns**
- Doji

**Pattern Detection**: Strict rule-based with configurable penetration thresholds

**Entry Rule**: Pattern detected at bar i, enter at next bar open
**Exit Rule**: Fixed TP/SL OR pattern invalidation OR max holding period (5 bars default)

## Trading Rules & Execution

### Entry Logic

1. **Signal Generation**: Indicator generates entry signal at bar i
2. **Entry Execution**: Enter at next bar (i+1) open to avoid look-ahead bias
3. **Slippage Applied**: Entry price adjusted by slippage percentage (default 0.05%)

### Position Sizing

```python
risk_amount = current_equity × risk_pct  # Default: 1% of equity
risk_per_share = entry_price - sl_price
position_size = floor(risk_amount / risk_per_share)
```

### Stop Loss & Take Profit

**Stop Loss Calculation**:
```python
sl_price = entry_price - (ATR_14 × 2.0)  # For long positions
```

**Take Profit Calculation** (1:2 Risk:Reward):
```python
risk_distance = entry_price - sl_price
tp_price = entry_price + (risk_distance × 2.0)
```

### Exit Conditions

Trades exit when ANY of these conditions are met:
1. **Take Profit Hit**: Price reaches TP level
2. **Stop Loss Hit**: Price reaches SL level
3. **Signal Exit**: Indicator generates opposite signal
4. **Max Holding Period**: For patterns only (default 5 bars)

### Risk Management Rules

- **Single Position**: Only one position per indicator per stock (no pyramiding)
- **Fixed Risk**: Always risk 1% of current equity per trade
- **No Martingale**: Position sizes don't increase after losses
- **Equity Updates**: Equity updated after each trade closes

## Output & Reports

### Excel Workbook Structure

The system generates `results/results_TIMESTAMP.xlsx` with these sheets:

#### 1. `master` Sheet
Complete results with all metrics for every stock-indicator combination.

**Columns**:
- `stock`: Stock symbol
- `indicator`: Indicator name
- `category`: Indicator category (TREND/MOMENTUM/VOLATILITY/VOLUME/PATTERN)
- `total_trades`: Total number of trades
- `tp_hits`: Number of take-profit exits
- `sl_hits`: Number of stop-loss exits
- `win_rate`: Percentage of winning trades
- `loss_rate`: Percentage of losing trades
- `avg_win`: Average winning trade (₹)
- `avg_loss`: Average losing trade (₹)
- `total_profit`: Sum of all winning trades (₹)
- `total_loss`: Sum of all losing trades (₹)
- `net_pnl`: Net profit/loss (₹)
- `net_pnl_pct`: Net profit/loss as percentage of initial capital
- `profit_factor`: Gross profit / Gross loss
- `max_drawdown`: Maximum drawdown percentage
- `sharpe_ratio`: Annualized Sharpe ratio
- `sortino_ratio`: Annualized Sortino ratio
- `cagr`: Compound Annual Growth Rate
- `avg_trade_duration`: Average bars held per trade
- `trades_per_year`: Annualized trade frequency

#### 2. `file_report` Sheet
Validation status for all CSV files.

**Columns**:
- `file`: Filename
- `status`: OK / SKIPPED / ERROR
- `reason`: Reason for skip/error
- `rows`: Number of data rows
- `date_range`: Data date range

#### 3. `by_category_*` Sheets
Separate sheets for each category (TREND, MOMENTUM, VOLATILITY, VOLUME, PATTERN) with filtered results.

#### 4. `top_by_pnl` Sheet
Top 50 strategies ranked by Net P&L.

#### 5. `top_by_profit_factor` Sheet
Top 50 strategies ranked by Profit Factor.

#### 6. `top_by_win_rate` Sheet
Top 50 strategies ranked by Win Rate (minimum 10 trades).

### Visualization Charts

All charts saved in `results/charts/` as PNG files (300 DPI):

#### 1. `top_10_win_rate.png`
Horizontal bar chart showing top 10 indicators by win rate.

#### 2. `top_10_profit_factor.png`
Horizontal bar chart showing top 10 indicators by profit factor.

#### 3. `category_analysis.png`
4-panel boxplot showing:
- Win Rate distribution by category
- Profit Factor distribution by category
- Net P&L distribution by category
- Sharpe Ratio distribution by category

#### 4. `returns_distribution.png`
Histogram showing distribution of strategy returns (Net P&L %).

### Additional Output Files

- `file_report_TIMESTAMP.csv`: Standalone CSV of file validation results
- `config_used_TIMESTAMP.json`: Copy of configuration used for the run

## Performance Metrics Explained

### Win Rate
```
Win Rate = (Winning Trades / Total Trades) × 100
```
Percentage of trades that were profitable. Higher is better, but not the only metric that matters.

### Profit Factor
```
Profit Factor = Total Profit / Total Loss
```
Ratio of gross profits to gross losses. Values > 1.0 indicate profitability.
- < 1.0: Losing system
- 1.0 - 1.5: Marginal
- 1.5 - 2.0: Good
- > 2.0: Excellent

### Max Drawdown
```
Drawdown = (Equity - Peak Equity) / Peak Equity × 100
Max Drawdown = Maximum of all drawdowns
```
Largest peak-to-trough decline in equity. Lower is better. Indicates risk exposure.

### Sharpe Ratio
```
Sharpe = (Mean Return / Std Dev of Returns) × √252
```
Risk-adjusted return metric. Annualized assuming 252 trading days.
- < 0: Losing strategy
- 0 - 1: Subpar
- 1 - 2: Good
- > 2: Excellent

### Sortino Ratio
```
Sortino = (Mean Return / Downside Deviation) × √252
```
Similar to Sharpe but only penalizes downside volatility. Higher is better.

### CAGR (Compound Annual Growth Rate)
```
CAGR = ((Final Equity / Initial Equity)^(1/Years) - 1) × 100
```
Annualized return rate. Accounts for compounding.

## Interpreting Results

### Finding Best Strategies

1. **Filter by Minimum Trades**: Focus on strategies with at least 10-20 trades for statistical significance
2. **Check Multiple Metrics**: Don't rely on single metric
   - High Win Rate + High Profit Factor = Robust strategy
   - High CAGR + Low Max Drawdown = Consistent returns
   - High Sharpe Ratio = Good risk-adjusted returns

3. **Category Analysis**: Compare performance across categories
   - Trend indicators: Often lower win rate but larger wins
   - Momentum indicators: Can have higher win rate
   - Patterns: Typically shorter holding periods

4. **Stock-Specific**: Some indicators work better on specific stocks
   - Check heatmaps for stock-indicator combinations
   - Volatile stocks may favor volatility indicators
   - Trending stocks may favor trend indicators

### Red Flags

- **Very High Win Rate (>90%)**: May indicate curve-fitting or look-ahead bias
- **Profit Factor < 1.0**: Losing strategy
- **Max Drawdown > 30%**: High risk, may not be sustainable
- **Very Few Trades (<5)**: Not statistically significant
- **Negative Sharpe Ratio**: Risk-adjusted returns are negative

## Customization & Extension

### Adding New Indicators

1. Add indicator calculation in `IndicatorLibrary.calculate_all_indicators()`:

```python
# Add your indicator
df['MY_INDICATOR'] = your_calculation(df)
```

2. Add configuration in `IndicatorLibrary.get_indicator_config()`:

```python
config['MOMENTUM'].append({
    'name': 'MY_INDICATOR',
    'params': {'period': 14},
    'rule_type': 'threshold'  # or 'crossover', 'zero_cross', etc.
})
```

3. Implement entry/exit logic in `BacktestEngine.generate_signals()` if using new rule type.

### Adding New Candlestick Patterns

1. Add pattern detection method in `CandlestickPatterns` class:

```python
@staticmethod
def my_pattern(df):
    """My Custom Pattern"""
    o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
    # Your pattern logic
    return pattern_signal  # Boolean Series
```

2. Call it in `IndicatorLibrary.calculate_all_indicators()`:

```python
df['PATTERN_MY_PATTERN'] = CandlestickPatterns.my_pattern(df).astype(int)
```

3. Add to config as shown above.

### Modifying Risk Management

Edit `RiskManager` class methods:
- `calculate_position_size()`: Change position sizing formula
- `calculate_sl_tp()`: Modify stop loss/take profit logic
- `apply_slippage()`: Adjust slippage model

### Enabling Trailing Stop Loss

Set in `config.json`:
```json
{
  "trailing_stop": true
}
```

Then implement trailing logic in `BacktestEngine.run_backtest()`.

## Performance Optimization

### Multiprocessing

The system uses Python's multiprocessing to parallelize backtests across CPU cores.

**Adjust workers in config**:
```json
{
  "max_workers": 8  // Use more cores for faster execution
}
```

**Memory Considerations**:
- Each worker loads a copy of the data
- More workers = more memory usage
- Recommended: `max_workers = CPU_cores - 1`

### Large Datasets

For very large datasets (>1000 stocks):
1. Process in batches
2. Use checkpointing (save intermediate results)
3. Consider distributed computing (Dask, Ray)

### Reducing Indicator Count

To test fewer indicators, edit `get_indicator_config()` to return only desired indicators.

## Troubleshooting

### Common Issues

**Issue**: `ModuleNotFoundError: No module named 'pandas_ta'`
**Solution**: Install required packages
```bash
pip install pandas-ta ta
```

**Issue**: "No valid data files found"
**Solution**: 
- Check `data_path` in config.json
- Ensure CSV files have required columns
- Check `file_report_TIMESTAMP.csv` for specific errors

**Issue**: "Memory Error"
**Solution**:
- Reduce `max_workers` in config
- Process fewer stocks at once
- Close other applications

**Issue**: Very slow execution
**Solution**:
- Increase `max_workers` (if you have CPU cores available)
- Reduce number of indicators being tested
- Use faster storage (SSD vs HDD)

**Issue**: All strategies showing 0 trades
**Solution**:
- Check if indicators are calculating correctly
- Verify signal generation logic
- Ensure sufficient data history (some indicators need 200+ bars)

### Debugging

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Check individual stock-indicator combination:

```python
# In backtest_engine.py, add print statements in run_backtest()
print(f"Processing {stock_name} - {indicator_name}")
print(f"Signals generated: {signals.sum()}")
```

## Best Practices

### Data Quality
- Always review `file_report_TIMESTAMP.csv` before analyzing results
- Remove or fix corrupted files
- Ensure consistent data frequency (all daily or all intraday)

### Backtesting
- Use out-of-sample testing (train on 70%, test on 30%)
- Avoid over-optimization (don't tune parameters excessively)
- Consider transaction costs and slippage
- Account for market impact on large positions

### Strategy Selection
- Require minimum sample size (20+ trades)
- Look for consistent performance across multiple stocks
- Prefer strategies with lower drawdowns
- Consider correlation between strategies for portfolio

### Risk Management
- Never risk more than 1-2% per trade
- Maintain proper position sizing
- Use stop losses religiously
- Diversify across multiple strategies and stocks

## System Architecture

```
backtest_engine.py
├── CandlestickPatterns      # Pattern detection library
├── IndicatorLibrary         # 162 technical indicators
├── RiskManager              # Position sizing & risk management
├── BacktestEngine           # Core backtesting logic
├── DataValidator            # Data validation & preprocessing
├── ReportGenerator          # Excel & chart generation
└── main()                   # Orchestration & multiprocessing
```

## Technical Details

### Look-Ahead Bias Prevention
- Signals generated at bar i
- Entry executed at bar i+1 open
- No intra-bar data used for decisions

### Data Integrity
- All indicators calculated on historical data only
- No future data leakage
- Proper handling of NaN values (forward fill where appropriate)

### Execution Model
- Bar-by-bar simulation (not vectorized execution)
- Single position per indicator per stock
- No pyramiding or averaging down
- Realistic slippage and transaction costs

## License

This backtesting system is provided as-is for educational and research purposes.

## Disclaimer

**IMPORTANT**: 
- Past performance does not guarantee future results
- This system is for research and educational purposes only
- Not financial advice
- Always do your own due diligence
- Consider paper trading before live trading
- Markets can behave irrationally and unpredictably
- Use proper risk management in live trading

## Support & Contribution

For issues, improvements, or questions:
1. Check this README thoroughly
2. Review the code comments
3. Test with small dataset first
4. Verify configuration settings

## Version History

- **v1.0** (2025-10-05): Initial release
  - 162 indicators implemented
  - Comprehensive risk management
  - Multi-sheet Excel reporting
  - Visualization suite
  - Multiprocessing support
  - Production-ready data validation

---

**Happy Backtesting! 📈**
