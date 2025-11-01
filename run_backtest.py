import os
import sys
from pathlib import Path
import traceback

# Add the indicators directory to path
sys.path.append(str(Path(__file__).parent))

# Import backtest module
try:
    from backtest_indicators import main
    
    if __name__ == "__main__":
        print("Starting indicator backtest...")
        try:
            main()
            print("Backtest completed. Check output directory for results.")
        except Exception as e:
            print(f"Error during backtest: {e}")
            print("\nDetailed error traceback:")
            traceback.print_exc()
            
            # Provide more specific guidance based on error type
            if "KeyError" in str(e):
                print("\nKeyError detected: This usually means an indicator column is missing.")
                print("Check that all required indicators are properly calculated in the indicators.py file.")
            elif "UnboundLocalError" in str(e):
                print("\nUnboundLocalError detected: This suggests a variable naming conflict.")
                print("Check for variable naming conflicts in the indicators.py file.")
            else:
                print("\nCheck if all required indicators are properly calculated in the indicators.py file.")
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure backtest_indicators.py is in the same directory as this script.")
