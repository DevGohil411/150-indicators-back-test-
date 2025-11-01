"""
Risk-Reward Backtesting Engine
Implements proper position sizing, TP/SL management, and trade execution
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class Trade:
    """Represents a single trade"""
    def __init__(self, entry_idx, entry_price, position_type, stop_loss, take_profit, 
                 position_size, risk_amount):
        self.entry_idx = entry_idx
        self.entry_price = entry_price
        self.position_type = position_type  # 'LONG' or 'SHORT'
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.position_size = position_size
        self.risk_amount = risk_amount
        self.exit_idx = None
        self.exit_price = None
        self.exit_reason = None
        self.pnl = 0.0
        self.pnl_pct = 0.0
        self.bars_held = 0


class BacktestEngine:
    """Backtesting engine with risk-reward management"""
    
    def __init__(self, config: dict):
        self.config = config
        self.risk_config = config['risk_management']
        
        self.initial_capital = self.risk_config['initial_capital']
        self.risk_per_trade_pct = self.risk_config['risk_per_trade_pct']
        self.risk_reward_ratio = self.risk_config['risk_reward_ratio']
        self.slippage_pct = self.risk_config['slippage_pct'] / 100
        self.commission_pct = self.risk_config['commission_pct'] / 100
        self.max_holding_period = self.risk_config['max_holding_period_bars']
        self.sl_method = self.risk_config['sl_calculation_method']
        self.atr_multiplier = self.risk_config['atr_multiplier']
        self.trailing_sl = self.risk_config['trailing_sl_enabled']
    
    def generate_signals(self, df: pd.DataFrame, indicator_name: str, 
                        indicator_config: dict) -> pd.Series:
        """
        Generate trading signals based on indicator and rule type
        
        Returns:
            Series with values: 1 (long), -1 (short), 0 (no signal)
        """
        rule_type = indicator_config.get('rule_type', 'default')
        category = indicator_config.get('category', 'unknown')
        
        # Check if indicator column exists
        if indicator_name not in df.columns:
            logger.warning(f"Indicator {indicator_name} not found in dataframe")
            return pd.Series(0, index=df.index)
        
        signals = pd.Series(0, index=df.index)
        ind_values = df[indicator_name]
        
        try:
            # Pattern Recognition - Direct signals
            if rule_type == 'pattern':
                signals = np.where(ind_values == 100, 1, 
                                 np.where(ind_values == -100, -1, 0))
            
            # Oscillator - Oversold/Overbought
            elif rule_type == 'oscillator':
                if 'RSI' in indicator_name or 'MFI' in indicator_name:
                    signals = np.where(ind_values < 30, 1, 
                                     np.where(ind_values > 70, -1, 0))
                elif 'WR' in indicator_name:
                    signals = np.where(ind_values < -80, 1, 
                                     np.where(ind_values > -20, -1, 0))
                elif 'CCI' in indicator_name:
                    signals = np.where(ind_values < -100, 1, 
                                     np.where(ind_values > 100, -1, 0))
                elif 'CMO' in indicator_name:
                    signals = np.where(ind_values < -50, 1, 
                                     np.where(ind_values > 50, -1, 0))
                elif 'UO' in indicator_name:
                    signals = np.where(ind_values < 30, 1, 
                                     np.where(ind_values > 70, -1, 0))
                elif 'STOCH' in indicator_name and '_K' in indicator_name:
                    # Stochastic crossover
                    d_col = indicator_name.replace('_K', '_D')
                    if d_col in df.columns:
                        signals = np.where(
                            (ind_values > df[d_col]) & (ind_values.shift(1) <= df[d_col].shift(1)), 1,
                            np.where((ind_values < df[d_col]) & (ind_values.shift(1) >= df[d_col].shift(1)), -1, 0)
                        )
                else:
                    # Generic oscillator
                    q30 = ind_values.quantile(0.3)
                    q70 = ind_values.quantile(0.7)
                    signals = np.where(ind_values < q30, 1, 
                                     np.where(ind_values > q70, -1, 0))
            
            # Signal Crossover (MACD, PPO, TSI, etc.)
            elif rule_type == 'signal_crossover':
                signal_col = None
                if 'MACD' in indicator_name and 'MACD_Signal' in df.columns:
                    signal_col = 'MACD_Signal_9'
                elif 'PPO' in indicator_name and 'PPO_Signal' in df.columns:
                    signal_col = 'PPO_Signal_9'
                elif 'TSI' in indicator_name and 'TSI_SIGNAL' in df.columns:
                    signal_col = 'TSI_SIGNAL_13'
                elif 'KST' in indicator_name and 'KST_SIGNAL' in df.columns:
                    signal_col = 'KST_SIGNAL'
                
                if signal_col and signal_col in df.columns:
                    signals = np.where(
                        (ind_values > df[signal_col]) & (ind_values.shift(1) <= df[signal_col].shift(1)), 1,
                        np.where((ind_values < df[signal_col]) & (ind_values.shift(1) >= df[signal_col].shift(1)), -1, 0)
                    )
            
            # MA Crossover - Price crosses MA
            elif rule_type == 'ma_crossover':
                close = df['Close']
                signals = np.where(
                    (close > ind_values) & (close.shift(1) <= ind_values.shift(1)), 1,
                    np.where((close < ind_values) & (close.shift(1) >= ind_values.shift(1)), -1, 0)
                )
            
            # Zero Crossover
            elif rule_type == 'zero_cross':
                signals = np.where(
                    (ind_values > 0) & (ind_values.shift(1) <= 0), 1,
                    np.where((ind_values < 0) & (ind_values.shift(1) >= 0), -1, 0)
                )
            
            # Directional indicators
            elif rule_type == 'directional':
                if 'PLUS_DI' in indicator_name and 'MINUS_DI_14' in df.columns:
                    signals = np.where(ind_values > df['MINUS_DI_14'], 1, 
                                     np.where(ind_values < df['MINUS_DI_14'], -1, 0))
                elif 'AROON_UP' in indicator_name and 'AROON_DOWN_25' in df.columns:
                    signals = np.where(
                        (ind_values > 70) & (df['AROON_DOWN_25'] < 30), 1,
                        np.where((ind_values < 30) & (df['AROON_DOWN_25'] > 70), -1, 0)
                    )
                elif 'VI_PLUS' in indicator_name and 'VI_MINUS_14' in df.columns:
                    signals = np.where(
                        (ind_values > df['VI_MINUS_14']) & (ind_values.shift(1) <= df['VI_MINUS_14'].shift(1)), 1,
                        np.where((ind_values < df['VI_MINUS_14']) & (ind_values.shift(1) >= df['VI_MINUS_14'].shift(1)), -1, 0)
                    )
            
            # Trend strength (ADX, ADXR, DX)
            elif rule_type == 'strength':
                if 'ADX' in indicator_name or 'DX' in indicator_name:
                    # ADX > 25 indicates strong trend, use DI for direction
                    if 'PLUS_DI_14' in df.columns and 'MINUS_DI_14' in df.columns:
                        signals = np.where(
                            (ind_values > 25) & (df['PLUS_DI_14'] > df['MINUS_DI_14']), 1,
                            np.where((ind_values > 25) & (df['MINUS_DI_14'] > df['PLUS_DI_14']), -1, 0)
                        )
            
            # Band breakout (BB, KC, DC)
            elif rule_type == 'band':
                if 'Lower' in indicator_name:
                    close = df['Close']
                    signals = np.where(
                        (close > ind_values) & (close.shift(1) <= ind_values.shift(1)), 1, 0
                    )
                elif 'Upper' in indicator_name:
                    close = df['Close']
                    signals = np.where(
                        (close < ind_values) & (close.shift(1) >= ind_values.shift(1)), -1, 0
                    )
            
            # Volatility expansion
            elif rule_type == 'expansion':
                signals = np.where(ind_values > ind_values.shift(3) * 1.2, 1,
                                 np.where(ind_values < ind_values.shift(3) * 0.8, -1, 0))
            
            # Sine wave crossover
            elif rule_type == 'sine_crossover':
                if 'HT_SINE' in indicator_name and 'HT_LEADSINE' in df.columns:
                    signals = np.where(
                        (ind_values > df['HT_LEADSINE']) & (ind_values.shift(1) <= df['HT_LEADSINE'].shift(1)), 1,
                        np.where((ind_values < df['HT_LEADSINE']) & (ind_values.shift(1) >= df['HT_LEADSINE'].shift(1)), -1, 0)
                    )
            
            # Mode change
            elif rule_type == 'mode_change':
                if 'HT_TRENDMODE' in indicator_name:
                    signals = np.where(
                        (ind_values == 1) & (ind_values.shift(1) == 0), 1,
                        np.where((ind_values == 0) & (ind_values.shift(1) == 1), -1, 0)
                    )
            
            # Threshold based
            elif rule_type == 'threshold':
                if 'BETA' in indicator_name or 'CORREL' in indicator_name:
                    signals = np.where(ind_values > 0.5, 1, 
                                     np.where(ind_values < -0.5, -1, 0))
                elif 'SLOPE' in indicator_name or 'ANGLE' in indicator_name:
                    signals = np.where(ind_values > 0, 1, 
                                     np.where(ind_values < 0, -1, 0))
                elif 'ROCR' in indicator_name:
                    signals = np.where(ind_values > 1.0, 1, 
                                     np.where(ind_values < 1.0, -1, 0))
            
            # Trend following (volume, price transforms)
            elif rule_type == 'trend':
                # Use momentum
                signals = np.sign(ind_values.diff(3))
            
            # Default momentum strategy
            else:
                signals = np.where(ind_values > ind_values.shift(3), 1,
                                 np.where(ind_values < ind_values.shift(3), -1, 0))
        
        except Exception as e:
            logger.warning(f"Error generating signals for {indicator_name}: {e}")
            signals = pd.Series(0, index=df.index)
        
        return pd.Series(signals, index=df.index)
    
    def calculate_stop_loss(self, df: pd.DataFrame, entry_idx: int, 
                           entry_price: float, position_type: str) -> float:
        """Calculate stop loss price based on configured method"""
        
        if self.sl_method == 'atr':
            # Use ATR for stop loss
            if 'ATR_14' in df.columns:
                atr = df['ATR_14'].iloc[entry_idx]
                if pd.isna(atr) or atr == 0:
                    atr = entry_price * 0.02  # 2% default
                else:
                    atr = atr * self.atr_multiplier
            else:
                # Fallback: use recent volatility
                recent_closes = df['Close'].iloc[max(0, entry_idx-14):entry_idx]
                atr = recent_closes.std() * self.atr_multiplier
                if pd.isna(atr) or atr == 0:
                    atr = entry_price * 0.02
            
            if position_type == 'LONG':
                sl_price = entry_price - atr
            else:  # SHORT
                sl_price = entry_price + atr
        
        else:  # Fixed percentage
            fixed_pct = 0.02  # 2% default
            if position_type == 'LONG':
                sl_price = entry_price * (1 - fixed_pct)
            else:
                sl_price = entry_price * (1 + fixed_pct)
        
        return sl_price
    
    def calculate_position_size(self, equity: float, entry_price: float, 
                                sl_price: float) -> Tuple[int, float]:
        """
        Calculate position size based on risk percentage
        
        Returns:
            (position_size, risk_amount)
        """
        risk_amount = equity * (self.risk_per_trade_pct / 100)
        risk_per_share = abs(entry_price - sl_price)
        
        if risk_per_share == 0:
            return 0, 0
        
        position_size = int(risk_amount / risk_per_share)
        
        # Ensure we don't exceed available capital
        max_position = int(equity / entry_price)
        position_size = min(position_size, max_position)
        
        return position_size, risk_amount
    
    def run_backtest(self, df: pd.DataFrame, indicator_name: str, 
                    indicator_config: dict, symbol: str) -> Dict:
        """
        Run backtest for a single indicator on a single stock
        
        Returns:
            Dictionary with backtest results
        """
        # Generate signals
        signals = self.generate_signals(df, indicator_name, indicator_config)
        
        # Initialize tracking
        equity = self.initial_capital
        trades = []
        current_trade = None
        equity_curve = [self.initial_capital]
        
        # Walk through bars
        for i in range(1, len(df)):
            current_bar = df.index[i]
            open_price = df['Open'].iloc[i]
            high_price = df['High'].iloc[i]
            low_price = df['Low'].iloc[i]
            close_price = df['Close'].iloc[i]
            signal = signals.iloc[i]
            
            # Check existing position
            if current_trade is not None:
                # Check stop loss
                if current_trade.position_type == 'LONG':
                    if low_price <= current_trade.stop_loss:
                        # Stop loss hit
                        exit_price = current_trade.stop_loss * (1 - self.slippage_pct)
                        current_trade.exit_idx = i
                        current_trade.exit_price = exit_price
                        current_trade.exit_reason = 'SL_HIT'
                        current_trade.bars_held = i - current_trade.entry_idx
                        
                        # Calculate P&L
                        gross_pnl = (exit_price - current_trade.entry_price) * current_trade.position_size
                        commission = (current_trade.entry_price + exit_price) * current_trade.position_size * self.commission_pct
                        current_trade.pnl = gross_pnl - commission
                        current_trade.pnl_pct = (exit_price / current_trade.entry_price - 1) * 100
                        
                        equity += current_trade.pnl
                        trades.append(current_trade)
                        current_trade = None
                        continue
                    
                    # Check take profit
                    if high_price >= current_trade.take_profit:
                        # Take profit hit
                        exit_price = current_trade.take_profit * (1 - self.slippage_pct)
                        current_trade.exit_idx = i
                        current_trade.exit_price = exit_price
                        current_trade.exit_reason = 'TP_HIT'
                        current_trade.bars_held = i - current_trade.entry_idx
                        
                        gross_pnl = (exit_price - current_trade.entry_price) * current_trade.position_size
                        commission = (current_trade.entry_price + exit_price) * current_trade.position_size * self.commission_pct
                        current_trade.pnl = gross_pnl - commission
                        current_trade.pnl_pct = (exit_price / current_trade.entry_price - 1) * 100
                        
                        equity += current_trade.pnl
                        trades.append(current_trade)
                        current_trade = None
                        continue
                
                else:  # SHORT
                    if high_price >= current_trade.stop_loss:
                        # Stop loss hit
                        exit_price = current_trade.stop_loss * (1 + self.slippage_pct)
                        current_trade.exit_idx = i
                        current_trade.exit_price = exit_price
                        current_trade.exit_reason = 'SL_HIT'
                        current_trade.bars_held = i - current_trade.entry_idx
                        
                        gross_pnl = (current_trade.entry_price - exit_price) * current_trade.position_size
                        commission = (current_trade.entry_price + exit_price) * current_trade.position_size * self.commission_pct
                        current_trade.pnl = gross_pnl - commission
                        current_trade.pnl_pct = (current_trade.entry_price / exit_price - 1) * 100
                        
                        equity += current_trade.pnl
                        trades.append(current_trade)
                        current_trade = None
                        continue
                    
                    if low_price <= current_trade.take_profit:
                        # Take profit hit
                        exit_price = current_trade.take_profit * (1 + self.slippage_pct)
                        current_trade.exit_idx = i
                        current_trade.exit_price = exit_price
                        current_trade.exit_reason = 'TP_HIT'
                        current_trade.bars_held = i - current_trade.entry_idx
                        
                        gross_pnl = (current_trade.entry_price - exit_price) * current_trade.position_size
                        commission = (current_trade.entry_price + exit_price) * current_trade.position_size * self.commission_pct
                        current_trade.pnl = gross_pnl - commission
                        current_trade.pnl_pct = (current_trade.entry_price / exit_price - 1) * 100
                        
                        equity += current_trade.pnl
                        trades.append(current_trade)
                        current_trade = None
                        continue
                
                # Check max holding period
                if (i - current_trade.entry_idx) >= self.max_holding_period:
                    exit_price = close_price
                    current_trade.exit_idx = i
                    current_trade.exit_price = exit_price
                    current_trade.exit_reason = 'MAX_HOLD'
                    current_trade.bars_held = i - current_trade.entry_idx
                    
                    if current_trade.position_type == 'LONG':
                        gross_pnl = (exit_price - current_trade.entry_price) * current_trade.position_size
                    else:
                        gross_pnl = (current_trade.entry_price - exit_price) * current_trade.position_size
                    
                    commission = (current_trade.entry_price + exit_price) * current_trade.position_size * self.commission_pct
                    current_trade.pnl = gross_pnl - commission
                    current_trade.pnl_pct = (gross_pnl / (current_trade.entry_price * current_trade.position_size)) * 100
                    
                    equity += current_trade.pnl
                    trades.append(current_trade)
                    current_trade = None
            
            # Check for new signal
            if current_trade is None and signal != 0:
                entry_price = open_price * (1 + self.slippage_pct if signal == 1 else 1 - self.slippage_pct)
                position_type = 'LONG' if signal == 1 else 'SHORT'
                
                # Calculate stop loss
                sl_price = self.calculate_stop_loss(df, i, entry_price, position_type)
                
                # Calculate take profit
                risk_distance = abs(entry_price - sl_price)
                if position_type == 'LONG':
                    tp_price = entry_price + (risk_distance * self.risk_reward_ratio)
                else:
                    tp_price = entry_price - (risk_distance * self.risk_reward_ratio)
                
                # Calculate position size
                position_size, risk_amount = self.calculate_position_size(equity, entry_price, sl_price)
                
                if position_size > 0:
                    current_trade = Trade(i, entry_price, position_type, sl_price, tp_price, 
                                        position_size, risk_amount)
            
            equity_curve.append(equity)
        
        # Close any remaining trade
        if current_trade is not None:
            exit_price = df['Close'].iloc[-1]
            current_trade.exit_idx = len(df) - 1
            current_trade.exit_price = exit_price
            current_trade.exit_reason = 'END_OF_DATA'
            current_trade.bars_held = len(df) - 1 - current_trade.entry_idx
            
            if current_trade.position_type == 'LONG':
                gross_pnl = (exit_price - current_trade.entry_price) * current_trade.position_size
            else:
                gross_pnl = (current_trade.entry_price - exit_price) * current_trade.position_size
            
            commission = (current_trade.entry_price + exit_price) * current_trade.position_size * self.commission_pct
            current_trade.pnl = gross_pnl - commission
            
            equity += current_trade.pnl
            trades.append(current_trade)
        
        # Calculate metrics
        metrics = self._calculate_metrics(trades, equity_curve, symbol, indicator_name, indicator_config)
        
        return metrics
    
    def _calculate_metrics(self, trades: List[Trade], equity_curve: List[float], 
                          symbol: str, indicator_name: str, indicator_config: dict) -> Dict:
        """Calculate comprehensive performance metrics"""
        
        if len(trades) == 0:
            return {
                'Symbol': symbol,
                'Indicator': indicator_name,
                'Category': indicator_config.get('category', 'unknown'),
                'Total Trades': 0,
                'TP Hits': 0,
                'SL Hits': 0,
                'Max Hold Exits': 0,
                'Win Rate (%)': 0,
                'Loss Rate (%)': 0,
                'Avg Win (₹)': 0,
                'Avg Loss (₹)': 0,
                'Total Profit (₹)': 0,
                'Total Loss (₹)': 0,
                'Net P&L (₹)': 0,
                'Net P&L (%)': 0,
                'Profit Factor': 0,
                'Max Drawdown (%)': 0,
                'Sharpe Ratio': 0,
                'Sortino Ratio': 0,
                'CAGR (%)': 0,
                'Avg Trade Duration (bars)': 0,
                'Trades Per Year': 0,
                'Final Equity (₹)': self.initial_capital
            }
        
        # Basic counts
        total_trades = len(trades)
        tp_hits = sum(1 for t in trades if t.exit_reason == 'TP_HIT')
        sl_hits = sum(1 for t in trades if t.exit_reason == 'SL_HIT')
        max_hold_exits = sum(1 for t in trades if t.exit_reason == 'MAX_HOLD')
        
        # P&L calculations
        winning_trades = [t for t in trades if t.pnl > 0]
        losing_trades = [t for t in trades if t.pnl < 0]
        
        total_profit = sum(t.pnl for t in winning_trades)
        total_loss = abs(sum(t.pnl for t in losing_trades))
        net_pnl = sum(t.pnl for t in trades)
        net_pnl_pct = (net_pnl / self.initial_capital) * 100
        
        win_rate = (len(winning_trades) / total_trades) * 100 if total_trades > 0 else 0
        loss_rate = (len(losing_trades) / total_trades) * 100 if total_trades > 0 else 0
        
        avg_win = total_profit / len(winning_trades) if len(winning_trades) > 0 else 0
        avg_loss = total_loss / len(losing_trades) if len(losing_trades) > 0 else 0
        
        profit_factor = total_profit / total_loss if total_loss > 0 else (float('inf') if total_profit > 0 else 0)
        if profit_factor == float('inf'):
            profit_factor = 999.99
        
        # Drawdown
        equity_series = pd.Series(equity_curve)
        cummax = equity_series.cummax()
        drawdown = (equity_series - cummax) / cummax * 100
        max_drawdown = drawdown.min()
        
        # Sharpe Ratio
        returns = equity_series.pct_change().dropna()
        if len(returns) > 0 and returns.std() > 0:
            sharpe_ratio = np.sqrt(252) * (returns.mean() / returns.std())  # Annualized
        else:
            sharpe_ratio = 0
        
        # Sortino Ratio
        negative_returns = returns[returns < 0]
        if len(negative_returns) > 0 and negative_returns.std() > 0:
            sortino_ratio = np.sqrt(252) * (returns.mean() / negative_returns.std())
        else:
            sortino_ratio = 0
        
        # CAGR (approximate)
        final_equity = equity_curve[-1]
        years = len(equity_curve) / 252  # Assuming daily data
        if years > 0:
            cagr = ((final_equity / self.initial_capital) ** (1 / years) - 1) * 100
        else:
            cagr = 0
        
        # Trade duration
        avg_duration = np.mean([t.bars_held for t in trades])
        trades_per_year = total_trades / years if years > 0 else 0
        
        return {
            'Symbol': symbol,
            'Indicator': indicator_name,
            'Category': indicator_config.get('category', 'unknown'),
            'Total Trades': total_trades,
            'TP Hits': tp_hits,
            'SL Hits': sl_hits,
            'Max Hold Exits': max_hold_exits,
            'Win Rate (%)': round(win_rate, 2),
            'Loss Rate (%)': round(loss_rate, 2),
            'Avg Win (₹)': round(avg_win, 2),
            'Avg Loss (₹)': round(avg_loss, 2),
            'Total Profit (₹)': round(total_profit, 2),
            'Total Loss (₹)': round(total_loss, 2),
            'Net P&L (₹)': round(net_pnl, 2),
            'Net P&L (%)': round(net_pnl_pct, 2),
            'Profit Factor': round(profit_factor, 2),
            'Max Drawdown (%)': round(max_drawdown, 2),
            'Sharpe Ratio': round(sharpe_ratio, 2),
            'Sortino Ratio': round(sortino_ratio, 2),
            'CAGR (%)': round(cagr, 2),
            'Avg Trade Duration (bars)': round(avg_duration, 1),
            'Trades Per Year': round(trades_per_year, 1),
            'Final Equity (₹)': round(final_equity, 2)
        }


if __name__ == '__main__':
    # Test
    import json
    with open('d:/indicators/config.json', 'r') as f:
        config = json.load(f)
    
    engine = BacktestEngine(config)
    print("Backtest engine initialized successfully")
