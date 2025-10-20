"""
TradingView Integration Module
===============================

Uses tradingview-ta library to get professional technical analysis
from TradingView's screener - the same data you see on their website.

This provides:
- Overall recommendation (Buy/Sell/Neutral)
- 26+ technical indicators
- Oscillator ratings (RSI, Stochastic, CCI, etc.)
- Moving Average ratings (EMA, SMA)
- Real-time market data
"""

from tradingview_ta import TA_Handler, Interval
import logging
from typing import Dict, Tuple, Optional

logger = logging.getLogger(__name__)


class TradingViewAnalyzer:
    """Get technical analysis from TradingView"""
    
    # Symbol mapping: MT5 symbol -> (TradingView symbol, Exchange, Screener)
    SYMBOL_MAP = {
        'EURUSD': ('EURUSD', 'FX_IDC', 'forex'),
        'GBPUSD': ('GBPUSD', 'FX_IDC', 'forex'),
        'USDJPY': ('USDJPY', 'FX_IDC', 'forex'),
        'AUDUSD': ('AUDUSD', 'FX_IDC', 'forex'),
        'USDCAD': ('USDCAD', 'FX_IDC', 'forex'),
        'USDCHF': ('USDCHF', 'FX_IDC', 'forex'),
        'NZDUSD': ('NZDUSD', 'FX_IDC', 'forex'),
        'EURGBP': ('EURGBP', 'FX_IDC', 'forex'),
        'EURJPY': ('EURJPY', 'FX_IDC', 'forex'),
        'GBPJPY': ('GBPJPY', 'FX_IDC', 'forex'),
        'AUDJPY': ('AUDJPY', 'FX_IDC', 'forex'),
        'EURAUD': ('EURAUD', 'FX_IDC', 'forex'),
        'XAUUSD': ('GOLD', 'TVC', 'cfd'),
        'BTCUSD': ('BTCUSD', 'BINANCE', 'crypto'),
        'ETHUSD': ('ETHUSD', 'BINANCE', 'crypto'),
    }
    
    # Timeframe mapping
    TIMEFRAME_MAP = {
        'M1': Interval.INTERVAL_1_MINUTE,
        'M5': Interval.INTERVAL_5_MINUTES,
        'M15': Interval.INTERVAL_15_MINUTES,
        'M30': Interval.INTERVAL_30_MINUTES,
        'H1': Interval.INTERVAL_1_HOUR,
        'H4': Interval.INTERVAL_4_HOURS,
        'D1': Interval.INTERVAL_1_DAY,
        'W1': Interval.INTERVAL_1_WEEK,
    }
    
    def get_analysis(self, symbol: str, timeframe: str = 'H1') -> Optional[Dict]:
        """
        Get TradingView technical analysis for a symbol
        
        Args:
            symbol: MT5 symbol (e.g., 'EURUSD')
            timeframe: Timeframe ('M1', 'M5', 'M15', 'M30', 'H1', 'H4', 'D1', 'W1')
        
        Returns:
            Dictionary with complete analysis or None if error
        """
        try:
            # Map symbol
            if symbol not in self.SYMBOL_MAP:
                logger.warning(f"Symbol {symbol} not in TradingView mapping")
                return None
            
            tv_symbol, exchange, screener = self.SYMBOL_MAP[symbol]
            interval = self.TIMEFRAME_MAP.get(timeframe, Interval.INTERVAL_1_HOUR)
            
            # Get analysis from TradingView
            handler = TA_Handler(
                symbol=tv_symbol,
                exchange=exchange,
                screener=screener,
                interval=interval
            )
            
            analysis = handler.get_analysis()
            
            # Extract all data
            result = {
                # Overall Summary
                'recommendation': analysis.summary['RECOMMENDATION'],
                'buy_signals': analysis.summary['BUY'],
                'sell_signals': analysis.summary['SELL'],
                'neutral_signals': analysis.summary['NEUTRAL'],
                
                # Oscillators (11 indicators)
                'oscillators_recommendation': analysis.oscillators['RECOMMENDATION'],
                'oscillators_buy': analysis.oscillators['BUY'],
                'oscillators_sell': analysis.oscillators['SELL'],
                'oscillators_neutral': analysis.oscillators['NEUTRAL'],
                
                # Moving Averages (12 indicators)
                'ma_recommendation': analysis.moving_averages['RECOMMENDATION'],
                'ma_buy': analysis.moving_averages['BUY'],
                'ma_sell': analysis.moving_averages['SELL'],
                'ma_neutral': analysis.moving_averages['NEUTRAL'],
                
                # Individual Oscillators
                'rsi': analysis.indicators.get('RSI'),
                'rsi_prev': analysis.indicators.get('RSI[1]'),
                'stoch_k': analysis.indicators.get('Stoch.K'),
                'stoch_d': analysis.indicators.get('Stoch.D'),
                'cci': analysis.indicators.get('CCI20'),
                'adx': analysis.indicators.get('ADX'),
                'ao': analysis.indicators.get('AO'),
                'momentum': analysis.indicators.get('Mom'),
                'macd': analysis.indicators.get('MACD.macd'),
                'macd_signal': analysis.indicators.get('MACD.signal'),
                'williams_r': analysis.indicators.get('W.R'),
                'uo': analysis.indicators.get('UO'),
                
                # Moving Averages
                'ema_10': analysis.indicators.get('EMA10'),
                'ema_20': analysis.indicators.get('EMA20'),
                'ema_30': analysis.indicators.get('EMA30'),
                'ema_50': analysis.indicators.get('EMA50'),
                'ema_100': analysis.indicators.get('EMA100'),
                'ema_200': analysis.indicators.get('EMA200'),
                'sma_10': analysis.indicators.get('SMA10'),
                'sma_20': analysis.indicators.get('SMA20'),
                'sma_30': analysis.indicators.get('SMA30'),
                'sma_50': analysis.indicators.get('SMA50'),
                'sma_100': analysis.indicators.get('SMA100'),
                'sma_200': analysis.indicators.get('SMA200'),
                
                # Price data
                'close': analysis.indicators.get('close'),
                'open': analysis.indicators.get('open'),
                'high': analysis.indicators.get('high'),
                'low': analysis.indicators.get('low'),
                'volume': analysis.indicators.get('volume'),
                
                # Metadata
                'symbol': symbol,
                'timeframe': timeframe,
            }
            
            logger.info(f"[TradingView] {symbol}: {result['recommendation']} "
                       f"(Buy:{result['buy_signals']} Sell:{result['sell_signals']} Neutral:{result['neutral_signals']})")
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting TradingView analysis for {symbol}: {e}")
            return None
    
    def generate_signal(self, symbol: str, timeframe: str = 'H1', 
                       min_confidence: int = 50) -> Tuple[Optional[str], float, Dict]:
        """
        Generate trading signal based on TradingView analysis
        
        Args:
            symbol: MT5 symbol
            timeframe: Timeframe to analyze
            min_confidence: Minimum confidence percentage (0-100)
        
        Returns:
            Tuple of (action, confidence, details)
            - action: 'BUY', 'SELL', or None
            - confidence: 0-100 percentage
            - details: Full analysis dictionary
        """
        analysis = self.get_analysis(symbol, timeframe)
        
        if analysis is None:
            return None, 0, {}
        
        # Calculate total signals
        total_signals = (analysis['buy_signals'] + 
                        analysis['sell_signals'] + 
                        analysis['neutral_signals'])
        
        if total_signals == 0:
            return None, 0, analysis
        
        action = None
        confidence = 0
        
        # Determine action based on recommendation
        if analysis['recommendation'] in ['STRONG_BUY', 'BUY']:
            action = 'BUY'
            # Confidence based on buy signal ratio
            confidence = (analysis['buy_signals'] / total_signals) * 100
            
        elif analysis['recommendation'] in ['STRONG_SELL', 'SELL']:
            action = 'SELL'
            # Confidence based on sell signal ratio
            confidence = (analysis['sell_signals'] / total_signals) * 100
        
        # Check if confidence meets minimum threshold
        if confidence < min_confidence:
            logger.info(f"{symbol}: TradingView signal too weak ({confidence:.1f}% < {min_confidence}%)")
            return None, 0, analysis
        
        # Add confidence to analysis
        analysis['confidence'] = confidence
        analysis['action'] = action
        
        return action, confidence, analysis
    
    def get_detailed_summary(self, symbol: str, timeframe: str = 'H1') -> str:
        """
        Get human-readable summary of TradingView analysis
        
        Returns formatted string with all key indicators
        """
        analysis = self.get_analysis(symbol, timeframe)
        
        if analysis is None:
            return f"{symbol}: Unable to get TradingView analysis"
        
        summary = f"""
TradingView Analysis: {symbol} ({timeframe})
{'=' * 60}
Overall: {analysis['recommendation']} ({analysis['buy_signals']} Buy, {analysis['sell_signals']} Sell, {analysis['neutral_signals']} Neutral)

Oscillators: {analysis['oscillators_recommendation']} ({analysis['oscillators_buy']} Buy, {analysis['oscillators_sell']} Sell)
  RSI(14): {analysis['rsi']:.2f}
  Stochastic: K={analysis['stoch_k']:.2f}, D={analysis['stoch_d']:.2f}
  CCI(20): {analysis['cci']:.2f}
  ADX(14): {analysis['adx']:.2f}
  MACD: {analysis['macd']:.5f} (Signal: {analysis['macd_signal']:.5f})
  Momentum: {analysis['momentum']:.5f}

Moving Averages: {analysis['ma_recommendation']} ({analysis['ma_buy']} Buy, {analysis['ma_sell']} Sell)
  EMA: 10={analysis['ema_10']:.5f}, 20={analysis['ema_20']:.5f}, 50={analysis['ema_50']:.5f}
  SMA: 10={analysis['sma_10']:.5f}, 20={analysis['sma_20']:.5f}, 50={analysis['sma_50']:.5f}

Price: {analysis['close']:.5f} (Open: {analysis['open']:.5f}, High: {analysis['high']:.5f}, Low: {analysis['low']:.5f})
{'=' * 60}
"""
        return summary

