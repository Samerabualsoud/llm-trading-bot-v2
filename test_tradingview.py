"""
TradingView Integration Test Script
====================================

This script tests the TradingView integration to verify:
1. Library is installed correctly
2. Can fetch data for all symbols
3. Indicators match what you see on TradingView website
4. Signal generation works

Run this BEFORE running the bot to ensure everything works.
"""

from tradingview_integration import TradingViewAnalyzer
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_single_symbol():
    """Test analysis for a single symbol"""
    logger.info("=" * 80)
    logger.info("TEST 1: Single Symbol Analysis (EURUSD)")
    logger.info("=" * 80)
    
    analyzer = TradingViewAnalyzer()
    
    # Get detailed summary
    summary = analyzer.get_detailed_summary('EURUSD', 'H1')
    print(summary)
    
    # Get signal
    action, confidence, details = analyzer.generate_signal('EURUSD', 'H1', min_confidence=50)
    
    if action:
        logger.info(f"\nSignal: {action} with {confidence:.1f}% confidence")
    else:
        logger.info(f"\nNo signal (confidence too low or neutral)")
    
    logger.info("\n")


def test_all_symbols():
    """Test analysis for all configured symbols"""
    logger.info("=" * 80)
    logger.info("TEST 2: All Symbols Analysis")
    logger.info("=" * 80)
    
    symbols = [
        'EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD',
        'USDCAD', 'USDCHF', 'NZDUSD',
        'EURGBP', 'EURJPY', 'GBPJPY',
        'XAUUSD', 'BTCUSD',
    ]
    
    analyzer = TradingViewAnalyzer()
    
    results = []
    
    for symbol in symbols:
        action, confidence, details = analyzer.generate_signal(symbol, 'H1', min_confidence=40)
        
        if details:
            results.append({
                'symbol': symbol,
                'recommendation': details.get('recommendation', 'N/A'),
                'action': action or 'NEUTRAL',
                'confidence': confidence,
                'buy_signals': details.get('buy_signals', 0),
                'sell_signals': details.get('sell_signals', 0),
                'rsi': details.get('rsi', 'N/A'),
            })
    
    # Print results table
    logger.info(f"\n{'Symbol':<10} {'TradingView':<15} {'Signal':<10} {'Conf%':<8} {'Buy':<5} {'Sell':<5} {'RSI':<8}")
    logger.info("-" * 80)
    
    for r in results:
        logger.info(f"{r['symbol']:<10} {r['recommendation']:<15} {r['action']:<10} "
                   f"{r['confidence']:<8.1f} {r['buy_signals']:<5} {r['sell_signals']:<5} "
                   f"{r['rsi'] if isinstance(r['rsi'], str) else f'{r['rsi']:.2f}':<8}")
    
    logger.info("\n")


def test_different_timeframes():
    """Test different timeframes for EURUSD"""
    logger.info("=" * 80)
    logger.info("TEST 3: Different Timeframes (EURUSD)")
    logger.info("=" * 80)
    
    timeframes = ['M15', 'M30', 'H1', 'H4', 'D1']
    analyzer = TradingViewAnalyzer()
    
    logger.info(f"\n{'Timeframe':<12} {'Recommendation':<15} {'Buy':<5} {'Sell':<5} {'RSI':<8}")
    logger.info("-" * 60)
    
    for tf in timeframes:
        analysis = analyzer.get_analysis('EURUSD', tf)
        if analysis:
            logger.info(f"{tf:<12} {analysis['recommendation']:<15} "
                       f"{analysis['buy_signals']:<5} {analysis['sell_signals']:<5} "
                       f"{analysis['rsi']:.2f if analysis['rsi'] else 'N/A':<8}")
    
    logger.info("\n")


def compare_with_website():
    """Instructions for manual comparison"""
    logger.info("=" * 80)
    logger.info("MANUAL VERIFICATION STEPS")
    logger.info("=" * 80)
    logger.info("""
To verify the data matches TradingView website:

1. Go to: https://www.tradingview.com/screener/
2. Select "Forex" tab
3. Find EURUSD in the list
4. Compare the values:
   - Tech Rating (should match 'recommendation')
   - RSI (should match 'rsi')
   - MA Rating (should match 'ma_recommendation')
   - Buy/Sell signal counts

5. Click on EURUSD to see detailed technical analysis
6. Verify individual indicators match

If values are different:
- Check the timeframe (default is H1)
- Wait a few minutes and try again (data updates)
- Ensure you're comparing the same timeframe

""")


def main():
    """Run all tests"""
    logger.info("\n" + "=" * 80)
    logger.info("TRADINGVIEW INTEGRATION TEST SUITE")
    logger.info("=" * 80)
    logger.info("This will test the TradingView integration and show you real data.\n")
    
    try:
        # Test 1: Single symbol with details
        test_single_symbol()
        
        # Test 2: All symbols
        test_all_symbols()
        
        # Test 3: Different timeframes
        test_different_timeframes()
        
        # Manual verification instructions
        compare_with_website()
        
        logger.info("=" * 80)
        logger.info("TESTS COMPLETE")
        logger.info("=" * 80)
        logger.info("""
If all tests passed:
1. The TradingView integration is working correctly
2. You can now run the bot: python tradingview_bot.py
3. Compare the RSI values with TradingView website to verify accuracy

If tests failed:
1. Make sure you installed: pip install tradingview-ta
2. Check your internet connection
3. Try again in a few minutes (TradingView might be rate limiting)
""")
        
    except Exception as e:
        logger.error(f"\nERROR: {e}")
        logger.error("\nMake sure you installed the library:")
        logger.error("pip install tradingview-ta")


if __name__ == "__main__":
    main()

