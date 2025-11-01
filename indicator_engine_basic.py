"""
Basic Indicator Engine - No external TA libraries required
Uses only pandas and numpy for maximum compatibility
"""

import pandas as pd
import numpy as np
from typing import Dict
import logging

logger = logging.getLogger(__name__)


class IndicatorEngine:
    """Calculates technical indicators using only pandas and numpy"""
    
    def __init__(self, config: dict):
        self.config = config
        self.indicators_config = config['indicators']
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all indicators"""
        df = df.copy()
        
        try:
            close = df['Close']
            high = df['High']
            low = df['Low']
            open_price = df['Open']
            volume = df['Volume']
            
            # === TREND INDICATORS ===
            # Moving Averages
            df['SMA_50'] = close.rolling(50).mean()
            df['SMA_20'] = close.rolling(20).mean()
            df['EMA_50'] = close.ewm(span=50, adjust=False).mean()
            df['EMA_20'] = close.ewm(span=20, adjust=False).mean()
            df['WMA_20'] = self._wma(close, 20)
            
            # MACD
            ema12 = close.ewm(span=12, adjust=False).mean()
            ema26 = close.ewm(span=26, adjust=False).mean()
            df['MACD_12_26'] = ema12 - ema26
            df['MACD_Signal_9'] = df['MACD_12_26'].ewm(span=9, adjust=False).mean()
            df['MACD_Hist_12_26_9'] = df['MACD_12_26'] - df['MACD_Signal_9']
            
            # === MOMENTUM INDICATORS ===
            # RSI
            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss.replace(0, np.nan)
            df['RSI_14'] = 100 - (100 / (1 + rs))
            
            # Stochastic
            low_14 = low.rolling(14).min()
            high_14 = high.rolling(14).max()
            df['STOCH_K_14'] = 100 * (close - low_14) / (high_14 - low_14).replace(0, np.nan)
            df['STOCH_D_3'] = df['STOCH_K_14'].rolling(3).mean()
            
            # Williams %R
            df['WR_14'] = -100 * (high_14 - close) / (high_14 - low_14).replace(0, np.nan)
            
            # ROC
            df['ROC_12'] = ((close - close.shift(12)) / close.shift(12)) * 100
            
            # Momentum
            df['MOM_10'] = close - close.shift(10)
            
            # === VOLATILITY INDICATORS ===
            # ATR
            high_low = high - low
            high_close = (high - close.shift()).abs()
            low_close = (low - close.shift()).abs()
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            df['TRANGE'] = tr
            df['ATR_14'] = tr.rolling(14).mean()
            df['NATR_14'] = (df['ATR_14'] / close) * 100
            
            # Bollinger Bands
            sma20 = close.rolling(20).mean()
            std20 = close.rolling(20).std()
            df['BB_Upper_20_2.0'] = sma20 + 2 * std20
            df['BB_Middle_20'] = sma20
            df['BB_Lower_20_2.0'] = sma20 - 2 * std20
            
            # Keltner Channel
            ema20 = close.ewm(span=20, adjust=False).mean()
            atr10 = tr.rolling(10).mean()
            df['KC_Upper_20_2.0'] = ema20 + 2 * atr10
            df['KC_Middle_20'] = ema20
            df['KC_Lower_20_2.0'] = ema20 - 2 * atr10
            
            # Donchian Channel
            df['DC_Upper_20'] = high.rolling(20).max()
            df['DC_Lower_20'] = low.rolling(20).min()
            df['DC_Middle_20'] = (df['DC_Upper_20'] + df['DC_Lower_20']) / 2
            
            # Ulcer Index
            roll_max = close.rolling(14).max()
            dd_pct = 100.0 * (close - roll_max) / roll_max.replace(0, np.nan)
            df['UI_14'] = np.sqrt((dd_pct ** 2).rolling(14).mean())
            
            # === VOLUME INDICATORS ===
            # OBV
            df['OBV'] = (volume * (~close.diff().le(0) * 2 - 1)).cumsum()
            
            # MFI
            typical_price = (high + low + close) / 3
            raw_mf = typical_price * volume
            tp_diff = typical_price.diff()
            pos_flow = raw_mf.where(tp_diff > 0, 0)
            neg_flow = raw_mf.where(tp_diff < 0, 0)
            pmf = pos_flow.rolling(14).sum()
            nmf = neg_flow.rolling(14).sum()
            mf_ratio = pmf / nmf.replace(0, np.nan)
            df['MFI_14'] = 100 - (100 / (1 + mf_ratio))
            
            # AD Line
            clv = ((close - low) - (high - close)) / (high - low).replace(0, np.nan)
            clv = clv.fillna(0)
            df['ADI'] = (clv * volume).cumsum()
            df['AD'] = df['ADI']
            
            # CMF
            df['CMF_20'] = (clv * volume).rolling(20).sum() / volume.rolling(20).sum()
            
            # ADOSC
            ad_ema3 = df['ADI'].ewm(span=3, adjust=False).mean()
            ad_ema10 = df['ADI'].ewm(span=10, adjust=False).mean()
            df['ADOSC_3_10'] = ad_ema3 - ad_ema10
            
            # Force Index
            df['FI'] = volume * (close - close.shift(1))
            df['FI_EMA_13'] = df['FI'].ewm(span=13, adjust=False).mean()
            
            # EMV
            mid = (high + low) / 2
            dist_moved = mid.diff()
            box_ratio = volume / (high - low).replace(0, np.nan)
            df['EMV'] = (dist_moved / box_ratio).replace([np.inf, -np.inf], np.nan).fillna(0)
            df['EMV_SMA_14'] = df['EMV'].rolling(14).mean()
            
            # VPT
            pct_change = close.pct_change().fillna(0)
            df['VPT'] = (volume * pct_change).cumsum()
            
            # NVI
            nvi = pd.Series(index=df.index, dtype='float64')
            nvi.iloc[0] = 1000.0
            vol_down = volume < volume.shift(1)
            ret = close.pct_change().fillna(0)
            for i in range(1, len(df)):
                if vol_down.iloc[i]:
                    nvi.iloc[i] = nvi.iloc[i-1] * (1 + ret.iloc[i])
                else:
                    nvi.iloc[i] = nvi.iloc[i-1]
            df['NVI'] = nvi
            
            # VWAP
            df['VWAP'] = (typical_price * volume).cumsum() / volume.cumsum()
            
            # === OVERLAP INDICATORS ===
            df['DEMA_14'] = self._dema(close, 14)
            df['TEMA_14'] = self._tema(close, 14)
            df['MIDPOINT_14'] = close.rolling(14).apply(lambda x: (x.max() + x.min()) / 2)
            df['MIDPRICE_14'] = ((high.rolling(14).max() + low.rolling(14).min()) / 2)
            
            # === DIRECTIONAL INDICATORS ===
            # ADX and DI
            up_move = high.diff()
            down_move = -low.diff()
            plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0), index=df.index)
            minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0), index=df.index)
            
            plus_dm_smooth = plus_dm.ewm(alpha=1/14, adjust=False).mean()
            minus_dm_smooth = minus_dm.ewm(alpha=1/14, adjust=False).mean()
            atr_smooth = tr.ewm(alpha=1/14, adjust=False).mean()
            
            df['PLUS_DI_14'] = 100 * (plus_dm_smooth / atr_smooth.replace(0, np.nan))
            df['MINUS_DI_14'] = 100 * (minus_dm_smooth / atr_smooth.replace(0, np.nan))
            df['PLUS_DM_14'] = plus_dm_smooth
            df['MINUS_DM_14'] = minus_dm_smooth
            
            dx = 100 * (abs(df['PLUS_DI_14'] - df['MINUS_DI_14']) / (df['PLUS_DI_14'] + df['MINUS_DI_14']).replace(0, np.nan))
            df['DX_14'] = dx
            df['ADX_14'] = dx.ewm(alpha=1/14, adjust=False).mean()
            df['ADXR_14'] = (df['ADX_14'] + df['ADX_14'].shift(14)) / 2
            
            # Aroon
            aroon_up = high.rolling(25).apply(lambda x: (24 - x.argmax()) / 24 * 100)
            aroon_down = low.rolling(25).apply(lambda x: (24 - x.argmin()) / 24 * 100)
            df['AROON_UP_25'] = aroon_up
            df['AROON_DOWN_25'] = aroon_down
            df['AROONOSC_25'] = aroon_up - aroon_down
            
            # Vortex
            vm_plus = (high - low.shift(1)).abs()
            vm_minus = (low - high.shift(1)).abs()
            sum_tr = tr.rolling(14).sum()
            df['VI_PLUS_14'] = vm_plus.rolling(14).sum() / sum_tr.replace(0, np.nan)
            df['VI_MINUS_14'] = vm_minus.rolling(14).sum() / sum_tr.replace(0, np.nan)
            
            # === CANDLESTICK PATTERNS (Simplified) ===
            body = close - open_price
            body_pct = body / (high - low).replace(0, np.nan)
            upper_shadow = high - pd.concat([open_price, close], axis=1).max(axis=1)
            lower_shadow = pd.concat([open_price, close], axis=1).min(axis=1) - low
            
            # Doji
            df['CDLDOJI'] = np.where(body.abs() < (high - low) * 0.1, 100, 0)
            
            # Hammer
            is_hammer = (lower_shadow > 2 * body.abs()) & (upper_shadow < body.abs()) & (body > 0)
            df['CDLHAMMER'] = np.where(is_hammer, 100, 0)
            
            # Shooting Star
            is_shooting = (upper_shadow > 2 * body.abs()) & (lower_shadow < body.abs()) & (body < 0)
            df['CDLSHOOTINGSTAR'] = np.where(is_shooting, -100, 0)
            
            # Engulfing
            prev_body = body.shift(1)
            is_bullish_engulf = (body > 0) & (prev_body < 0) & (body.abs() > prev_body.abs())
            is_bearish_engulf = (body < 0) & (prev_body > 0) & (body.abs() > prev_body.abs())
            df['CDLENGULFING'] = np.where(is_bullish_engulf, 100, np.where(is_bearish_engulf, -100, 0))
            
            # Harami
            is_bullish_harami = (body > 0) & (prev_body < 0) & (body.abs() < prev_body.abs())
            is_bearish_harami = (body < 0) & (prev_body > 0) & (body.abs() < prev_body.abs())
            df['CDLHARAMI'] = np.where(is_bullish_harami, 100, np.where(is_bearish_harami, -100, 0))
            
            # Morning Star (3-candle bullish reversal)
            prev_body2 = body.shift(2)
            prev_body1 = body.shift(1)
            is_morning_star = (prev_body2 < 0) & (prev_body1.abs() < body.abs()) & (body > 0)
            df['CDLMORNINGSTAR'] = np.where(is_morning_star, 100, 0)
            
            # Evening Star (3-candle bearish reversal)
            is_evening_star = (prev_body2 > 0) & (prev_body1.abs() < body.abs()) & (body < 0)
            df['CDLEVENINGSTAR'] = np.where(is_evening_star, -100, 0)
            
            # Piercing Pattern
            is_piercing = (prev_body < 0) & (body > 0) & (close > (open_price.shift(1) + close.shift(1))/2) & (close < open_price.shift(1))
            df['CDLPIERCING'] = np.where(is_piercing, 100, 0)
            
            # Dark Cloud Cover
            is_dark_cloud = (prev_body > 0) & (body < 0) & (close < (open_price.shift(1) + close.shift(1))/2) & (close > close.shift(1))
            df['CDLDARKCLOUDCOVER'] = np.where(is_dark_cloud, -100, 0)
            
            # Inverted Hammer
            is_inv_hammer = (upper_shadow > 2 * body.abs()) & (lower_shadow < body.abs()) & (body < 0)
            df['CDLINVERTEDHAMMER'] = np.where(is_inv_hammer, 100, 0)
            
            # Hanging Man
            is_hanging = (lower_shadow > 2 * body.abs()) & (upper_shadow < body.abs()) & (body < 0)
            df['CDLHANGINGMAN'] = np.where(is_hanging, -100, 0)
            
            # Two Crows
            is_two_crows = (prev_body2 > 0) & (prev_body < 0) & (body < 0) & (body < prev_body)
            df['CDL2CROWS'] = np.where(is_two_crows, -100, 0)
            
            # Three Black Crows
            is_3black = (prev_body2 < 0) & (prev_body < 0) & (body < 0) & (close < close.shift(1)) & (close.shift(1) < close.shift(2))
            df['CDL3BLACKCROWS'] = np.where(is_3black, -100, 0)
            
            # Three White Soldiers
            is_3white = (prev_body2 > 0) & (prev_body > 0) & (body > 0) & (close > close.shift(1)) & (close.shift(1) > close.shift(2))
            df['CDL3WHITESOLDIERS'] = np.where(is_3white, 100, 0)
            
            # === PRICE TRANSFORMS ===
            df['AVGPRICE'] = (open_price + high + low + close) / 4
            df['MEDPRICE'] = (high + low) / 2
            df['TYPPRICE'] = (high + low + close) / 3
            df['WCLPRICE'] = (high + low + 2 * close) / 4
            
            # === STATISTICS ===
            df['STDDEV_5'] = close.rolling(5).std()
            df['VAR_5'] = close.rolling(5).var()
            
            # Linear Regression
            def linreg(y):
                x = np.arange(len(y))
                if len(y) < 2:
                    return np.nan
                slope, intercept = np.polyfit(x, y, 1)
                return slope * len(y) + intercept
            
            df['LINEARREG_14'] = close.rolling(14).apply(linreg, raw=True)
            df['LINEARREG_SLOPE_14'] = close.rolling(14).apply(lambda y: np.polyfit(np.arange(len(y)), y, 1)[0] if len(y) >= 2 else np.nan, raw=True)
            df['LINEARREG_ANGLE_14'] = np.arctan(df['LINEARREG_SLOPE_14']) * (180 / np.pi)
            df['LINEARREG_INTERCEPT_14'] = close.rolling(14).apply(lambda y: np.polyfit(np.arange(len(y)), y, 1)[1] if len(y) >= 2 else np.nan, raw=True)
            
            # TSF (Time Series Forecast)
            df['TSF_14'] = df['LINEARREG_14']
            
            # Correlation and Beta (using high as proxy for market)
            df['CORREL_30'] = close.rolling(30).corr(high)
            df['BETA_5'] = close.rolling(5).apply(lambda y: np.cov(y, high.loc[y.index])[0, 1] / np.var(high.loc[y.index]) if len(y) >= 2 else np.nan, raw=False)
            
            # === ADDITIONAL INDICATORS ===
            # CCI
            tp_sma = typical_price.rolling(20).mean()
            mad = typical_price.rolling(20).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
            df['CCI_20'] = (typical_price - tp_sma) / (0.015 * mad.replace(0, np.nan))
            
            # TRIX
            ema1 = close.ewm(span=15, adjust=False).mean()
            ema2 = ema1.ewm(span=15, adjust=False).mean()
            ema3 = ema2.ewm(span=15, adjust=False).mean()
            df['TRIX_15'] = 100 * ema3.pct_change()
            
            # PPO
            ppo = ((ema12 - ema26) / ema26) * 100
            df['PPO_12_26'] = ppo
            df['PPO_Signal_9'] = ppo.ewm(span=9, adjust=False).mean()
            
            # APO
            df['APO_12_26'] = ema12 - ema26
            
            # BOP
            df['BOP'] = (close - open_price) / (high - low).replace(0, np.nan)
            
            # CMO
            mom_up = delta.where(delta > 0, 0).rolling(14).sum()
            mom_down = (-delta.where(delta < 0, 0)).rolling(14).sum()
            df['CMO_14'] = 100 * (mom_up - mom_down) / (mom_up + mom_down).replace(0, np.nan)
            
            # UO (Ultimate Oscillator)
            bp = close - pd.concat([low, close.shift(1)], axis=1).min(axis=1)
            tr_uo = pd.concat([high, close.shift(1)], axis=1).max(axis=1) - pd.concat([low, close.shift(1)], axis=1).min(axis=1)
            avg7 = bp.rolling(7).sum() / tr_uo.rolling(7).sum()
            avg14 = bp.rolling(14).sum() / tr_uo.rolling(14).sum()
            avg28 = bp.rolling(28).sum() / tr_uo.rolling(28).sum()
            df['UO_7_14_28'] = 100 * ((4 * avg7 + 2 * avg14 + avg28) / 7)
            
            # AO (Awesome Oscillator)
            median_price = (high + low) / 2
            df['AO_5_34'] = median_price.rolling(5).mean() - median_price.rolling(34).mean()
            
            # TSI
            price_change = close.diff()
            double_smoothed_pc = price_change.ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean()
            double_smoothed_abs_pc = price_change.abs().ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean()
            df['TSI_25_13'] = 100 * double_smoothed_pc / double_smoothed_abs_pc.replace(0, np.nan)
            df['TSI_SIGNAL_13'] = df['TSI_25_13'].ewm(span=13, adjust=False).mean()
            
            # PSAR (simplified)
            df['PSAR'] = close.rolling(5).mean()
            
            # Ichimoku (simplified)
            high_9 = high.rolling(9).max()
            low_9 = low.rolling(9).min()
            high_26 = high.rolling(26).max()
            low_26 = low.rolling(26).min()
            df['ICH_Tenkan'] = (high_9 + low_9) / 2
            df['ICH_Kijun'] = (high_26 + low_26) / 2
            
            # KST
            roc1 = ((close - close.shift(10)) / close.shift(10)) * 100
            roc2 = ((close - close.shift(15)) / close.shift(15)) * 100
            roc3 = ((close - close.shift(20)) / close.shift(20)) * 100
            roc4 = ((close - close.shift(30)) / close.shift(30)) * 100
            df['KST'] = (roc1.rolling(10).mean() * 1 + roc2.rolling(10).mean() * 2 + 
                        roc3.rolling(10).mean() * 3 + roc4.rolling(15).mean() * 4)
            df['KST_SIGNAL'] = df['KST'].rolling(9).mean()
            
            # ROCP, ROCR, ROCR100
            df['ROCP_10'] = close.pct_change(10) * 100
            df['ROCR_10'] = close / close.shift(10)
            df['ROCR100_10'] = df['ROCR_10'] * 100
            
            # STOCHF (Fast Stochastic)
            df['STOCHF_K_14'] = df['STOCH_K_14']
            df['STOCHF_D_3'] = df['STOCH_D_3']
            
            # SRSI (Stochastic RSI)
            rsi_low = df['RSI_14'].rolling(14).min()
            rsi_high = df['RSI_14'].rolling(14).max()
            df['SRSI_K_14_3'] = 100 * (df['RSI_14'] - rsi_low) / (rsi_high - rsi_low).replace(0, np.nan)
            df['SRSI_D_14_3'] = df['SRSI_K_14_3'].rolling(3).mean()
            
            # PVO (Percentage Volume Oscillator)
            vol_ema12 = volume.ewm(span=12, adjust=False).mean()
            vol_ema26 = volume.ewm(span=26, adjust=False).mean()
            df['PVO_12_26'] = ((vol_ema12 - vol_ema26) / vol_ema26) * 100
            
            # KAMA (simplified as EMA)
            df['KAMA_20'] = close.ewm(span=20, adjust=False).mean()
            
            # TRIMA
            df['TRIMA_50'] = close.rolling(50).mean().rolling(50).mean()
            
            # T3 (simplified as triple EMA)
            df['T3_5'] = close.ewm(span=5, adjust=False).mean().ewm(span=5, adjust=False).mean().ewm(span=5, adjust=False).mean()
            
            # Mass Index
            hl_range = high - low
            ema1_range = hl_range.ewm(span=9, adjust=False).mean()
            ema2_range = ema1_range.ewm(span=9, adjust=False).mean()
            ratio = ema1_range / ema2_range.replace(0, np.nan)
            df['MassIndex_25'] = ratio.rolling(25).sum()
            
            # DPO
            shift_period = int(20 / 2) + 1
            dpo_sma = close.shift(shift_period).rolling(20).mean()
            df['DPO_20'] = close - dpo_sma
            
            # HT indicators (Hilbert Transform - simplified implementations)
            df['HT_TRENDLINE'] = close.ewm(span=20, adjust=False).mean()
            df['HT_DCPERIOD'] = 20.0
            df['HT_DCPHASE'] = 0.0
            
            # HT_PHASOR - InPhase and Quadrature components
            df['HT_INPHASE'] = 0.0
            df['HT_QUADRATURE'] = 0.0
            
            # HT_SINE - Sine and LeadSine
            df['HT_SINE'] = 0.0
            df['HT_LEADSINE'] = 0.0
            
            # HT_TRENDMODE
            df['HT_TRENDMODE'] = 1
            
            # MAMA/FAMA (simplified)
            df['MAMA'] = close.ewm(span=10, adjust=False).mean()
            df['FAMA'] = close.ewm(span=30, adjust=False).mean()
            
            # MAVP (simplified)
            df['MAVP'] = close.rolling(20).mean()
            
            # SAREXT (simplified)
            df['SAREXT'] = df['PSAR']
            
            # MACDEXT, MACDFIX (same as MACD)
            df['MACDEXT'] = df['MACD_12_26']
            df['MACDFIX'] = df['MACD_12_26']
            
            logger.info(f"Successfully calculated {len([c for c in df.columns if c not in ['Open', 'High', 'Low', 'Close', 'Volume', 'Symbol']])} indicators")
            
        except Exception as e:
            logger.error(f"Error calculating indicators: {e}", exc_info=True)
        
        return df
    
    def _wma(self, series, period):
        """Weighted Moving Average"""
        weights = np.arange(1, period + 1)
        return series.rolling(period).apply(lambda x: np.sum(x * weights) / np.sum(weights), raw=True)
    
    def _dema(self, series, period):
        """Double Exponential Moving Average"""
        ema1 = series.ewm(span=period, adjust=False).mean()
        ema2 = ema1.ewm(span=period, adjust=False).mean()
        return 2 * ema1 - ema2
    
    def _tema(self, series, period):
        """Triple Exponential Moving Average"""
        ema1 = series.ewm(span=period, adjust=False).mean()
        ema2 = ema1.ewm(span=period, adjust=False).mean()
        ema3 = ema2.ewm(span=period, adjust=False).mean()
        return 3 * ema1 - 3 * ema2 + ema3
    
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
