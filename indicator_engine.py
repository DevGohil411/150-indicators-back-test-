"""
Comprehensive Indicator Engine
Implements all 162 technical indicators including 61 candlestick patterns
"""

import pandas as pd
import numpy as np
import pandas_ta as ta
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class IndicatorEngine:
    """Calculates all technical indicators"""
    
    def __init__(self, config: dict):
        self.config = config
        self.indicators_config = config['indicators']
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all 162 indicators for the given dataframe
        
        Parameters:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with all indicator columns added
        """
        df = df.copy()
        
        # Extract OHLCV arrays
        open_prices = df['Open'].values
        high_prices = df['High'].values
        low_prices = df['Low'].values
        close_prices = df['Close'].values
        volume = df['Volume'].values
        
        # Calculate each category
        df = self._add_volume_indicators(df, open_prices, high_prices, low_prices, close_prices, volume)
        df = self._add_volatility_indicators(df, high_prices, low_prices, close_prices)
        df = self._add_trend_indicators(df, open_prices, high_prices, low_prices, close_prices, volume)
        df = self._add_momentum_indicators(df, high_prices, low_prices, close_prices, volume)
        df = self._add_overlap_indicators(df, close_prices)
        df = self._add_cycle_indicators(df, close_prices)
        df = self._add_price_transform_indicators(df, open_prices, high_prices, low_prices, close_prices)
        df = self._add_statistics_indicators(df, high_prices, low_prices, close_prices)
        df = self._add_pattern_indicators(df, open_prices, high_prices, low_prices, close_prices)
        
        return df
    
    def _add_volume_indicators(self, df, open_p, high, low, close, volume):
        """Add volume-based indicators"""
        try:
            # Money Flow Index
            mfi = ta.mfi(pd.Series(high), pd.Series(low), pd.Series(close), pd.Series(volume), length=14)
            df['MFI_14'] = mfi.values if mfi is not None else np.nan
            
            # Accumulation/Distribution Index
            ad = ta.ad(pd.Series(high), pd.Series(low), pd.Series(close), pd.Series(volume))
            df['ADI'] = ad.values if ad is not None else np.nan
            df['AD'] = df['ADI']  # Alias
            
            # On-Balance Volume
            obv = ta.obv(pd.Series(close), pd.Series(volume))
            df['OBV'] = obv.values if obv is not None else np.nan
            
            # Chaikin A/D Oscillator
            adosc = ta.adosc(pd.Series(high), pd.Series(low), pd.Series(close), pd.Series(volume), fast=3, slow=10)
            df['ADOSC_3_10'] = adosc.values if adosc is not None else np.nan
            
            # Chaikin Money Flow (custom calculation)
            mfm = ((close - low) - (high - close)) / (high - low)
            mfm = mfm.fillna(0)
            mfv = mfm * volume
            df['CMF_20'] = mfv.rolling(20).sum() / volume.rolling(20).sum()
            
            # Force Index (custom)
            df['FI'] = volume * (close - pd.Series(close).shift(1))
            df['FI_EMA_13'] = talib.EMA(df['FI'].values, timeperiod=13)
            
            # Ease of Movement (custom)
            mid = (high + low) / 2
            dist_moved = pd.Series(mid).diff()
            box_ratio = volume / (high - low + 0.0001)
            df['EMV'] = dist_moved / box_ratio
            df['EMV_SMA_14'] = talib.SMA(df['EMV'].values, timeperiod=14)
            
            # Volume Price Trend (custom)
            pct_change = pd.Series(close).pct_change().fillna(0)
            df['VPT'] = (volume * pct_change).cumsum()
            
            # Negative Volume Index (custom)
            nvi = pd.Series(index=df.index, dtype='float64')
            nvi.iloc[0] = 1000.0
            vol_series = pd.Series(volume)
            vol_down = vol_series < vol_series.shift(1)
            ret = pd.Series(close).pct_change().fillna(0)
            for i in range(1, len(df)):
                if vol_down.iloc[i]:
                    nvi.iloc[i] = nvi.iloc[i-1] * (1 + ret.iloc[i])
                else:
                    nvi.iloc[i] = nvi.iloc[i-1]
            df['NVI'] = nvi
            
            # VWAP (custom - daily reset)
            tp = (high + low + close) / 3
            df['VWAP'] = (tp * volume).cumsum() / volume.cumsum()
            
        except Exception as e:
            logger.warning(f"Error calculating volume indicators: {e}")
        
        return df
    
    def _add_volatility_indicators(self, df, high, low, close):
        """Add volatility indicators"""
        try:
            # True Range
            df['TRANGE'] = talib.TRANGE(high, low, close)
            
            # Average True Range
            df['ATR_14'] = talib.ATR(high, low, close, timeperiod=14)
            
            # Normalized ATR
            df['NATR_14'] = talib.NATR(high, low, close, timeperiod=14)
            
            # Bollinger Bands
            upper, middle, lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
            df['BB_Upper_20_2.0'] = upper
            df['BB_Middle_20'] = middle
            df['BB_Lower_20_2.0'] = lower
            
            # Keltner Channel (custom using ATR)
            ema20 = talib.EMA(close, timeperiod=20)
            atr10 = talib.ATR(high, low, close, timeperiod=10)
            df['KC_Middle_20'] = ema20
            df['KC_Upper_20_2.0'] = ema20 + 2.0 * atr10
            df['KC_Lower_20_2.0'] = ema20 - 2.0 * atr10
            
            # Donchian Channel
            df['DC_Upper_20'] = pd.Series(high).rolling(20).max()
            df['DC_Lower_20'] = pd.Series(low).rolling(20).min()
            df['DC_Middle_20'] = (df['DC_Upper_20'] + df['DC_Lower_20']) / 2
            
            # Ulcer Index (custom)
            close_series = pd.Series(close)
            roll_max = close_series.rolling(14).max()
            dd_pct = 100.0 * (close_series - roll_max) / roll_max
            df['UI_14'] = np.sqrt((dd_pct ** 2).rolling(14).mean())
            
        except Exception as e:
            logger.warning(f"Error calculating volatility indicators: {e}")
        
        return df
    
    def _add_trend_indicators(self, df, open_p, high, low, close, volume):
        """Add trend indicators"""
        try:
            # Moving Averages
            df['SMA_50'] = talib.SMA(close, timeperiod=50)
            df['EMA_50'] = talib.EMA(close, timeperiod=50)
            df['WMA_20'] = talib.WMA(close, timeperiod=20)
            df['TRIMA_50'] = talib.TRIMA(close, timeperiod=50)
            df['T3_5'] = talib.T3(close, timeperiod=5, vfactor=0.7)
            df['KAMA_20'] = talib.KAMA(close, timeperiod=20)
            
            # MACD
            macd, signal, hist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
            df['MACD_12_26'] = macd
            df['MACD_Signal_9'] = signal
            df['MACD_Hist_12_26_9'] = hist
            
            # MACD Extended
            macdext, signalext, histext = talib.MACDEXT(close, fastperiod=12, fastmatype=0, 
                                                         slowperiod=26, slowmatype=0, 
                                                         signalperiod=9, signalmatype=0)
            df['MACDEXT'] = macdext
            
            # MACD Fix
            macdfix, signalfix, histfix = talib.MACDFIX(close, signalperiod=9)
            df['MACDFIX'] = macdfix
            
            # ADX and Directional Movement
            df['ADX_14'] = talib.ADX(high, low, close, timeperiod=14)
            df['ADXR_14'] = talib.ADXR(high, low, close, timeperiod=14)
            df['PLUS_DI_14'] = talib.PLUS_DI(high, low, close, timeperiod=14)
            df['MINUS_DI_14'] = talib.MINUS_DI(high, low, close, timeperiod=14)
            df['PLUS_DM_14'] = talib.PLUS_DM(high, low, timeperiod=14)
            df['MINUS_DM_14'] = talib.MINUS_DM(high, low, timeperiod=14)
            df['DX_14'] = talib.DX(high, low, close, timeperiod=14)
            
            # Aroon
            aroon_down, aroon_up = talib.AROON(high, low, timeperiod=25)
            df['AROON_UP_25'] = aroon_up
            df['AROON_DOWN_25'] = aroon_down
            df['AROONOSC_25'] = talib.AROONOSC(high, low, timeperiod=25)
            
            # Parabolic SAR
            df['PSAR'] = talib.SAR(high, low, acceleration=0.02, maximum=0.2)
            df['SAREXT'] = talib.SAREXT(high, low, startvalue=0, offsetonreverse=0,
                                        accelerationinitlong=0.02, accelerationlong=0.02,
                                        accelerationmaxlong=0.2, accelerationinitshort=0.02,
                                        accelerationshort=0.02, accelerationmaxshort=0.2)
            
            # CCI
            df['CCI_20'] = talib.CCI(high, low, close, timeperiod=20)
            
            # TRIX
            df['TRIX_15'] = talib.TRIX(close, timeperiod=15)
            
            # Mass Index (custom)
            hl_range = pd.Series(high - low)
            ema1 = hl_range.ewm(span=9, adjust=False).mean()
            ema2 = ema1.ewm(span=9, adjust=False).mean()
            ratio = ema1 / ema2.replace(0, np.nan)
            df['MassIndex_25'] = ratio.rolling(25).sum()
            
            # DPO
            df['DPO_20'] = talib.DX(high, low, close, timeperiod=20)  # Placeholder
            close_series = pd.Series(close)
            shift_period = int(20 / 2) + 1
            dpo_sma = close_series.shift(shift_period).rolling(20).mean()
            df['DPO_20'] = close_series - dpo_sma
            
            # KST Oscillator (custom)
            roc1 = talib.ROC(close, timeperiod=10)
            roc2 = talib.ROC(close, timeperiod=15)
            roc3 = talib.ROC(close, timeperiod=20)
            roc4 = talib.ROC(close, timeperiod=30)
            kst = (talib.SMA(roc1, 10) * 1 + talib.SMA(roc2, 10) * 2 + 
                   talib.SMA(roc3, 10) * 3 + talib.SMA(roc4, 15) * 4)
            df['KST'] = kst
            df['KST_SIGNAL'] = talib.SMA(kst, timeperiod=9)
            
            # Ichimoku
            high_9 = pd.Series(high).rolling(9).max()
            low_9 = pd.Series(low).rolling(9).min()
            high_26 = pd.Series(high).rolling(26).max()
            low_26 = pd.Series(low).rolling(26).min()
            high_52 = pd.Series(high).rolling(52).max()
            low_52 = pd.Series(low).rolling(52).min()
            
            df['ICH_Tenkan'] = (high_9 + low_9) / 2
            df['ICH_Kijun'] = (high_26 + low_26) / 2
            df['ICH_SenkouA'] = ((df['ICH_Tenkan'] + df['ICH_Kijun']) / 2).shift(26)
            df['ICH_SenkouB'] = ((high_52 + low_52) / 2).shift(26)
            
            # Vortex Indicator
            vm_plus = (pd.Series(high) - pd.Series(low).shift(1)).abs()
            vm_minus = (pd.Series(low) - pd.Series(high).shift(1)).abs()
            tr = talib.TRANGE(high, low, close)
            sum_tr = pd.Series(tr).rolling(14).sum()
            df['VI_PLUS_14'] = vm_plus.rolling(14).sum() / sum_tr
            df['VI_MINUS_14'] = vm_minus.rolling(14).sum() / sum_tr
            
            # Hilbert Transform Trendline
            df['HT_TRENDLINE'] = talib.HT_TRENDLINE(close)
            
            # MAMA
            mama, fama = talib.MAMA(close, fastlimit=0.5, slowlimit=0.05)
            df['MAMA'] = mama
            df['FAMA'] = fama
            
            # MAVP (using variable period based on ATR)
            periods = np.clip(df['ATR_14'].values / close * 100, 2, 30).astype(int)
            df['MAVP'] = talib.MAVP(close, periods, minperiod=2, maxperiod=30, matype=0)
            
        except Exception as e:
            logger.warning(f"Error calculating trend indicators: {e}")
        
        return df
    
    def _add_momentum_indicators(self, df, high, low, close, volume):
        """Add momentum indicators"""
        try:
            # RSI
            df['RSI_14'] = talib.RSI(close, timeperiod=14)
            
            # Stochastic
            slowk, slowd = talib.STOCH(high, low, close, fastk_period=14, 
                                       slowk_period=3, slowk_matype=0, 
                                       slowd_period=3, slowd_matype=0)
            df['STOCH_K_14'] = slowk
            df['STOCH_D_3'] = slowd
            
            # Stochastic Fast
            fastk, fastd = talib.STOCHF(high, low, close, fastk_period=14, 
                                        fastd_period=3, fastd_matype=0)
            df['STOCHF_K_14'] = fastk
            df['STOCHF_D_3'] = fastd
            
            # Stochastic RSI
            fastk_rsi, fastd_rsi = talib.STOCHRSI(close, timeperiod=14, 
                                                  fastk_period=3, fastd_period=3, fastd_matype=0)
            df['SRSI_K_14_3'] = fastk_rsi
            df['SRSI_D_14_3'] = fastd_rsi
            
            # Williams %R
            df['WR_14'] = talib.WILLR(high, low, close, timeperiod=14)
            
            # Ultimate Oscillator
            df['UO_7_14_28'] = talib.ULTOSC(high, low, close, timeperiod1=7, 
                                            timeperiod2=14, timeperiod3=28)
            
            # ROC family
            df['ROC_12'] = talib.ROC(close, timeperiod=12)
            df['ROCP_10'] = talib.ROCP(close, timeperiod=10)
            df['ROCR_10'] = talib.ROCR(close, timeperiod=10)
            df['ROCR100_10'] = talib.ROCR100(close, timeperiod=10)
            
            # Momentum
            df['MOM_10'] = talib.MOM(close, timeperiod=10)
            
            # CMO
            df['CMO_14'] = talib.CMO(close, timeperiod=14)
            
            # PPO
            df['PPO_12_26'] = talib.PPO(close, fastperiod=12, slowperiod=26, matype=0)
            df['PPO_Signal_9'] = talib.EMA(df['PPO_12_26'].values, timeperiod=9)
            
            # PVO (custom - PPO on volume)
            df['PVO_12_26'] = talib.PPO(volume, fastperiod=12, slowperiod=26, matype=0)
            
            # APO
            df['APO_12_26'] = talib.APO(close, fastperiod=12, slowperiod=26, matype=0)
            
            # BOP
            df['BOP'] = talib.BOP(open_p, high, low, close)
            
            # Awesome Oscillator (custom)
            ao = talib.SMA(((high + low) / 2), timeperiod=5) - talib.SMA(((high + low) / 2), timeperiod=34)
            df['AO_5_34'] = ao
            
            # TSI (custom)
            price_change = pd.Series(close).diff()
            double_smoothed_pc = price_change.ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean()
            double_smoothed_abs_pc = price_change.abs().ewm(span=25, adjust=False).mean().ewm(span=13, adjust=False).mean()
            df['TSI_25_13'] = 100 * double_smoothed_pc / double_smoothed_abs_pc
            df['TSI_SIGNAL_13'] = df['TSI_25_13'].ewm(span=13, adjust=False).mean()
            
        except Exception as e:
            logger.warning(f"Error calculating momentum indicators: {e}")
        
        return df
    
    def _add_overlap_indicators(self, df, close):
        """Add overlap studies"""
        try:
            df['DEMA_14'] = talib.DEMA(close, timeperiod=14)
            df['TEMA_14'] = talib.TEMA(close, timeperiod=14)
            df['MIDPOINT_14'] = talib.MIDPOINT(close, timeperiod=14)
            df['MIDPRICE_14'] = talib.MIDPRICE(df['High'].values, df['Low'].values, timeperiod=14)
        except Exception as e:
            logger.warning(f"Error calculating overlap indicators: {e}")
        
        return df
    
    def _add_cycle_indicators(self, df, close):
        """Add cycle indicators (Hilbert Transform)"""
        try:
            df['HT_DCPERIOD'] = talib.HT_DCPERIOD(close)
            df['HT_DCPHASE'] = talib.HT_DCPHASE(close)
            inphase, quadrature = talib.HT_PHASOR(close)
            df['HT_INPHASE'] = inphase
            df['HT_QUADRATURE'] = quadrature
            sine, leadsine = talib.HT_SINE(close)
            df['HT_SINE'] = sine
            df['HT_LEADSINE'] = leadsine
            df['HT_TRENDMODE'] = talib.HT_TRENDMODE(close)
        except Exception as e:
            logger.warning(f"Error calculating cycle indicators: {e}")
        
        return df
    
    def _add_price_transform_indicators(self, df, open_p, high, low, close):
        """Add price transform indicators"""
        try:
            df['AVGPRICE'] = talib.AVGPRICE(open_p, high, low, close)
            df['MEDPRICE'] = talib.MEDPRICE(high, low)
            df['TYPPRICE'] = talib.TYPPRICE(high, low, close)
            df['WCLPRICE'] = talib.WCLPRICE(high, low, close)
        except Exception as e:
            logger.warning(f"Error calculating price transform indicators: {e}")
        
        return df
    
    def _add_statistics_indicators(self, df, high, low, close):
        """Add statistical functions"""
        try:
            # Beta (using high as market proxy)
            df['BETA_5'] = talib.BETA(high, close, timeperiod=5)
            
            # Correlation
            df['CORREL_30'] = talib.CORREL(high, low, timeperiod=30)
            
            # Linear Regression
            df['LINEARREG_14'] = talib.LINEARREG(close, timeperiod=14)
            df['LINEARREG_ANGLE_14'] = talib.LINEARREG_ANGLE(close, timeperiod=14)
            df['LINEARREG_INTERCEPT_14'] = talib.LINEARREG_INTERCEPT(close, timeperiod=14)
            df['LINEARREG_SLOPE_14'] = talib.LINEARREG_SLOPE(close, timeperiod=14)
            
            # Standard Deviation
            df['STDDEV_5'] = talib.STDDEV(close, timeperiod=5, nbdev=1)
            
            # Time Series Forecast
            df['TSF_14'] = talib.TSF(close, timeperiod=14)
            
            # Variance
            df['VAR_5'] = talib.VAR(close, timeperiod=5, nbdev=1)
            
        except Exception as e:
            logger.warning(f"Error calculating statistics indicators: {e}")
        
        return df
    
    def _add_pattern_indicators(self, df, open_p, high, low, close):
        """Add all 61 candlestick pattern recognition indicators"""
        try:
            # All TA-Lib candlestick patterns
            df['CDL2CROWS'] = talib.CDL2CROWS(open_p, high, low, close)
            df['CDL3BLACKCROWS'] = talib.CDL3BLACKCROWS(open_p, high, low, close)
            df['CDL3INSIDE'] = talib.CDL3INSIDE(open_p, high, low, close)
            df['CDL3LINESTRIKE'] = talib.CDL3LINESTRIKE(open_p, high, low, close)
            df['CDL3OUTSIDE'] = talib.CDL3OUTSIDE(open_p, high, low, close)
            df['CDL3STARSINSOUTH'] = talib.CDL3STARSINSOUTH(open_p, high, low, close)
            df['CDL3WHITESOLDIERS'] = talib.CDL3WHITESOLDIERS(open_p, high, low, close)
            df['CDLABANDONEDBABY'] = talib.CDLABANDONEDBABY(open_p, high, low, close, penetration=0.3)
            df['CDLADVANCEBLOCK'] = talib.CDLADVANCEBLOCK(open_p, high, low, close)
            df['CDLBELTHOLD'] = talib.CDLBELTHOLD(open_p, high, low, close)
            df['CDLBREAKAWAY'] = talib.CDLBREAKAWAY(open_p, high, low, close)
            df['CDLCLOSINGMARUBOZU'] = talib.CDLCLOSINGMARUBOZU(open_p, high, low, close)
            df['CDLCONCEALBABYSWALL'] = talib.CDLCONCEALBABYSWALL(open_p, high, low, close)
            df['CDLCOUNTERATTACK'] = talib.CDLCOUNTERATTACK(open_p, high, low, close)
            df['CDLDARKCLOUDCOVER'] = talib.CDLDARKCLOUDCOVER(open_p, high, low, close, penetration=0.3)
            df['CDLDOJI'] = talib.CDLDOJI(open_p, high, low, close)
            df['CDLDOJISTAR'] = talib.CDLDOJISTAR(open_p, high, low, close)
            df['CDLDRAGONFLYDOJI'] = talib.CDLDRAGONFLYDOJI(open_p, high, low, close)
            df['CDLENGULFING'] = talib.CDLENGULFING(open_p, high, low, close)
            df['CDLEVENINGDOJISTAR'] = talib.CDLEVENINGDOJISTAR(open_p, high, low, close, penetration=0.3)
            df['CDLEVENINGSTAR'] = talib.CDLEVENINGSTAR(open_p, high, low, close, penetration=0.3)
            df['CDLGAPSIDESIDEWHITE'] = talib.CDLGAPSIDESIDEWHITE(open_p, high, low, close)
            df['CDLGRAVESTONEDOJI'] = talib.CDLGRAVESTONEDOJI(open_p, high, low, close)
            df['CDLHAMMER'] = talib.CDLHAMMER(open_p, high, low, close)
            df['CDLHANGINGMAN'] = talib.CDLHANGINGMAN(open_p, high, low, close)
            df['CDLHARAMI'] = talib.CDLHARAMI(open_p, high, low, close)
            df['CDLHARAMICROSS'] = talib.CDLHARAMICROSS(open_p, high, low, close)
            df['CDLHIGHWAVE'] = talib.CDLHIGHWAVE(open_p, high, low, close)
            df['CDLHIKKAKE'] = talib.CDLHIKKAKE(open_p, high, low, close)
            df['CDLHIKKAKEMOD'] = talib.CDLHIKKAKEMOD(open_p, high, low, close)
            df['CDLHOMINGPIGEON'] = talib.CDLHOMINGPIGEON(open_p, high, low, close)
            df['CDLIDENTICAL3CROWS'] = talib.CDLIDENTICAL3CROWS(open_p, high, low, close)
            df['CDLINNECK'] = talib.CDLINNECK(open_p, high, low, close)
            df['CDLINVERTEDHAMMER'] = talib.CDLINVERTEDHAMMER(open_p, high, low, close)
            df['CDLKICKING'] = talib.CDLKICKING(open_p, high, low, close)
            df['CDLKICKINGBYLENGTH'] = talib.CDLKICKINGBYLENGTH(open_p, high, low, close)
            df['CDLLADDERBOTTOM'] = talib.CDLLADDERBOTTOM(open_p, high, low, close)
            df['CDLLONGLEGGEDDOJI'] = talib.CDLLONGLEGGEDDOJI(open_p, high, low, close)
            df['CDLLONGLINE'] = talib.CDLLONGLINE(open_p, high, low, close)
            df['CDLMARUBOZU'] = talib.CDLMARUBOZU(open_p, high, low, close)
            df['CDLMATCHINGLOW'] = talib.CDLMATCHINGLOW(open_p, high, low, close)
            df['CDLMATHOLD'] = talib.CDLMATHOLD(open_p, high, low, close, penetration=0.3)
            df['CDLMORNINGDOJISTAR'] = talib.CDLMORNINGDOJISTAR(open_p, high, low, close, penetration=0.3)
            df['CDLMORNINGSTAR'] = talib.CDLMORNINGSTAR(open_p, high, low, close, penetration=0.3)
            df['CDLONNECK'] = talib.CDLONNECK(open_p, high, low, close)
            df['CDLPIERCING'] = talib.CDLPIERCING(open_p, high, low, close)
            df['CDLRICKSHAWMAN'] = talib.CDLRICKSHAWMAN(open_p, high, low, close)
            df['CDLRISEFALL3METHODS'] = talib.CDLRISEFALL3METHODS(open_p, high, low, close)
            df['CDLSEPARATINGLINES'] = talib.CDLSEPARATINGLINES(open_p, high, low, close)
            df['CDLSHOOTINGSTAR'] = talib.CDLSHOOTINGSTAR(open_p, high, low, close)
            df['CDLSHORTLINE'] = talib.CDLSHORTLINE(open_p, high, low, close)
            df['CDLSPINNINGTOP'] = talib.CDLSPINNINGTOP(open_p, high, low, close)
            df['CDLSTALLEDPATTERN'] = talib.CDLSTALLEDPATTERN(open_p, high, low, close)
            df['CDLSTICKSANDWICH'] = talib.CDLSTICKSANDWICH(open_p, high, low, close)
            df['CDLTAKURI'] = talib.CDLTAKURI(open_p, high, low, close)
            df['CDLTASUKIGAP'] = talib.CDLTASUKIGAP(open_p, high, low, close)
            df['CDLTHRUSTING'] = talib.CDLTHRUSTING(open_p, high, low, close)
            df['CDLTRISTAR'] = talib.CDLTRISTAR(open_p, high, low, close)
            df['CDLUNIQUE3RIVER'] = talib.CDLUNIQUE3RIVER(open_p, high, low, close)
            df['CDLUPSIDEGAP2CROWS'] = talib.CDLUPSIDEGAP2CROWS(open_p, high, low, close)
            df['CDLXSIDEGAP3METHODS'] = talib.CDLXSIDEGAP3METHODS(open_p, high, low, close)
            
        except Exception as e:
            logger.warning(f"Error calculating pattern indicators: {e}")
        
        return df
    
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
    print(f"Total indicators configured: {len(engine.get_indicator_list())}")
