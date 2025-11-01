"""
Data Validation and CSV Scanner Module
Validates OHLCV data files and generates file reports
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataValidator:
    """Validates and prepares CSV files for backtesting"""
    
    def __init__(self, config: dict):
        self.config = config
        self.data_path = Path(config['data']['data_path'])
        self.required_columns = config['data']['required_columns']
        self.min_rows = config['data']['min_rows']
        self.timeframe = config['data']['timeframe']
        
    def scan_directory(self) -> List[Path]:
        """Scan directory for CSV files"""
        logger.info(f"Scanning directory: {self.data_path}")
        
        if not self.data_path.exists():
            raise FileNotFoundError(f"Data path does not exist: {self.data_path}")
        
        csv_files = list(self.data_path.glob("*.csv"))
        logger.info(f"Found {len(csv_files)} CSV files")
        
        return csv_files
    
    def validate_file(self, filepath: Path) -> Dict:
        """
        Validate a single CSV file
        
        Returns:
            Dict with validation results
        """
        result = {
            'filename': filepath.name,
            'filepath': str(filepath),
            'status': 'OK',
            'reason': '',
            'rows': 0,
            'date_range_start': None,
            'date_range_end': None,
            'missing_intervals': 0,
            'columns_found': [],
            'symbol': filepath.stem.replace('.NS', '').replace('.BO', '')
        }
        
        try:
            # Try to read the file
            df = pd.read_csv(filepath)
            
            if df.empty:
                result['status'] = 'SKIPPED'
                result['reason'] = 'Empty file'
                return result
            
            result['rows'] = len(df)
            result['columns_found'] = list(df.columns)
            
            # Check for required columns (flexible - Date or Datetime)
            date_col = None
            for col in ['Date', 'Datetime', 'date', 'datetime', 'DateTime']:
                if col in df.columns:
                    date_col = col
                    break
            
            if date_col is None:
                result['status'] = 'SKIPPED'
                result['reason'] = 'No Date/Datetime column found'
                return result
            
            # Check for OHLCV columns (case-insensitive)
            required_ohlcv = ['Open', 'High', 'Low', 'Close', 'Volume']
            df_cols_lower = {col.lower(): col for col in df.columns}
            
            missing_cols = []
            for req_col in required_ohlcv:
                if req_col.lower() not in df_cols_lower:
                    missing_cols.append(req_col)
            
            if missing_cols:
                result['status'] = 'SKIPPED'
                result['reason'] = f'Missing columns: {", ".join(missing_cols)}'
                return result
            
            # Normalize column names
            col_mapping = {}
            for req_col in required_ohlcv:
                actual_col = df_cols_lower.get(req_col.lower())
                if actual_col and actual_col != req_col:
                    col_mapping[actual_col] = req_col
            
            if col_mapping:
                df = df.rename(columns=col_mapping)
            
            # Parse datetime
            try:
                df[date_col] = pd.to_datetime(df[date_col])
                # Remove timezone if present
                if df[date_col].dt.tz is not None:
                    df[date_col] = df[date_col].dt.tz_localize(None)
                
                df = df.sort_values(date_col)
                
                result['date_range_start'] = df[date_col].iloc[0].strftime('%Y-%m-%d')
                result['date_range_end'] = df[date_col].iloc[-1].strftime('%Y-%m-%d')
                
            except Exception as e:
                result['status'] = 'SKIPPED'
                result['reason'] = f'Date parsing error: {str(e)}'
                return result
            
            # Check minimum rows
            if len(df) < self.min_rows:
                result['status'] = 'SKIPPED'
                result['reason'] = f'Insufficient data: {len(df)} rows < {self.min_rows} required'
                return result
            
            # Check for missing data in OHLCV
            null_counts = df[required_ohlcv].isnull().sum()
            if null_counts.sum() > len(df) * 0.1:  # More than 10% missing
                result['status'] = 'WARNING'
                result['reason'] = f'High missing data: {null_counts.to_dict()}'
            
            # Check for data quality issues
            if (df['High'] < df['Low']).any():
                result['status'] = 'SKIPPED'
                result['reason'] = 'Data integrity error: High < Low'
                return result
            
            if (df['Close'] > df['High']).any() or (df['Close'] < df['Low']).any():
                result['status'] = 'SKIPPED'
                result['reason'] = 'Data integrity error: Close outside High-Low range'
                return result
            
            if (df['Open'] > df['High']).any() or (df['Open'] < df['Low']).any():
                result['status'] = 'SKIPPED'
                result['reason'] = 'Data integrity error: Open outside High-Low range'
                return result
            
            # Check for zero or negative prices
            if (df[['Open', 'High', 'Low', 'Close']] <= 0).any().any():
                result['status'] = 'SKIPPED'
                result['reason'] = 'Data error: Zero or negative prices found'
                return result
            
            # Estimate missing intervals (simple check)
            time_diffs = df[date_col].diff()
            if len(time_diffs) > 1:
                median_diff = time_diffs.median()
                large_gaps = (time_diffs > median_diff * 3).sum()
                result['missing_intervals'] = int(large_gaps)
            
        except Exception as e:
            result['status'] = 'ERROR'
            result['reason'] = f'Exception: {str(e)[:100]}'
            logger.error(f"Error validating {filepath.name}: {e}")
        
        return result
    
    def validate_all_files(self) -> Tuple[List[Dict], pd.DataFrame]:
        """
        Validate all CSV files in directory
        
        Returns:
            Tuple of (results_list, results_dataframe)
        """
        csv_files = self.scan_directory()
        results = []
        
        logger.info("Validating files...")
        for i, filepath in enumerate(csv_files, 1):
            if i % 100 == 0:
                logger.info(f"Validated {i}/{len(csv_files)} files...")
            
            result = self.validate_file(filepath)
            results.append(result)
        
        results_df = pd.DataFrame(results)
        
        # Summary statistics
        total = len(results_df)
        ok = len(results_df[results_df['status'] == 'OK'])
        warning = len(results_df[results_df['status'] == 'WARNING'])
        skipped = len(results_df[results_df['status'] == 'SKIPPED'])
        error = len(results_df[results_df['status'] == 'ERROR'])
        
        logger.info(f"\n{'='*60}")
        logger.info(f"VALIDATION SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"Total files: {total}")
        logger.info(f"OK: {ok} ({ok/total*100:.1f}%)")
        logger.info(f"WARNING: {warning} ({warning/total*100:.1f}%)")
        logger.info(f"SKIPPED: {skipped} ({skipped/total*100:.1f}%)")
        logger.info(f"ERROR: {error} ({error/total*100:.1f}%)")
        logger.info(f"{'='*60}\n")
        
        return results, results_df
    
    def load_validated_file(self, filepath: Path) -> pd.DataFrame:
        """
        Load and prepare a validated CSV file for backtesting
        
        Returns:
            DataFrame with normalized columns and datetime index
        """
        df = pd.read_csv(filepath)
        
        # Find date column
        date_col = None
        for col in ['Date', 'Datetime', 'date', 'datetime', 'DateTime']:
            if col in df.columns:
                date_col = col
                break
        
        # Normalize column names (case-insensitive)
        df_cols_lower = {col.lower(): col for col in df.columns}
        col_mapping = {}
        
        for req_col in ['Open', 'High', 'Low', 'Close', 'Volume']:
            actual_col = df_cols_lower.get(req_col.lower())
            if actual_col and actual_col != req_col:
                col_mapping[actual_col] = req_col
        
        if col_mapping:
            df = df.rename(columns=col_mapping)
        
        # Parse and set datetime index
        df[date_col] = pd.to_datetime(df[date_col])
        if df[date_col].dt.tz is not None:
            df[date_col] = df[date_col].dt.tz_localize(None)
        
        df = df.sort_values(date_col)
        df = df.set_index(date_col)
        
        # Ensure numeric types
        for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Forward fill missing values (limited)
        df = df.fillna(method='ffill', limit=3)
        
        # Drop rows with remaining NaN in OHLCV
        df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume'])
        
        # Add symbol column if not present
        if 'Symbol' not in df.columns:
            symbol = filepath.stem.replace('.NS', '').replace('.BO', '')
            df['Symbol'] = symbol
        
        return df
    
    def save_file_report(self, results_df: pd.DataFrame, output_path: Path):
        """Save file validation report to CSV"""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        results_df.to_csv(output_path, index=False)
        logger.info(f"File report saved to: {output_path}")


def main():
    """Test the data validator"""
    import json
    
    with open('d:/indicators/config.json', 'r') as f:
        config = json.load(f)
    
    validator = DataValidator(config)
    results, results_df = validator.validate_all_files()
    
    # Save report
    output_path = Path(config['data']['output_path']) / 'file_report.csv'
    validator.save_file_report(results_df, output_path)
    
    # Show sample of OK files
    ok_files = results_df[results_df['status'] == 'OK']
    print(f"\nSample of OK files ({len(ok_files)} total):")
    print(ok_files.head(10)[['filename', 'rows', 'date_range_start', 'date_range_end']])


if __name__ == '__main__':
    main()
