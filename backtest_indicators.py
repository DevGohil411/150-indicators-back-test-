import os
import sys
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from pathlib import Path

# Add the indicators module to the path
sys.path.append(str(Path(__file__).parent))

# Import indicator functions
from indicators import (
    add_volume_indicators,
    add_volatility_indicators,
    add_trend_indicators,
    add_momentum_indicators,
    add_overlap_indicators,
    add_price_transform_indicators,
    add_pattern_recognition_indicators,
    add_pattern_recognition_indicators_part2,
    add_pattern_recognition_indicators_part3,
    add_statistic_functions
)

from indicators_extended import (
    add_missing_trend_indicators,
    add_missing_momentum_indicators,
    add_missing_overlap_indicators,
    add_cycle_indicators,
    add_missing_price_transform,
    add_complete_statistic_functions
)

# Define constants
INITIAL_CAPITAL = 100000
POSITION_SIZE_PCT = 0.10
TRANSACTION_COST_PCT = 0.001  # 0.1%
DATA_PATH = r'd:\indicators\data\tatamotors_15m_60d.csv'
OUTPUT_DIR = r'd:\indicators\output'
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Helper functions
def load_and_prepare_data(filepath):
    """Load and prepare data with datetime index"""
    df = pd.read_csv(filepath)
    df['DateTime'] = pd.to_datetime(df['DateTime'])
    df = df.set_index('DateTime')
    
    # Ensure sorted by time
    df = df.sort_index()
    
    # Make sure we have required OHLCV columns
    required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Required column {col} not found in data")
    
    return df

def add_all_indicators(df):
    """Add all technical indicators to the dataframe"""
    print("Computing indicators...")
    
    # Add Volume indicators
    df = add_volume_indicators(df)
    
    # Add Volatility indicators
    df = add_volatility_indicators(df)
    
    # Add Trend indicators
    df = add_trend_indicators(df)
    
    # Add Momentum indicators
    df = add_momentum_indicators(df)
    
    # Add Overlap indicators
    df = add_overlap_indicators(df)
    
    # Add Price Transform indicators
    df = add_price_transform_indicators(df)
    
    # Add Pattern Recognition indicators (all parts)
    df = add_pattern_recognition_indicators(df)
    df = add_pattern_recognition_indicators_part2(df)
    df = add_pattern_recognition_indicators_part3(df)
    
    # Add Statistic Functions
    df = add_statistic_functions(df)
    
    # Add Extended Indicators (NEW - 70+ additional indicators)
    print("Adding extended trend indicators...")
    df = add_missing_trend_indicators(df)
    
    print("Adding extended momentum indicators...")
    df = add_missing_momentum_indicators(df)
    
    print("Adding extended overlap indicators...")
    df = add_missing_overlap_indicators(df)
    
    print("Adding cycle indicators...")
    df = add_cycle_indicators(df)
    
    print("Adding extended price transform...")
    df = add_missing_price_transform(df)
    
    print("Adding complete statistic functions...")
    df = add_complete_statistic_functions(df)
    
    # Forward fill any NaN values in indicators
    df = df.ffill()
    
    # Drop rows where core price data is missing (but keep rows where only indicators are NaN)
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume'])
    
    return df

class Backtest:
    def __init__(self, df, indicator_name, rule_name, signal_func):
        """
        Initialize backtest for a specific indicator
        
        Parameters:
        -----------
        df : pandas.DataFrame
            DataFrame with price and indicator data
        indicator_name : str
            Name of the indicator being tested
        rule_name : str
            Description of the trading rule
        signal_func : callable
            Function that generates trading signals (1, 0, -1)
        """
        self.df = df.copy()
        self.indicator_name = indicator_name
        self.rule_name = rule_name
        self.signal_func = signal_func
        self.initial_capital = INITIAL_CAPITAL
        self.position_size_pct = POSITION_SIZE_PCT
        self.transaction_cost_pct = TRANSACTION_COST_PCT
        
    def run(self):
        """Run backtest and return results"""
        # Generate signals
        self.df['signal'] = self.signal_func(self.df)
        
        # Forward fill signals to handle NaNs
        self.df['signal'] = self.df['signal'].fillna(0)
        
        # Calculate position changes
        self.df['position'] = self.df['signal']
        self.df['position_change'] = self.df['position'].diff()
        
        # Calculate returns
        self.df['returns'] = self.df['Close'].pct_change()
        
        # Initialize portfolio metrics
        self.df['trade'] = np.where(self.df['position_change'] != 0, 1, 0)
        self.df['capital'] = float(self.initial_capital)
        self.df['holdings'] = 0.0
        self.df['cash'] = float(self.initial_capital)
        
        # Simulate trading
        for i in range(1, len(self.df)):
            prev_capital = self.df['capital'].iloc[i-1]
            position_change = self.df['position_change'].iloc[i]
            close_price = self.df['Close'].iloc[i]
            
            # No position change
            if position_change == 0:
                self.df.loc[self.df.index[i], 'cash'] = self.df['cash'].iloc[i-1]
                self.df.loc[self.df.index[i], 'holdings'] = self.df['holdings'].iloc[i-1] * (1 + self.df['returns'].iloc[i])
            
            # Position changed
            else:
                # Position size in monetary value
                trade_value = prev_capital * self.position_size_pct
                
                # Apply transaction costs
                trade_cost = trade_value * self.transaction_cost_pct
                trade_value -= trade_cost
                
                if position_change > 0:  # Buy
                    self.df.loc[self.df.index[i], 'cash'] = self.df['cash'].iloc[i-1] - trade_value
                    self.df.loc[self.df.index[i], 'holdings'] = self.df['holdings'].iloc[i-1] + trade_value
                else:  # Sell
                    self.df.loc[self.df.index[i], 'cash'] = self.df['cash'].iloc[i-1] + trade_value
                    self.df.loc[self.df.index[i], 'holdings'] = self.df['holdings'].iloc[i-1] - trade_value
            
            # Update capital
            self.df.loc[self.df.index[i], 'capital'] = self.df['cash'].iloc[i] + self.df['holdings'].iloc[i]
        
        # Calculate strategy metrics
        total_return = (self.df['capital'].iloc[-1] / self.initial_capital - 1) * 100
        
        # Calculate daily returns for annualization
        self.df['daily_returns'] = self.df['capital'].pct_change()
        
        # Calculate Sharpe Ratio (annualized)
        # Assuming 252 trading days per year, each with approximately 26 15-min periods
        periods_per_year = 252 * 26
        sharpe_ratio = np.sqrt(periods_per_year) * np.mean(self.df['daily_returns']) / np.std(self.df['daily_returns']) if np.std(self.df['daily_returns']) > 0 else 0
        
        # Calculate maximum drawdown
        self.df['cummax'] = self.df['capital'].cummax()
        self.df['drawdown'] = (self.df['capital'] / self.df['cummax'] - 1) * 100
        max_drawdown = self.df['drawdown'].min()
        
        # Calculate trade statistics
        trades = self.df[self.df['trade'] == 1]
        num_trades = len(trades)
        
        # Identify trade entry and exit points
        trade_entries = self.df[self.df['position_change'] != 0].index
        
        # Calculate trade returns
        trade_returns = []
        positions = []
        
        for i in range(len(trade_entries) - 1):
            entry_date = trade_entries[i]
            exit_date = trade_entries[i+1]
            entry_price = self.df.loc[entry_date, 'Close']
            exit_price = self.df.loc[exit_date, 'Close']
            position = self.df.loc[entry_date, 'position']
            positions.append(position)
            
            if position > 0:  # Long position
                trade_return = (exit_price / entry_price - 1) * 100
            elif position < 0:  # Short position
                trade_return = (entry_price / exit_price - 1) * 100
            else:
                trade_return = 0
                
            # Apply transaction cost
            trade_return -= self.transaction_cost_pct * 200  # 0.1% * 2 (entry + exit)
            trade_returns.append(trade_return)
        
        # Handle case with one or zero trades
        if len(trade_returns) > 0:
            avg_trade_return = np.mean(trade_returns)
            win_rate = sum(1 for ret in trade_returns if ret > 0) / len(trade_returns) * 100
        else:
            avg_trade_return = 0
            win_rate = 0
        
        return {
            'Indicator': self.indicator_name,
            'Strategy': self.rule_name,
            'Total Return (%)': total_return,
            'Sharpe Ratio': sharpe_ratio,
            'Max Drawdown (%)': max_drawdown,
            'Win Rate (%)': win_rate,
            'Avg Trade Return (%)': avg_trade_return,
            'Number of Trades': num_trades,
            'Equity Curve': self.df['capital']
        }

def define_trading_rules(df):
    """Define trading rules for each indicator category"""
    rules = []
    
    # 1. VOLUME INDICATORS RULES
    # Money Flow Index (MFI)
    rules.append({
        'name': 'MFI_14',
        'rule': 'Buy when MFI < 20, Sell when MFI > 80',
        'signal_func': lambda df: np.where(df['MFI_14'] < 20, 1, np.where(df['MFI_14'] > 80, -1, 0))
    })
    
    # On-Balance Volume (OBV)
    rules.append({
        'name': 'OBV',
        'rule': 'Buy when OBV increasing, Sell when decreasing',
        'signal_func': lambda df: np.sign(df['OBV'].diff(3))
    })
    
    # Chaikin Money Flow (CMF)
    rules.append({
        'name': 'CMF_20',
        'rule': 'Buy when CMF > 0.05, Sell when CMF < -0.05',
        'signal_func': lambda df: np.where(df['CMF_20'] > 0.05, 1, np.where(df['CMF_20'] < -0.05, -1, 0))
    })
    
    # Force Index (FI)
    rules.append({
        'name': 'FI_EMA_13',
        'rule': 'Buy when FI_EMA crosses above 0, Sell when crosses below 0',
        'signal_func': lambda df: np.where(
            (df['FI_EMA_13'] > 0) & (df['FI_EMA_13'].shift(1) <= 0), 1,
            np.where((df['FI_EMA_13'] < 0) & (df['FI_EMA_13'].shift(1) >= 0), -1, 0)
        )
    })
    
    # Volume-price Trend (VPT)
    rules.append({
        'name': 'VPT',
        'rule': 'Buy when VPT crosses its 20-period SMA from below, Sell when crosses from above',
        'signal_func': lambda df: np.where(
            (df['VPT'] > df['VPT'].rolling(20).mean()) & (df['VPT'].shift(1) <= df['VPT'].rolling(20).mean().shift(1)), 1,
            np.where((df['VPT'] < df['VPT'].rolling(20).mean()) & (df['VPT'].shift(1) >= df['VPT'].rolling(20).mean().shift(1)), -1, 0)
        )
    })
    
    # Chaikin A/D Oscillator (ADOSC)
    rules.append({
        'name': 'ADOSC_3_10',
        'rule': 'Buy when ADOSC crosses above 0, Sell when crosses below 0',
        'signal_func': lambda df: np.where(
            (df['ADOSC_3_10'] > 0) & (df['ADOSC_3_10'].shift(1) <= 0), 1,
            np.where((df['ADOSC_3_10'] < 0) & (df['ADOSC_3_10'].shift(1) >= 0), -1, 0)
        )
    })
    
    # 2. VOLATILITY INDICATORS RULES
    # Average True Range (ATR)
    rules.append({
        'name': 'ATR_14',
        'rule': 'Buy when ATR increases 20%, Sell when ATR decreases 20%',
        'signal_func': lambda df: np.where(
            df['ATR_14'] > df['ATR_14'].shift(3) * 1.2, 1,
            np.where(df['ATR_14'] < df['ATR_14'].shift(3) * 0.8, -1, 0)
        )
    })
    
    # Bollinger Bands (BB)
    rules.append({
        'name': 'BB_20_2.0',
        'rule': 'Buy when price crosses above lower band, Sell when crosses below upper band',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['BB_Lower_20_2.0']) & (df['Close'].shift(1) <= df['BB_Lower_20_2.0'].shift(1)), 1,
            np.where((df['Close'] < df['BB_Upper_20_2.0']) & (df['Close'].shift(1) >= df['BB_Upper_20_2.0'].shift(1)), -1, 0)
        )
    })
    
    # Keltner Channel (KC)
    rules.append({
        'name': 'KC_20_2.0',
        'rule': 'Buy when price crosses above lower KC, Sell when crosses below upper KC',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['KC_Lower_20_2.0']) & (df['Close'].shift(1) <= df['KC_Lower_20_2.0'].shift(1)), 1,
            np.where((df['Close'] < df['KC_Upper_20_2.0']) & (df['Close'].shift(1) >= df['KC_Upper_20_2.0'].shift(1)), -1, 0)
        )
    })
    
    # Donchian Channel (DC)
    rules.append({
        'name': 'DC_20',
        'rule': 'Buy when price breaks above upper DC, Sell when breaks below lower DC',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['DC_Upper_20']) & (df['Close'].shift(1) <= df['DC_Upper_20'].shift(1)), 1,
            np.where((df['Close'] < df['DC_Lower_20']) & (df['Close'].shift(1) >= df['DC_Lower_20'].shift(1)), -1, 0)
        )
    })
    
    # Ulcer Index (UI)
    rules.append({
        'name': 'UI_14',
        'rule': 'Buy when UI decreases, Sell when UI increases',
        'signal_func': lambda df: np.where(
            df['UI_14'] < df['UI_14'].shift(3), 1,
            np.where(df['UI_14'] > df['UI_14'].shift(3), -1, 0)
        )
    })
    
    # 3. TREND INDICATORS RULES
    # Simple Moving Average (SMA)
    rules.append({
        'name': 'SMA_50',
        'rule': 'Buy when price crosses above SMA, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['SMA_50']) & (df['Close'].shift(1) <= df['SMA_50'].shift(1)), 1,
            np.where((df['Close'] < df['SMA_50']) & (df['Close'].shift(1) >= df['SMA_50'].shift(1)), -1, 0)
        )
    })
    
    # Exponential Moving Average (EMA)
    rules.append({
        'name': 'EMA_50',
        'rule': 'Buy when price crosses above EMA, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['EMA_50']) & (df['Close'].shift(1) <= df['EMA_50'].shift(1)), 1,
            np.where((df['Close'] < df['EMA_50']) & (df['Close'].shift(1) >= df['EMA_50'].shift(1)), -1, 0)
        )
    })
    
    # Moving Average Convergence Divergence (MACD)
    rules.append({
        'name': 'MACD_12_26_9',
        'rule': 'Buy when MACD crosses above signal line, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['MACD_12_26'] > df['MACD_Signal_9']) & (df['MACD_12_26'].shift(1) <= df['MACD_Signal_9'].shift(1)), 1,
            np.where((df['MACD_12_26'] < df['MACD_Signal_9']) & (df['MACD_12_26'].shift(1) >= df['MACD_Signal_9'].shift(1)), -1, 0)
        )
    })
    
    # Average Directional Movement Index (ADX)
    rules.append({
        'name': 'ADX_14',
        'rule': 'Buy when ADX > 25 and +DI > -DI, Sell when ADX > 25 and -DI > +DI',
        'signal_func': lambda df: np.where(
            (df['ADX_14'] > 25) & (df['PLUS_DI_14'] > df['MINUS_DI_14']), 1,
            np.where((df['ADX_14'] > 25) & (df['MINUS_DI_14'] > df['PLUS_DI_14']), -1, 0)
        )
    })
    
    # Parabolic SAR
    rules.append({
        'name': 'PSAR',
        'rule': 'Buy when price crosses above PSAR, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['PSAR']) & (df['Close'].shift(1) <= df['PSAR'].shift(1)), 1,
            np.where((df['Close'] < df['PSAR']) & (df['Close'].shift(1) >= df['PSAR'].shift(1)), -1, 0)
        )
    })
    
    # Ichimoku Cloud
    rules.append({
        'name': 'Ichimoku',
        'rule': 'Buy when Conversion Line crosses above Base Line, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['ICH_Tenkan'] > df['ICH_Kijun']) & (df['ICH_Tenkan'].shift(1) <= df['ICH_Kijun'].shift(1)), 1,
            np.where((df['ICH_Tenkan'] < df['ICH_Kijun']) & (df['ICH_Tenkan'].shift(1) >= df['ICH_Kijun'].shift(1)), -1, 0)
        )
    })
    
    # 4. MOMENTUM INDICATORS RULES
    # Relative Strength Index (RSI)
    rules.append({
        'name': 'RSI_14',
        'rule': 'Buy when RSI < 30, Sell when RSI > 70',
        'signal_func': lambda df: np.where(df['RSI_14'] < 30, 1, np.where(df['RSI_14'] > 70, -1, 0))
    })
    
    # Stochastic RSI (SRSI)
    rules.append({
        'name': 'SRSI_14_3',
        'rule': 'Buy when SRSI_K crosses above SRSI_D from below 20, Sell when crosses below from above 80',
        'signal_func': lambda df: np.where(
            (df['SRSI_K_14_3'] < 20) & (df['SRSI_K_14_3'] > df['SRSI_D_14_3']) & (df['SRSI_K_14_3'].shift(1) <= df['SRSI_D_14_3'].shift(1)), 1,
            np.where((df['SRSI_K_14_3'] > 80) & (df['SRSI_K_14_3'] < df['SRSI_D_14_3']) & (df['SRSI_K_14_3'].shift(1) >= df['SRSI_D_14_3'].shift(1)), -1, 0)
        )
    })
    
    # Williams %R (WR)
    rules.append({
        'name': 'WR_14',
        'rule': 'Buy when WR < -80, Sell when WR > -20',
        'signal_func': lambda df: np.where(df['WR_14'] < -80, 1, np.where(df['WR_14'] > -20, -1, 0))
    })
    
    # Awesome Oscillator (AO)
    rules.append({
        'name': 'AO_5_34',
        'rule': 'Buy when AO crosses above 0, Sell when crosses below 0',
        'signal_func': lambda df: np.where(
            (df['AO_5_34'] > 0) & (df['AO_5_34'].shift(1) <= 0), 1,
            np.where((df['AO_5_34'] < 0) & (df['AO_5_34'].shift(1) >= 0), -1, 0)
        )
    })
    
    # Rate of Change (ROC)
    rules.append({
        'name': 'ROC_12',
        'rule': 'Buy when ROC crosses above 0, Sell when crosses below 0',
        'signal_func': lambda df: np.where(
            (df['ROC_12'] > 0) & (df['ROC_12'].shift(1) <= 0), 1,
            np.where((df['ROC_12'] < 0) & (df['ROC_12'].shift(1) >= 0), -1, 0)
        )
    })
    
    # 5. OVERLAP STUDIES RULES
    # Double Exponential Moving Average (DEMA)
    rules.append({
        'name': 'DEMA_14',
        'rule': 'Buy when price crosses above DEMA, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['DEMA_14']) & (df['Close'].shift(1) <= df['DEMA_14'].shift(1)), 1,
            np.where((df['Close'] < df['DEMA_14']) & (df['Close'].shift(1) >= df['DEMA_14'].shift(1)), -1, 0)
        )
    })
    
    # Triple Exponential Moving Average (TEMA)
    rules.append({
        'name': 'TEMA_14',
        'rule': 'Buy when price crosses above TEMA, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['TEMA_14']) & (df['Close'].shift(1) <= df['TEMA_14'].shift(1)), 1,
            np.where((df['Close'] < df['TEMA_14']) & (df['Close'].shift(1) >= df['TEMA_14'].shift(1)), -1, 0)
        )
    })
    
    # 6. PRICE TRANSFORM INDICATORS RULES
    # Typical Price (TYPPRICE)
    rules.append({
        'name': 'TYPPRICE',
        'rule': 'Buy when TYPPRICE > SMA(TYPPRICE,20), Sell when TYPPRICE < SMA(TYPPRICE,20)',
        'signal_func': lambda df: np.where(
            (df['TYPPRICE'] > df['TYPPRICE'].rolling(20).mean()) & (df['TYPPRICE'].shift(1) <= df['TYPPRICE'].rolling(20).mean().shift(1)), 1,
            np.where((df['TYPPRICE'] < df['TYPPRICE'].rolling(20).mean()) & (df['TYPPRICE'].shift(1) >= df['TYPPRICE'].rolling(20).mean().shift(1)), -1, 0)
        )
    })
    
    # 7. PATTERN RECOGNITION RULES
    # Engulfing Pattern (CDLENGULFING)
    rules.append({
        'name': 'CDLENGULFING',
        'rule': 'Buy on bullish engulfing (100), Sell on bearish engulfing (-100)',
        'signal_func': lambda df: np.where(df['CDLENGULFING'] == 100, 1, np.where(df['CDLENGULFING'] == -100, -1, 0))
    })
    
    # Morning Star / Evening Star
    rules.append({
        'name': 'CDLMORNINGSTAR_EVENINGSTAR',
        'rule': 'Buy on Morning Star (100), Sell on Evening Star (-100)',
        'signal_func': lambda df: np.where(df['CDLMORNINGSTAR'] == 100, 1, np.where(df['CDLEVENINGSTAR'] == -100, -1, 0))
    })
    
    # Hammer / Shooting Star
    rules.append({
        'name': 'CDLHAMMER_SHOOTINGSTAR',
        'rule': 'Buy on Hammer (100), Sell on Shooting Star (-100)',
        'signal_func': lambda df: np.where(df['CDLHAMMER'] == 100, 1, np.where(df['CDLSHOOTINGSTAR'] == -100, -1, 0))
    })
    
    # 8. STATISTICAL FUNCTIONS RULES
    # Linear Regression Slope (LINEARREG_SLOPE)
    rules.append({
        'name': 'LINEARREG_SLOPE_14',
        'rule': 'Buy when slope > 0, Sell when slope < 0',
        'signal_func': lambda df: np.where(df['LINEARREG_SLOPE_14'] > 0, 1, np.where(df['LINEARREG_SLOPE_14'] < 0, -1, 0))
    })
    
    # Standard Deviation (STDDEV)
    rules.append({
        'name': 'STDDEV_5',
        'rule': 'Buy when STDDEV decreases, Sell when STDDEV increases',
        'signal_func': lambda df: np.where(
            df['STDDEV_5'] < df['STDDEV_5'].shift(3), 1,
            np.where(df['STDDEV_5'] > df['STDDEV_5'].shift(3) * 1.1, -1, 0)
        )
    })
    
    # PPO rule
    rules.append({
        'name': 'PPO_12_26_9',
        'rule': 'Buy when PPO crosses above signal line, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['PPO_12_26'] > df['PPO_Signal_9']) & (df['PPO_12_26'].shift(1) <= df['PPO_Signal_9'].shift(1)), 1,
            np.where((df['PPO_12_26'] < df['PPO_Signal_9']) & (df['PPO_12_26'].shift(1) >= df['PPO_Signal_9'].shift(1)), -1, 0)
        )
    })
    
    # 9. EXTENDED TREND INDICATORS RULES
    # WMA
    rules.append({
        'name': 'WMA_20',
        'rule': 'Buy when price crosses above WMA, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['WMA_20']) & (df['Close'].shift(1) <= df['WMA_20'].shift(1)), 1,
            np.where((df['Close'] < df['WMA_20']) & (df['Close'].shift(1) >= df['WMA_20'].shift(1)), -1, 0)
        )
    })
    
    # CCI
    rules.append({
        'name': 'CCI_20',
        'rule': 'Buy when CCI < -100, Sell when CCI > 100',
        'signal_func': lambda df: np.where(df['CCI_20'] < -100, 1, np.where(df['CCI_20'] > 100, -1, 0))
    })
    
    # Aroon
    rules.append({
        'name': 'AROON_25',
        'rule': 'Buy when Aroon Up > 70 and Aroon Down < 30, Sell when opposite',
        'signal_func': lambda df: np.where(
            (df['AROON_UP_25'] > 70) & (df['AROON_DOWN_25'] < 30), 1,
            np.where((df['AROON_UP_25'] < 30) & (df['AROON_DOWN_25'] > 70), -1, 0)
        )
    })
    
    # KAMA
    rules.append({
        'name': 'KAMA_20',
        'rule': 'Buy when price crosses above KAMA, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['Close'] > df['KAMA_20']) & (df['Close'].shift(1) <= df['KAMA_20'].shift(1)), 1,
            np.where((df['Close'] < df['KAMA_20']) & (df['Close'].shift(1) >= df['KAMA_20'].shift(1)), -1, 0)
        )
    })
    
    # Vortex Indicator
    rules.append({
        'name': 'VI_14',
        'rule': 'Buy when VI+ crosses above VI-, Sell when VI+ crosses below VI-',
        'signal_func': lambda df: np.where(
            (df['VI_PLUS_14'] > df['VI_MINUS_14']) & (df['VI_PLUS_14'].shift(1) <= df['VI_MINUS_14'].shift(1)), 1,
            np.where((df['VI_PLUS_14'] < df['VI_MINUS_14']) & (df['VI_PLUS_14'].shift(1) >= df['VI_MINUS_14'].shift(1)), -1, 0)
        )
    })
    
    # TRIX
    rules.append({
        'name': 'TRIX_15',
        'rule': 'Buy when TRIX crosses above 0, Sell when crosses below 0',
        'signal_func': lambda df: np.where(
            (df['TRIX_15'] > 0) & (df['TRIX_15'].shift(1) <= 0), 1,
            np.where((df['TRIX_15'] < 0) & (df['TRIX_15'].shift(1) >= 0), -1, 0)
        )
    })
    
    # KST Oscillator
    rules.append({
        'name': 'KST',
        'rule': 'Buy when KST crosses above signal, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['KST'] > df['KST_SIGNAL']) & (df['KST'].shift(1) <= df['KST_SIGNAL'].shift(1)), 1,
            np.where((df['KST'] < df['KST_SIGNAL']) & (df['KST'].shift(1) >= df['KST_SIGNAL'].shift(1)), -1, 0)
        )
    })
    
    # 10. EXTENDED MOMENTUM INDICATORS RULES
    # TSI
    rules.append({
        'name': 'TSI_25_13',
        'rule': 'Buy when TSI crosses above signal, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['TSI_25_13'] > df['TSI_SIGNAL_13']) & (df['TSI_25_13'].shift(1) <= df['TSI_SIGNAL_13'].shift(1)), 1,
            np.where((df['TSI_25_13'] < df['TSI_SIGNAL_13']) & (df['TSI_25_13'].shift(1) >= df['TSI_SIGNAL_13'].shift(1)), -1, 0)
        )
    })
    
    # Ultimate Oscillator
    rules.append({
        'name': 'UO_7_14_28',
        'rule': 'Buy when UO < 30, Sell when UO > 70',
        'signal_func': lambda df: np.where(df['UO_7_14_28'] < 30, 1, np.where(df['UO_7_14_28'] > 70, -1, 0))
    })
    
    # CMO
    rules.append({
        'name': 'CMO_14',
        'rule': 'Buy when CMO < -50, Sell when CMO > 50',
        'signal_func': lambda df: np.where(df['CMO_14'] < -50, 1, np.where(df['CMO_14'] > 50, -1, 0))
    })
    
    # Stochastic Fast
    rules.append({
        'name': 'STOCHF_14',
        'rule': 'Buy when K crosses above D from below 20, Sell when K crosses below D from above 80',
        'signal_func': lambda df: np.where(
            (df['STOCHF_K_14'] < 20) & (df['STOCHF_K_14'] > df['STOCHF_D_3']) & (df['STOCHF_K_14'].shift(1) <= df['STOCHF_D_3'].shift(1)), 1,
            np.where((df['STOCHF_K_14'] > 80) & (df['STOCHF_K_14'] < df['STOCHF_D_3']) & (df['STOCHF_K_14'].shift(1) >= df['STOCHF_D_3'].shift(1)), -1, 0)
        )
    })
    
    # 11. CYCLE INDICATORS RULES
    # HT_TRENDMODE
    rules.append({
        'name': 'HT_TRENDMODE',
        'rule': 'Buy when entering trend mode (1), Sell when entering cycle mode (0)',
        'signal_func': lambda df: np.where(
            (df['HT_TRENDMODE'] == 1) & (df['HT_TRENDMODE'].shift(1) == 0), 1,
            np.where((df['HT_TRENDMODE'] == 0) & (df['HT_TRENDMODE'].shift(1) == 1), -1, 0)
        )
    })
    
    # HT_SINE
    rules.append({
        'name': 'HT_SINE',
        'rule': 'Buy when sine crosses above leadsine, Sell when crosses below',
        'signal_func': lambda df: np.where(
            (df['HT_SINE'] > df['HT_LEADSINE']) & (df['HT_SINE'].shift(1) <= df['HT_LEADSINE'].shift(1)), 1,
            np.where((df['HT_SINE'] < df['HT_LEADSINE']) & (df['HT_SINE'].shift(1) >= df['HT_LEADSINE'].shift(1)), -1, 0)
        )
    })
    
    # 12. PRICE TRANSFORM RULES
    # AVGPRICE
    rules.append({
        'name': 'AVGPRICE',
        'rule': 'Buy when AVGPRICE > SMA(AVGPRICE,20), Sell when below',
        'signal_func': lambda df: np.where(
            (df['AVGPRICE'] > df['AVGPRICE'].rolling(20).mean()) & (df['AVGPRICE'].shift(1) <= df['AVGPRICE'].rolling(20).mean().shift(1)), 1,
            np.where((df['AVGPRICE'] < df['AVGPRICE'].rolling(20).mean()) & (df['AVGPRICE'].shift(1) >= df['AVGPRICE'].rolling(20).mean().shift(1)), -1, 0)
        )
    })
    
    return rules

def plot_equity_curves(top_results, output_path):
    """Plot equity curves for top performing strategies"""
    plt.figure(figsize=(14, 7))
    for idx, result in enumerate(top_results):
        plt.plot(result['Equity Curve'], label=f"{result['Indicator']} - {result['Strategy']}")
    
    plt.title('Equity Curves for Top Performing Strategies')
    plt.xlabel('Date')
    plt.ylabel('Capital ($)')
    plt.legend()
    plt.grid(True)
    plt.savefig(output_path, dpi=300)

def plot_top_indicators(results_df, metric, output_path, top_n=10):
    """Plot top performing indicators by a specific metric"""
    top_df = results_df.nlargest(top_n, metric).copy()
    top_df = top_df.sort_values(by=metric)
    
    plt.figure(figsize=(12, 8))
    bars = plt.barh(top_df['Indicator'], top_df[metric], color='skyblue')
    plt.title(f'Top {top_n} Indicators by {metric}')
    plt.xlabel(metric)
    plt.ylabel('Indicator')
    plt.grid(True, axis='x', linestyle='--', alpha=0.7)
    
    # Add values at the end of bars
    for bar in bars:
        width = bar.get_width()
        plt.text(width + (width * 0.01), 
                 bar.get_y() + bar.get_height()/2, 
                 f'{width:.2f}', 
                 ha='left', va='center')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300)

def main():
    # 1. Load data
    print("Loading data...")
    df = load_and_prepare_data(DATA_PATH)
    print(f"Loaded data with {len(df)} rows")
    
    # 2. Add indicators
    df = add_all_indicators(df)
    print(f"Computed indicators. Data now has {len(df)} rows and {len(df.columns)} columns")
    
    # 3. Define trading rules
    rules = define_trading_rules(df)
    print(f"Defined {len(rules)} trading rules")
    
    # 4. Run backtests
    results = []
    
    for rule in rules:
        print(f"Backtesting {rule['name']} - {rule['rule']}...")
        backtest = Backtest(df, rule['name'], rule['rule'], rule['signal_func'])
        result = backtest.run()
        results.append(result)
        print(f"  Return: {result['Total Return (%)']:.2f}%, Sharpe: {result['Sharpe Ratio']:.2f}")
    
    # 5. Create results dataframe
    results_df = pd.DataFrame(results)
    results_df = results_df.drop('Equity Curve', axis=1)  # Remove equity curve for CSV export
    
    # 6. Save results to CSV
    output_file = os.path.join(OUTPUT_DIR, 'indicator_backtest_results.csv')
    results_df.to_csv(output_file, index=False)
    print(f"Results saved to {output_file}")
    
    # 7. Plot results
    # Top 10 by total return
    plot_top_indicators(results_df, 'Total Return (%)', 
                        os.path.join(OUTPUT_DIR, 'top10_indicators_return.png'))
    
    # Top 10 by Sharpe ratio
    plot_top_indicators(results_df, 'Sharpe Ratio', 
                        os.path.join(OUTPUT_DIR, 'top10_indicators_sharpe.png'))
    
    # Top 3 equity curves
    top_results = []
    for idx in results_df.nlargest(3, 'Total Return (%)')['Indicator']:
        for result in results:
            if result['Indicator'] == idx:
                top_results.append(result)
                break
    
    plot_equity_curves(top_results, os.path.join(OUTPUT_DIR, 'equity_curves.png'))
    
    # 8. Display summary
    print("\nBacktest Summary:")
    print("-" * 50)
    print("Top 5 Indicators by Total Return:")
    print(results_df.nlargest(5, 'Total Return (%)')[['Indicator', 'Strategy', 'Total Return (%)', 'Sharpe Ratio', 'Max Drawdown (%)', 'Win Rate (%)', 'Number of Trades']])
    
    print("\nTop 5 Indicators by Sharpe Ratio:")
    print(results_df.nlargest(5, 'Sharpe Ratio')[['Indicator', 'Strategy', 'Total Return (%)', 'Sharpe Ratio', 'Max Drawdown (%)', 'Win Rate (%)', 'Number of Trades']])

if __name__ == "__main__":
    main()
