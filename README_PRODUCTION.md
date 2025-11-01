# Production-Ready Backtesting System for NSE Stock Market Data

## Overview

This is a comprehensive, production-ready backtesting system designed for Indian stock market data (NSE). It tests **162 technical indicators** (including 61 candlestick patterns) across your entire dataset with proper risk management, position sizing, and detailed performance metrics.

## Features

### ✅ Complete Implementation
- **162 Indicators**: All volume, volatility, trend, momentum, overlap, cycle, price transform, statistical indicators, and 61 candlestick patterns
- **Automatic Data Validation**: Scans and validates CSV files, reports data quality issues
- **Risk Management**: 1:2 Risk-Reward ratio, 1% risk per trade, proper position sizing
- **Stop Loss & Take Profit**: ATR-based or fixed percentage SL, automatic TP calculation
- **Comprehensive Metrics**: Win rate, profit factor, Sharpe ratio, Sortino ratio, CAGR, max drawdown, and more
- **Multi-Stock Support**: Processes entire dataset folder automatically
- **Multiprocessing**: Parallel processing for faster execution
- **Excel Reports**: Multiple sheets with categorized results
- **Charts**: Automatic PNG chart generation
- **Progress Tracking**: Real-time progress bars and logging

### 📊 Output Files

Each run creates a timestamped folder with:
1. **`results_YYYYMMDD_HHMMSS.xlsx`** - Excel workbook with multiple sheets:
   - `master` - All results sorted by Net P&L
   - `by_volume`, `by_trend`, `by_momentum`, etc. - Results by category
   - `top_50_pnl` - Top 50 strategies by P&L
   - `top_50_profit_factor` - Top 50 by profit factor
   - `top_50_win_rate` - Top 50 by win rate
   - `top_50_sharpe` - Top 50 by Sharpe ratio

2. **`file_report.csv`** - Data validation report for all CSV files

3. **`config_used.json`** - Configuration used for this run

4. **`charts/`** folder with PNG visualizations:
   - Top 10 strategies by win rate
   - Top 10 by profit factor
   - Category-wise performance
   - Win rate distribution

5. **`backtest.log`** - Detailed execution log

## Installation

### Prerequisites
- Python 3.8 or higher
- Windows/Linux/Mac

### Step 1: Install Required Packages

```bash
pip install pandas numpy talib-binary matplotlib seaborn openpyxl xlsxwriter tqdm
```

**Note**: If `talib-binary` fails, install TA-Lib manually:
- **Windows**: Download from https://github.com/cgohlke/talib-build/releases
- **Linux**: `sudo apt-get install ta-lib` then `pip install TA-Lib`
- **Mac**: `brew install ta-lib` then `pip install TA-Lib`

### Step 2: Verify Installation

```python
import talib
import pandas as pd
import numpy as np
print("All packages installed successfully!")
```

## Configuration

Edit `config.json` to customize parameters:

### Data Settings
```json
{
  "data": {
    "data_path": "d:/indicators/NSE-stock-market-historical-data-main/v1",
    "output_path": "d:/indicators/results",
    "timeframe": "1D",
    "min_rows": 100
  }
}
```

### Risk Management
```json
{
  "risk_management": {
    "initial_capital": 100000,        // ₹1 Lakh
    "risk_per_trade_pct": 1.0,        // Risk 1% per trade
    "risk_reward_ratio": 2.0,         // 1:2 RR ratio
    "slippage_pct": 0.05,             // 0.05% slippage
    "commission_pct": 0.1,            // 0.1% commission
    "max_holding_period_bars": 50,    // Max 50 bars per trade
    "sl_calculation_method": "atr",   // "atr" or "fixed"
    "atr_multiplier": 2.0,            // 2x ATR for SL
    "trailing_sl_enabled": false
  }
}
```

### Execution Settings
```json
{
  "execution": {
    "multiprocessing_enabled": true,
    "max_workers": 4,                 // CPU cores to use
    "checkpoint_interval": 100,
    "progress_bar": true
  }
}
```

## Usage

### Quick Start

```bash
cd d:\indicators
python production_backtester.py
```

### Step-by-Step Process

The system automatically:
1. **Validates Data** - Scans all CSV files, checks for required columns, data integrity
2. **Calculates Indicators** - Computes all 162 indicators for each stock
3. **Runs Backtests** - Tests each indicator with appropriate trading rules
4. **Generates Reports** - Creates Excel files and charts
5. **Prints Summary** - Shows overall performance statistics

### Expected Runtime

- **Small dataset** (10-50 stocks): 5-15 minutes
- **Medium dataset** (100-500 stocks): 30-90 minutes
- **Large dataset** (1000+ stocks): 2-4 hours

*With multiprocessing enabled (4 cores)*

## Understanding the Results

### Key Metrics Explained

| Metric | Description | Good Value |
|--------|-------------|------------|
| **Total Trades** | Number of trades executed | >10 for reliability |
| **TP Hits** | Take profit hits | Higher is better |
| **SL Hits** | Stop loss hits | Lower is better |
| **Win Rate (%)** | Percentage of winning trades | >50% |
| **Profit Factor** | Gross profit / Gross loss | >1.5 |
| **Net P&L (₹)** | Total profit/loss in rupees | Positive |
| **Net P&L (%)** | Return on initial capital | >10% |
| **Max Drawdown (%)** | Largest peak-to-trough decline | <20% |
| **Sharpe Ratio** | Risk-adjusted return | >1.0 |
| **Sortino Ratio** | Downside risk-adjusted return | >1.5 |
| **CAGR (%)** | Compound annual growth rate | >15% |

### Interpreting Results

**Excellent Strategy:**
- Win Rate > 55%
- Profit Factor > 2.0
- Sharpe Ratio > 1.5
- Max Drawdown < 15%
- Total Trades > 20

**Good Strategy:**
- Win Rate > 50%
- Profit Factor > 1.5
- Sharpe Ratio > 1.0
- Max Drawdown < 20%
- Total Trades > 10

**Avoid:**
- Win Rate < 40%
- Profit Factor < 1.0
- Sharpe Ratio < 0.5
- Max Drawdown > 30%

## Trading Rules by Indicator Type

### Oscillators (RSI, MFI, Stochastic, Williams %R)
- **Entry (Long)**: Indicator < oversold threshold (e.g., RSI < 30)
- **Entry (Short)**: Indicator > overbought threshold (e.g., RSI > 70)
- **Exit**: TP/SL hit or opposite signal

### Moving Averages (SMA, EMA, WMA, DEMA, TEMA)
- **Entry (Long)**: Price crosses above MA
- **Entry (Short)**: Price crosses below MA
- **Exit**: TP/SL hit or opposite crossover

### MACD-Style (MACD, PPO, TSI)
- **Entry (Long)**: MACD line crosses above signal line
- **Entry (Short)**: MACD line crosses below signal line
- **Exit**: TP/SL hit or opposite crossover

### Directional (ADX, +DI/-DI, Aroon, Vortex)
- **Entry (Long)**: +DI > -DI (or equivalent)
- **Entry (Short)**: -DI > +DI
- **Exit**: TP/SL hit or direction change

### Candlestick Patterns
- **Entry (Long)**: Bullish pattern detected (value = 100)
- **Entry (Short)**: Bearish pattern detected (value = -100)
- **Exit**: TP/SL hit or max holding period (5 bars default for patterns)

### Volatility Bands (Bollinger, Keltner, Donchian)
- **Entry (Long)**: Price breaks above lower band
- **Entry (Short)**: Price breaks below upper band
- **Exit**: TP/SL hit or price returns to middle band

## Data Requirements

### CSV File Format

Your CSV files must have these columns (case-insensitive):
- `Date` or `Datetime` - Timestamp
- `Open` - Opening price
- `High` - High price
- `Low` - Low price
- `Close` - Closing price
- `Volume` - Trading volume

### Example CSV Structure
```csv
Date,Open,High,Low,Close,Volume
2024-01-01,100.5,102.3,99.8,101.2,1000000
2024-01-02,101.3,103.5,100.9,102.8,1200000
```

### Data Quality Checks

The system automatically validates:
- ✅ Required columns present
- ✅ Date parsing successful
- ✅ Minimum rows (default: 100)
- ✅ No High < Low violations
- ✅ Close within High-Low range
- ✅ No zero or negative prices
- ✅ Missing data < 10%

## Troubleshooting

### Issue: "No valid files found"
**Solution**: Check that:
- CSV files are in the correct directory
- Files have required columns (Date, Open, High, Low, Close, Volume)
- Files have at least 100 rows of data

### Issue: "TA-Lib import error"
**Solution**: 
```bash
# Windows
pip install talib-binary

# Linux
sudo apt-get install ta-lib
pip install TA-Lib

# Mac
brew install ta-lib
pip install TA-Lib
```

### Issue: "Memory error with large dataset"
**Solution**: 
- Reduce `max_workers` in config.json (try 2 instead of 4)
- Process stocks in batches
- Increase system RAM or use swap space

### Issue: "Slow execution"
**Solution**:
- Enable multiprocessing in config.json
- Increase `max_workers` (up to CPU core count)
- Use SSD for data storage
- Close other applications

### Issue: "Excel file too large"
**Solution**:
- Results are automatically split by category
- Large trade logs can be saved separately
- Consider filtering results (e.g., only strategies with >10 trades)

## Advanced Usage

### Running Specific Indicators Only

Edit `config.json` and remove unwanted indicator categories:

```json
{
  "indicators": {
    "momentum": [...],  // Keep only momentum indicators
    // Remove or comment out other categories
  }
}
```

### Custom Risk Parameters

Test different risk-reward ratios:

```json
{
  "risk_management": {
    "risk_reward_ratio": 3.0,  // Try 1:3 instead of 1:2
    "risk_per_trade_pct": 0.5  // More conservative: 0.5%
  }
}
```

### Batch Processing

For very large datasets, process in batches:

```python
# Create multiple config files with different data_path
# Run separately:
python production_backtester.py --config config_batch1.json
python production_backtester.py --config config_batch2.json
```

## Performance Optimization

### Speed Tips
1. **Use SSD** for data storage
2. **Enable multiprocessing** with `max_workers = CPU_cores`
3. **Filter stocks** - Remove low-volume or illiquid stocks
4. **Reduce indicators** - Test categories separately
5. **Increase RAM** - 8GB minimum, 16GB recommended

### Memory Tips
1. **Process in batches** if dataset is very large
2. **Reduce max_workers** if running out of memory
3. **Close other applications** during execution
4. **Use 64-bit Python** for large datasets

## Output Interpretation

### Finding Best Strategies

1. **Open Excel file** → `top_50_pnl` sheet
2. **Filter by**:
   - Total Trades > 10 (for statistical significance)
   - Win Rate > 50%
   - Profit Factor > 1.5
   - Max Drawdown < 20%

3. **Cross-reference** with:
   - `top_50_profit_factor` - Most efficient strategies
   - `top_50_sharpe` - Best risk-adjusted returns
   - Category sheets - Best in each indicator type

### Red Flags to Avoid

⚠️ **Warning Signs:**
- Very few trades (<5) - Not statistically significant
- Win rate >90% - Likely overfitting or data issues
- Profit factor >10 - Unrealistic, check data
- All TP hits, no SL hits - Suspicious, verify logic

## System Architecture

```
production_backtester.py (Main orchestrator)
├── data_validator.py (CSV validation & loading)
├── indicator_engine.py (162 indicator calculations)
├── backtest_engine.py (Risk management & execution)
└── config.json (Configuration parameters)
```

## Support & Contribution

### Getting Help
- Check `backtest.log` for detailed error messages
- Review `file_report.csv` for data validation issues
- Verify config.json syntax (use JSON validator)

### Reporting Issues
Include:
1. Error message from `backtest.log`
2. Sample CSV file (first 10 rows)
3. Your `config.json` settings
4. Python version and OS

## License

This backtesting system is provided as-is for research and educational purposes.

## Disclaimer

**Important**: 
- Past performance does not guarantee future results
- This is for research and backtesting only
- Always paper trade before live trading
- Consult a financial advisor before making investment decisions
- The authors are not responsible for any trading losses

## Version History

### v1.0.0 (Current)
- ✅ 162 indicators implemented
- ✅ 61 candlestick patterns
- ✅ Risk-reward management (1:2 ratio)
- ✅ Position sizing based on risk percentage
- ✅ Comprehensive metrics (Sharpe, Sortino, CAGR, etc.)
- ✅ Multi-stock support with multiprocessing
- ✅ Excel reports with multiple sheets
- ✅ Automatic chart generation
- ✅ Data validation and quality checks
- ✅ Progress tracking and logging

---

**Ready to start? Run:**
```bash
python production_backtester.py
```

Good luck with your backtesting! 🚀📈
