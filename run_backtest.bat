@echo off
REM Batch script to run the production backtesting system
REM For Windows users

echo ================================================================================
echo PRODUCTION BACKTESTING SYSTEM
echo ================================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

echo Python found!
echo.

REM Ask user what to do
echo What would you like to do?
echo.
echo 1. Quick Start (verify installation)
echo 2. Test Single Stock
echo 3. Run Full Backtest
echo 4. Exit
echo.
set /p choice="Enter your choice (1-4): "

if "%choice%"=="1" (
    echo.
    echo Running Quick Start...
    echo.
    python quick_start.py
    pause
    exit /b 0
)

if "%choice%"=="2" (
    echo.
    echo Running Single Stock Test...
    echo.
    python test_single_stock.py
    pause
    exit /b 0
)

if "%choice%"=="3" (
    echo.
    echo ================================================================================
    echo STARTING FULL BACKTEST
    echo ================================================================================
    echo.
    echo This may take a while depending on your dataset size.
    echo Progress will be shown below.
    echo.
    echo Press Ctrl+C to cancel at any time.
    echo.
    pause
    python production_backtester.py
    echo.
    echo ================================================================================
    echo BACKTEST COMPLETE!
    echo ================================================================================
    echo.
    echo Results are saved in: d:\indicators\results\
    echo.
    pause
    exit /b 0
)

if "%choice%"=="4" (
    echo.
    echo Exiting...
    exit /b 0
)

echo.
echo Invalid choice. Please run the script again.
pause
