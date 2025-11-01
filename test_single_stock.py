"""
Test Single Stock Script
Use this to test the backtesting system on a single stock before running the full batch
"""

import json
import sys
from pathlib import Path
import pandas as pd
from datetime import datetime

from data_validator import DataValidator
try:
    from indicator_engine_basic import IndicatorEngine
except ImportError:
    from indicator_engine import IndicatorEngine
from backtest_engine import BacktestEngine


def test_single_stock(stock_file: str = None):
    """Test backtesting on a single stock"""
    
    print("="*80)
    print("SINGLE STOCK BACKTEST TEST")
    print("="*80)
    
    # Load config
    with open('d:/indicators/config.json', 'r') as f:
        config = json.load(f)
    
    # Find stock file
    data_path = Path(config['data']['data_path'])
    
    if stock_file:
        test_file = data_path / stock_file
        if not test_file.exists():
            print(f"Error: File not found: {test_file}")
            return
    else:
        # Use first available CSV
        csv_files = list(data_path.glob('*.csv'))
        if not csv_files:
            print(f"Error: No CSV files found in {data_path}")
            return
        test_file = csv_files[0]
    
    print(f"\nTesting with: {test_file.name}")
    print(f"Stock symbol: {test_file.stem}")
    
    # Initialize components
    validator = DataValidator(config)
    indicator_engine = IndicatorEngine(config)
    backtest_engine = BacktestEngine(config)
    
    # Step 1: Validate file
    print("\n" + "-"*80)
    print("STEP 1: VALIDATING DATA")
    print("-"*80)
    
    validation_result = validator.validate_file(test_file)
    
    if validation_result['status'] != 'OK':
        print(f"❌ Validation failed: {validation_result['reason']}")
        return
    
    print(f"✓ File validated successfully")
    print(f"  - Rows: {validation_result['rows']}")
    print(f"  - Date range: {validation_result['date_range_start']} to {validation_result['date_range_end']}")
    print(f"  - Columns: {', '.join(validation_result['columns_found'][:8])}")
    
    # Step 2: Load data
    print("\n" + "-"*80)
    print("STEP 2: LOADING DATA")
    print("-"*80)
    
    df = validator.load_validated_file(test_file)
    print(f"✓ Data loaded: {len(df)} rows")
    print(f"\nFirst 3 rows:")
    print(df[['Open', 'High', 'Low', 'Close', 'Volume']].head(3))
    
    # Step 3: Calculate indicators
    print("\n" + "-"*80)
    print("STEP 3: CALCULATING INDICATORS")
    print("-"*80)
    
    df_with_indicators = indicator_engine.calculate_all_indicators(df)
    
    indicator_cols = [col for col in df_with_indicators.columns 
                     if col not in ['Open', 'High', 'Low', 'Close', 'Volume', 'Symbol']]
    
    print(f"✓ Calculated {len(indicator_cols)} indicators")
    print(f"\nSample indicators:")
    for i, ind in enumerate(indicator_cols[:10], 1):
        print(f"  {i}. {ind}")
    print(f"  ... and {len(indicator_cols) - 10} more")
    
    # Step 4: Run backtests on sample indicators
    print("\n" + "-"*80)
    print("STEP 4: RUNNING SAMPLE BACKTESTS")
    print("-"*80)
    
    # Test a few representative indicators
    test_indicators = [
        ('RSI_14', {'name': 'RSI', 'category': 'momentum', 'rule_type': 'oscillator'}),
        ('MACD_12_26', {'name': 'MACD', 'category': 'trend', 'rule_type': 'signal_crossover'}),
        ('SMA_50', {'name': 'SMA', 'category': 'trend', 'rule_type': 'ma_crossover'}),
        ('BB_Lower_20_2.0', {'name': 'BB', 'category': 'volatility', 'rule_type': 'band'}),
        ('CDLENGULFING', {'name': 'CDLENGULFING', 'category': 'pattern', 'rule_type': 'pattern'}),
    ]
    
    results = []
    symbol = test_file.stem
    
    for indicator_name, indicator_config in test_indicators:
        if indicator_name not in df_with_indicators.columns:
            print(f"⊘ {indicator_name} - Not found in dataframe")
            continue
        
        try:
            result = backtest_engine.run_backtest(
                df_with_indicators, 
                indicator_name, 
                indicator_config, 
                symbol
            )
            results.append(result)
            
            print(f"\n✓ {indicator_name} ({indicator_config['category']})")
            print(f"  Trades: {result['Total Trades']}")
            if result['Total Trades'] > 0:
                print(f"  Win Rate: {result['Win Rate (%)']}%")
                print(f"  Net P&L: ₹{result['Net P&L (₹)']:,.2f} ({result['Net P&L (%)']}%)")
                print(f"  Profit Factor: {result['Profit Factor']}")
                print(f"  Sharpe Ratio: {result['Sharpe Ratio']}")
            else:
                print(f"  No trades generated")
        
        except Exception as e:
            print(f"✗ {indicator_name} - Error: {str(e)[:50]}")
    
    # Step 5: Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    
    if results:
        results_df = pd.DataFrame(results)
        
        print(f"\nTested {len(results)} indicators on {symbol}")
        print(f"Indicators with trades: {len(results_df[results_df['Total Trades'] > 0])}")
        
        if len(results_df[results_df['Total Trades'] > 0]) > 0:
            traded = results_df[results_df['Total Trades'] > 0]
            
            print(f"\nBest performer:")
            best = traded.nlargest(1, 'Net P&L (₹)').iloc[0]
            print(f"  {best['Indicator']}")
            print(f"  Net P&L: ₹{best['Net P&L (₹)']:,.2f} ({best['Net P&L (%)']}%)")
            print(f"  Win Rate: {best['Win Rate (%)']}%")
            print(f"  Profit Factor: {best['Profit Factor']}")
            print(f"  Total Trades: {best['Total Trades']}")
            
            print(f"\nAverage metrics (for strategies with trades):")
            print(f"  Avg Win Rate: {traded['Win Rate (%)'].mean():.2f}%")
            print(f"  Avg Profit Factor: {traded['Profit Factor'].mean():.2f}")
            print(f"  Avg Net P&L: ₹{traded['Net P&L (₹)'].mean():,.2f}")
        
        # Save results
        output_path = Path('d:/indicators/results/test_single_stock')
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        csv_path = output_path / f'test_{symbol}_{timestamp}.csv'
        results_df.to_csv(csv_path, index=False)
        
        print(f"\n✓ Results saved to: {csv_path}")
    
    print("\n" + "="*80)
    print("TEST COMPLETE")
    print("="*80)
    print("\nIf this test was successful, you can run the full backtest with:")
    print("python production_backtester.py")
    print("="*80)


def main():
    """Main function"""
    if len(sys.argv) > 1:
        # Stock file specified
        stock_file = sys.argv[1]
        test_single_stock(stock_file)
    else:
        # Use first available file
        print("Usage: python test_single_stock.py [stock_file.csv]")
        print("No file specified, will use first available CSV file\n")
        test_single_stock()


if __name__ == '__main__':
    main()
