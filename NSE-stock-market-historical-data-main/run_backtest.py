"""
Quick Start Script for NSE Backtesting System
==============================================
Simple wrapper to run the backtesting system with progress tracking.
"""

import sys
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backtest.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def check_dependencies():
    """Check if all required packages are installed"""
    required_packages = [
        'pandas', 'numpy', 'pandas_ta', 'ta', 
        'matplotlib', 'seaborn', 'openpyxl', 'tqdm'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        logger.error(f"Missing required packages: {', '.join(missing)}")
        logger.error("Install with: pip install -r requirements.txt")
        return False
    
    return True

def main():
    """Run the backtesting system"""
    logger.info("=" * 80)
    logger.info("NSE Stock Market Backtesting System - Quick Start")
    logger.info("=" * 80)
    
    # Check dependencies
    logger.info("\n[Step 1/3] Checking dependencies...")
    if not check_dependencies():
        sys.exit(1)
    logger.info("✓ All dependencies installed")
    
    # Check data directory
    logger.info("\n[Step 2/3] Checking data directory...")
    data_path = Path('v1')
    if not data_path.exists():
        logger.error(f"Data directory not found: {data_path}")
        logger.error("Please ensure your CSV files are in the 'v1' folder")
        sys.exit(1)
    
    csv_files = list(data_path.glob('*.csv'))
    logger.info(f"✓ Found {len(csv_files)} CSV files in {data_path}")
    
    if len(csv_files) == 0:
        logger.error("No CSV files found in data directory")
        sys.exit(1)
    
    # Run backtesting
    logger.info("\n[Step 3/3] Starting backtesting engine...")
    logger.info("This may take several minutes depending on data size and CPU cores...")
    
    try:
        from backtest_engine import main as run_backtest
        run_backtest()
        
        logger.info("\n" + "=" * 80)
        logger.info("✓ Backtesting completed successfully!")
        logger.info("=" * 80)
        logger.info("\nResults saved in 'results/' folder:")
        logger.info("  - results_TIMESTAMP.xlsx (Excel workbook with all metrics)")
        logger.info("  - charts/ (PNG visualizations)")
        logger.info("  - file_report_TIMESTAMP.csv (Data validation report)")
        logger.info("  - config_used_TIMESTAMP.json (Configuration used)")
        logger.info("\nCheck BACKTEST_README.md for detailed documentation.")
        
    except Exception as e:
        logger.error(f"\n✗ Error during backtesting: {str(e)}")
        logger.error("Check backtest.log for detailed error information")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
