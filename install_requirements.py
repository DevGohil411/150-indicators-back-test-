"""
Requirements for NIFTY 50 Backtesting System
Install all required packages for the complete system
"""

import subprocess
import sys

REQUIRED_PACKAGES = [
    'pandas>=1.5.0',
    'numpy>=1.21.0',
    'matplotlib>=3.5.0',
    'seaborn>=0.11.0',
    'yfinance>=0.1.87',
    'tqdm>=4.64.0',
    'scipy>=1.7.0',
    'scikit-learn>=1.0.0',
]

def install_package(package):
    """Install a single package"""
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
        print(f"✅ {package}")
    except subprocess.CalledProcessError:
        print(f"❌ Failed to install {package}")

def install_requirements():
    """Install all required packages"""
    print("📦 Installing required packages...")
    print("-" * 40)

    for package in REQUIRED_PACKAGES:
        print(f"Installing {package}...")
        install_package(package)

    print("-" * 40)
    print("✅ Installation complete!")
    print("🚀 You can now run the NIFTY 50 backtesting system!")

if __name__ == "__main__":
    install_requirements()
