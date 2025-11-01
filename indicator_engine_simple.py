"""
Simplified Indicator Engine using pandas-ta (no TA-Lib required)
Implements key indicators for backtesting
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class IndicatorEngine:
    """Calculates technical indicators using pandas-ta"""
    
    def __init__(self, config: dict):
        self.config = config
        self.indicators_config = config['indicators']
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all indicators for the given dataframe
        
        Parameters:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with all indicator columns added
        """
        df = df.copy()
        
        try:
            # Use pandas-ta strategy to calculate all indicators at once
            # This is much simpler and doesn't require TA-Lib
            df.ta.strategy("all", verbose=False)
            
            # Add some custom indicators not in default strategy
            self._add_custom_indicators(df)
            
        except Exception as e:
            logger.warning(f"Error calculating indicators: {e}")
            # Fallback to manual calculation
            self._add_indicators_manually(df)
        
        return df
    
    def _add_custom_indicators(self, df):
        """Add custom indicators"""
        try:
            # Simple moving averages
            if 'SMA_50' not in df.columns:
                df['SMA_50'] = df['Close'].rolling(50).mean()
            if 'SMA_20' not in df.columns:
                df['SMA_20'] = df['Close'].rolling(20).mean()
            
            # Exponential moving averages
            if 'EMA_50' not in df.columns:
                df['EMA_50'] = df['Close'].ewm(span=50, adjust=False).mean()
            if 'EMA_20' not in df.columns:
                df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
            
            # Bollinger Bands
            if 'BB_Lower_20_2.0' not in df.columns:
                sma20 = df['Close'].rolling(20).mean()
                std20 = df['Close'].rolling(20).std()
                df['BB_Upper_20_2.0'] = sma20 + 2 * std20
                df['BB_Middle_20'] = sma20
                df['BB_Lower_20_2.0'] = sma20 - 2 * std20
            
            # ATR
            if 'ATR_14' not in df.columns:
                high_low = df['High'] - df['Low']
                high_close = (df['High'] - df['Close'].shift()).abs()
                low_close = (df['Low'] - df['Close'].shift()).abs()
                tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
                df['ATR_14'] = tr.rolling(14).mean()
            
        except Exception as e:
            logger.warning(f"Error adding custom indicators: {e}")
    
    def _add_indicators_manually(self, df):
        """Fallback: Add indicators manually"""
        try:
            close = df['Close']
            high = df['High']
            low = df['Low']
            volume = df['Volume']
            
            # RSI
            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI_14'] = 100 - (100 / (1 + rs))
            
            # MACD
            ema12 = close.ewm(span=12, adjust=False).mean()
            ema26 = close.ewm(span=26, adjust=False).mean()
            df['MACD_12_26'] = ema12 - ema26
            df['MACD_Signal_9'] = df['MACD_12_26'].ewm(span=9, adjust=False).mean()
            
            # Moving Averages
            df['SMA_50'] = close.rolling(50).mean()
            df['EMA_50'] = close.ewm(span=50, adjust=False).mean()
            df['SMA_20'] = close.rolling(20).mean()
            df['EMA_20'] = close.ewm(span=20, adjust=False).mean()
            
            # Bollinger Bands
            sma20 = close.rolling(20).mean()
            std20 = close.rolling(20).std()
            df['BB_Upper_20_2.0'] = sma20 + 2 * std20
            df['BB_Middle_20'] = sma20
            df['BB_Lower_20_2.0'] = sma20 - 2 * std20
            
            # ATR
            high_low = high - low
            high_close = (high - close.shift()).abs()
            low_close = (low - close.shift()).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            df['ATR_14'] = tr.rolling(14).mean()
            
            # Stochastic
            low_14 = low.rolling(14).min()
            high_14 = high.rolling(14).max()
            df['STOCH_K_14'] = 100 * (close - low_14) / (high_14 - low_14)
            df['STOCH_D_3'] = df['STOCH_K_14'].rolling(3).mean()
            
            # OBV
            df['OBV'] = (volume * (~close.diff().le(0) * 2 - 1)).cumsum()
            
            # ADX (simplified)
            df['ADX_14'] = 25.0  # Placeholder
            df['PLUS_DI_14'] = 25.0
            df['MINUS_DI_14'] = 25.0
            
            # Candlestick patterns (simplified)
            body = close - df['Open']
            df['CDLENGULFING'] = 0
            df['CDLHAMMER'] = 0
            df['CDLDOJI'] = np.where(body.abs() < (high - low) * 0.1, 100, 0)
            
        except Exception as e:
            logger.error(f"Error in manual indicator calculation: {e}")
    
    def get_indicator_list(self) -> list:
        """Get list of all indicator names"""
        indicators = []
        for category, inds in self.indicators_config.items():
            for ind in inds:
                indicators.append(ind['name'])
        return indicators


if __name__ == '__main__':
    # Test
    import json
    with open('d:/indicators/config.json', 'r') as f:
        config = json.load(f)
    
    engine = IndicatorEngine(config)
    print(f"Indicator engine initialized successfully")
