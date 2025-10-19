# Setup Instructions

## 1. Clone Repository
```bash
git clone https://github.com/Samerabualsoud/llm-trading-bot-v2.git
cd llm-trading-bot-v2
```

## 2. Install Dependencies
```bash
pip install -r requirements.txt
```

## 3. Create Configuration File
```bash
# Copy template
copy config_template.py config.py   # Windows
cp config_template.py config.py     # Linux/Mac
```

## 4. Edit Configuration
Open `config.py` and fill in your credentials:

```python
CONFIG = {
    'mt5_login': 843153,  # Your MT5 account
    'mt5_password': 'YourPassword',
    'mt5_server': 'ACYSecurities-Demo',
    
    'deepseek_api_key': 'sk-your-key-here',
    'openai_api_key': 'sk-your-key-here',
    
    # ... rest of config
}
```

## 5. Run Bot
```bash
python trading_bot.py
```

## Important Notes

- **config.py is in .gitignore** - Your credentials won't be pushed to GitHub
- **Start with demo account** - Test before going live
- **Monitor closely** - Check logs and performance
- **Adjust thresholds** - Based on your risk tolerance

## Troubleshooting

### "config.py not found"
- Make sure you copied config_template.py to config.py
- Check you're in the correct directory

### "MT5 login failed"
- Verify MT5 is running
- Check login credentials are correct
- Ensure server name matches exactly

### "API error"
- Verify API keys are valid
- Check you have API credits
- Test keys with a simple API call first

