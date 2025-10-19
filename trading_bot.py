"""
LLM-Enhanced Trading Bot v2.0
==============================

Clean, working implementation with:
- Symbol-specific adaptive strategies
- Proven indicator combinations
- Realistic signal generation
- LLM approval system
- Proper risk management
"""

import MetaTrader5 as mt5
import pandas as pd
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

from adaptive_strategy import AdaptiveStrategy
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
        logging.FileHandler('trading_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class TradingBot:
    """Main trading bot with adaptive strategies and LLM approval"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.start_balance = 0
        self.daily_trades = 0
        self.trade_history = []
        
        # Initialize components
        self.strategy = AdaptiveStrategy()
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
        logger.info("LLM TRADING BOT v2.0 - ADAPTIVE STRATEGIES")
        logger.info("=" * 80)
        logger.info(f"Account: {account_info.login}")
        logger.info(f"Balance: ${account_info.balance:,.2f}")
        logger.info(f"Leverage: 1:{account_info.leverage}")
        logger.info(f"Symbols: {len(config['symbols'])}")
        logger.info("=" * 80)
    
    def scan_markets(self):
        """Scan all symbols for trading opportunities"""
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
        
        for symbol in self.config['symbols']:
            # Skip if already have position
            if positions and any(pos.symbol == symbol for pos in positions):
                continue
            
            # Generate signal using adaptive strategy
            action, confidence, details = self.strategy.generate_signal(symbol)
            
            if self.config.get('debug_mode') and details:
                strategy_name = details.get('strategy', 'unknown')
                if action:
                    logger.info(f"\n[{strategy_name.upper()}] {symbol}: {action} signal ({confidence:.1f}%)")
                    for key, value in details.items():
                        if key != 'strategy':
                            logger.info(f"  {key}: {value}")
                else:
                    logger.info(f"[{strategy_name.upper()}] {symbol}: No signal")
            
            if action is None:
                continue
            
            if confidence < self.config['min_technical_confidence']:
                logger.info(f"{symbol}: Signal too weak ({confidence:.1f}% < {self.config['min_technical_confidence']}%)")
                continue
            
            signals_found += 1
            logger.info(f"\n>>> {symbol}: {action} signal detected ({confidence:.1f}%)")
            
            # Get current price
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                continue
            
            # Get symbol-specific parameters
            params = self.strategy.get_symbol_parameters(symbol)
            
            # Prepare signal for LLM
            signal_data = {
                'symbol': symbol,
                'action': action,
                'confidence': confidence,
                'strategy': details.get('strategy', 'unknown'),
                'balance': account_info.balance,
                'risk_percent': self.config['risk_percent'],
                'lot_size': self.calculate_position_size(account_info.balance, symbol, params['stop_loss_pips']),
                'stop_loss': params['stop_loss_pips'],
                'take_profit': params['take_profit_pips'],
                'risk_reward': params['risk_reward'],
                'spread': (tick.ask - tick.bid) / mt5.symbol_info(symbol).point / 10,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            }
            
            # Add indicator details
            signal_data.update(details)
            
            # Get LLM consensus
            logger.info("Sending to LLM agents for approval...")
            approved, consensus = self.llm_engine.get_consensus(signal_data, self.config['min_llm_confidence'])
            
            if approved:
                signals_approved += 1
                logger.info(f"[LLM APPROVED] {symbol} {action}")
                self.execute_trade(symbol, action, tick, confidence, consensus, params)
            else:
                logger.info(f"[LLM REJECTED] {symbol} {action}")
        
        logger.info("\n" + "=" * 80)
        logger.info(f"SCAN COMPLETE: Signals {signals_found} | Approved {signals_approved}")
        logger.info("=" * 80)
    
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
                     llm_consensus: Dict, params: Dict):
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
            "comment": f"LLM_v2_{llm_consensus['avg_confidence']:.0f}",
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
            'technical_confidence': technical_confidence,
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
        logger.info(f"Technical: {technical_confidence:.1f}% | LLM: {llm_consensus['avg_confidence']:.1f}%")
        logger.info("=" * 80)
    
    def save_trade_history(self):
        """Save trade history to file"""
        with open('trade_history.json', 'w') as f:
            json.dump(self.trade_history, f, indent=2)
    
    def run(self):
        """Main bot loop"""
        logger.info("\n>>> Bot started - Adaptive strategies active")
        logger.info(f"Technical threshold: {self.config['min_technical_confidence']}%")
        logger.info(f"LLM threshold: {self.config['min_llm_confidence']}%")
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
    bot = TradingBot(CONFIG)
    bot.run()

