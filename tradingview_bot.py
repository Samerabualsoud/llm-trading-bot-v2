"""
TradingView + LLM Trading Bot
==============================

Professional trading bot that combines:
1. TradingView's technical analysis (26+ indicators)
2. LLM strategic approval (DeepSeek + OpenAI)
3. MT5 automated execution

This bot uses the EXACT same analysis you see on TradingView's website,
then filters it through AI for maximum reliability.
"""

import MetaTrader5 as mt5
from datetime import datetime
import time
import logging
from typing import Dict
import json
import sys

# Fix Windows encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from tradingview_integration import TradingViewAnalyzer
from llm_agents import LLMConsensusEngine

# Import configuration
try:
    from config import CONFIG
except ImportError:
    print("ERROR: config.py not found!")
    print("Please copy config_template.py to config.py and fill in your credentials.")
    sys.exit(1)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tradingview_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TradingViewBot:
    """Trading bot powered by TradingView analysis + LLM approval"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.start_balance = 0
        self.daily_trades = 0
        self.trade_history = []
        
        # Initialize components
        self.tv_analyzer = TradingViewAnalyzer()
        self.llm_engine = LLMConsensusEngine(
            config['deepseek_api_key'],
            config['openai_api_key']
        )
        
        # Initialize MT5
        if not mt5.initialize():
            raise Exception("MT5 initialization failed")
        
        if not mt5.login(config['mt5_login'], password=config['mt5_password'], server=config['mt5_server']):
            raise Exception(f"MT5 login failed: {mt5.last_error()}")
        
        account_info = mt5.account_info()
        self.start_balance = account_info.balance
        
        logger.info("=" * 80)
        logger.info("TRADINGVIEW + LLM TRADING BOT")
        logger.info("=" * 80)
        logger.info(f"Account: {account_info.login}")
        logger.info(f"Balance: ${account_info.balance:,.2f}")
        logger.info(f"Leverage: 1:{account_info.leverage}")
        logger.info(f"Symbols: {len(config['symbols'])}")
        logger.info(f"Timeframe: {config.get('timeframe', 'H1')}")
        logger.info("=" * 80)
    
    def scan_markets(self):
        """Scan all symbols using TradingView analysis"""
        account_info = mt5.account_info()
        positions = mt5.positions_get()
        open_positions_count = len(positions) if positions else 0
        
        logger.info("\n" + "=" * 80)
        logger.info(f"SCANNING MARKETS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Balance: ${account_info.balance:,.2f} | Equity: ${account_info.equity:,.2f}")
        logger.info(f"Open Positions: {open_positions_count} | Daily Trades: {self.daily_trades}")
        logger.info("=" * 80)
        
        # Safety checks
        if open_positions_count >= self.config['max_positions']:
            logger.info(f"Max positions reached ({self.config['max_positions']})")
            return
        
        if self.daily_trades >= self.config['max_daily_trades']:
            logger.info(f"Max daily trades reached ({self.config['max_daily_trades']})")
            return
        
        daily_pnl_pct = ((account_info.balance - self.start_balance) / self.start_balance) * 100
        if daily_pnl_pct <= -self.config['max_daily_loss'] * 100:
            logger.info(f"Daily loss limit reached ({daily_pnl_pct:.2f}%)")
            return
        
        # Scan each symbol
        signals_found = 0
        signals_approved = 0
        timeframe = self.config.get('timeframe', 'H1')
        
        for symbol in self.config['symbols']:
            # Skip if already have position
            if positions and any(pos.symbol == symbol for pos in positions):
                continue
            
            # Get TradingView analysis
            action, confidence, tv_analysis = self.tv_analyzer.generate_signal(
                symbol, 
                timeframe,
                self.config.get('min_tradingview_confidence', 50)
            )
            
            # Log analysis
            if self.config.get('debug_mode') and tv_analysis:
                logger.info(f"\n[TradingView] {symbol}:")
                logger.info(f"  Overall: {tv_analysis.get('recommendation', 'N/A')}")
                logger.info(f"  Signals: Buy={tv_analysis.get('buy_signals', 0)}, "
                          f"Sell={tv_analysis.get('sell_signals', 0)}, "
                          f"Neutral={tv_analysis.get('neutral_signals', 0)}")
                logger.info(f"  RSI: {tv_analysis.get('rsi', 'N/A')}")
                logger.info(f"  MACD: {tv_analysis.get('macd', 'N/A')}")
                logger.info(f"  MA Rating: {tv_analysis.get('ma_recommendation', 'N/A')}")
            
            if action is None:
                continue
            
            signals_found += 1
            logger.info(f"\n>>> {symbol}: {action} signal from TradingView ({confidence:.1f}%)")
            logger.info(f"    Recommendation: {tv_analysis['recommendation']}")
            logger.info(f"    Buy signals: {tv_analysis['buy_signals']}, Sell signals: {tv_analysis['sell_signals']}")
            
            # Get current price
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                continue
            
            # Get symbol-specific parameters
            params = self.get_symbol_parameters(symbol)
            
            # Prepare signal for LLM
            signal_data = {
                'symbol': symbol,
                'action': action,
                'confidence': confidence,
                'source': 'TradingView',
                'timeframe': timeframe,
                
                # TradingView ratings
                'tradingview_rating': tv_analysis['recommendation'],
                'buy_signals': tv_analysis['buy_signals'],
                'sell_signals': tv_analysis['sell_signals'],
                'neutral_signals': tv_analysis['neutral_signals'],
                
                # Oscillators
                'oscillators_rating': tv_analysis['oscillators_recommendation'],
                'rsi': tv_analysis.get('rsi'),
                'stochastic_k': tv_analysis.get('stoch_k'),
                'cci': tv_analysis.get('cci'),
                'adx': tv_analysis.get('adx'),
                'macd': tv_analysis.get('macd'),
                'momentum': tv_analysis.get('momentum'),
                
                # Moving Averages
                'ma_rating': tv_analysis['ma_recommendation'],
                'ma_buy_signals': tv_analysis['ma_buy'],
                'ma_sell_signals': tv_analysis['ma_sell'],
                'ema_20': tv_analysis.get('ema_20'),
                'ema_50': tv_analysis.get('ema_50'),
                'sma_200': tv_analysis.get('sma_200'),
                
                # Risk parameters
                'balance': account_info.balance,
                'risk_percent': self.config['risk_percent'],
                'lot_size': self.calculate_position_size(account_info.balance, symbol, params['stop_loss_pips']),
                'stop_loss': params['stop_loss_pips'],
                'take_profit': params['take_profit_pips'],
                'risk_reward': params['risk_reward'],
                'spread': (tick.ask - tick.bid) / mt5.symbol_info(symbol).point / 10,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            
            # Get LLM consensus
            logger.info("Sending TradingView signal to LLM agents for approval...")
            approved, consensus = self.llm_engine.get_consensus(
                signal_data, 
                self.config.get('min_llm_confidence', 50)
            )
            
            if approved:
                signals_approved += 1
                logger.info(f"[LLM APPROVED] {symbol} {action}")
                self.execute_trade(symbol, action, tick, confidence, consensus, params, tv_analysis)
            else:
                logger.info(f"[LLM REJECTED] {symbol} {action}")
        
        logger.info("\n" + "=" * 80)
        logger.info(f"SCAN COMPLETE: TradingView Signals {signals_found} | LLM Approved {signals_approved}")
        logger.info("=" * 80)
    
    def get_symbol_parameters(self, symbol: str) -> Dict:
        """Get symbol-specific trading parameters"""
        # Major pairs
        if symbol in ['EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD', 'USDCAD', 'USDCHF', 'NZDUSD']:
            return {'stop_loss_pips': 30, 'take_profit_pips': 60, 'risk_reward': 2.0}
        # Cross pairs
        elif symbol in ['EURGBP', 'EURJPY', 'GBPJPY', 'AUDJPY']:
            return {'stop_loss_pips': 40, 'take_profit_pips': 80, 'risk_reward': 2.0}
        # Gold
        elif symbol == 'XAUUSD':
            return {'stop_loss_pips': 50, 'take_profit_pips': 100, 'risk_reward': 2.0}
        # Crypto
        elif symbol in ['BTCUSD', 'ETHUSD']:
            return {'stop_loss_pips': 100, 'take_profit_pips': 200, 'risk_reward': 2.0}
        else:
            return {'stop_loss_pips': 30, 'take_profit_pips': 60, 'risk_reward': 2.0}
    
    def calculate_position_size(self, balance: float, symbol: str, stop_loss_pips: int) -> float:
        """Calculate position size based on risk percentage"""
        risk_amount = balance * self.config['risk_percent']
        symbol_info = mt5.symbol_info(symbol)
        
        if symbol_info is None:
            return 0.01
        
        pip_value = symbol_info.trade_tick_value
        if 'JPY' in symbol:
            pip_value *= 100
        
        lots = risk_amount / (stop_loss_pips * pip_value)
        lots = round(lots / symbol_info.volume_step) * symbol_info.volume_step
        lots = max(symbol_info.volume_min, min(lots, symbol_info.volume_max))
        
        return lots
    
    def execute_trade(self, symbol: str, action: str, tick, technical_confidence: float,
                     llm_consensus: Dict, params: Dict, tv_analysis: Dict):
        """Execute approved trade"""
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            logger.error(f"Cannot get symbol info for {symbol}")
            return
        
        point = symbol_info.point
        price = tick.ask if action == 'BUY' else tick.bid
        
        # Calculate SL/TP
        if action == 'BUY':
            sl = price - (params['stop_loss_pips'] * point * 10)
            tp = price + (params['take_profit_pips'] * point * 10)
            order_type = mt5.ORDER_TYPE_BUY
        else:
            sl = price + (params['stop_loss_pips'] * point * 10)
            tp = price - (params['take_profit_pips'] * point * 10)
            order_type = mt5.ORDER_TYPE_SELL
        
        lots = self.calculate_position_size(mt5.account_info().balance, symbol, params['stop_loss_pips'])
        
        # Prepare order
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lots,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": 20,
            "magic": 234000,
            "comment": f"TV_LLM_{llm_consensus['avg_confidence']:.0f}",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        # Send order
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.retcode} - {result.comment}")
            return
        
        self.daily_trades += 1
        
        # Log trade
        trade_record = {
            'timestamp': datetime.now().isoformat(),
            'symbol': symbol,
            'action': action,
            'lots': lots,
            'price': price,
            'sl': sl,
            'tp': tp,
            'tradingview_confidence': technical_confidence,
            'tradingview_rating': tv_analysis['recommendation'],
            'llm_confidence': llm_consensus['avg_confidence'],
            'deepseek_decision': llm_consensus['deepseek'],
            'openai_decision': llm_consensus['openai'],
        }
        
        self.trade_history.append(trade_record)
        self.save_trade_history()
        
        logger.info("\n" + "=" * 80)
        logger.info("[TRADE EXECUTED]")
        logger.info(f"Symbol: {symbol} | Action: {action}")
        logger.info(f"Lots: {lots:.2f} | Price: {price:.5f}")
        logger.info(f"SL: {sl:.5f} | TP: {tp:.5f}")
        logger.info(f"TradingView: {technical_confidence:.1f}% ({tv_analysis['recommendation']})")
        logger.info(f"LLM Consensus: {llm_consensus['avg_confidence']:.1f}%")
        logger.info("=" * 80)
    
    def save_trade_history(self):
        """Save trade history to file"""
        with open('trade_history.json', 'w') as f:
            json.dump(self.trade_history, f, indent=2)
    
    def run(self):
        """Main bot loop"""
        logger.info("\n>>> Bot started - TradingView + LLM analysis active")
        logger.info(f"TradingView threshold: {self.config.get('min_tradingview_confidence', 50)}%")
        logger.info(f"LLM threshold: {self.config.get('min_llm_confidence', 50)}%")
        logger.info(f"Scan interval: {self.config['check_interval']} seconds\n")
        
        try:
            while True:
                self.scan_markets()
                logger.info(f"\n>>> Next scan in {self.config['check_interval']} seconds...\n")
                time.sleep(self.config['check_interval'])
        except KeyboardInterrupt:
            logger.info("\n>>> Bot stopped by user")
        finally:
            mt5.shutdown()


if __name__ == "__main__":
    bot = TradingViewBot(CONFIG)
    bot.run()

