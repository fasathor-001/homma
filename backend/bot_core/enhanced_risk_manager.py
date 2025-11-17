import numpy as np
import logging
from datetime import datetime, timedelta

class EnhancedRiskManager:
    def __init__(self, config=None):
        if config is None:
            config = {}
        self.config = config
        self.max_risk_per_trade = config.get('max_risk_per_trade', 0.01)
        self.max_daily_loss = config.get('max_daily_loss', 0.05)
        self.max_position_size = config.get('max_position_size', 0.1)
        self.min_equity = config.get('min_equity_for_trading', 100)
        
        logging.info("✅ Enhanced Risk Manager initialized")
    
    def should_trade(self, account_balance, market_regime=None):
        if account_balance < self.min_equity:
            logging.warning(f"❌ Insufficient balance:  < ")
            return False
        return True
    
    def calculate_enhanced_position_size(self, account_balance, entry_price, stop_loss_price, pattern_confidence=75, market_regime=None, win_streak=0):
        if not self.should_trade(account_balance, market_regime):
            return 0
        
        # Base risk (1% of account)
        base_risk = account_balance * self.max_risk_per_trade
        
        # Confidence factor (0.5 to 1.5)
        confidence_factor = max(0.5, min(pattern_confidence / 100, 1.5))
        
        # Calculate final risk amount
        risk_amount = base_risk * confidence_factor
        
        # Position size calculation
        price_risk = abs(entry_price - stop_loss_price)
        if price_risk == 0:
            return 0.01  # Default small position
        
        position_size = risk_amount / price_risk
        
        # Maximum position size limit
        max_position_value = account_balance * self.max_position_size
        max_position_size = max_position_value / entry_price
        
        if position_size > max_position_size:
            position_size = max_position_size
        
        logging.info(f"📊 Position size: {position_size:.4f} | Risk: ")
        return position_size
