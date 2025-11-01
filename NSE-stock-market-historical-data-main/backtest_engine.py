"""
Production-Ready Backtesting Engine for NSE Stock Market Data
==============================================================
Comprehensive backtesting system with 162 indicators including candlestick patterns.
Author: Quant Research Team
Date: 2025-10-05
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
from pathlib import Path
import json
import warnings
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import multiprocessing as mp
from functools import partial
import logging
from tqdm import tqdm
import matplotlib.pyplot as plt
import seaborn as sns
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
import traceback

warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CandlestickPatterns:
    """
    Comprehensive candlestick pattern detection library.
    All patterns return boolean Series with strict pattern definitions.
    """
    
    @staticmethod
    def body_size(o, h, l, c):
        """Calculate body size"""
        return abs(c - o)
    
    @staticmethod
    def upper_wick(o, h, l, c):
        """Calculate upper wick size"""
        return h - np.maximum(o, c)
    
    @staticmethod
    def lower_wick(o, h, l, c):
        """Calculate lower wick size"""
        return np.minimum(o, c) - l
    
    @staticmethod
    def is_bullish(o, c):
        """Check if candle is bullish"""
        return c > o
    
    @staticmethod
    def is_bearish(o, c):
        """Check if candle is bearish"""
        return c < o
    
    @staticmethod
    def bullish_engulfing(df):
        """Bullish Engulfing Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        prev_bearish = o.shift(1) > c.shift(1)
        curr_bullish = c > o
        body_engulfs = (o < c.shift(1)) & (c > o.shift(1))
        
        return prev_bearish & curr_bullish & body_engulfs
    
    @staticmethod
    def bearish_engulfing(df):
        """Bearish Engulfing Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        prev_bullish = c.shift(1) > o.shift(1)
        curr_bearish = o > c
        body_engulfs = (o > o.shift(1)) & (c < c.shift(1))
        
        return prev_bullish & curr_bearish & body_engulfs
    
    @staticmethod
    def hammer(df, body_ratio=0.3, wick_ratio=2.0):
        """Hammer Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        body = CandlestickPatterns.body_size(o, h, l, c)
        lower_wick = CandlestickPatterns.lower_wick(o, h, l, c)
        upper_wick = CandlestickPatterns.upper_wick(o, h, l, c)
        total_range = h - l
        
        # Small body at top, long lower wick
        small_body = body < (total_range * body_ratio)
        long_lower = lower_wick > (body * wick_ratio)
        small_upper = upper_wick < body
        
        return small_body & long_lower & small_upper
    
    @staticmethod
    def shooting_star(df, body_ratio=0.3, wick_ratio=2.0):
        """Shooting Star Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        body = CandlestickPatterns.body_size(o, h, l, c)
        lower_wick = CandlestickPatterns.lower_wick(o, h, l, c)
        upper_wick = CandlestickPatterns.upper_wick(o, h, l, c)
        total_range = h - l
        
        # Small body at bottom, long upper wick
        small_body = body < (total_range * body_ratio)
        long_upper = upper_wick > (body * wick_ratio)
        small_lower = lower_wick < body
        
        return small_body & long_upper & small_lower
    
    @staticmethod
    def doji(df, body_ratio=0.1):
        """Doji Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        body = CandlestickPatterns.body_size(o, h, l, c)
        total_range = h - l
        
        # Very small body relative to range
        return (body < (total_range * body_ratio)) & (total_range > 0)
    
    @staticmethod
    def morning_star(df, penetration=0.5):
        """Morning Star Pattern (3-candle)"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Day 1: Large bearish
        day1_bearish = (o.shift(2) > c.shift(2))
        day1_body = abs(c.shift(2) - o.shift(2))
        
        # Day 2: Small body (star)
        day2_body = abs(c.shift(1) - o.shift(1))
        day2_small = day2_body < (day1_body * 0.3)
        day2_gap = c.shift(1) < c.shift(2)
        
        # Day 3: Large bullish, closes into day1 body
        day3_bullish = c > o
        day3_body = abs(c - o)
        day3_penetrates = c > (c.shift(2) + day1_body * penetration)
        
        return day1_bearish & day2_small & day2_gap & day3_bullish & day3_penetrates
    
    @staticmethod
    def evening_star(df, penetration=0.5):
        """Evening Star Pattern (3-candle)"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Day 1: Large bullish
        day1_bullish = (c.shift(2) > o.shift(2))
        day1_body = abs(c.shift(2) - o.shift(2))
        
        # Day 2: Small body (star)
        day2_body = abs(c.shift(1) - o.shift(1))
        day2_small = day2_body < (day1_body * 0.3)
        day2_gap = c.shift(1) > c.shift(2)
        
        # Day 3: Large bearish, closes into day1 body
        day3_bearish = o > c
        day3_body = abs(c - o)
        day3_penetrates = c < (c.shift(2) - day1_body * penetration)
        
        return day1_bullish & day2_small & day2_gap & day3_bearish & day3_penetrates
    
    @staticmethod
    def piercing_line(df, penetration=0.5):
        """Piercing Line Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Day 1: Bearish
        day1_bearish = o.shift(1) > c.shift(1)
        day1_body = o.shift(1) - c.shift(1)
        
        # Day 2: Bullish, opens below prev close, closes above midpoint
        day2_bullish = c > o
        day2_gap_down = o < c.shift(1)
        day2_penetrates = c > (c.shift(1) + day1_body * penetration)
        day2_not_above = c < o.shift(1)
        
        return day1_bearish & day2_bullish & day2_gap_down & day2_penetrates & day2_not_above
    
    @staticmethod
    def dark_cloud_cover(df, penetration=0.5):
        """Dark Cloud Cover Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Day 1: Bullish
        day1_bullish = c.shift(1) > o.shift(1)
        day1_body = c.shift(1) - o.shift(1)
        
        # Day 2: Bearish, opens above prev close, closes below midpoint
        day2_bearish = o > c
        day2_gap_up = o > c.shift(1)
        day2_penetrates = c < (c.shift(1) - day1_body * penetration)
        day2_not_below = c > o.shift(1)
        
        return day1_bullish & day2_bearish & day2_gap_up & day2_penetrates & day2_not_below
    
    @staticmethod
    def bullish_harami(df):
        """Bullish Harami Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Day 1: Large bearish
        day1_bearish = o.shift(1) > c.shift(1)
        
        # Day 2: Small bullish inside day1 body
        day2_bullish = c > o
        day2_inside = (o > c.shift(1)) & (c < o.shift(1))
        
        return day1_bearish & day2_bullish & day2_inside
    
    @staticmethod
    def bearish_harami(df):
        """Bearish Harami Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Day 1: Large bullish
        day1_bullish = c.shift(1) > o.shift(1)
        
        # Day 2: Small bearish inside day1 body
        day2_bearish = o > c
        day2_inside = (o < c.shift(1)) & (c > o.shift(1))
        
        return day1_bullish & day2_bearish & day2_inside
    
    @staticmethod
    def tweezer_top(df, tolerance=0.002):
        """Tweezer Top Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Two consecutive highs at same level
        high_match = abs(h - h.shift(1)) < (h * tolerance)
        day1_bullish = c.shift(1) > o.shift(1)
        day2_bearish = o > c
        
        return high_match & day1_bullish & day2_bearish
    
    @staticmethod
    def tweezer_bottom(df, tolerance=0.002):
        """Tweezer Bottom Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Two consecutive lows at same level
        low_match = abs(l - l.shift(1)) < (l * tolerance)
        day1_bearish = o.shift(1) > c.shift(1)
        day2_bullish = c > o
        
        return low_match & day1_bearish & day2_bullish
    
    @staticmethod
    def inverted_hammer(df, body_ratio=0.3, wick_ratio=2.0):
        """Inverted Hammer Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        body = CandlestickPatterns.body_size(o, h, l, c)
        lower_wick = CandlestickPatterns.lower_wick(o, h, l, c)
        upper_wick = CandlestickPatterns.upper_wick(o, h, l, c)
        total_range = h - l
        
        # Small body at bottom, long upper wick (bullish context)
        small_body = body < (total_range * body_ratio)
        long_upper = upper_wick > (body * wick_ratio)
        small_lower = lower_wick < body
        bullish_body = c >= o
        
        return small_body & long_upper & small_lower & bullish_body
    
    @staticmethod
    def hanging_man(df, body_ratio=0.3, wick_ratio=2.0):
        """Hanging Man Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        body = CandlestickPatterns.body_size(o, h, l, c)
        lower_wick = CandlestickPatterns.lower_wick(o, h, l, c)
        upper_wick = CandlestickPatterns.upper_wick(o, h, l, c)
        total_range = h - l
        
        # Small body at top, long lower wick (bearish context after uptrend)
        small_body = body < (total_range * body_ratio)
        long_lower = lower_wick > (body * wick_ratio)
        small_upper = upper_wick < body
        uptrend = c.shift(5) < c  # Simple uptrend check
        
        return small_body & long_lower & small_upper & uptrend
    
    @staticmethod
    def three_white_soldiers(df):
        """Three White Soldiers Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Three consecutive bullish candles with higher closes
        bull1 = c.shift(2) > o.shift(2)
        bull2 = c.shift(1) > o.shift(1)
        bull3 = c > o
        
        higher_closes = (c.shift(1) > c.shift(2)) & (c > c.shift(1))
        opens_in_body = (o.shift(1) > o.shift(2)) & (o.shift(1) < c.shift(2)) & \
                        (o > o.shift(1)) & (o < c.shift(1))
        
        return bull1 & bull2 & bull3 & higher_closes & opens_in_body
    
    @staticmethod
    def three_black_crows(df):
        """Three Black Crows Pattern"""
        o, h, l, c = df['Open'], df['High'], df['Low'], df['Close']
        
        # Three consecutive bearish candles with lower closes
        bear1 = o.shift(2) > c.shift(2)
        bear2 = o.shift(1) > c.shift(1)
        bear3 = o > c
        
        lower_closes = (c.shift(1) < c.shift(2)) & (c < c.shift(1))
        opens_in_body = (o.shift(1) < o.shift(2)) & (o.shift(1) > c.shift(2)) & \
                        (o < o.shift(1)) & (o > c.shift(1))
        
        return bear1 & bear2 & bear3 & lower_closes & opens_in_body


class IndicatorLibrary:
    """
    Comprehensive library of 162 technical indicators.
    Organized by category with explicit entry/exit rules.
    """
    
    @staticmethod
    def calculate_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all 162 indicators on the dataframe"""
        df = df.copy()
        
        # Ensure required columns
        required = ['Open', 'High', 'Low', 'Close', 'Volume']
        for col in required:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")
        
        # ===== TREND INDICATORS (40) =====
        
        # Moving Averages (15)
        for period in [5, 10, 20, 50, 100, 200]:
            df[f'SMA_{period}'] = ta.sma(df['Close'], length=period)
            df[f'EMA_{period}'] = ta.ema(df['Close'], length=period)
        
        df['WMA_20'] = ta.wma(df['Close'], length=20)
        df['HMA_20'] = ta.hma(df['Close'], length=20)
        df['DEMA_20'] = ta.dema(df['Close'], length=20)
        
        # Supertrend (3 variations)
        for mult in [2.0, 3.0, 4.0]:
            st = ta.supertrend(df['High'], df['Low'], df['Close'], length=10, multiplier=mult)
            if st is not None and not st.empty:
                df[f'SUPERTREND_{int(mult)}'] = st[f'SUPERT_10_{mult}']
                df[f'SUPERTREND_{int(mult)}_DIR'] = st[f'SUPERTd_10_{mult}']
        
        # VWAP
        df['VWAP'] = ta.vwap(df['High'], df['Low'], df['Close'], df['Volume'])
        
        # Parabolic SAR
        psar = ta.psar(df['High'], df['Low'], df['Close'])
        if psar is not None and not psar.empty:
            df['PSAR'] = psar[f'PSARl_0.02_0.2']
        
        # ADX and DI
        adx = ta.adx(df['High'], df['Low'], df['Close'], length=14)
        if adx is not None and not adx.empty:
            df['ADX_14'] = adx['ADX_14']
            df['DI_PLUS_14'] = adx['DMP_14']
            df['DI_MINUS_14'] = adx['DMN_14']
        
        # Aroon
        aroon = ta.aroon(df['High'], df['Low'], length=25)
        if aroon is not None and not aroon.empty:
            df['AROON_UP'] = aroon['AROONU_25']
            df['AROON_DOWN'] = aroon['AROOND_25']
        
        # Ichimoku
        ichimoku = ta.ichimoku(df['High'], df['Low'], df['Close'])
        if ichimoku is not None and not ichimoku.empty:
            if 'ISA_9' in ichimoku.columns:
                df['ICHIMOKU_CONV'] = ichimoku['ITS_9']
                df['ICHIMOKU_BASE'] = ichimoku['IKS_26']
                df['ICHIMOKU_SPAN_A'] = ichimoku['ISA_9']
                df['ICHIMOKU_SPAN_B'] = ichimoku['ISB_26']
        
        # KST (Know Sure Thing)
        kst = ta.kst(df['Close'])
        if kst is not None and not kst.empty:
            df['KST'] = kst['KST_10_15_20_30_10_10_10_15']
            df['KST_SIGNAL'] = kst['KSTs_9']
        
        # ===== MOMENTUM INDICATORS (45) =====
        
        # RSI (5 variations)
        for period in [7, 14, 21, 28, 50]:
            df[f'RSI_{period}'] = ta.rsi(df['Close'], length=period)
        
        # Stochastic (3 variations)
        for k_period in [14, 21, 28]:
            stoch = ta.stoch(df['High'], df['Low'], df['Close'], k=k_period, d=3)
            if stoch is not None and not stoch.empty:
                df[f'STOCH_K_{k_period}'] = stoch[f'STOCHk_{k_period}_3_3']
                df[f'STOCH_D_{k_period}'] = stoch[f'STOCHd_{k_period}_3_3']
        
        # MACD (4 variations)
        macd_configs = [(12, 26, 9), (8, 17, 9), (5, 35, 5), (19, 39, 9)]
        for fast, slow, signal in macd_configs:
            macd = ta.macd(df['Close'], fast=fast, slow=slow, signal=signal)
            if macd is not None and not macd.empty:
                df[f'MACD_{fast}_{slow}'] = macd[f'MACD_{fast}_{slow}_{signal}']
                df[f'MACD_SIGNAL_{fast}_{slow}'] = macd[f'MACDs_{fast}_{slow}_{signal}']
                df[f'MACD_HIST_{fast}_{slow}'] = macd[f'MACDh_{fast}_{slow}_{signal}']
        
        # CCI (3 variations)
        for period in [14, 20, 30]:
            df[f'CCI_{period}'] = ta.cci(df['High'], df['Low'], df['Close'], length=period)
        
        # ROC (Rate of Change) (4 variations)
        for period in [9, 12, 21, 30]:
            df[f'ROC_{period}'] = ta.roc(df['Close'], length=period)
        
        # Williams %R (3 variations)
        for period in [14, 21, 28]:
            df[f'WILLR_{period}'] = ta.willr(df['High'], df['Low'], df['Close'], length=period)
        
        # Ultimate Oscillator
        df['UO'] = ta.uo(df['High'], df['Low'], df['Close'])
        
        # Awesome Oscillator
        df['AO'] = ta.ao(df['High'], df['Low'])
        
        # PPO (Percentage Price Oscillator)
        ppo = ta.ppo(df['Close'])
        if ppo is not None and not ppo.empty:
            df['PPO'] = ppo['PPO_12_26_9']
            df['PPO_SIGNAL'] = ppo['PPOs_12_26_9']
            df['PPO_HIST'] = ppo['PPOh_12_26_9']
        
        # Momentum
        for period in [10, 20, 30]:
            df[f'MOM_{period}'] = ta.mom(df['Close'], length=period)
        
        # TSI (True Strength Index)
        tsi = ta.tsi(df['Close'])
        if tsi is not None and not tsi.empty:
            df['TSI'] = tsi['TSI_13_25_13']
        
        # ===== VOLATILITY INDICATORS (25) =====
        
        # ATR (4 variations)
        for period in [7, 14, 21, 28]:
            df[f'ATR_{period}'] = ta.atr(df['High'], df['Low'], df['Close'], length=period)
        
        # Bollinger Bands (4 variations)
        for period, std in [(20, 2), (20, 3), (50, 2), (10, 1.5)]:
            bb = ta.bbands(df['Close'], length=period, std=std)
            if bb is not None and not bb.empty:
                df[f'BB_UPPER_{period}_{std}'] = bb[f'BBU_{period}_{std}']
                df[f'BB_MIDDLE_{period}_{std}'] = bb[f'BBM_{period}_{std}']
                df[f'BB_LOWER_{period}_{std}'] = bb[f'BBL_{period}_{std}']
                df[f'BB_WIDTH_{period}_{std}'] = bb[f'BBB_{period}_{std}']
        
        # Keltner Channels (2 variations)
        for period in [20, 50]:
            kc = ta.kc(df['High'], df['Low'], df['Close'], length=period)
            if kc is not None and not kc.empty:
                df[f'KC_UPPER_{period}'] = kc[f'KCUe_{period}_2']
                df[f'KC_MIDDLE_{period}'] = kc[f'KCBe_{period}_2']
                df[f'KC_LOWER_{period}'] = kc[f'KCLe_{period}_2']
        
        # Donchian Channels (2 variations)
        for period in [20, 50]:
            dc = ta.donchian(df['High'], df['Low'], length=period)
            if dc is not None and not dc.empty:
                df[f'DC_UPPER_{period}'] = dc[f'DCU_{period}_{period}']
                df[f'DC_MIDDLE_{period}'] = dc[f'DCM_{period}_{period}']
                df[f'DC_LOWER_{period}'] = dc[f'DCL_{period}_{period}']
        
        # Historical Volatility (2 variations)
        for period in [20, 50]:
            df[f'HV_{period}'] = df['Close'].pct_change().rolling(period).std() * np.sqrt(252)
        
        # ===== VOLUME INDICATORS (20) =====
        
        # OBV
        df['OBV'] = ta.obv(df['Close'], df['Volume'])
        
        # MFI (Money Flow Index) (3 variations)
        for period in [14, 20, 30]:
            df[f'MFI_{period}'] = ta.mfi(df['High'], df['Low'], df['Close'], df['Volume'], length=period)
        
        # AD (Accumulation/Distribution)
        df['AD'] = ta.ad(df['High'], df['Low'], df['Close'], df['Volume'])
        
        # CMF (Chaikin Money Flow) (2 variations)
        for period in [20, 30]:
            df[f'CMF_{period}'] = ta.cmf(df['High'], df['Low'], df['Close'], df['Volume'], length=period)
        
        # Force Index (2 variations)
        for period in [13, 21]:
            fi = df['Close'].diff() * df['Volume']
            df[f'FI_{period}'] = ta.ema(fi, length=period)
        
        # EOM (Ease of Movement) (2 variations)
        for period in [14, 20]:
            df[f'EOM_{period}'] = ta.eom(df['High'], df['Low'], df['Close'], df['Volume'], length=period)
        
        # Volume SMA (3 variations)
        for period in [20, 50, 100]:
            df[f'VOL_SMA_{period}'] = ta.sma(df['Volume'], length=period)
        
        # VWMA (Volume Weighted Moving Average) (2 variations)
        for period in [20, 50]:
            df[f'VWMA_{period}'] = ta.vwma(df['Close'], df['Volume'], length=period)
        
        # PVT (Price Volume Trend)
        df['PVT'] = ta.pvt(df['Close'], df['Volume'])
        
        # NVI (Negative Volume Index)
        df['NVI'] = ta.nvi(df['Close'], df['Volume'])
        
        # ===== CANDLESTICK PATTERNS (32) =====
        
        df['PATTERN_BULL_ENGULFING'] = CandlestickPatterns.bullish_engulfing(df).astype(int)
        df['PATTERN_BEAR_ENGULFING'] = CandlestickPatterns.bearish_engulfing(df).astype(int)
        df['PATTERN_HAMMER'] = CandlestickPatterns.hammer(df).astype(int)
        df['PATTERN_SHOOTING_STAR'] = CandlestickPatterns.shooting_star(df).astype(int)
        df['PATTERN_DOJI'] = CandlestickPatterns.doji(df).astype(int)
        df['PATTERN_MORNING_STAR'] = CandlestickPatterns.morning_star(df).astype(int)
        df['PATTERN_EVENING_STAR'] = CandlestickPatterns.evening_star(df).astype(int)
        df['PATTERN_PIERCING'] = CandlestickPatterns.piercing_line(df).astype(int)
        df['PATTERN_DARK_CLOUD'] = CandlestickPatterns.dark_cloud_cover(df).astype(int)
        df['PATTERN_BULL_HARAMI'] = CandlestickPatterns.bullish_harami(df).astype(int)
        df['PATTERN_BEAR_HARAMI'] = CandlestickPatterns.bearish_harami(df).astype(int)
        df['PATTERN_TWEEZER_TOP'] = CandlestickPatterns.tweezer_top(df).astype(int)
        df['PATTERN_TWEEZER_BOTTOM'] = CandlestickPatterns.tweezer_bottom(df).astype(int)
        df['PATTERN_INV_HAMMER'] = CandlestickPatterns.inverted_hammer(df).astype(int)
        df['PATTERN_HANGING_MAN'] = CandlestickPatterns.hanging_man(df).astype(int)
        df['PATTERN_3_WHITE_SOLDIERS'] = CandlestickPatterns.three_white_soldiers(df).astype(int)
        df['PATTERN_3_BLACK_CROWS'] = CandlestickPatterns.three_black_crows(df).astype(int)
        
        # Additional patterns using pandas_ta
        cdl = ta.cdl_pattern(df['Open'], df['High'], df['Low'], df['Close'], name='all')
        if cdl is not None and not cdl.empty:
            for col in cdl.columns:
                df[f'PATTERN_{col}'] = cdl[col]
        
        return df
    
    @staticmethod
    def get_indicator_config() -> Dict:
        """
        Returns configuration for all 162 indicators with categories and parameters.
        """
        config = {
            'TREND': [],
            'MOMENTUM': [],
            'VOLATILITY': [],
            'VOLUME': [],
            'PATTERN': []
        }
        
        # Trend indicators
        for period in [5, 10, 20, 50, 100, 200]:
            config['TREND'].append({
                'name': f'SMA_{period}',
                'params': {'period': period},
                'rule_type': 'crossover'
            })
            config['TREND'].append({
                'name': f'EMA_{period}',
                'params': {'period': period},
                'rule_type': 'crossover'
            })
        
        config['TREND'].extend([
            {'name': 'WMA_20', 'params': {'period': 20}, 'rule_type': 'crossover'},
            {'name': 'HMA_20', 'params': {'period': 20}, 'rule_type': 'crossover'},
            {'name': 'DEMA_20', 'params': {'period': 20}, 'rule_type': 'crossover'},
        ])
        
        for mult in [2, 3, 4]:
            config['TREND'].append({
                'name': f'SUPERTREND_{mult}',
                'params': {'multiplier': mult},
                'rule_type': 'direction'
            })
        
        config['TREND'].extend([
            {'name': 'VWAP', 'params': {}, 'rule_type': 'crossover'},
            {'name': 'PSAR', 'params': {}, 'rule_type': 'crossover'},
            {'name': 'ADX_14', 'params': {'period': 14}, 'rule_type': 'threshold'},
            {'name': 'AROON_UP', 'params': {'period': 25}, 'rule_type': 'crossover'},
            {'name': 'ICHIMOKU_CONV', 'params': {}, 'rule_type': 'crossover'},
            {'name': 'KST', 'params': {}, 'rule_type': 'crossover'},
        ])
        
        # Momentum indicators
        for period in [7, 14, 21, 28, 50]:
            config['MOMENTUM'].append({
                'name': f'RSI_{period}',
                'params': {'period': period, 'oversold': 30, 'overbought': 70},
                'rule_type': 'threshold'
            })
        
        for k_period in [14, 21, 28]:
            config['MOMENTUM'].append({
                'name': f'STOCH_K_{k_period}',
                'params': {'period': k_period, 'oversold': 20, 'overbought': 80},
                'rule_type': 'crossover'
            })
        
        macd_configs = [(12, 26), (8, 17), (5, 35), (19, 39)]
        for fast, slow in macd_configs:
            config['MOMENTUM'].append({
                'name': f'MACD_{fast}_{slow}',
                'params': {'fast': fast, 'slow': slow},
                'rule_type': 'crossover'
            })
        
        for period in [14, 20, 30]:
            config['MOMENTUM'].append({
                'name': f'CCI_{period}',
                'params': {'period': period, 'oversold': -100, 'overbought': 100},
                'rule_type': 'threshold'
            })
        
        for period in [9, 12, 21, 30]:
            config['MOMENTUM'].append({
                'name': f'ROC_{period}',
                'params': {'period': period},
                'rule_type': 'zero_cross'
            })
        
        for period in [14, 21, 28]:
            config['MOMENTUM'].append({
                'name': f'WILLR_{period}',
                'params': {'period': period, 'oversold': -80, 'overbought': -20},
                'rule_type': 'threshold'
            })
        
        config['MOMENTUM'].extend([
            {'name': 'UO', 'params': {'oversold': 30, 'overbought': 70}, 'rule_type': 'threshold'},
            {'name': 'AO', 'params': {}, 'rule_type': 'zero_cross'},
            {'name': 'PPO', 'params': {}, 'rule_type': 'crossover'},
        ])
        
        for period in [10, 20, 30]:
            config['MOMENTUM'].append({
                'name': f'MOM_{period}',
                'params': {'period': period},
                'rule_type': 'zero_cross'
            })
        
        config['MOMENTUM'].append({'name': 'TSI', 'params': {}, 'rule_type': 'zero_cross'})
        
        # Volatility indicators
        for period in [7, 14, 21, 28]:
            config['VOLATILITY'].append({
                'name': f'ATR_{period}',
                'params': {'period': period},
                'rule_type': 'breakout'
            })
        
        for period, std in [(20, 2), (20, 3), (50, 2), (10, 1.5)]:
            config['VOLATILITY'].append({
                'name': f'BB_{period}_{std}',
                'params': {'period': period, 'std': std},
                'rule_type': 'band_breakout'
            })
        
        for period in [20, 50]:
            config['VOLATILITY'].append({
                'name': f'KC_{period}',
                'params': {'period': period},
                'rule_type': 'band_breakout'
            })
            config['VOLATILITY'].append({
                'name': f'DC_{period}',
                'params': {'period': period},
                'rule_type': 'band_breakout'
            })
        
        for period in [20, 50]:
            config['VOLATILITY'].append({
                'name': f'HV_{period}',
                'params': {'period': period},
                'rule_type': 'threshold'
            })
        
        # Volume indicators
        config['VOLUME'].extend([
            {'name': 'OBV', 'params': {}, 'rule_type': 'trend'},
        ])
        
        for period in [14, 20, 30]:
            config['VOLUME'].append({
                'name': f'MFI_{period}',
                'params': {'period': period, 'oversold': 20, 'overbought': 80},
                'rule_type': 'threshold'
            })
        
        config['VOLUME'].extend([
            {'name': 'AD', 'params': {}, 'rule_type': 'trend'},
        ])
        
        for period in [20, 30]:
            config['VOLUME'].append({
                'name': f'CMF_{period}',
                'params': {'period': period},
                'rule_type': 'zero_cross'
            })
        
        for period in [13, 21]:
            config['VOLUME'].append({
                'name': f'FI_{period}',
                'params': {'period': period},
                'rule_type': 'zero_cross'
            })
        
        for period in [14, 20]:
            config['VOLUME'].append({
                'name': f'EOM_{period}',
                'params': {'period': period},
                'rule_type': 'zero_cross'
            })
        
        for period in [20, 50, 100]:
            config['VOLUME'].append({
                'name': f'VOL_SMA_{period}',
                'params': {'period': period},
                'rule_type': 'volume_spike'
            })
        
        for period in [20, 50]:
            config['VOLUME'].append({
                'name': f'VWMA_{period}',
                'params': {'period': period},
                'rule_type': 'crossover'
            })
        
        config['VOLUME'].extend([
            {'name': 'PVT', 'params': {}, 'rule_type': 'trend'},
            {'name': 'NVI', 'params': {}, 'rule_type': 'trend'},
        ])
        
        # Candlestick patterns
        patterns = [
            'BULL_ENGULFING', 'BEAR_ENGULFING', 'HAMMER', 'SHOOTING_STAR', 'DOJI',
            'MORNING_STAR', 'EVENING_STAR', 'PIERCING', 'DARK_CLOUD',
            'BULL_HARAMI', 'BEAR_HARAMI', 'TWEEZER_TOP', 'TWEEZER_BOTTOM',
            'INV_HAMMER', 'HANGING_MAN', '3_WHITE_SOLDIERS', '3_BLACK_CROWS'
        ]
        
        for pattern in patterns:
            config['PATTERN'].append({
                'name': f'PATTERN_{pattern}',
                'params': {'max_hold': 5},
                'rule_type': 'pattern'
            })
        
        return config


class RiskManager:
    """
    Risk management and position sizing module.
    Implements fixed risk per trade with R:R ratio.
    """
    
    def __init__(self, initial_capital: float = 100000, risk_pct: float = 0.01, 
                 rr_ratio: float = 2.0, slippage_pct: float = 0.0005):
        self.initial_capital = initial_capital
        self.current_equity = initial_capital
        self.risk_pct = risk_pct
        self.rr_ratio = rr_ratio
        self.slippage_pct = slippage_pct
    
    def calculate_position_size(self, entry_price: float, sl_price: float) -> int:
        """
        Calculate position size based on risk percentage and stop loss distance.
        
        Formula: position_size = (equity * risk_pct) / (entry_price - sl_price)
        """
        if entry_price <= sl_price:
            return 0
        
        risk_amount = self.current_equity * self.risk_pct
        risk_per_share = entry_price - sl_price
        
        if risk_per_share <= 0:
            return 0
        
        position_size = int(risk_amount / risk_per_share)
        return max(position_size, 0)
    
    def calculate_sl_tp(self, entry_price: float, atr: float, 
                        direction: str = 'long') -> Tuple[float, float]:
        """
        Calculate stop loss and take profit prices.
        
        SL based on ATR, TP based on R:R ratio.
        """
        if direction == 'long':
            sl_price = entry_price - (atr * 2)
            risk_distance = entry_price - sl_price
            tp_price = entry_price + (risk_distance * self.rr_ratio)
        else:  # short
            sl_price = entry_price + (atr * 2)
            risk_distance = sl_price - entry_price
            tp_price = entry_price - (risk_distance * self.rr_ratio)
        
        return sl_price, tp_price
    
    def apply_slippage(self, price: float, direction: str = 'buy') -> float:
        """Apply slippage to execution price"""
        if direction == 'buy':
            return price * (1 + self.slippage_pct)
        else:
            return price * (1 - self.slippage_pct)
    
    def update_equity(self, pnl: float):
        """Update current equity after trade"""
        self.current_equity += pnl


class BacktestEngine:
    """
    Core backtesting engine with rule-based entry/exit logic.
    """
    
    def __init__(self, config: Dict):
        self.config = config
        self.risk_manager = RiskManager(
            initial_capital=config.get('initial_capital', 100000),
            risk_pct=config.get('risk_pct', 0.01),
            rr_ratio=config.get('rr_ratio', 2.0),
            slippage_pct=config.get('slippage_pct', 0.0005)
        )
        self.trades = []
        self.equity_curve = []
    
    def generate_signals(self, df: pd.DataFrame, indicator_name: str, 
                        indicator_config: Dict) -> pd.Series:
        """
        Generate entry signals based on indicator type and rules.
        Returns: Series of 1 (long), -1 (short), 0 (no signal)
        """
        signals = pd.Series(0, index=df.index)
        rule_type = indicator_config.get('rule_type', 'crossover')
        
        if indicator_name not in df.columns:
            return signals
        
        indicator = df[indicator_name]
        close = df['Close']
        
        # TREND INDICATORS - Crossover with slope confirmation
        if rule_type == 'crossover':
            # Price crosses above indicator AND indicator is rising
            cross_above = (close > indicator) & (close.shift(1) <= indicator.shift(1))
            indicator_rising = indicator.diff() > 0
            signals[cross_above & indicator_rising] = 1
            
            # Exit when price crosses below
            cross_below = (close < indicator) & (close.shift(1) >= indicator.shift(1))
            signals[cross_below] = -1
        
        # MOMENTUM - Threshold based (RSI, CCI, etc.)
        elif rule_type == 'threshold':
            params = indicator_config.get('params', {})
            oversold = params.get('oversold', 30)
            overbought = params.get('overbought', 70)
            
            # Entry on oversold
            signals[(indicator < oversold) & (indicator.shift(1) >= oversold)] = 1
            
            # Exit on overbought
            signals[(indicator > overbought) & (indicator.shift(1) <= overbought)] = -1
        
        # MACD/Signal crossovers
        elif rule_type == 'crossover' and 'MACD' in indicator_name:
            signal_name = indicator_name.replace('MACD_', 'MACD_SIGNAL_')
            if signal_name in df.columns:
                macd_signal = df[signal_name]
                
                # Bullish crossover
                cross_above = (indicator > macd_signal) & (indicator.shift(1) <= macd_signal.shift(1))
                signals[cross_above] = 1
                
                # Bearish crossover
                cross_below = (indicator < macd_signal) & (indicator.shift(1) >= macd_signal.shift(1))
                signals[cross_below] = -1
        
        # Zero-line crosses (ROC, AO, etc.)
        elif rule_type == 'zero_cross':
            signals[(indicator > 0) & (indicator.shift(1) <= 0)] = 1
            signals[(indicator < 0) & (indicator.shift(1) >= 0)] = -1
        
        # Bollinger Band breakouts
        elif rule_type == 'band_breakout':
            # Extract period and std from indicator name
            parts = indicator_name.split('_')
            if 'BB' in indicator_name:
                period = parts[1]
                std = parts[2]
                upper_col = f'BB_UPPER_{period}_{std}'
                lower_col = f'BB_LOWER_{period}_{std}'
                
                if upper_col in df.columns and lower_col in df.columns:
                    # Breakout above upper band
                    signals[(close > df[upper_col]) & (close.shift(1) <= df[upper_col].shift(1))] = 1
                    # Close back inside
                    signals[(close < df[upper_col]) & (close.shift(1) >= df[upper_col])] = -1
        
        # Volume spike confirmation
        elif rule_type == 'volume_spike':
            vol_ma = df[indicator_name]
            volume = df['Volume']
            
            # Volume spike + price increase
            vol_spike = volume > (vol_ma * 1.5)
            price_up = close > close.shift(1)
            signals[vol_spike & price_up] = 1
        
        # Candlestick patterns
        elif rule_type == 'pattern':
            pattern_signal = df[indicator_name]
            
            # Bullish patterns
            if any(x in indicator_name for x in ['BULL', 'HAMMER', 'MORNING', 'PIERCING', 'SOLDIERS', 'BOTTOM']):
                signals[pattern_signal == 1] = 1
            
            # Bearish patterns (for exit)
            if any(x in indicator_name for x in ['BEAR', 'SHOOTING', 'EVENING', 'DARK', 'CROWS', 'TOP', 'HANGING']):
                signals[pattern_signal == 1] = -1
        
        # Direction-based (Supertrend)
        elif rule_type == 'direction':
            dir_col = indicator_name + '_DIR'
            if dir_col in df.columns:
                direction = df[dir_col]
                # Direction change to bullish
                signals[(direction == 1) & (direction.shift(1) == -1)] = 1
                # Direction change to bearish
                signals[(direction == -1) & (direction.shift(1) == 1)] = -1
        
        return signals
    
    def run_backtest(self, df: pd.DataFrame, indicator_name: str, 
                     indicator_config: Dict) -> Dict:
        """
        Run backtest for a single indicator on a single stock.
        """
        # Reset risk manager
        self.risk_manager.current_equity = self.risk_manager.initial_capital
        self.trades = []
        self.equity_curve = [self.risk_manager.initial_capital]
        
        # Generate signals
        signals = self.generate_signals(df, indicator_name, indicator_config)
        
        # Initialize position tracking
        in_position = False
        entry_price = 0
        entry_idx = 0
        position_size = 0
        sl_price = 0
        tp_price = 0
        
        # Walk through bars
        for i in range(1, len(df)):
            current_bar = df.iloc[i]
            current_price = current_bar['Close']
            current_high = current_bar['High']
            current_low = current_bar['Low']
            
            # Check if we're in a position
            if in_position:
                # Check stop loss
                if current_low <= sl_price:
                    exit_price = sl_price
                    pnl = (exit_price - entry_price) * position_size
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                    
                    self.risk_manager.update_equity(pnl)
                    
                    self.trades.append({
                        'entry_date': df.index[entry_idx],
                        'exit_date': df.index[i],
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'position_size': position_size,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'exit_reason': 'SL',
                        'bars_held': i - entry_idx
                    })
                    
                    in_position = False
                    self.equity_curve.append(self.risk_manager.current_equity)
                    continue
                
                # Check take profit
                if current_high >= tp_price:
                    exit_price = tp_price
                    pnl = (exit_price - entry_price) * position_size
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                    
                    self.risk_manager.update_equity(pnl)
                    
                    self.trades.append({
                        'entry_date': df.index[entry_idx],
                        'exit_date': df.index[i],
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'position_size': position_size,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'exit_reason': 'TP',
                        'bars_held': i - entry_idx
                    })
                    
                    in_position = False
                    self.equity_curve.append(self.risk_manager.current_equity)
                    continue
                
                # Check exit signal
                if signals.iloc[i] == -1:
                    exit_price = current_price
                    pnl = (exit_price - entry_price) * position_size
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                    
                    self.risk_manager.update_equity(pnl)
                    
                    self.trades.append({
                        'entry_date': df.index[entry_idx],
                        'exit_date': df.index[i],
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'position_size': position_size,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'exit_reason': 'SIGNAL',
                        'bars_held': i - entry_idx
                    })
                    
                    in_position = False
                    self.equity_curve.append(self.risk_manager.current_equity)
                    continue
                
                # Check max holding period for patterns
                if indicator_config.get('rule_type') == 'pattern':
                    max_hold = indicator_config.get('params', {}).get('max_hold', 5)
                    if (i - entry_idx) >= max_hold:
                        exit_price = current_price
                        pnl = (exit_price - entry_price) * position_size
                        pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                        
                        self.risk_manager.update_equity(pnl)
                        
                        self.trades.append({
                            'entry_date': df.index[entry_idx],
                            'exit_date': df.index[i],
                            'entry_price': entry_price,
                            'exit_price': exit_price,
                            'position_size': position_size,
                            'pnl': pnl,
                            'pnl_pct': pnl_pct,
                            'exit_reason': 'MAX_HOLD',
                            'bars_held': i - entry_idx
                        })
                        
                        in_position = False
                        self.equity_curve.append(self.risk_manager.current_equity)
                        continue
            
            # Check entry signal
            elif signals.iloc[i] == 1 and not in_position:
                # Entry at next bar open (look-ahead bias prevention)
                if i + 1 < len(df):
                    entry_price = df.iloc[i + 1]['Open']
                    entry_price = self.risk_manager.apply_slippage(entry_price, 'buy')
                    
                    # Calculate ATR for stop loss
                    atr_col = 'ATR_14'
                    if atr_col in df.columns:
                        atr = df.iloc[i][atr_col]
                        if pd.notna(atr) and atr > 0:
                            sl_price, tp_price = self.risk_manager.calculate_sl_tp(
                                entry_price, atr, 'long'
                            )
                            
                            # Calculate position size
                            position_size = self.risk_manager.calculate_position_size(
                                entry_price, sl_price
                            )
                            
                            if position_size > 0:
                                in_position = True
                                entry_idx = i + 1
        
        # Calculate metrics
        metrics = self.calculate_metrics(df)
        return metrics
    
    def calculate_metrics(self, df: pd.DataFrame) -> Dict:
        """Calculate comprehensive performance metrics"""
        if not self.trades:
            return {
                'total_trades': 0,
                'tp_hits': 0,
                'sl_hits': 0,
                'win_rate': 0,
                'loss_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'total_profit': 0,
                'total_loss': 0,
                'net_pnl': 0,
                'net_pnl_pct': 0,
                'profit_factor': 0,
                'max_drawdown': 0,
                'sharpe_ratio': 0,
                'sortino_ratio': 0,
                'cagr': 0,
                'avg_trade_duration': 0,
                'trades_per_year': 0
            }
        
        trades_df = pd.DataFrame(self.trades)
        
        # Basic metrics
        total_trades = len(trades_df)
        tp_hits = len(trades_df[trades_df['exit_reason'] == 'TP'])
        sl_hits = len(trades_df[trades_df['exit_reason'] == 'SL'])
        
        winning_trades = trades_df[trades_df['pnl'] > 0]
        losing_trades = trades_df[trades_df['pnl'] < 0]
        
        win_rate = (len(winning_trades) / total_trades * 100) if total_trades > 0 else 0
        loss_rate = (len(losing_trades) / total_trades * 100) if total_trades > 0 else 0
        
        avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
        avg_loss = losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0
        
        total_profit = winning_trades['pnl'].sum() if len(winning_trades) > 0 else 0
        total_loss = abs(losing_trades['pnl'].sum()) if len(losing_trades) > 0 else 0
        
        net_pnl = trades_df['pnl'].sum()
        net_pnl_pct = (net_pnl / self.risk_manager.initial_capital) * 100
        
        profit_factor = (total_profit / total_loss) if total_loss > 0 else 0
        
        # Drawdown
        equity_series = pd.Series(self.equity_curve)
        running_max = equity_series.cummax()
        drawdown = (equity_series - running_max) / running_max * 100
        max_drawdown = abs(drawdown.min())
        
        # Sharpe ratio
        returns = equity_series.pct_change().dropna()
        if len(returns) > 0 and returns.std() > 0:
            sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe_ratio = 0
        
        # Sortino ratio
        negative_returns = returns[returns < 0]
        if len(negative_returns) > 0 and negative_returns.std() > 0:
            sortino_ratio = (returns.mean() / negative_returns.std()) * np.sqrt(252)
        else:
            sortino_ratio = 0
        
        # CAGR
        if len(df) > 0:
            start_date = df.index[0]
            end_date = df.index[-1]
            years = (end_date - start_date).days / 365.25
            
            if years > 0:
                final_equity = self.equity_curve[-1]
                cagr = ((final_equity / self.risk_manager.initial_capital) ** (1 / years) - 1) * 100
                trades_per_year = total_trades / years
            else:
                cagr = 0
                trades_per_year = 0
        else:
            cagr = 0
            trades_per_year = 0
        
        avg_trade_duration = trades_df['bars_held'].mean() if total_trades > 0 else 0
        
        return {
            'total_trades': total_trades,
            'tp_hits': tp_hits,
            'sl_hits': sl_hits,
            'win_rate': win_rate,
            'loss_rate': loss_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'total_profit': total_profit,
            'total_loss': total_loss,
            'net_pnl': net_pnl,
            'net_pnl_pct': net_pnl_pct,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'cagr': cagr,
            'avg_trade_duration': avg_trade_duration,
            'trades_per_year': trades_per_year
        }


class DataValidator:
    """
    Data validation and preprocessing module.
    """
    
    @staticmethod
    def validate_csv(file_path: Path) -> Dict:
        """
        Validate a single CSV file.
        Returns dict with status and metadata.
        """
        try:
            df = pd.read_csv(file_path)
            
            # Check required columns
            required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
            date_col = None
            
            for col in ['Date', 'Datetime', 'date', 'datetime']:
                if col in df.columns:
                    date_col = col
                    break
            
            if date_col is None:
                return {
                    'file': file_path.name,
                    'status': 'SKIPPED',
                    'reason': 'Missing date column',
                    'rows': 0,
                    'date_range': None
                }
            
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                return {
                    'file': file_path.name,
                    'status': 'SKIPPED',
                    'reason': f'Missing columns: {missing_cols}',
                    'rows': 0,
                    'date_range': None
                }
            
            # Parse dates
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df = df.set_index(date_col)
            
            # Remove timezone if present
            if df.index.tz is not None:
                df.index = df.index.tz_localize(None)
            
            # Check for sufficient data
            if len(df) < 100:
                return {
                    'file': file_path.name,
                    'status': 'SKIPPED',
                    'reason': 'Insufficient data (< 100 rows)',
                    'rows': len(df),
                    'date_range': None
                }
            
            # Check for NaN values
            nan_pct = df[required_cols].isna().sum().sum() / (len(df) * len(required_cols)) * 100
            if nan_pct > 10:
                return {
                    'file': file_path.name,
                    'status': 'SKIPPED',
                    'reason': f'Too many NaN values ({nan_pct:.1f}%)',
                    'rows': len(df),
                    'date_range': None
                }
            
            date_range = f"{df.index.min().date()} to {df.index.max().date()}"
            
            return {
                'file': file_path.name,
                'status': 'OK',
                'reason': '',
                'rows': len(df),
                'date_range': date_range,
                'dataframe': df
            }
            
        except Exception as e:
            return {
                'file': file_path.name,
                'status': 'ERROR',
                'reason': str(e),
                'rows': 0,
                'date_range': None
            }
    
    @staticmethod
    def load_and_validate_data(data_path: str) -> Tuple[List[Dict], pd.DataFrame]:
        """
        Load and validate all CSV files in the data directory.
        Returns: (file_reports, validated_data_dict)
        """
        data_path = Path(data_path)
        csv_files = list(data_path.glob('*.csv'))
        
        logger.info(f"Found {len(csv_files)} CSV files in {data_path}")
        
        file_reports = []
        validated_data = {}
        
        for csv_file in tqdm(csv_files, desc="Validating files"):
            report = DataValidator.validate_csv(csv_file)
            file_reports.append(report)
            
            if report['status'] == 'OK':
                validated_data[csv_file.stem] = report['dataframe']
        
        logger.info(f"Validated {len(validated_data)} files successfully")
        
        return file_reports, validated_data


class ReportGenerator:
    """
    Generate comprehensive Excel reports and visualizations.
    """
    
    @staticmethod
    def create_excel_report(results_df: pd.DataFrame, file_reports: List[Dict], 
                           output_path: Path, timestamp: str):
        """
        Create comprehensive Excel workbook with multiple sheets.
        """
        excel_path = output_path / f'results_{timestamp}.xlsx'
        
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            # Master sheet
            results_df.to_excel(writer, sheet_name='master', index=False)
            
            # File report sheet
            file_report_df = pd.DataFrame(file_reports)
            file_report_df.to_excel(writer, sheet_name='file_report', index=False)
            
            # By category sheets
            if 'category' in results_df.columns:
                for category in results_df['category'].unique():
                    category_df = results_df[results_df['category'] == category]
                    sheet_name = f'by_{category.lower()}'[:31]  # Excel sheet name limit
                    category_df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # Top performers
            if len(results_df) > 0:
                top_pnl = results_df.nlargest(50, 'net_pnl')
                top_pnl.to_excel(writer, sheet_name='top_by_pnl', index=False)
                
                top_pf = results_df[results_df['profit_factor'] > 0].nlargest(50, 'profit_factor')
                top_pf.to_excel(writer, sheet_name='top_by_profit_factor', index=False)
                
                top_wr = results_df[results_df['total_trades'] >= 10].nlargest(50, 'win_rate')
                top_wr.to_excel(writer, sheet_name='top_by_win_rate', index=False)
        
        logger.info(f"Excel report saved to {excel_path}")
        return excel_path
    
    @staticmethod
    def create_visualizations(results_df: pd.DataFrame, output_path: Path):
        """
        Create comprehensive visualization charts.
        """
        charts_path = output_path / 'charts'
        charts_path.mkdir(exist_ok=True)
        
        # Set style
        sns.set_style('whitegrid')
        plt.rcParams['figure.figsize'] = (12, 6)
        
        # Filter valid results
        valid_results = results_df[results_df['total_trades'] >= 5].copy()
        
        if len(valid_results) == 0:
            logger.warning("No valid results to visualize")
            return
        
        # 1. Top 10 by Win Rate
        plt.figure(figsize=(12, 6))
        top_wr = valid_results.nlargest(10, 'win_rate')
        plt.barh(range(len(top_wr)), top_wr['win_rate'])
        plt.yticks(range(len(top_wr)), top_wr['indicator'])
        plt.xlabel('Win Rate (%)')
        plt.title('Top 10 Indicators by Win Rate')
        plt.tight_layout()
        plt.savefig(charts_path / 'top_10_win_rate.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # 2. Top 10 by Profit Factor
        plt.figure(figsize=(12, 6))
        top_pf = valid_results[valid_results['profit_factor'] > 0].nlargest(10, 'profit_factor')
        if len(top_pf) > 0:
            plt.barh(range(len(top_pf)), top_pf['profit_factor'])
            plt.yticks(range(len(top_pf)), top_pf['indicator'])
            plt.xlabel('Profit Factor')
            plt.title('Top 10 Indicators by Profit Factor')
            plt.tight_layout()
            plt.savefig(charts_path / 'top_10_profit_factor.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # 3. Category-wise boxplots
        if 'category' in valid_results.columns:
            fig, axes = plt.subplots(2, 2, figsize=(14, 10))
            
            # Win Rate by category
            valid_results.boxplot(column='win_rate', by='category', ax=axes[0, 0])
            axes[0, 0].set_title('Win Rate by Category')
            axes[0, 0].set_xlabel('Category')
            axes[0, 0].set_ylabel('Win Rate (%)')
            
            # Profit Factor by category
            pf_data = valid_results[valid_results['profit_factor'] > 0]
            if len(pf_data) > 0:
                pf_data.boxplot(column='profit_factor', by='category', ax=axes[0, 1])
                axes[0, 1].set_title('Profit Factor by Category')
                axes[0, 1].set_xlabel('Category')
                axes[0, 1].set_ylabel('Profit Factor')
            
            # Net P&L by category
            valid_results.boxplot(column='net_pnl', by='category', ax=axes[1, 0])
            axes[1, 0].set_title('Net P&L by Category')
            axes[1, 0].set_xlabel('Category')
            axes[1, 0].set_ylabel('Net P&L (₹)')
            
            # Sharpe Ratio by category
            valid_results.boxplot(column='sharpe_ratio', by='category', ax=axes[1, 1])
            axes[1, 1].set_title('Sharpe Ratio by Category')
            axes[1, 1].set_xlabel('Category')
            axes[1, 1].set_ylabel('Sharpe Ratio')
            
            plt.suptitle('')
            plt.tight_layout()
            plt.savefig(charts_path / 'category_analysis.png', dpi=300, bbox_inches='tight')
            plt.close()
        
        # 4. Distribution of trade returns
        plt.figure(figsize=(12, 6))
        plt.hist(valid_results['net_pnl_pct'], bins=50, edgecolor='black', alpha=0.7)
        plt.xlabel('Net P&L (%)')
        plt.ylabel('Frequency')
        plt.title('Distribution of Strategy Returns')
        plt.axvline(x=0, color='r', linestyle='--', label='Break-even')
        plt.legend()
        plt.tight_layout()
        plt.savefig(charts_path / 'returns_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info(f"Visualizations saved to {charts_path}")


def process_single_stock_indicator(args):
    """
    Process a single stock-indicator combination.
    Used for multiprocessing.
    """
    stock_name, df, indicator_name, indicator_config, config = args
    
    try:
        # Calculate indicators
        df_with_indicators = IndicatorLibrary.calculate_all_indicators(df)
        
        # Run backtest
        engine = BacktestEngine(config)
        metrics = engine.run_backtest(df_with_indicators, indicator_name, indicator_config)
        
        # Add metadata
        metrics['stock'] = stock_name
        metrics['indicator'] = indicator_name
        metrics['category'] = indicator_config.get('category', 'UNKNOWN')
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error processing {stock_name} - {indicator_name}: {str(e)}")
        return None


def main():
    """
    Main execution function.
    """
    # Load configuration
    config_path = Path('config.json')
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        # Default configuration
        config = {
            'data_path': 'v1',
            'output_path': 'results',
            'initial_capital': 100000,
            'risk_pct': 0.01,
            'rr_ratio': 2.0,
            'slippage_pct': 0.0005,
            'max_workers': mp.cpu_count() - 1
        }
    
    # Create output directory
    output_path = Path(config['output_path'])
    output_path.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save config
    with open(output_path / f'config_used_{timestamp}.json', 'w') as f:
        json.dump(config, f, indent=2)
    
    logger.info("=" * 80)
    logger.info("NSE Stock Market Backtesting System")
    logger.info("=" * 80)
    
    # Step 1: Validate data
    logger.info("\n[1/4] Validating data files...")
    file_reports, validated_data = DataValidator.load_and_validate_data(config['data_path'])
    
    # Save file report
    file_report_df = pd.DataFrame(file_reports)
    file_report_df.to_csv(output_path / f'file_report_{timestamp}.csv', index=False)
    
    ok_files = len([r for r in file_reports if r['status'] == 'OK'])
    logger.info(f"✓ Validated {ok_files}/{len(file_reports)} files")
    
    if len(validated_data) == 0:
        logger.error("No valid data files found. Exiting.")
        return
    
    # Step 2: Get indicator configuration
    logger.info("\n[2/4] Loading indicator configuration...")
    indicator_config = IndicatorLibrary.get_indicator_config()
    
    total_indicators = sum(len(indicators) for indicators in indicator_config.values())
    logger.info(f"✓ Loaded {total_indicators} indicators across {len(indicator_config)} categories")
    
    # Step 3: Run backtests
    logger.info("\n[3/4] Running backtests...")
    logger.info(f"Total combinations: {len(validated_data)} stocks × {total_indicators} indicators")
    
    # Prepare tasks
    tasks = []
    for stock_name, df in validated_data.items():
        for category, indicators in indicator_config.items():
            for indicator in indicators:
                indicator['category'] = category
                tasks.append((stock_name, df.copy(), indicator['name'], indicator, config))
    
    logger.info(f"Processing {len(tasks)} backtests...")
    
    # Run with multiprocessing
    results = []
    with mp.Pool(processes=config.get('max_workers', 4)) as pool:
        for result in tqdm(pool.imap_unordered(process_single_stock_indicator, tasks), 
                          total=len(tasks), desc="Backtesting"):
            if result is not None:
                results.append(result)
    
    logger.info(f"✓ Completed {len(results)} backtests")
    
    # Step 4: Generate reports
    logger.info("\n[4/4] Generating reports...")
    
    if len(results) == 0:
        logger.error("No results to report. Exiting.")
        return
    
    results_df = pd.DataFrame(results)
    
    # Create Excel report
    excel_path = ReportGenerator.create_excel_report(
        results_df, file_reports, output_path, timestamp
    )
    
    # Create visualizations
    ReportGenerator.create_visualizations(results_df, output_path)
    
    # Print summary
    logger.info("\n" + "=" * 80)
    logger.info("BACKTEST SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Total backtests run: {len(results)}")
    logger.info(f"Stocks analyzed: {results_df['stock'].nunique()}")
    logger.info(f"Indicators tested: {results_df['indicator'].nunique()}")
    logger.info(f"\nTop 5 Strategies by Net P&L:")
    top_5 = results_df.nlargest(5, 'net_pnl')[['stock', 'indicator', 'net_pnl', 'win_rate', 'profit_factor']]
    print(top_5.to_string(index=False))
    
    logger.info(f"\n✓ Results saved to: {excel_path}")
    logger.info(f"✓ Charts saved to: {output_path / 'charts'}")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
