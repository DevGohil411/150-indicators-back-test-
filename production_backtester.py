"""
Production-Ready Backtesting System
Main orchestrator for running backtests across all stocks and indicators
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
import logging
from tqdm import tqdm
import multiprocessing as mp
from functools import partial
import warnings
warnings.filterwarnings('ignore')

# Setup logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backtest.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Import custom modules
from data_validator import DataValidator
try:
    from indicator_engine_basic import IndicatorEngine
    logger.info("Using basic indicator engine (no TA-Lib required)")
except ImportError:
    try:
        from indicator_engine_simple import IndicatorEngine
        logger.info("Using simplified indicator engine")
    except ImportError:
        from indicator_engine import IndicatorEngine
        logger.info("Using full indicator engine")
from backtest_engine import BacktestEngine


class ProductionBacktester:
    """Main orchestrator for production backtesting"""
    
    def __init__(self, config_path: str = 'd:/indicators/config.json'):
        """Initialize the backtester with configuration"""
        logger.info("="*80)
        logger.info("PRODUCTION BACKTESTING SYSTEM")
        logger.info("="*80)
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        logger.info(f"Configuration loaded from: {config_path}")
        
        # Initialize components
        self.validator = DataValidator(self.config)
        self.indicator_engine = IndicatorEngine(self.config)
        self.backtest_engine = BacktestEngine(self.config)
        
        # Setup output directory
        self.output_path = Path(self.config['data']['output_path'])
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # Create timestamp for this run
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.run_output_path = self.output_path / f'run_{self.timestamp}'
        self.run_output_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Output directory: {self.run_output_path}")
        
        # Save configuration used for this run
        config_save_path = self.run_output_path / 'config_used.json'
        with open(config_save_path, 'w') as f:
            json.dump(self.config, f, indent=2)
        logger.info(f"Configuration saved to: {config_save_path}")
        
        # Get indicator list
        self.indicators_to_test = self._build_indicator_list()
        logger.info(f"Total indicators to test: {len(self.indicators_to_test)}")
        
    def _build_indicator_list(self) -> List[Tuple[str, dict]]:
        """Build list of (indicator_name, indicator_config) tuples"""
        indicators = []
        
        for category, ind_list in self.config['indicators'].items():
            for ind_config in ind_list:
                indicator_name = ind_config['name']
                
                # For indicators with parameters, create specific column names
                if category == 'volume':
                    if indicator_name == 'MFI':
                        indicators.append(('MFI_14', ind_config))
                    elif indicator_name == 'CMF':
                        indicators.append(('CMF_20', ind_config))
                    elif indicator_name == 'FI':
                        indicators.append(('FI_EMA_13', ind_config))
                    elif indicator_name == 'EMV':
                        indicators.append(('EMV_SMA_14', ind_config))
                    elif indicator_name == 'ADOSC':
                        indicators.append(('ADOSC_3_10', ind_config))
                    else:
                        indicators.append((indicator_name, ind_config))
                
                elif category == 'volatility':
                    if indicator_name == 'ATR':
                        indicators.append(('ATR_14', ind_config))
                    elif indicator_name == 'NATR':
                        indicators.append(('NATR_14', ind_config))
                    elif indicator_name == 'BB':
                        indicators.append(('BB_Lower_20_2.0', ind_config))
                    elif indicator_name == 'KC':
                        indicators.append(('KC_Lower_20_2.0', ind_config))
                    elif indicator_name == 'DC':
                        indicators.append(('DC_Lower_20', ind_config))
                    elif indicator_name == 'UI':
                        indicators.append(('UI_14', ind_config))
                    else:
                        indicators.append((indicator_name, ind_config))
                
                elif category == 'trend':
                    if indicator_name == 'SMA':
                        indicators.append(('SMA_50', ind_config))
                    elif indicator_name == 'EMA':
                        indicators.append(('EMA_50', ind_config))
                    elif indicator_name == 'WMA':
                        indicators.append(('WMA_20', ind_config))
                    elif indicator_name == 'MACD':
                        indicators.append(('MACD_12_26', ind_config))
                    elif indicator_name == 'ADX':
                        indicators.append(('ADX_14', ind_config))
                    elif indicator_name == 'VI':
                        indicators.append(('VI_PLUS_14', ind_config))
                    elif indicator_name == 'TRIX':
                        indicators.append(('TRIX_15', ind_config))
                    elif indicator_name == 'MI':
                        indicators.append(('MassIndex_25', ind_config))
                    elif indicator_name == 'CCI':
                        indicators.append(('CCI_20', ind_config))
                    elif indicator_name == 'DPO':
                        indicators.append(('DPO_20', ind_config))
                    elif indicator_name == 'AROON':
                        indicators.append(('AROON_UP_25', ind_config))
                    elif indicator_name == 'KAMA':
                        indicators.append(('KAMA_20', ind_config))
                    elif indicator_name == 'T3':
                        indicators.append(('T3_5', ind_config))
                    elif indicator_name == 'TRIMA':
                        indicators.append(('TRIMA_50', ind_config))
                    elif indicator_name == 'ADXR':
                        indicators.append(('ADXR_14', ind_config))
                    elif indicator_name == 'PLUS_DI':
                        indicators.append(('PLUS_DI_14', ind_config))
                    elif indicator_name == 'MINUS_DI':
                        indicators.append(('MINUS_DI_14', ind_config))
                    elif indicator_name == 'PLUS_DM':
                        indicators.append(('PLUS_DM_14', ind_config))
                    elif indicator_name == 'MINUS_DM':
                        indicators.append(('MINUS_DM_14', ind_config))
                    elif indicator_name == 'DX':
                        indicators.append(('DX_14', ind_config))
                    elif indicator_name == 'ICHIMOKU':
                        indicators.append(('ICH_Tenkan', ind_config))
                    else:
                        indicators.append((indicator_name, ind_config))
                
                elif category == 'momentum':
                    if indicator_name == 'RSI':
                        indicators.append(('RSI_14', ind_config))
                    elif indicator_name == 'SRSI':
                        indicators.append(('SRSI_K_14_3', ind_config))
                    elif indicator_name == 'TSI':
                        indicators.append(('TSI_25_13', ind_config))
                    elif indicator_name == 'UO':
                        indicators.append(('UO_7_14_28', ind_config))
                    elif indicator_name == 'STOCH':
                        indicators.append(('STOCH_K_14', ind_config))
                    elif indicator_name == 'WR':
                        indicators.append(('WR_14', ind_config))
                    elif indicator_name == 'AO':
                        indicators.append(('AO_5_34', ind_config))
                    elif indicator_name == 'ROC':
                        indicators.append(('ROC_12', ind_config))
                    elif indicator_name == 'PPO':
                        indicators.append(('PPO_12_26', ind_config))
                    elif indicator_name == 'PVO':
                        indicators.append(('PVO_12_26', ind_config))
                    elif indicator_name == 'APO':
                        indicators.append(('APO_12_26', ind_config))
                    elif indicator_name == 'AROONOSC':
                        indicators.append(('AROONOSC_25', ind_config))
                    elif indicator_name == 'CMO':
                        indicators.append(('CMO_14', ind_config))
                    elif indicator_name == 'MOM':
                        indicators.append(('MOM_10', ind_config))
                    elif indicator_name == 'ROCP':
                        indicators.append(('ROCP_10', ind_config))
                    elif indicator_name == 'ROCR':
                        indicators.append(('ROCR_10', ind_config))
                    elif indicator_name == 'ROCR100':
                        indicators.append(('ROCR100_10', ind_config))
                    elif indicator_name == 'STOCHF':
                        indicators.append(('STOCHF_K_14', ind_config))
                    else:
                        indicators.append((indicator_name, ind_config))
                
                elif category == 'overlap':
                    if indicator_name == 'DEMA':
                        indicators.append(('DEMA_14', ind_config))
                    elif indicator_name == 'TEMA':
                        indicators.append(('TEMA_14', ind_config))
                    elif indicator_name == 'MIDPOINT':
                        indicators.append(('MIDPOINT_14', ind_config))
                    elif indicator_name == 'MIDPRICE':
                        indicators.append(('MIDPRICE_14', ind_config))
                
                elif category == 'statistics':
                    if indicator_name == 'BETA':
                        indicators.append(('BETA_5', ind_config))
                    elif indicator_name == 'CORREL':
                        indicators.append(('CORREL_30', ind_config))
                    elif indicator_name == 'LINEARREG':
                        indicators.append(('LINEARREG_14', ind_config))
                    elif indicator_name == 'LINEARREG_ANGLE':
                        indicators.append(('LINEARREG_ANGLE_14', ind_config))
                    elif indicator_name == 'LINEARREG_INTERCEPT':
                        indicators.append(('LINEARREG_INTERCEPT_14', ind_config))
                    elif indicator_name == 'LINEARREG_SLOPE':
                        indicators.append(('LINEARREG_SLOPE_14', ind_config))
                    elif indicator_name == 'STDDEV':
                        indicators.append(('STDDEV_5', ind_config))
                    elif indicator_name == 'TSF':
                        indicators.append(('TSF_14', ind_config))
                    elif indicator_name == 'VAR':
                        indicators.append(('VAR_5', ind_config))
                
                else:  # patterns, cycle, price_transform
                    indicators.append((indicator_name, ind_config))
        
        return indicators
    
    def validate_data(self) -> pd.DataFrame:
        """Validate all CSV files and return report"""
        logger.info("\n" + "="*80)
        logger.info("STEP 1: DATA VALIDATION")
        logger.info("="*80)
        
        results, results_df = self.validator.validate_all_files()
        
        # Save file report
        report_path = self.run_output_path / 'file_report.csv'
        self.validator.save_file_report(results_df, report_path)
        
        # Get OK files
        ok_files = results_df[results_df['status'] == 'OK']
        logger.info(f"\nFiles ready for backtesting: {len(ok_files)}")
        
        return ok_files
    
    def process_single_stock(self, file_info: dict) -> List[Dict]:
        """Process a single stock file - calculate indicators and run backtests"""
        filepath = Path(file_info['filepath'])
        symbol = file_info['symbol']
        
        results = []
        
        try:
            # Load data
            df = self.validator.load_validated_file(filepath)
            
            if len(df) < self.config['data']['min_rows']:
                return results
            
            # Calculate all indicators
            df = self.indicator_engine.calculate_all_indicators(df)
            
            # Run backtest for each indicator
            for indicator_name, indicator_config in self.indicators_to_test:
                try:
                    result = self.backtest_engine.run_backtest(
                        df, indicator_name, indicator_config, symbol
                    )
                    results.append(result)
                except Exception as e:
                    logger.debug(f"Error backtesting {symbol} - {indicator_name}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error processing {symbol}: {e}")
        
        return results
    
    def run_backtests(self, ok_files: pd.DataFrame) -> pd.DataFrame:
        """Run backtests for all stocks and indicators"""
        logger.info("\n" + "="*80)
        logger.info("STEP 2: RUNNING BACKTESTS")
        logger.info("="*80)
        logger.info(f"Stocks to process: {len(ok_files)}")
        logger.info(f"Indicators per stock: {len(self.indicators_to_test)}")
        logger.info(f"Total backtests: {len(ok_files) * len(self.indicators_to_test)}")
        
        # Convert ok_files to list of dicts
        file_list = ok_files.to_dict('records')
        
        all_results = []
        
        if self.config['execution']['multiprocessing_enabled']:
            # Multiprocessing
            max_workers = self.config['execution']['max_workers']
            logger.info(f"Using multiprocessing with {max_workers} workers")
            
            with mp.Pool(processes=max_workers) as pool:
                # Process with progress bar
                for stock_results in tqdm(
                    pool.imap(self.process_single_stock, file_list),
                    total=len(file_list),
                    desc="Processing stocks"
                ):
                    all_results.extend(stock_results)
        
        else:
            # Single process with progress bar
            logger.info("Using single process")
            for file_info in tqdm(file_list, desc="Processing stocks"):
                stock_results = self.process_single_stock(file_info)
                all_results.extend(stock_results)
        
        logger.info(f"\nTotal backtest results: {len(all_results)}")
        
        # Convert to DataFrame
        results_df = pd.DataFrame(all_results)
        
        return results_df
    
    def save_results(self, results_df: pd.DataFrame):
        """Save results to Excel with multiple sheets and generate charts"""
        logger.info("\n" + "="*80)
        logger.info("STEP 3: SAVING RESULTS")
        logger.info("="*80)
        
        if len(results_df) == 0:
            logger.warning("No results to save!")
            return
        
        # Create Excel writer
        excel_path = self.run_output_path / f'results_{self.timestamp}.xlsx'
        writer = pd.ExcelWriter(excel_path, engine='xlsxwriter')
        
        # Sheet 1: Master results
        master_df = results_df.sort_values('Net P&L (₹)', ascending=False)
        master_df.to_excel(writer, sheet_name='master', index=False)
        logger.info(f"✓ Master sheet: {len(master_df)} rows")
        
        # Sheet 2-N: By category
        for category in results_df['Category'].unique():
            category_df = results_df[results_df['Category'] == category].sort_values('Net P&L (₹)', ascending=False)
            sheet_name = f'by_{category}'[:31]  # Excel sheet name limit
            category_df.to_excel(writer, sheet_name=sheet_name, index=False)
            logger.info(f"✓ {sheet_name} sheet: {len(category_df)} rows")
        
        # Sheet: Top overall by Net P&L
        top_pnl = master_df.head(50)
        top_pnl.to_excel(writer, sheet_name='top_50_pnl', index=False)
        logger.info(f"✓ Top 50 by P&L sheet")
        
        # Sheet: Top by Profit Factor
        top_pf = master_df[master_df['Total Trades'] >= 10].nlargest(50, 'Profit Factor')
        top_pf.to_excel(writer, sheet_name='top_50_profit_factor', index=False)
        logger.info(f"✓ Top 50 by Profit Factor sheet")
        
        # Sheet: Top by Win Rate
        top_wr = master_df[master_df['Total Trades'] >= 10].nlargest(50, 'Win Rate (%)')
        top_wr.to_excel(writer, sheet_name='top_50_win_rate', index=False)
        logger.info(f"✓ Top 50 by Win Rate sheet")
        
        # Sheet: Top by Sharpe Ratio
        top_sharpe = master_df[master_df['Total Trades'] >= 10].nlargest(50, 'Sharpe Ratio')
        top_sharpe.to_excel(writer, sheet_name='top_50_sharpe', index=False)
        logger.info(f"✓ Top 50 by Sharpe Ratio sheet")
        
        # Save and close
        writer.close()
        logger.info(f"\n✓ Excel file saved: {excel_path}")
        
        # Generate charts
        self._generate_charts(results_df)
    
    def _generate_charts(self, results_df: pd.DataFrame):
        """Generate PNG charts"""
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        charts_path = self.run_output_path / 'charts'
        charts_path.mkdir(exist_ok=True)
        
        logger.info("\nGenerating charts...")
        
        # Filter for meaningful results
        valid_df = results_df[results_df['Total Trades'] >= 5].copy()
        
        if len(valid_df) == 0:
            logger.warning("Not enough data for charts")
            return
        
        # Chart 1: Top 10 by Win Rate
        plt.figure(figsize=(12, 8))
        top10_wr = valid_df.nlargest(10, 'Win Rate (%)')
        plt.barh(range(len(top10_wr)), top10_wr['Win Rate (%)'], color='steelblue')
        plt.yticks(range(len(top10_wr)), 
                  [f"{row['Symbol'][:10]}-{row['Indicator'][:15]}" for _, row in top10_wr.iterrows()],
                  fontsize=9)
        plt.xlabel('Win Rate (%)')
        plt.title('Top 10 Strategies by Win Rate', fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        plt.tight_layout()
        plt.savefig(charts_path / 'top10_win_rate.png', dpi=300, bbox_inches='tight')
        plt.close()
        logger.info("✓ Top 10 Win Rate chart")
        
        # Chart 2: Top 10 by Profit Factor
        plt.figure(figsize=(12, 8))
        top10_pf = valid_df[valid_df['Profit Factor'] < 100].nlargest(10, 'Profit Factor')
        plt.barh(range(len(top10_pf)), top10_pf['Profit Factor'], color='green')
        plt.yticks(range(len(top10_pf)), 
                  [f"{row['Symbol'][:10]}-{row['Indicator'][:15]}" for _, row in top10_pf.iterrows()],
                  fontsize=9)
        plt.xlabel('Profit Factor')
        plt.title('Top 10 Strategies by Profit Factor', fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        plt.tight_layout()
        plt.savefig(charts_path / 'top10_profit_factor.png', dpi=300, bbox_inches='tight')
        plt.close()
        logger.info("✓ Top 10 Profit Factor chart")
        
        # Chart 3: Category-wise performance
        plt.figure(figsize=(14, 8))
        category_stats = valid_df.groupby('Category')['Net P&L (₹)'].agg(['mean', 'median', 'sum'])
        category_stats = category_stats.sort_values('mean', ascending=False)
        
        x = range(len(category_stats))
        plt.bar(x, category_stats['mean'], alpha=0.7, label='Mean P&L')
        plt.xticks(x, category_stats.index, rotation=45, ha='right')
        plt.ylabel('Average Net P&L (₹)')
        plt.title('Average Performance by Indicator Category', fontweight='bold')
        plt.legend()
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        plt.savefig(charts_path / 'category_performance.png', dpi=300, bbox_inches='tight')
        plt.close()
        logger.info("✓ Category performance chart")
        
        # Chart 4: Win Rate distribution
        plt.figure(figsize=(10, 6))
        plt.hist(valid_df['Win Rate (%)'], bins=30, color='skyblue', edgecolor='black')
        plt.xlabel('Win Rate (%)')
        plt.ylabel('Frequency')
        plt.title('Distribution of Win Rates', fontweight='bold')
        plt.axvline(valid_df['Win Rate (%)'].median(), color='red', linestyle='--', 
                   label=f"Median: {valid_df['Win Rate (%)'].median():.1f}%")
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()
        plt.savefig(charts_path / 'win_rate_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        logger.info("✓ Win Rate distribution chart")
        
        logger.info(f"\n✓ All charts saved to: {charts_path}")
    
    def print_summary(self, results_df: pd.DataFrame):
        """Print comprehensive summary"""
        logger.info("\n" + "="*80)
        logger.info("BACKTEST SUMMARY")
        logger.info("="*80)
        
        if len(results_df) == 0:
            logger.info("No results to summarize")
            return
        
        valid_df = results_df[results_df['Total Trades'] > 0]
        
        logger.info(f"\nTotal Results: {len(results_df)}")
        logger.info(f"Strategies with Trades: {len(valid_df)}")
        logger.info(f"Strategies without Trades: {len(results_df) - len(valid_df)}")
        
        if len(valid_df) > 0:
            logger.info(f"\nTotal Trades Executed: {valid_df['Total Trades'].sum()}")
            logger.info(f"Total TP Hits: {valid_df['TP Hits'].sum()}")
            logger.info(f"Total SL Hits: {valid_df['SL Hits'].sum()}")
            
            profitable = len(valid_df[valid_df['Net P&L (₹)'] > 0])
            logger.info(f"\nProfitable Strategies: {profitable} ({profitable/len(valid_df)*100:.1f}%)")
            logger.info(f"Loss-Making Strategies: {len(valid_df) - profitable}")
            
            logger.info(f"\nAverage Win Rate: {valid_df['Win Rate (%)'].mean():.2f}%")
            logger.info(f"Average Profit Factor: {valid_df['Profit Factor'].mean():.2f}")
            logger.info(f"Average Sharpe Ratio: {valid_df['Sharpe Ratio'].mean():.2f}")
            
            logger.info(f"\nBest Strategy:")
            best = valid_df.nlargest(1, 'Net P&L (₹)').iloc[0]
            logger.info(f"  {best['Symbol']} - {best['Indicator']}")
            logger.info(f"  Net P&L: ₹{best['Net P&L (₹)']:,.2f} ({best['Net P&L (%)']:.2f}%)")
            logger.info(f"  Win Rate: {best['Win Rate (%)']:.2f}%")
            logger.info(f"  Profit Factor: {best['Profit Factor']:.2f}")
        
        logger.info("\n" + "="*80)
    
    def run(self):
        """Main execution flow"""
        start_time = datetime.now()
        logger.info(f"\nBacktest started at: {start_time}")
        
        try:
            # Step 1: Validate data
            ok_files = self.validate_data()
            
            if len(ok_files) == 0:
                logger.error("No valid files found. Exiting.")
                return
            
            # Step 2: Run backtests
            results_df = self.run_backtests(ok_files)
            
            # Step 3: Save results
            self.save_results(results_df)
            
            # Step 4: Print summary
            self.print_summary(results_df)
            
            end_time = datetime.now()
            duration = end_time - start_time
            logger.info(f"\nBacktest completed at: {end_time}")
            logger.info(f"Total duration: {duration}")
            logger.info(f"\nAll results saved to: {self.run_output_path}")
            
        except Exception as e:
            logger.error(f"Fatal error: {e}", exc_info=True)
            raise


def main():
    """Entry point"""
    backtester = ProductionBacktester()
    backtester.run()


if __name__ == '__main__':
    main()
