"""
Quick Start Script for Production Backtesting System
Run this to verify installation and do a quick test
"""

import sys
import json
from pathlib import Path

def check_dependencies():
    """Check if all required packages are installed"""
    print("="*60)
    print("CHECKING DEPENDENCIES")
    print("="*60)
    
    required = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'talib': 'TA-Lib',
        'matplotlib': 'matplotlib',
        'seaborn': 'seaborn',
        'openpyxl': 'openpyxl',
        'xlsxwriter': 'xlsxwriter',
        'tqdm': 'tqdm'
    }
    
    missing = []
    for module, name in required.items():
        try:
            __import__(module)
            print(f"✓ {name}")
        except ImportError:
            print(f"✗ {name} - NOT INSTALLED")
            missing.append(name)
    
    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print("\nInstall with:")
        print("pip install -r requirements.txt")
        return False
    else:
        print("\n✅ All dependencies installed!")
        return True

def check_config():
    """Check if config.json exists and is valid"""
    print("\n" + "="*60)
    print("CHECKING CONFIGURATION")
    print("="*60)
    
    config_path = Path('d:/indicators/config.json')
    
    if not config_path.exists():
        print(f"✗ Config file not found: {config_path}")
        return False
    
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        print(f"✓ Config file loaded: {config_path}")
        
        # Check data path
        data_path = Path(config['data']['data_path'])
        if data_path.exists():
            csv_files = list(data_path.glob('*.csv'))
            print(f"✓ Data directory exists: {data_path}")
            print(f"  Found {len(csv_files)} CSV files")
        else:
            print(f"✗ Data directory not found: {data_path}")
            print("  Please update 'data_path' in config.json")
            return False
        
        # Check output path
        output_path = Path(config['data']['output_path'])
        output_path.mkdir(parents=True, exist_ok=True)
        print(f"✓ Output directory ready: {output_path}")
        
        return True
        
    except json.JSONDecodeError as e:
        print(f"✗ Invalid JSON in config file: {e}")
        return False
    except Exception as e:
        print(f"✗ Error reading config: {e}")
        return False

def check_modules():
    """Check if custom modules are present"""
    print("\n" + "="*60)
    print("CHECKING CUSTOM MODULES")
    print("="*60)
    
    modules = [
        'data_validator.py',
        'indicator_engine.py',
        'backtest_engine.py',
        'production_backtester.py'
    ]
    
    all_present = True
    for module in modules:
        module_path = Path(f'd:/indicators/{module}')
        if module_path.exists():
            print(f"✓ {module}")
        else:
            print(f"✗ {module} - NOT FOUND")
            all_present = False
    
    if all_present:
        print("\n✅ All modules present!")
    else:
        print("\n❌ Some modules are missing!")
    
    return all_present

def run_quick_test():
    """Run a quick test on a single file"""
    print("\n" + "="*60)
    print("RUNNING QUICK TEST")
    print("="*60)
    
    try:
        from data_validator import DataValidator
        from indicator_engine import IndicatorEngine
        
        with open('d:/indicators/config.json', 'r') as f:
            config = json.load(f)
        
        # Find first CSV file
        data_path = Path(config['data']['data_path'])
        csv_files = list(data_path.glob('*.csv'))
        
        if not csv_files:
            print("✗ No CSV files found for testing")
            return False
        
        test_file = csv_files[0]
        print(f"\nTesting with: {test_file.name}")
        
        # Test data validation
        print("\n1. Testing data validation...")
        validator = DataValidator(config)
        result = validator.validate_file(test_file)
        
        if result['status'] == 'OK':
            print(f"   ✓ File validated successfully")
            print(f"   - Rows: {result['rows']}")
            print(f"   - Date range: {result['date_range_start']} to {result['date_range_end']}")
        else:
            print(f"   ✗ Validation failed: {result['reason']}")
            return False
        
        # Test data loading
        print("\n2. Testing data loading...")
        df = validator.load_validated_file(test_file)
        print(f"   ✓ Data loaded: {len(df)} rows, {len(df.columns)} columns")
        
        # Test indicator calculation
        print("\n3. Testing indicator calculation...")
        engine = IndicatorEngine(config)
        df_with_indicators = engine.calculate_all_indicators(df)
        
        indicator_cols = [col for col in df_with_indicators.columns 
                         if col not in ['Open', 'High', 'Low', 'Close', 'Volume', 'Symbol']]
        print(f"   ✓ Indicators calculated: {len(indicator_cols)} indicators")
        print(f"   - Sample indicators: {', '.join(indicator_cols[:5])}")
        
        print("\n✅ Quick test passed!")
        print("\nYou're ready to run the full backtest:")
        print("python production_backtester.py")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    print("\n" + "="*60)
    print("PRODUCTION BACKTESTING SYSTEM - QUICK START")
    print("="*60)
    
    # Step 1: Check dependencies
    if not check_dependencies():
        print("\n❌ Please install missing dependencies first")
        return
    
    # Step 2: Check configuration
    if not check_config():
        print("\n❌ Please fix configuration issues")
        return
    
    # Step 3: Check modules
    if not check_modules():
        print("\n❌ Please ensure all modules are present")
        return
    
    # Step 4: Run quick test
    print("\n" + "="*60)
    print("SYSTEM CHECK COMPLETE")
    print("="*60)
    print("\nWould you like to run a quick test? (y/n): ", end='')
    
    try:
        response = input().strip().lower()
        if response == 'y':
            run_quick_test()
        else:
            print("\nSkipping test. You can run the full backtest with:")
            print("python production_backtester.py")
    except KeyboardInterrupt:
        print("\n\nTest cancelled.")
    
    print("\n" + "="*60)
    print("For help, see: README_PRODUCTION.md")
    print("="*60)

if __name__ == '__main__':
    main()
