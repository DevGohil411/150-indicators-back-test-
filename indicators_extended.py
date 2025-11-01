"""
Extended Technical Indicators Module
Implements the remaining 70+ indicators not in the base indicators.py
"""

import pandas as pd
import numpy as np
from scipy.signal import hilbert


def add_missing_trend_indicators(
    df,
    high_col='High',
    low_col='Low',
    close_col='Close',
    open_col='Open',
    volume_col='Volume',
    date_col=None,
    symbol_col=None
):
    """
    Add missing trend indicators: WMA, CCI, Aroon, KAMA, T3, TRIMA, VI, TRIX, MI, DPO, KST, STC
    """
    df = df.copy()
    
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).set_index(date_col)
    else:
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Provide a DatetimeIndex or pass date_col with datetime values.")
        df = df.sort_index()
    
    def _compute_group(g):
        H = g[high_col].astype(float)
        L = g[low_col].astype(float)
        C = g[close_col].astype(float)
        O = g[open_col].astype(float)
        V = g[volume_col].astype(float)
        
        # 1. Weighted Moving Average (WMA)
        def wma(series, period):
            weights = np.arange(1, period + 1)
            return series.rolling(period).apply(lambda x: np.dot(x, weights) / weights.sum(), raw=True)
        
        g['WMA_10'] = wma(C, 10)
        g['WMA_20'] = wma(C, 20)
        g['WMA_50'] = wma(C, 50)
        
        # 2. Commodity Channel Index (CCI)
        def cci(high, low, close, period=20):
            tp = (high + low + close) / 3
            sma_tp = tp.rolling(period).mean()
            mad = tp.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
            return (tp - sma_tp) / (0.015 * mad)
        
        g['CCI_14'] = cci(H, L, C, 14)
        g['CCI_20'] = cci(H, L, C, 20)
        
        # 3. Aroon Indicator
        def aroon(high, low, period=25):
            aroon_up = high.rolling(period + 1).apply(
                lambda x: float(np.argmax(x)) / period * 100, raw=True
            )
            aroon_down = low.rolling(period + 1).apply(
                lambda x: float(np.argmin(x)) / period * 100, raw=True
            )
            return aroon_up, aroon_down
        
        aroon_up, aroon_down = aroon(H, L, 25)
        g['AROON_UP_25'] = aroon_up
        g['AROON_DOWN_25'] = aroon_down
        g['AROON_OSC_25'] = aroon_up - aroon_down
        
        # 4. Kaufman Adaptive Moving Average (KAMA)
        def kama(close, period=10, fast=2, slow=30):
            change = abs(close - close.shift(period))
            volatility = close.diff().abs().rolling(period).sum()
            er = change / volatility  # Efficiency Ratio
            
            fast_sc = 2 / (fast + 1)
            slow_sc = 2 / (slow + 1)
            sc = (er * (fast_sc - slow_sc) + slow_sc) ** 2  # Smoothing Constant
            
            kama_values = np.zeros(len(close))
            kama_values[period - 1] = close.iloc[period - 1]
            
            for i in range(period, len(close)):
                kama_values[i] = kama_values[i - 1] + sc.iloc[i] * (close.iloc[i] - kama_values[i - 1])
            
            return pd.Series(kama_values, index=close.index)
        
        g['KAMA_10'] = kama(C, 10)
        g['KAMA_20'] = kama(C, 20)
        
        # 5. Triple Exponential Moving Average (T3)
        def t3(close, period=5, vfactor=0.7):
            ema1 = close.ewm(span=period, adjust=False).mean()
            ema2 = ema1.ewm(span=period, adjust=False).mean()
            ema3 = ema2.ewm(span=period, adjust=False).mean()
            ema4 = ema3.ewm(span=period, adjust=False).mean()
            ema5 = ema4.ewm(span=period, adjust=False).mean()
            ema6 = ema5.ewm(span=period, adjust=False).mean()
            
            c1 = -vfactor ** 3
            c2 = 3 * vfactor ** 2 + 3 * vfactor ** 3
            c3 = -6 * vfactor ** 2 - 3 * vfactor - 3 * vfactor ** 3
            c4 = 1 + 3 * vfactor + vfactor ** 3 + 3 * vfactor ** 2
            
            return c1 * ema6 + c2 * ema5 + c3 * ema4 + c4 * ema3
        
        g['T3_5'] = t3(C, 5)
        g['T3_10'] = t3(C, 10)
        
        # 6. Triangular Moving Average (TRIMA)
        def trima(close, period=20):
            sma1 = close.rolling(period).mean()
            return sma1.rolling(period).mean()
        
        g['TRIMA_10'] = trima(C, 10)
        g['TRIMA_20'] = trima(C, 20)
        
        # 7. Vortex Indicator (VI)
        def vortex(high, low, close, period=14):
            tr = pd.concat([
                high - low,
                abs(high - close.shift(1)),
                abs(low - close.shift(1))
            ], axis=1).max(axis=1)
            
            vm_plus = abs(high - low.shift(1))
            vm_minus = abs(low - high.shift(1))
            
            tr_sum = tr.rolling(period).sum()
            vm_plus_sum = vm_plus.rolling(period).sum()
            vm_minus_sum = vm_minus.rolling(period).sum()
            
            vi_plus = vm_plus_sum / tr_sum
            vi_minus = vm_minus_sum / tr_sum
            
            return vi_plus, vi_minus
        
        vi_plus, vi_minus = vortex(H, L, C, 14)
        g['VI_PLUS_14'] = vi_plus
        g['VI_MINUS_14'] = vi_minus
        
        # 8. TRIX
        def trix(close, period=15):
            ema1 = close.ewm(span=period, adjust=False).mean()
            ema2 = ema1.ewm(span=period, adjust=False).mean()
            ema3 = ema2.ewm(span=period, adjust=False).mean()
            return ema3.pct_change() * 100
        
        g['TRIX_15'] = trix(C, 15)
        
        # 9. Mass Index (MI)
        def mass_index(high, low, period=9, sum_period=25):
            hl_range = high - low
            ema1 = hl_range.ewm(span=period, adjust=False).mean()
            ema2 = ema1.ewm(span=period, adjust=False).mean()
            ratio = ema1 / ema2
            return ratio.rolling(sum_period).sum()
        
        g['MI_9_25'] = mass_index(H, L, 9, 25)
        
        # 10. Detrended Price Oscillator (DPO)
        def dpo(close, period=20):
            sma = close.rolling(period).mean()
            return close.shift(int(period / 2) + 1) - sma
        
        g['DPO_20'] = dpo(C, 20)
        
        # 11. KST Oscillator
        def kst(close):
            roc1 = close.pct_change(10) * 100
            roc2 = close.pct_change(15) * 100
            roc3 = close.pct_change(20) * 100
            roc4 = close.pct_change(30) * 100
            
            roc1_sma = roc1.rolling(10).mean()
            roc2_sma = roc2.rolling(10).mean()
            roc3_sma = roc3.rolling(10).mean()
            roc4_sma = roc4.rolling(15).mean()
            
            kst = (roc1_sma * 1) + (roc2_sma * 2) + (roc3_sma * 3) + (roc4_sma * 4)
            kst_signal = kst.rolling(9).mean()
            
            return kst, kst_signal
        
        kst_line, kst_signal = kst(C)
        g['KST'] = kst_line
        g['KST_SIGNAL'] = kst_signal
        
        # 12. Directional Movement Indicators (DI, DM, DX, ADXR)
        def directional_movement(high, low, close, period=14):
            # Plus and Minus Directional Movement
            plus_dm = high.diff()
            minus_dm = -low.diff()
            
            plus_dm[plus_dm < 0] = 0
            minus_dm[minus_dm < 0] = 0
            plus_dm[(plus_dm < minus_dm)] = 0
            minus_dm[(minus_dm < plus_dm)] = 0
            
            # True Range
            tr = pd.concat([
                high - low,
                abs(high - close.shift(1)),
                abs(low - close.shift(1))
            ], axis=1).max(axis=1)
            
            # Smoothed values
            atr = tr.ewm(alpha=1/period, adjust=False).mean()
            plus_dm_smooth = plus_dm.ewm(alpha=1/period, adjust=False).mean()
            minus_dm_smooth = minus_dm.ewm(alpha=1/period, adjust=False).mean()
            
            # Directional Indicators
            plus_di = 100 * plus_dm_smooth / atr
            minus_di = 100 * minus_dm_smooth / atr
            
            # Directional Movement Index
            dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
            
            # ADX and ADXR
            adx = dx.ewm(alpha=1/period, adjust=False).mean()
            adxr = (adx + adx.shift(period)) / 2
            
            return plus_di, minus_di, plus_dm_smooth, minus_dm_smooth, dx, adxr
        
        plus_di, minus_di, plus_dm, minus_dm, dx, adxr = directional_movement(H, L, C, 14)
        g['PLUS_DI_14'] = plus_di
        g['MINUS_DI_14'] = minus_di
        g['PLUS_DM_14'] = plus_dm
        g['MINUS_DM_14'] = minus_dm
        g['DX_14'] = dx
        g['ADXR_14'] = adxr
        
        return g
    
    if symbol_col and symbol_col in df.columns:
        df = df.groupby(symbol_col, group_keys=False).apply(_compute_group)
    else:
        df = _compute_group(df)
    
    return df


def add_missing_momentum_indicators(
    df,
    high_col='High',
    low_col='Low',
    close_col='Close',
    volume_col='Volume',
    date_col=None,
    symbol_col=None
):
    """
    Add missing momentum indicators: TSI, UO, CMO, MOM, STOCHF, PVO, APO, BOP, ROCP, ROCR, ROCR100
    """
    df = df.copy()
    
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).set_index(date_col)
    else:
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Provide a DatetimeIndex or pass date_col with datetime values.")
        df = df.sort_index()
    
    def _compute_group(g):
        H = g[high_col].astype(float)
        L = g[low_col].astype(float)
        C = g[close_col].astype(float)
        V = g[volume_col].astype(float)
        
        # 1. True Strength Index (TSI)
        def tsi(close, long_period=25, short_period=13, signal_period=13):
            momentum = close.diff()
            abs_momentum = abs(momentum)
            
            # Double smoothed momentum
            ema_momentum_long = momentum.ewm(span=long_period, adjust=False).mean()
            ema_momentum_short = ema_momentum_long.ewm(span=short_period, adjust=False).mean()
            
            # Double smoothed absolute momentum
            ema_abs_long = abs_momentum.ewm(span=long_period, adjust=False).mean()
            ema_abs_short = ema_abs_long.ewm(span=short_period, adjust=False).mean()
            
            tsi = 100 * ema_momentum_short / ema_abs_short
            signal = tsi.ewm(span=signal_period, adjust=False).mean()
            
            return tsi, signal
        
        tsi_line, tsi_signal = tsi(C)
        g['TSI_25_13'] = tsi_line
        g['TSI_SIGNAL_13'] = tsi_signal
        
        # 2. Ultimate Oscillator (UO)
        def ultimate_oscillator(high, low, close, period1=7, period2=14, period3=28):
            bp = close - pd.concat([low, close.shift(1)], axis=1).min(axis=1)
            tr = pd.concat([
                high - low,
                abs(high - close.shift(1)),
                abs(low - close.shift(1))
            ], axis=1).max(axis=1)
            
            avg1 = bp.rolling(period1).sum() / tr.rolling(period1).sum()
            avg2 = bp.rolling(period2).sum() / tr.rolling(period2).sum()
            avg3 = bp.rolling(period3).sum() / tr.rolling(period3).sum()
            
            uo = 100 * (4 * avg1 + 2 * avg2 + avg3) / 7
            return uo
        
        g['UO_7_14_28'] = ultimate_oscillator(H, L, C)
        
        # 3. Chande Momentum Oscillator (CMO)
        def cmo(close, period=14):
            momentum = close.diff()
            gains = momentum.copy()
            losses = momentum.copy()
            gains[gains < 0] = 0
            losses[losses > 0] = 0
            losses = abs(losses)
            
            sum_gains = gains.rolling(period).sum()
            sum_losses = losses.rolling(period).sum()
            
            return 100 * (sum_gains - sum_losses) / (sum_gains + sum_losses)
        
        g['CMO_14'] = cmo(C, 14)
        
        # 4. Momentum (MOM)
        def momentum(close, period=10):
            return close.diff(period)
        
        g['MOM_10'] = momentum(C, 10)
        g['MOM_20'] = momentum(C, 20)
        
        # 5. Stochastic Fast (STOCHF)
        def stochastic_fast(high, low, close, k_period=14, d_period=3):
            lowest_low = low.rolling(k_period).min()
            highest_high = high.rolling(k_period).max()
            
            k = 100 * (close - lowest_low) / (highest_high - lowest_low)
            d = k.rolling(d_period).mean()
            
            return k, d
        
        k, d = stochastic_fast(H, L, C, 14, 3)
        g['STOCHF_K_14'] = k
        g['STOCHF_D_3'] = d
        
        # 6. Percentage Volume Oscillator (PVO)
        def pvo(volume, fast=12, slow=26, signal=9):
            ema_fast = volume.ewm(span=fast, adjust=False).mean()
            ema_slow = volume.ewm(span=slow, adjust=False).mean()
            pvo = 100 * (ema_fast - ema_slow) / ema_slow
            pvo_signal = pvo.ewm(span=signal, adjust=False).mean()
            pvo_hist = pvo - pvo_signal
            return pvo, pvo_signal, pvo_hist
        
        pvo_line, pvo_sig, pvo_hist = pvo(V)
        g['PVO_12_26'] = pvo_line
        g['PVO_SIGNAL_9'] = pvo_sig
        g['PVO_HIST'] = pvo_hist
        
        # 7. Absolute Price Oscillator (APO)
        def apo(close, fast=12, slow=26):
            ema_fast = close.ewm(span=fast, adjust=False).mean()
            ema_slow = close.ewm(span=slow, adjust=False).mean()
            return ema_fast - ema_slow
        
        g['APO_12_26'] = apo(C)
        
        # 8. Balance Of Power (BOP)
        def bop(open_price, high, low, close):
            return (close - open_price) / (high - low)
        
        g['BOP'] = bop(g[high_col.replace('High', 'Open')], H, L, C)
        
        # 9. Rate of Change Percentage (ROCP)
        def rocp(close, period=10):
            return close.pct_change(period) * 100
        
        g['ROCP_10'] = rocp(C, 10)
        g['ROCP_20'] = rocp(C, 20)
        
        # 10. Rate of Change Ratio (ROCR)
        def rocr(close, period=10):
            return close / close.shift(period)
        
        g['ROCR_10'] = rocr(C, 10)
        
        # 11. Rate of Change Ratio 100 Scale (ROCR100)
        def rocr100(close, period=10):
            return 100 * close / close.shift(period)
        
        g['ROCR100_10'] = rocr100(C, 10)
        
        return g
    
    if symbol_col and symbol_col in df.columns:
        df = df.groupby(symbol_col, group_keys=False).apply(_compute_group)
    else:
        df = _compute_group(df)
    
    return df


def add_missing_overlap_indicators(
    df,
    high_col='High',
    low_col='Low',
    close_col='Close',
    date_col=None,
    symbol_col=None
):
    """
    Add missing overlap indicators: MIDPOINT, MIDPRICE
    """
    df = df.copy()
    
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).set_index(date_col)
    else:
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Provide a DatetimeIndex or pass date_col with datetime values.")
        df = df.sort_index()
    
    def _compute_group(g):
        H = g[high_col].astype(float)
        L = g[low_col].astype(float)
        C = g[close_col].astype(float)
        
        # 1. MidPoint over Period (MIDPOINT)
        def midpoint(close, period=14):
            return (close.rolling(period).max() + close.rolling(period).min()) / 2
        
        g['MIDPOINT_14'] = midpoint(C, 14)
        g['MIDPOINT_20'] = midpoint(C, 20)
        
        # 2. Midpoint Price over Period (MIDPRICE)
        def midprice(high, low, period=14):
            return (high.rolling(period).max() + low.rolling(period).min()) / 2
        
        g['MIDPRICE_14'] = midprice(H, L, 14)
        g['MIDPRICE_20'] = midprice(H, L, 20)
        
        return g
    
    if symbol_col and symbol_col in df.columns:
        df = df.groupby(symbol_col, group_keys=False).apply(_compute_group)
    else:
        df = _compute_group(df)
    
    return df


def add_cycle_indicators(
    df,
    close_col='Close',
    date_col=None,
    symbol_col=None
):
    """
    Add Hilbert Transform cycle indicators: HT_DCPERIOD, HT_DCPHASE, HT_PHASOR, HT_SINE, HT_TRENDMODE
    """
    df = df.copy()
    
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).set_index(date_col)
    else:
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Provide a DatetimeIndex or pass date_col with datetime values.")
        df = df.sort_index()
    
    def _compute_group(g):
        C = g[close_col].astype(float)
        
        # Apply Hilbert Transform
        analytic_signal = hilbert(C.fillna(0).values)
        amplitude = np.abs(analytic_signal)
        phase = np.angle(analytic_signal)
        
        # 1. Dominant Cycle Period (HT_DCPERIOD)
        # Estimate the dominant cycle period
        period = np.zeros(len(C))
        for i in range(7, len(C)):
            # Simple period estimation based on phase changes
            phase_diff = np.diff(phase[max(0, i-20):i])
            if len(phase_diff) > 0:
                avg_phase_change = np.mean(np.abs(phase_diff))
                if avg_phase_change > 0:
                    period[i] = 2 * np.pi / avg_phase_change
                else:
                    period[i] = period[i-1] if i > 0 else 20
            else:
                period[i] = 20
        
        period = np.clip(period, 6, 50)  # Limit period to reasonable range
        g['HT_DCPERIOD'] = pd.Series(period, index=C.index)
        
        # 2. Dominant Cycle Phase (HT_DCPHASE)
        g['HT_DCPHASE'] = pd.Series(np.degrees(phase), index=C.index)
        
        # 3. Phasor Components (HT_PHASOR)
        inphase = np.real(analytic_signal)
        quadrature = np.imag(analytic_signal)
        g['HT_PHASOR_INPHASE'] = pd.Series(inphase, index=C.index)
        g['HT_PHASOR_QUADRATURE'] = pd.Series(quadrature, index=C.index)
        
        # 4. SineWave (HT_SINE)
        # Lead sine and sine based on dominant cycle
        sine = np.sin(phase)
        lead_sine = np.sin(phase + np.pi/4)  # Lead by 45 degrees
        g['HT_SINE'] = pd.Series(sine, index=C.index)
        g['HT_LEADSINE'] = pd.Series(lead_sine, index=C.index)
        
        # 5. Trend vs Cycle Mode (HT_TRENDMODE)
        # 1 = Trend, 0 = Cycle
        # Based on amplitude and period stability
        trend_mode = np.zeros(len(C))
        for i in range(20, len(C)):
            amp_std = np.std(amplitude[i-20:i])
            period_std = np.std(period[i-20:i])
            # If amplitude and period are stable, it's likely a trend
            if amp_std < np.mean(amplitude[i-20:i]) * 0.3 and period_std < 5:
                trend_mode[i] = 1
        
        g['HT_TRENDMODE'] = pd.Series(trend_mode, index=C.index)
        
        return g
    
    if symbol_col and symbol_col in df.columns:
        df = df.groupby(symbol_col, group_keys=False).apply(_compute_group)
    else:
        df = _compute_group(df)
    
    return df


def add_missing_price_transform(
    df,
    high_col='High',
    low_col='Low',
    close_col='Close',
    open_col='Open',
    date_col=None,
    symbol_col=None
):
    """
    Add missing price transform indicators: AVGPRICE, MEDPRICE, WCLPRICE
    """
    df = df.copy()
    
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).set_index(date_col)
    else:
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Provide a DatetimeIndex or pass date_col with datetime values.")
        df = df.sort_index()
    
    def _compute_group(g):
        H = g[high_col].astype(float)
        L = g[low_col].astype(float)
        C = g[close_col].astype(float)
        O = g[open_col].astype(float)
        
        # 1. Average Price (AVGPRICE)
        g['AVGPRICE'] = (O + H + L + C) / 4
        
        # 2. Median Price (MEDPRICE)
        g['MEDPRICE'] = (H + L) / 2
        
        # 3. Weighted Close Price (WCLPRICE)
        g['WCLPRICE'] = (H + L + 2 * C) / 4
        
        return g
    
    if symbol_col and symbol_col in df.columns:
        df = df.groupby(symbol_col, group_keys=False).apply(_compute_group)
    else:
        df = _compute_group(df)
    
    return df


def add_complete_statistic_functions(
    df,
    close_col='Close',
    high_col='High',
    low_col='Low',
    benchmark_col=None,
    date_col=None,
    symbol_col=None
):
    """
    Add complete statistical functions: BETA, CORREL, LINEARREG suite, TSF
    """
    df = df.copy()
    
    if date_col is not None:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).set_index(date_col)
    else:
        if not isinstance(df.index, pd.DatetimeIndex):
            raise ValueError("Provide a DatetimeIndex or pass date_col with datetime values.")
        df = df.sort_index()
    
    def _compute_group(g):
        C = g[close_col].astype(float)
        H = g[high_col].astype(float)
        L = g[low_col].astype(float)
        
        # 1. Beta (BETA)
        if benchmark_col and benchmark_col in g.columns:
            benchmark = g[benchmark_col].astype(float)
            stock_returns = C.pct_change()
            benchmark_returns = benchmark.pct_change()
            
            covariance = stock_returns.rolling(20).cov(benchmark_returns)
            variance = benchmark_returns.rolling(20).var()
            g['BETA_20'] = covariance / variance.replace(0, np.nan)
        else:
            g['BETA_20'] = np.nan
        
        # 2. Pearson's Correlation Coefficient (CORREL)
        if benchmark_col and benchmark_col in g.columns:
            benchmark = g[benchmark_col].astype(float)
            g['CORREL_30'] = C.rolling(30).corr(benchmark)
        else:
            g['CORREL_30'] = np.nan
        
        # 3. Linear Regression Suite
        def linear_regression(close, period=14):
            y = np.arange(period)
            results = {}
            
            def calc_linreg(x):
                if len(x) < period:
                    return np.nan, np.nan, np.nan, np.nan
                slope, intercept = np.polyfit(y, x.iloc[-period:], 1)
                linreg = slope * (period - 1) + intercept
                angle = np.degrees(np.arctan(slope))
                forecast = slope * period + intercept
                return linreg, angle, intercept, slope, forecast
            
            linreg_vals = []
            angle_vals = []
            intercept_vals = []
            slope_vals = []
            forecast_vals = []
            
            for i in range(len(close)):
                if i < period - 1:
                    linreg_vals.append(np.nan)
                    angle_vals.append(np.nan)
                    intercept_vals.append(np.nan)
                    slope_vals.append(np.nan)
                    forecast_vals.append(np.nan)
                else:
                    lr, ang, inter, slp, fcst = calc_linreg(close.iloc[max(0, i-period+1):i+1])
                    linreg_vals.append(lr)
                    angle_vals.append(ang)
                    intercept_vals.append(inter)
                    slope_vals.append(slp)
                    forecast_vals.append(fcst)
            
            return (pd.Series(linreg_vals, index=close.index),
                    pd.Series(angle_vals, index=close.index),
                    pd.Series(intercept_vals, index=close.index),
                    pd.Series(slope_vals, index=close.index),
                    pd.Series(forecast_vals, index=close.index))
        
        linreg, angle, intercept, slope, tsf = linear_regression(C, 14)
        g['LINEARREG_14'] = linreg
        g['LINEARREG_ANGLE_14'] = angle
        g['LINEARREG_INTERCEPT_14'] = intercept
        g['LINEARREG_SLOPE_14'] = slope
        g['TSF_14'] = tsf  # Time Series Forecast
        
        return g
    
    if symbol_col and symbol_col in df.columns:
        df = df.groupby(symbol_col, group_keys=False).apply(_compute_group)
    else:
        df = _compute_group(df)
    
    return df


def add_all_extended_indicators(df):
    """
    Convenience function to add all extended indicators at once
    """
    print("Adding missing trend indicators...")
    df = add_missing_trend_indicators(df)
    
    print("Adding missing momentum indicators...")
    df = add_missing_momentum_indicators(df)
    
    print("Adding missing overlap indicators...")
    df = add_missing_overlap_indicators(df)
    
    print("Adding cycle indicators...")
    df = add_cycle_indicators(df)
    
    print("Adding missing price transform indicators...")
    df = add_missing_price_transform(df)
    
    print("Adding complete statistic functions...")
    df = add_complete_statistic_functions(df)
    
    return df
