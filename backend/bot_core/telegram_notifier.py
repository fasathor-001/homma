import requests
import os
import logging
from dotenv import load_dotenv

# Load production environment
load_dotenv('.env.production')

class FixedTelegramNotifier:
    def __init__(self):
        self.bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.enable_alerts = os.getenv('ENABLE_TELEGRAM_ALERTS', 'true').lower() == 'true'
        
        if not self.bot_token or not self.chat_id:
            logging.warning("Telegram credentials not found in .env.production")
            self.enabled = False
        elif not self.enable_alerts:
            logging.warning("Telegram alerts disabled in config")
            self.enabled = False
        else:
            self.enabled = True
            logging.info(f"Telegram notifier initialized for chat {self.chat_id}")
    
    def send_message(self, message):
        if not self.enabled:
            return False
            
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            payload = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                logging.info("Telegram message sent successfully")
                return True
            else:
                logging.error(f"Telegram API error: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logging.error(f"Telegram send failed: {e}")
            return False
    
    def send_trade_alert(self, trade_data):
        if not self.enabled:
            return False
            
        # FIX: Ensure all values are properly formatted
        entry_price = trade_data.get('entry_price', 0)
        balance = trade_data.get('balance', 0)
        size = trade_data.get('size', 0)
        confidence = trade_data.get('confidence', 0)
        
        message = f"""
🚀 <b>TRADE EXECUTED - PRODUCTION</b>
├ Action: {trade_data.get('action', 'UNKNOWN')}
├ Pair: {trade_data.get('symbol', 'BTC/USDT')}
├ Size: {size:.4f}
├ Entry: 
├ Pattern: {trade_data.get('pattern', 'UNKNOWN')}
├ Confidence: {confidence:.1f}%
└ Balance: 
        """
        return self.send_message(message.strip())
    
    def send_pattern_alert(self, patterns_dict, current_price):
        if not self.enabled:
            return False
            
        # FIX: Properly format patterns
        patterns_text = ", ".join([f"{pattern}({confidence}%)" for pattern, confidence in patterns_dict.items()])
        
        message = f"""
🔍 <b>PATTERN DETECTED - PRODUCTION</b>
├ Patterns: {patterns_text}
├ Price: 
└ Time: {__import__('datetime').datetime.now().strftime('%H:%M:%S')}
        """
        return self.send_message(message.strip())
