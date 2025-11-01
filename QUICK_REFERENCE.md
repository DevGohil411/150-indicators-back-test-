# Quick Reference Guide

## 🚀 Getting Started (3 Steps)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Verify Setup
```bash
python quick_start.py
```

### 3. Run Backtest
```bash
python production_backtester.py
```

**OR** on Windows, just double-click: `run_backtest.bat`

---

## 📁 File Structure

```
d:\indicators\
├── config.json                      # Main configuration
├── production_backtester.py         # Main script (RUN THIS)
├── data_validator.py                # Data validation module
├── indicator_engine.py              # Indicator calculations
├── backtest_engine.py               # Backtesting logic
├── quick_start.py                   # Setup verification
├── test_single_stock.py             # Single stock test
├── run_backtest.bat                 # Windows launcher
├── requirements.txt                 # Python packages
├── README_PRODUCTION.md             # Full documentation
├── QUICK_REFERENCE.md               # This file
├── NSE-stock-market-historical-data-main/  # Your data folder
│   └── v1/*.csv                     # Stock CSV files
└── results/                         # Output folder (auto-created)
    └── run_YYYYMMDD_HHMMSS/
        ├── results_*.xlsx           # Main results
        ├── file_report.csv          # Data validation
        ├── config_used.json         # Config snapshot
        ├── charts/*.png             # Visualizations
        └── backtest.log             # Execution log
```

---

## ⚙️ Configuration Cheat Sheet

Edit `config.json`:

### Change Data Path
```json
"data_path": "d:/indicators/NSE-stock-market-historical-data-main/v1"
```

### Adjust Risk (Conservative → Aggressive)
```json
"risk_per_trade_pct": 0.5,    // Conservative
"risk_per_trade_pct": 1.0,    // Moderate (default)
"risk_per_trade_pct": 2.0,    // Aggressive
```

### Change Risk-Reward Ratio
```json
"risk_reward_ratio": 1.5,     // 1:1.5
"risk_reward_ratio": 2.0,     // 1:2 (default)
"risk_reward_ratio": 3.0,     // 1:3
```

### Adjust Performance
```json
"max_workers": 2,             // Slower, less memory
"max_workers": 4,             // Balanced (default)
"max_workers": 8,             // Faster, more memory
```

---

## 📊 Understanding Results

### Excel Sheets

| Sheet Name | Description |
|------------|-------------|
| `master` | All results sorted by Net P&L |
| `by_volume` | Volume indicator results |
| `by_trend` | Trend indicator results |
| `by_momentum` | Momentum indicator results |
| `by_pattern` | Candlestick pattern results |
| `top_50_pnl` | Top 50 by profit |
| `top_50_profit_factor` | Top 50 by efficiency |
| `top_50_win_rate` | Top 50 by win rate |
| `top_50_sharpe` | Top 50 by risk-adjusted return |

### Key Metrics

| Metric | Good Value | Meaning |
|--------|------------|---------|
| **Win Rate** | >50% | Percentage of winning trades |
| **Profit Factor** | >1.5 | Gross profit ÷ Gross loss |
| **Sharpe Ratio** | >1.0 | Risk-adjusted return |
| **Max Drawdown** | <20% | Largest decline from peak |
| **Net P&L (%)** | >10% | Total return percentage |

### Finding Best Strategies

1. Open `top_50_pnl` sheet
2. Filter:
   - Total Trades > 10
   - Win Rate > 50%
   - Profit Factor > 1.5
3. Sort by Net P&L (₹)

---

## 🎯 162 Indicators Tested

### Volume (11)
MFI, OBV, CMF, ADI, AD, FI, EMV, VPT, NVI, VWAP, ADOSC

### Volatility (7)
ATR, NATR, TRANGE, BB, KC, DC, UI

### Trend (29)
SMA, EMA, WMA, MACD, ADX, ADXR, +DI, -DI, +DM, -DM, DX, VI, TRIX, MI, CCI, DPO, KST, Ichimoku, PSAR, SAREXT, Aroon, KAMA, MAMA, MAVP, T3, TRIMA, HT_TRENDLINE

### Momentum (21)
RSI, SRSI, TSI, UO, STOCH, STOCHF, WR, AO, ROC, ROCP, ROCR, ROCR100, PPO, PVO, APO, AROONOSC, BOP, CMO, MOM, MACDEXT, MACDFIX

### Overlap (4)
DEMA, TEMA, MIDPOINT, MIDPRICE

### Cycle (5)
HT_DCPERIOD, HT_DCPHASE, HT_PHASOR, HT_SINE, HT_TRENDMODE

### Price Transform (4)
AVGPRICE, MEDPRICE, TYPPRICE, WCLPRICE

### Statistics (9)
BETA, CORREL, LINEARREG, LINEARREG_ANGLE, LINEARREG_INTERCEPT, LINEARREG_SLOPE, STDDEV, TSF, VAR

### Candlestick Patterns (61)
All TA-Lib patterns including: Engulfing, Hammer, Shooting Star, Doji, Morning Star, Evening Star, Harami, Piercing, Dark Cloud Cover, Three White Soldiers, Three Black Crows, and 50+ more

---

## 🔧 Common Commands

### Full Backtest
```bash
python production_backtester.py
```

### Test Single Stock
```bash
python test_single_stock.py
# OR specify file:
python test_single_stock.py RELIANCE.NS.csv
```

### Verify Installation
```bash
python quick_start.py
```

### Check Python Version
```bash
python --version
```

### Install/Update Packages
```bash
pip install -r requirements.txt --upgrade
```

---

## 🐛 Troubleshooting

### Problem: "TA-Lib not found"
**Solution:**
```bash
pip install talib-binary
```

### Problem: "No valid files found"
**Solution:**
- Check `data_path` in config.json
- Ensure CSV files have: Date, Open, High, Low, Close, Volume
- Run `python quick_start.py` to diagnose

### Problem: "Memory error"
**Solution:**
- Reduce `max_workers` to 2 in config.json
- Close other applications
- Process in batches

### Problem: "Slow performance"
**Solution:**
- Enable multiprocessing in config.json
- Increase `max_workers`
- Use SSD storage

### Problem: "Excel file too large"
**Solution:**
- Results are already split by category
- Filter results (e.g., only trades > 10)

---

## 📈 Performance Tips

### Speed Optimization
1. ✅ Enable multiprocessing
2. ✅ Set `max_workers` = CPU cores
3. ✅ Use SSD for data
4. ✅ Close other apps
5. ✅ Test categories separately first

### Memory Optimization
1. ✅ Reduce `max_workers`
2. ✅ Process in batches
3. ✅ Use 64-bit Python
4. ✅ 8GB+ RAM recommended

---

## 🎓 Trading Rules Summary

### Oscillators (RSI, MFI, Stochastic)
- **Long**: Indicator < 30 (oversold)
- **Short**: Indicator > 70 (overbought)

### Moving Averages (SMA, EMA, WMA)
- **Long**: Price crosses above MA
- **Short**: Price crosses below MA

### MACD-Style (MACD, PPO, TSI)
- **Long**: Line crosses above signal
- **Short**: Line crosses below signal

### Candlestick Patterns
- **Long**: Bullish pattern (value = 100)
- **Short**: Bearish pattern (value = -100)

### All Strategies
- **Exit**: TP hit OR SL hit OR max holding period

---

## 📞 Quick Help

### Check Logs
```bash
# View last 50 lines of log
tail -n 50 backtest.log        # Linux/Mac
Get-Content backtest.log -Tail 50  # Windows PowerShell
```

### View File Report
```bash
# Open in Excel or text editor
results/run_*/file_report.csv
```

### Check Configuration
```bash
# Validate JSON syntax
python -m json.tool config.json
```

---

## 🎯 Workflow Checklist

- [ ] Install Python 3.8+
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Verify setup: `python quick_start.py`
- [ ] (Optional) Test single stock: `python test_single_stock.py`
- [ ] Review/edit `config.json`
- [ ] Run backtest: `python production_backtester.py`
- [ ] Open results Excel file
- [ ] Review charts in `charts/` folder
- [ ] Check `file_report.csv` for data issues
- [ ] Analyze top strategies
- [ ] Paper trade best strategies
- [ ] Validate in live market

---

## 📊 Expected Runtime

| Dataset Size | Runtime (4 cores) | Memory |
|--------------|-------------------|--------|
| 10 stocks | 5-10 min | 2-4 GB |
| 50 stocks | 15-30 min | 4-6 GB |
| 100 stocks | 30-60 min | 6-8 GB |
| 500 stocks | 2-3 hours | 8-12 GB |
| 1000+ stocks | 4-6 hours | 12-16 GB |

---

## ⚠️ Important Notes

1. **Backtest ≠ Future**: Past performance doesn't guarantee future results
2. **Paper Trade First**: Always validate before live trading
3. **Risk Management**: Never risk more than you can afford to lose
4. **Data Quality**: Garbage in = garbage out
5. **Overfitting**: Strategies with >90% win rate are suspicious

---

## 🎉 Quick Start Summary

```bash
# 1. Install
pip install -r requirements.txt

# 2. Verify
python quick_start.py

# 3. Run
python production_backtester.py

# 4. Results
# Open: results/run_*/results_*.xlsx
```

**That's it!** 🚀

---

## 📚 More Help

- **Full Guide**: `README_PRODUCTION.md`
- **Implementation Details**: `IMPLEMENTATION_COMPLETE.md`
- **Logs**: `backtest.log`
- **Data Report**: `results/run_*/file_report.csv`

---

**Last Updated**: 2025-01-04  
**Version**: 1.0.0  
**Status**: ✅ Production Ready
