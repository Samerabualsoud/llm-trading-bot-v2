# TradingView + LLM Trading Bot v2.0

## 🎯 What This Bot Does

This bot combines **TradingView's professional technical analysis** with **AI-powered strategic approval** to make trading decisions.

### The Two-Layer System:

**Layer 1: TradingView Analysis**
- Uses the EXACT same analysis you see on TradingView.com
- 26+ technical indicators (RSI, MACD, Stochastic, CCI, etc.)
- Consensus approach (multiple indicators vote)
- Professional-grade, battle-tested analysis

**Layer 2: LLM Approval**
- DeepSeek + OpenAI analyze the TradingView signal
- Evaluate market context, risk/reward, timing
- Both AIs must approve before trade executes
- Filters out low-quality signals

**Result**: Only high-quality, AI-approved trades are executed in MT5.

---

## 📊 What You Get from TradingView

### Overall Technical Rating
- **STRONG_BUY** - 12+ indicators say buy
- **BUY** - 8-11 indicators say buy
- **NEUTRAL** - Mixed signals
- **SELL** - 8-11 indicators say sell
- **STRONG_SELL** - 12+ indicators say sell

### 11 Oscillators
1. RSI (14)
2. Stochastic %K (14,3,3)
3. CCI (20)
4. ADX (14)
5. Awesome Oscillator
6. Momentum (10)
7. MACD Level (12, 26)
8. Stochastic RSI
9. Williams %R
10. Bull Bear Power
11. Ultimate Oscillator

### 12 Moving Averages
1-6. EMA (10, 20, 30, 50, 100, 200)
7-12. SMA (10, 20, 30, 50, 100, 200)

### Plus
- Current price data
- Volume
- Volatility indicators
- Trend direction

---

## 🚀 Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

This installs:
- `MetaTrader5` - MT5 connection
- `tradingview-ta` - TradingView analysis
- `pandas`, `numpy` - Data processing
- `requests` - API calls
- `Flask` - Dashboard (optional)

### 2. Create Configuration
```bash
copy config_template.py config.py  # Windows
cp config_template.py config.py    # Linux/Mac
```

### 3. Edit Configuration
Open `config.py` and fill in:

```python
CONFIG = {
    # MT5 Connection
    'mt5_login': 843153,
    'mt5_password': 'YourPassword',
    'mt5_server': 'ACYSecurities-Demo',
    
    # API Keys
    'deepseek_api_key': 'sk-your-deepseek-key',
    'openai_api_key': 'sk-your-openai-key',
    
    # Symbols to trade
    'symbols': [
        'EURUSD', 'GBPUSD', 'USDJPY', 'AUDUSD',
        'USDCAD', 'USDCHF', 'NZDUSD',
        'EURGBP', 'EURJPY', 'GBPJPY',
        'XAUUSD',  # Gold
        'BTCUSD',  # Bitcoin
    ],
    
    # Thresholds
    'min_tradingview_confidence': 50,  # 50-100 (lower = more signals)
    'min_llm_confidence': 50,  # 50-100 (LLM approval threshold)
    
    # Timeframe
    'timeframe': 'H1',  # M1, M5, M15, M30, H1, H4, D1, W1
    
    # Risk Management
    'risk_percent': 0.02,  # 2% risk per trade
    'max_positions': 5,
    'max_daily_loss': 0.05,  # Stop at -5%
    'max_daily_trades': 10,
    'check_interval': 300,  # 5 minutes
    
    # Debug
    'debug_mode': True,
}
```

### 4. Test TradingView Integration
```bash
python test_tradingview.py
```

This will:
- Test connection to TradingView
- Show analysis for all symbols
- Display RSI, MACD, and other indicators
- Verify data matches TradingView.com

**Example output:**
```
Symbol     TradingView     Signal     Conf%    Buy   Sell  RSI
------------------------------------------------------------------------
EURUSD     BUY             BUY        65.4     12    3     48.47
GBPUSD     NEUTRAL         NEUTRAL    0.0      6     6     49.50
USDJPY     STRONG_BUY      BUY        73.1     14    2     56.27
...
```

### 5. Run the Bot
```bash
python tradingview_bot.py
```

---

## 🎯 How It Works

### Every 5 Minutes (configurable):

**Step 1: TradingView Scan**
```
For each symbol:
  Get TradingView analysis
  Check if rating is BUY/SELL
  Calculate confidence (buy_signals / total_signals)
```

**Step 2: Filter by Confidence**
```
If confidence >= min_tradingview_confidence:
  Proceed to LLM
Else:
  Skip (signal too weak)
```

**Step 3: LLM Analysis**
```
Send to DeepSeek:
  - TradingView rating
  - All 26 indicators
  - Risk parameters
  → DeepSeek: APPROVE or REJECT

Send to OpenAI:
  - Same data
  → OpenAI: APPROVE or REJECT

Calculate consensus:
  If both approve → EXECUTE TRADE
  If one rejects → SKIP
```

**Step 4: Execute in MT5**
```
If approved:
  Calculate position size (risk-based)
  Set stop loss and take profit
  Send order to MT5
  Log trade
```

---

## 📈 Example Trade Flow

### Scenario: EURUSD Analysis

**TradingView Analysis:**
```
Overall: STRONG_BUY
Buy signals: 14
Sell signals: 2
Neutral: 10
Confidence: 53.8% (14/26)

Oscillators: BUY (6 buy, 2 sell)
  RSI: 32.5 (oversold)
  Stochastic: 28.3 (oversold)
  MACD: Bullish crossover

Moving Averages: STRONG_BUY (10 buy, 0 sell)
  Price above EMA20, EMA50
  All EMAs trending up
```

**LLM Analysis:**

**DeepSeek:**
```
Analysis: EURUSD shows strong buy signals from TradingView.
RSI at 32.5 indicates oversold conditions in an uptrend.
14 out of 26 indicators confirm buy signal.
Moving averages strongly bullish.
Risk/reward 2:1 is acceptable.
Decision: APPROVE (85% confidence)
```

**OpenAI:**
```
Analysis: Technical setup is solid with STRONG_BUY rating.
Multiple timeframe alignment confirmed.
Oversold RSI in uptrend is classic mean reversion setup.
Spread is acceptable at 1.2 pips.
Decision: APPROVE (80% confidence)
```

**Result:**
```
✅ BOTH APPROVED
Consensus: 82.5%
→ EXECUTE BUY ORDER

Order details:
  Symbol: EURUSD
  Action: BUY
  Lots: 6.5
  Price: 1.0850
  SL: 1.0820 (-30 pips)
  TP: 1.0910 (+60 pips)
  Risk: $19,000 (2% of $950k)
```

---

## ⚙️ Configuration Guide

### TradingView Confidence Threshold

```python
'min_tradingview_confidence': 50,
```

**What it means:**
- Percentage of indicators that must agree
- 50% = at least 13 out of 26 indicators
- 60% = at least 16 out of 26 indicators

**Recommendations:**
- **50%** - Balanced (recommended for start)
- **40%** - More signals, less strict
- **60%** - Fewer signals, higher quality
- **70%+** - Very strict, rare signals

### LLM Confidence Threshold

```python
'min_llm_confidence': 50,
```

**What it means:**
- Average confidence of DeepSeek + OpenAI
- Both must approve for trade to execute

**Recommendations:**
- **50%** - Balanced approval
- **60%** - Stricter filtering
- **70%+** - Very conservative

### Timeframe

```python
'timeframe': 'H1',
```

**Options:**
- **M1, M5, M15, M30** - Intraday (scalping)
- **H1, H4** - Swing trading (recommended)
- **D1, W1** - Position trading (long-term)

**Recommendations:**
- **H1** - Best balance of signals and quality
- **H4** - Fewer but higher quality signals
- **M15** - More signals but noisier

---

## 🔍 Comparing with TradingView Website

### To Verify Accuracy:

1. **Go to TradingView**
   - Visit: https://www.tradingview.com/screener/
   - Select "Forex" tab

2. **Find Your Symbol**
   - Look for EURUSD (or any symbol)
   - Check the "Tech Rating" column

3. **Compare Values**
   - Tech Rating → Should match bot's "recommendation"
   - RSI → Should match bot's "rsi"
   - Buy/Sell counts → Should match exactly

4. **Click for Details**
   - Click on EURUSD
   - See all 26 indicators
   - Verify they match bot's output

### Expected Match:
- ✅ Overall recommendation (STRONG_BUY, BUY, etc.)
- ✅ Buy/Sell/Neutral signal counts
- ✅ RSI value (within 0.5 points)
- ✅ MACD, Stochastic, CCI values
- ✅ Moving average ratings

**Note:** Values update every minute, so small differences are normal.

---

## 📊 Performance Expectations

### Signal Frequency (H1 timeframe, 50% threshold):

| Timeframe | Signals/Day | Signals/Week |
|-----------|-------------|--------------|
| M15 | 10-20 | 50-100 |
| H1 | 3-8 | 15-40 |
| H4 | 1-3 | 5-15 |
| D1 | 0-1 | 2-5 |

### After LLM Filtering:

- **Approval rate**: 40-60%
- **Executed trades**: 1-4 per day (H1)
- **Win rate target**: 60-70%
- **Profit factor target**: 1.5-2.0

---

## 🎯 Advantages Over Previous Bot

| Feature | Old Bot | TradingView Bot |
|---------|---------|-----------------|
| **Indicators** | 3-4 custom | 26 professional |
| **Signal Quality** | Unproven | Battle-tested |
| **RSI Accuracy** | Questionable | Verified |
| **Consensus** | Single method | 26 indicators vote |
| **Maintenance** | Manual updates | Auto-updated |
| **Reliability** | Unknown | Millions of users |

---

## 🚨 Important Notes

### 1. TradingView Library

The `tradingview-ta` library is **community-maintained**:
- ✅ Free to use
- ✅ Gets real TradingView data
- ⚠️ Unofficial (web scraping)
- ⚠️ Could break if TradingView changes website
- ⚠️ Rate limiting possible

**Recommendation**: Don't abuse it. Scanning every 5 minutes is fine.

### 2. Data Accuracy

The bot gets the EXACT same data as TradingView.com, but:
- Data updates every 1-5 minutes
- Small delays are normal
- Compare manually to verify

### 3. Risk Management

Even with TradingView + LLM:
- **Start with demo account**
- **Use conservative risk (0.5-1%)**
- **Monitor closely for first week**
- **Adjust thresholds based on results**

---

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'tradingview_ta'"
```bash
pip install tradingview-ta
```

### "Symbol EURUSD not found"
- Check symbol mapping in `tradingview_integration.py`
- Some symbols use different names (e.g., XAUUSD → GOLD)

### "Rate limit exceeded"
- TradingView is blocking too many requests
- Increase `check_interval` to 600 (10 minutes)
- Wait 1 hour and try again

### "Values don't match TradingView website"
- Check you're comparing same timeframe
- Wait a few minutes (data updates)
- Verify symbol name is correct

---

## 📞 Support

For issues with:
- **TradingView library**: https://github.com/brian-the-dev/python-tradingview-ta
- **Bot configuration**: Check config_template.py
- **MT5 connection**: Verify credentials and server

---

## 🎓 Learning Resources

- **TradingView Screener**: https://www.tradingview.com/screener/
- **Technical Analysis Guide**: https://www.tradingview.com/support/solutions/43000594683/
- **Indicator Explanations**: https://www.tradingview.com/support/solutions/folders/43000534874/

---

**Ready to start?**

1. Install: `pip install -r requirements.txt`
2. Configure: `copy config_template.py config.py`
3. Test: `python test_tradingview.py`
4. Run: `python tradingview_bot.py`

Good luck! 🚀

