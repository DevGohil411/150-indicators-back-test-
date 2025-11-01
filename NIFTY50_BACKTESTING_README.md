# 🚀 NIFTY 50 Complete Backtesting System

## 📋 Overview
**Complete technical analysis and backtesting system** for all 50 NIFTY stocks with 15-minute timeframe data. Features 162+ technical indicators, 61 candlestick patterns, and comprehensive performance analysis.

## 🎯 Features
- ✅ **162 Technical Indicators** (Moving averages, oscillators, volume indicators, etc.)
- ✅ **61 Candlestick Patterns** (Single, double, triple patterns)
- ✅ **50 NIFTY Stocks** (Complete coverage)
- ✅ **1-Year 15-Min Data** (Comprehensive historical data)
- ✅ **Risk-Reward Analysis** (2% risk, 2% target)
- ✅ **Multi-Timeframe Support** (Extensible to other timeframes)
- ✅ **Visual Reports** (Charts and performance graphs)
- ✅ **Export to CSV** (Detailed trade logs)

## 📁 File Structure
```
d:\indicators\
├── 📊 indicators.py              # Core indicators (162 indicators)
├── 🔧 indicators_extended.py     # Extended indicators (70+ additional)
├── 🎯 backtest_indicators.py     # Backtesting engine
├── 📈 fetch_nifty50_data.py     # Data fetching script
├── 🏢 nifty50_backtest.py        # Multi-stock backtester
├── 🎛️ master_backtester.py       # Master control system
├── ⚙️ install_requirements.py    # Dependencies installer
├── 📊 backtest_complete_with_rr.py # Original single-stock system
├── 📁 data/                      # Stock data directory
│   ├── tatamotors_15m_60d.csv   # Sample single stock data
│   └── nifty50_1year_15min/     # NIFTY 50 data (auto-created)
└── 📁 output/                    # Results directory
    ├── COMPLETE_BACKTEST_WITH_RR.csv
    ├── top15_by_pnl_rr.png
    └── nifty50_backtest/        # Multi-stock results
```

## 🚀 Quick Start Guide

### Step 1: Install Dependencies
```bash
cd d:\indicators
python install_requirements.py
```

### Step 2: Fetch NIFTY 50 Data (First Time Only)
```bash
python fetch_nifty50_data.py
```
**⏱️ Time:** ~15-20 minutes (downloads ~2GB data)

### Step 3: Run Backtests

#### Option A: Single Stock (Tata Motors)
```bash
python backtest_complete_with_rr.py
```

#### Option B: All NIFTY 50 Stocks
```bash
python master_backtester.py
# Choose option 2 for multi-stock backtest
```

#### Option C: Direct NIFTY 50 Backtest
```bash
python nifty50_backtest.py
```

## 📊 What You Get

### Single Stock Results:
- **167 indicators tested** individually
- **Win rate analysis** for each indicator
- **P&L tracking** with 2% risk-reward
- **Visual charts** (top performers)
- **CSV export** with detailed trades

### Multi-Stock Results:
- **50 stocks × 167 indicators** = 8,350+ tests
- **Stock-wise performance** ranking
- **Sector analysis** (if needed)
- **Correlation studies** between stocks
- **Portfolio optimization** insights

## 🎯 Sample Results

### Top Performing Indicators (Sample):
```
🏆 TOP PERFORMERS:
1. VI_PLUS_14: ₹46,000 profit (63.9% win rate)
2. ROCP_10: ₹36,000 profit (61.0% win rate)
3. MOM_10: ₹36,000 profit (61.0% win rate)
4. WMA_20: ₹36,000 profit (61.3% win rate)
5. WMA_10: ₹34,000 profit (67.3% win rate)
```

### Top Candlestick Patterns:
```
📈 TOP CANDLESTICK PATTERNS:
1. CDLLONGLINE: ₹20,000 (55.7% win rate)
2. CDLDARKCLOUDCOVER: ₹14,000 (60% win rate)
3. CDLINNECK: ₹10,000 (58.1% win rate)
```

## ⚙️ Configuration

### Risk Management:
```python
INITIAL_CAPITAL = 100000  # ₹1 Lakh per stock
TARGET_PROFIT = 0.02      # 2% target
STOP_LOSS = 0.01          # 1% stop loss
TRANSACTION_COST = 0.001  # 0.1% per trade
```

### Data Parameters:
```python
TIMEFRAME = '15m'         # 15-minute candles
PERIOD = '1year'          # 1 year of data
STOCKS_COUNT = 50         # All NIFTY 50 stocks
```

## 🔧 Customization

### Add New Indicators:
1. Edit `indicators.py` or `indicators_extended.py`
2. Add your custom indicator function
3. Update the `add_all_indicators()` function

### Modify Risk Parameters:
1. Edit configuration variables in the backtester files
2. Adjust `TARGET_PROFIT`, `STOP_LOSS`, `INITIAL_CAPITAL`
3. Re-run backtests

### Add More Stocks:
1. Edit `NIFTY50_STOCKS` list in `fetch_nifty50_data.py`
2. Add stock symbols (Yahoo Finance format: 'SYMBOL.NS')
3. Re-run data fetcher

## 📈 Output Files

### CSV Reports:
- `COMPLETE_BACKTEST_WITH_RR.csv` - Single stock detailed results
- `nifty50_stock_summary.csv` - Multi-stock summary
- `nifty50_detailed_trades.csv` - Individual trade logs

### Visual Reports:
- `top15_by_pnl_rr.png` - Best performers by profit
- `top15_by_winrate_rr.png` - Best performers by win rate
- `pnl_distribution.png` - P&L distribution across stocks

## 🛠️ Troubleshooting

### Common Issues:

**❌ "No module named 'yfinance'"**
```bash
python install_requirements.py
```

**❌ "No data found"**
```bash
python fetch_nifty50_data.py
```

**❌ "Import errors"**
- Ensure all Python files are in the same directory
- Check file paths in the code

**❌ "Memory errors"**
- Close other applications
- Use smaller timeframes for testing

### Performance Tips:
- **RAM:** 8GB+ recommended for full NIFTY 50 backtest
- **Time:** Single stock ~5-10 min, NIFTY 50 ~30-45 min
- **Storage:** ~2GB for 1-year 15min data

## 🎓 Learning Resources

### Technical Indicators Guide:
- **Trend:** WMA, EMA, SMA, TEMA, DEMA
- **Momentum:** RSI, MACD, Stochastic, ROC
- **Volatility:** ATR, Bollinger Bands, VI+
- **Volume:** OBV, AD, ADOSC

### Candlestick Patterns:
- **Bullish:** Hammer, Morning Star, Piercing
- **Bearish:** Shooting Star, Evening Star, Dark Cloud
- **Reversal:** Doji, Harami, Engulfing

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Verify all dependencies are installed
3. Ensure data files exist in correct directories
4. Check Python path and file permissions

## 🎉 Success Metrics

**Expected Results:**
- **Win Rate:** 45-55% (normal for systematic trading)
- **Best Indicators:** 60-70% win rate
- **Total Indicators:** 167 tested
- **Data Coverage:** 100% of NIFTY 50

**Your system is now ready for professional-grade backtesting!** 🚀📈
