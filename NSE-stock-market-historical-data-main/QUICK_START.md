# Quick Start Guide - NSE Backtesting System

## 📁 File Structure

```
NSE-stock-market-historical-data-main/
│
├── v1/                          # Your CSV data files (1940 stocks)
│   ├── AAVAS.NS.csv
│   ├── ABB.NS.csv
│   └── ...
│
├── backtest_engine.py           # Main backtesting engine (2000+ lines)
├── run_backtest.py              # Quick start wrapper script
├── config.json                  # Configuration file
├── requirements.txt             # Python dependencies
│
├── BACKTEST_README.md           # Comprehensive documentation
├── QUICK_START.md              # This file
│
└── results/                     # Output folder (created automatically)
    ├── results_TIMESTAMP.xlsx  # Excel workbook with all metrics
    ├── file_report_TIMESTAMP.csv
    ├── config_used_TIMESTAMP.json
    └── charts/                  # PNG visualizations
        ├── top_10_win_rate.png
        ├── top_10_profit_factor.png
        ├── category_analysis.png
        └── returns_distribution.png
```

## 🚀 Installation (One-Time Setup)

### Step 1: Install Python Packages

```bash
pip install -r requirements.txt
```

This installs:
- pandas (data manipulation)
- numpy (numerical computing)
- pandas-ta (technical indicators)
- ta (additional indicators)
- matplotlib & seaborn (visualizations)
- openpyxl (Excel export)
- tqdm (progress bars)

## ▶️ Running the Backtest

### Option 1: Quick Start (Recommended)

```bash
python run_backtest.py
```

This will:
1. ✓ Check all dependencies
2. ✓ Validate data directory
3. ✓ Run complete backtesting system
4. ✓ Generate all reports and charts

### Option 2: Direct Execution

```bash
python backtest_engine.py
```

## ⚙️ Configuration

Edit `config.json` before running:

```json
{
  "data_path": "v1",              // Your CSV folder
  "output_path": "results",       // Output folder
  "initial_capital": 100000,      // Starting capital (₹100,000)
  "risk_pct": 0.01,              // Risk 1% per trade
  "rr_ratio": 2.0,               // Risk:Reward = 1:2
  "max_workers": 4               // CPU cores to use
}
```

## 📊 What Gets Tested

### 162 Indicators Across 5 Categories:

1. **TREND (40)**: SMA, EMA, Supertrend, VWAP, ADX, Ichimoku, etc.
2. **MOMENTUM (45)**: RSI, MACD, Stochastic, CCI, ROC, Williams %R, etc.
3. **VOLATILITY (25)**: ATR, Bollinger Bands, Keltner Channels, etc.
4. **VOLUME (20)**: OBV, MFI, CMF, Force Index, etc.
5. **PATTERNS (32)**: Engulfing, Hammer, Doji, Morning Star, etc.

### For Each Stock × Indicator Combination:

- Entry/exit signals generated based on indicator-specific rules
- Position sizing based on 1% risk per trade
- Stop loss calculated from ATR (2× ATR below entry)
- Take profit at 2:1 risk-reward ratio
- Comprehensive metrics calculated

## 📈 Understanding the Results

### Excel Workbook Sheets:

1. **master**: All results (Stock × Indicator × Metrics)
2. **file_report**: Data validation status for each CSV
3. **by_category_***: Results filtered by indicator category
4. **top_by_pnl**: Top 50 strategies by Net P&L
5. **top_by_profit_factor**: Top 50 by Profit Factor
6. **top_by_win_rate**: Top 50 by Win Rate

### Key Metrics to Look At:

| Metric | What It Means | Good Value |
|--------|---------------|------------|
| **Win Rate** | % of profitable trades | 50-70% |
| **Profit Factor** | Gross Profit / Gross Loss | > 1.5 |
| **Net P&L** | Total profit/loss in ₹ | Positive |
| **Max Drawdown** | Largest equity decline | < 20% |
| **Sharpe Ratio** | Risk-adjusted returns | > 1.0 |
| **CAGR** | Annualized return rate | > 15% |

### Charts Generated:

1. **top_10_win_rate.png**: Best indicators by win rate
2. **top_10_profit_factor.png**: Best indicators by profit factor
3. **category_analysis.png**: Performance comparison across categories
4. **returns_distribution.png**: Distribution of strategy returns

## 🎯 Example Workflow

### 1. First Run (Test with Small Dataset)

```bash
# Move only 10 stocks to a test folder
mkdir v1_test
cp v1/AAVAS.NS.csv v1/ABB.NS.csv ... v1_test/

# Update config.json
{
  "data_path": "v1_test",
  "max_workers": 2
}

# Run backtest
python run_backtest.py
```

### 2. Analyze Results

```bash
# Open Excel file
results/results_20251005_114500.xlsx

# Check file_report sheet first
# Then look at top_by_profit_factor sheet
# Review charts in results/charts/
```

### 3. Full Run (All Stocks)

```bash
# Update config.json
{
  "data_path": "v1",
  "max_workers": 4  // Use more cores for speed
}

# Run full backtest (this will take time!)
python run_backtest.py
```

## ⏱️ Expected Runtime

| Stocks | Indicators | CPU Cores | Approx. Time |
|--------|-----------|-----------|--------------|
| 10 | 162 | 4 | 5-10 min |
| 50 | 162 | 4 | 20-30 min |
| 100 | 162 | 4 | 40-60 min |
| 1940 | 162 | 4 | 10-15 hours |
| 1940 | 162 | 8 | 5-8 hours |

**Tip**: Start with small dataset to verify everything works!

## 🔧 Troubleshooting

### Issue: "ModuleNotFoundError"
**Solution**: Install requirements
```bash
pip install -r requirements.txt
```

### Issue: "No valid data files found"
**Solution**: Check config.json `data_path` points to correct folder

### Issue: Very slow execution
**Solution**: 
- Increase `max_workers` in config.json
- Test with fewer stocks first
- Close other applications

### Issue: Memory error
**Solution**: 
- Reduce `max_workers` to 2
- Process in batches (split v1 folder)

## 📚 Next Steps

1. **Read Full Documentation**: `BACKTEST_README.md`
2. **Customize Indicators**: Edit `backtest_engine.py`
3. **Adjust Risk Parameters**: Modify `config.json`
4. **Add New Patterns**: Extend `CandlestickPatterns` class

## 🎓 Learning Resources

### Understanding the Code:

- `CandlestickPatterns`: Pattern detection logic
- `IndicatorLibrary`: All 162 indicators
- `RiskManager`: Position sizing & risk management
- `BacktestEngine`: Core backtesting loop
- `DataValidator`: Data validation & preprocessing
- `ReportGenerator`: Excel & chart generation

### Key Concepts:

1. **Look-Ahead Bias Prevention**: Signals at bar i, entry at bar i+1
2. **Position Sizing**: Risk-based, not fixed quantity
3. **R:R Ratio**: 1:2 means risk ₹1 to make ₹2
4. **ATR-Based Stops**: Dynamic stops based on volatility
5. **Vectorized Indicators**: Fast calculation using pandas

## ⚠️ Important Notes

1. **Data Quality**: Always check `file_report` sheet first
2. **Minimum Trades**: Ignore results with < 10 trades
3. **Overfitting**: Don't over-optimize parameters
4. **Slippage**: Real trading has costs (included in backtest)
5. **Paper Trade First**: Test strategies before live trading

## 💡 Pro Tips

1. **Filter Results**: Focus on strategies with:
   - Win Rate > 50%
   - Profit Factor > 1.5
   - Total Trades > 20
   - Max Drawdown < 20%

2. **Combine Strategies**: Use multiple uncorrelated indicators

3. **Stock Selection**: Some indicators work better on:
   - Trending stocks → Trend indicators
   - Ranging stocks → Oscillators
   - Volatile stocks → Volatility indicators

4. **Time Diversification**: Test on different time periods

5. **Walk-Forward Analysis**: Split data into train/test sets

## 📞 Support

- Check `backtest.log` for detailed error messages
- Review code comments in `backtest_engine.py`
- Read comprehensive docs in `BACKTEST_README.md`

---

**Ready to start? Run:**
```bash
python run_backtest.py
```

**Good luck with your backtesting! 📈🚀**
