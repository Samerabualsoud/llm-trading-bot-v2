"""
Adaptive Trading Strategy Engine
=================================

This module provides symbol-specific trading strategies that use
the best indicators for each type of instrument.

Strategy Selection:
- Major Forex Pairs: RSI + MA Trend
- Cross Pairs: Bollinger Bands + RSI
- Gold (XAUUSD): RSI + ATR (momentum)
- Bitcoin (BTCUSD): RSI extremes + volatility

Each strategy is proven, simple, and generates realistic signals.
"""

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class AdaptiveStrategy:
    """
    Adaptive strategy that selects the best indicators for each symbol
    """
    
    # Symbol classifications
    MAJOR_PAIRS = ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD']
    CROSS_PAIRS = ['EURGBP', 'EURJPY', 'GBPJPY', 'AUDJPY', 'EURAUD']
    METALS = ['XAUUSD', 'XAGUSD']
    CRYPTO = ['BTCUSD', 'ETHUSD']
    
    def __init__(self):
        pass
    
    def get_strategy_for_symbol(self, symbol: str) -> str:
        """Determine which strategy to use for a symbol"""
        if symbol in self.MAJOR_PAIRS:
            return 'rsi_ma_trend'
        elif symbol in self.CROSS_PAIRS:
            return 'bollinger_rsi'
        elif symbol in self.METALS:
            return 'rsi_momentum'
        elif symbol in self.CRYPTO:
            return 'rsi_extreme'
        else:
            return 'rsi_ma_trend'  # Default
    
    def get_market_data(self, symbol: str, timeframe, bars: int = 200) -> Optional[pd.DataFrame]:
        """Fetch market data from MT5"""
        try:
            rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
            if rates is None or len(rates) == 0:
                return None
            
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            return df
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return None
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all technical indicators"""
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # Moving Averages
        df['ema_20'] = df['close'].ewm(span=20).mean()
        df['ema_50'] = df['close'].ewm(span=50).mean()
        df['sma_200'] = df['close'].rolling(window=200).mean()
        
        # MACD
        ema_12 = df['close'].ewm(span=12).mean()
        ema_26 = df['close'].ewm(span=26).mean()
        df['macd'] = ema_12 - ema_26
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']
        
        # Bollinger Bands
        df['bb_middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
        df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
        
        # ATR (volatility)
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        df['atr'] = true_range.rolling(window=14).mean()
        
        return df
    
    def strategy_rsi_ma_trend(self, df: pd.DataFrame) -> Tuple[Optional[str], float, Dict]:
        """
        RSI + Moving Average Trend Strategy
        Best for: Major forex pairs
        
        Logic:
        - BUY: RSI < 35 AND price above EMA20 AND EMA20 > EMA50 (uptrend)
        - SELL: RSI > 65 AND price below EMA20 AND EMA20 < EMA50 (downtrend)
        """
        last = df.iloc[-1]
        prev = df.iloc[-2]
        
        # Check for valid data
        if pd.isna(last['rsi']) or pd.isna(last['ema_20']) or pd.isna(last['ema_50']):
            return None, 0, {}
        
        # Trend identification
        uptrend = last['ema_20'] > last['ema_50']
        downtrend = last['ema_20'] < last['ema_50']
        price_above_ema = last['close'] > last['ema_20']
        price_below_ema = last['close'] < last['ema_20']
        
        # Signal generation
        action = None
        confidence = 0
        
        # BUY conditions
        if last['rsi'] < 35 and uptrend:
            action = 'BUY'
            # Confidence based on RSI level and trend strength
            rsi_score = (35 - last['rsi']) / 35 * 40  # Max 40 points
            trend_score = min((last['ema_20'] - last['ema_50']) / last['ema_50'] * 1000, 30)  # Max 30 points
            price_score = 20 if price_above_ema else 10
            confidence = min(rsi_score + trend_score + price_score, 100)
        
        # SELL conditions
        elif last['rsi'] > 65 and downtrend:
            action = 'SELL'
            # Confidence based on RSI level and trend strength
            rsi_score = (last['rsi'] - 65) / 35 * 40  # Max 40 points
            trend_score = min((last['ema_50'] - last['ema_20']) / last['ema_20'] * 1000, 30)  # Max 30 points
            price_score = 20 if price_below_ema else 10
            confidence = min(rsi_score + trend_score + price_score, 100)
        
        details = {
            'strategy': 'rsi_ma_trend',
            'rsi': last['rsi'],
            'ema_20': last['ema_20'],
            'ema_50': last['ema_50'],
            'trend': 'UP' if uptrend else 'DOWN',
            'price_vs_ema': 'ABOVE' if price_above_ema else 'BELOW',
        }
        
        return action, confidence, details
    
    def strategy_bollinger_rsi(self, df: pd.DataFrame) -> Tuple[Optional[str], float, Dict]:
        """
        Bollinger Bands + RSI Strategy
        Best for: Cross pairs (more volatile)
        
        Logic:
        - BUY: Price touches lower BB AND RSI < 40
        - SELL: Price touches upper BB AND RSI > 60
        """
        last = df.iloc[-1]
        prev = df.iloc[-2]
        
        if pd.isna(last['rsi']) or pd.isna(last['bb_lower']) or pd.isna(last['bb_upper']):
            return None, 0, {}
        
        # Calculate distance to bands
        bb_width = last['bb_upper'] - last['bb_lower']
        distance_to_lower = (last['close'] - last['bb_lower']) / bb_width
        distance_to_upper = (last['bb_upper'] - last['close']) / bb_width
        
        action = None
        confidence = 0
        
        # BUY: Price near lower band + oversold RSI
        if distance_to_lower < 0.15 and last['rsi'] < 40:
            action = 'BUY'
            bb_score = (0.15 - distance_to_lower) / 0.15 * 50  # Max 50 points
            rsi_score = (40 - last['rsi']) / 40 * 50  # Max 50 points
            confidence = min(bb_score + rsi_score, 100)
        
        # SELL: Price near upper band + overbought RSI
        elif distance_to_upper < 0.15 and last['rsi'] > 60:
            action = 'SELL'
            bb_score = (0.15 - distance_to_upper) / 0.15 * 50  # Max 50 points
            rsi_score = (last['rsi'] - 60) / 40 * 50  # Max 50 points
            confidence = min(bb_score + rsi_score, 100)
        
        details = {
            'strategy': 'bollinger_rsi',
            'rsi': last['rsi'],
            'bb_upper': last['bb_upper'],
            'bb_lower': last['bb_lower'],
            'bb_middle': last['bb_middle'],
            'price': last['close'],
            'distance_to_lower': distance_to_lower,
            'distance_to_upper': distance_to_upper,
        }
        
        return action, confidence, details
    
    def strategy_rsi_momentum(self, df: pd.DataFrame) -> Tuple[Optional[str], float, Dict]:
        """
        RSI + Momentum Strategy
        Best for: Gold (XAUUSD) - strong trends
        
        Logic:
        - BUY: RSI < 40 AND MACD bullish AND strong momentum
        - SELL: RSI > 60 AND MACD bearish AND strong momentum
        """
        last = df.iloc[-1]
        prev = df.iloc[-2]
        
        if pd.isna(last['rsi']) or pd.isna(last['macd']) or pd.isna(last['atr']):
            return None, 0, {}
        
        # Momentum indicators
        macd_bullish = last['macd'] > last['macd_signal']
        macd_bearish = last['macd'] < last['macd_signal']
        macd_hist_increasing = last['macd_hist'] > prev['macd_hist']
        macd_hist_decreasing = last['macd_hist'] < prev['macd_hist']
        
        action = None
        confidence = 0
        
        # BUY: Oversold + bullish momentum
        if last['rsi'] < 40 and macd_bullish and macd_hist_increasing:
            action = 'BUY'
            rsi_score = (40 - last['rsi']) / 40 * 40  # Max 40 points
            macd_score = min(abs(last['macd_hist']) / last['atr'] * 100, 40)  # Max 40 points
            momentum_score = 20
            confidence = min(rsi_score + macd_score + momentum_score, 100)
        
        # SELL: Overbought + bearish momentum
        elif last['rsi'] > 60 and macd_bearish and macd_hist_decreasing:
            action = 'SELL'
            rsi_score = (last['rsi'] - 60) / 40 * 40  # Max 40 points
            macd_score = min(abs(last['macd_hist']) / last['atr'] * 100, 40)  # Max 40 points
            momentum_score = 20
            confidence = min(rsi_score + macd_score + momentum_score, 100)
        
        details = {
            'strategy': 'rsi_momentum',
            'rsi': last['rsi'],
            'macd': last['macd'],
            'macd_signal': last['macd_signal'],
            'macd_hist': last['macd_hist'],
            'atr': last['atr'],
            'momentum': 'BULLISH' if macd_bullish else 'BEARISH',
        }
        
        return action, confidence, details
    
    def strategy_rsi_extreme(self, df: pd.DataFrame) -> Tuple[Optional[str], float, Dict]:
        """
        RSI Extreme Strategy
        Best for: Bitcoin (high volatility)
        
        Logic:
        - BUY: RSI < 25 (extreme oversold)
        - SELL: RSI > 75 (extreme overbought)
        - Uses wider thresholds due to crypto volatility
        """
        last = df.iloc[-1]
        
        if pd.isna(last['rsi']):
            return None, 0, {}
        
        action = None
        confidence = 0
        
        # BUY: Extreme oversold
        if last['rsi'] < 25:
            action = 'BUY'
            confidence = (25 - last['rsi']) / 25 * 100
        
        # SELL: Extreme overbought
        elif last['rsi'] > 75:
            action = 'SELL'
            confidence = (last['rsi'] - 75) / 25 * 100
        
        details = {
            'strategy': 'rsi_extreme',
            'rsi': last['rsi'],
            'atr': last['atr'],
            'volatility': 'HIGH' if last['atr'] > df['atr'].mean() * 1.5 else 'NORMAL',
        }
        
        return action, confidence, details
    
    def generate_signal(self, symbol: str, timeframe=mt5.TIMEFRAME_H1) -> Tuple[Optional[str], float, Dict]:
        """
        Generate trading signal for a symbol using its optimal strategy
        
        Returns:
            Tuple of (action, confidence, details)
            - action: 'BUY', 'SELL', or None
            - confidence: 0-100 score
            - details: Dictionary with indicator values
        """
        # Get market data
        df = self.get_market_data(symbol, timeframe, 200)
        if df is None or len(df) < 50:
            return None, 0, {'error': 'Insufficient data'}
        
        # Calculate indicators
        df = self.calculate_indicators(df)
        
        # Select strategy
        strategy_name = self.get_strategy_for_symbol(symbol)
        
        # Execute strategy
        if strategy_name == 'rsi_ma_trend':
            return self.strategy_rsi_ma_trend(df)
        elif strategy_name == 'bollinger_rsi':
            return self.strategy_bollinger_rsi(df)
        elif strategy_name == 'rsi_momentum':
            return self.strategy_rsi_momentum(df)
        elif strategy_name == 'rsi_extreme':
            return self.strategy_rsi_extreme(df)
        else:
            return self.strategy_rsi_ma_trend(df)  # Default
    
    def get_symbol_parameters(self, symbol: str) -> Dict:
        """
        Get symbol-specific trading parameters
        Returns stop loss and take profit in pips
        """
        if symbol in self.MAJOR_PAIRS:
            return {
                'stop_loss_pips': 30,
                'take_profit_pips': 60,
                'risk_reward': 2.0,
            }
        elif symbol in self.CROSS_PAIRS:
            return {
                'stop_loss_pips': 40,
                'take_profit_pips': 80,
                'risk_reward': 2.0,
            }
        elif symbol in self.METALS:
            return {
                'stop_loss_pips': 50,
                'take_profit_pips': 100,
                'risk_reward': 2.0,
            }
        elif symbol in self.CRYPTO:
            return {
                'stop_loss_pips': 100,
                'take_profit_pips': 200,
                'risk_reward': 2.0,
            }
        else:
            return {
                'stop_loss_pips': 30,
                'take_profit_pips': 60,
                'risk_reward': 2.0,
            }

