import pandas as pd
import logging
import time
from datetime import datetime
from typing import Dict

from homma_patterns import HommaPatternDetector
from enhanced_risk_manager import EnhancedRiskManager
from config import load_enhanced_config

class EnhancedTradingBot:
    """
    Main trading bot integrating all enhancements
    """
    
    def __init__(self):
        self.config = load_enhanced_config()
        self.pattern_detector = HommaPatternDetector()
        self.risk_manager = EnhancedRiskManager(self.config)
        
        # Trading state
        self.account_balance = self.config['initial_paper_balance']
        self.active_positions = {}
        self.trade_history = []
        
        # Performance tracking
        self.performance_stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'total_pnl': 0
        }
        
        logging.info("Enhanced Trading Bot initialized")
        logging.info(f"Initial balance: ${self.account_balance:,.2f}")
    
    def run_trading_cycle(self, market_data: pd.DataFrame):
        """Execute one complete trading cycle"""
        try:
            logging.info("=" * 50)
            logging.info(f"Trading Cycle - {datetime.now()}")
            
            # 1. Detect patterns with all enhancements
            patterns = self.pattern_detector.detect_all_patterns(market_data)
            
            if not patterns:
                logging.info("No patterns detected")
                return
            
            # 2. Generate enhanced trading signals
            signals = self.pattern_detector.generate_enhanced_trading_signals(
                patterns, market_data, self.account_balance
            )
            
            if not signals:
                logging.info("No valid signals after enhancements")
                return
            
            # 3. Execute best signal
            best_signal = signals[0]  # Highest confidence
            
            # Final risk check
            market_regime = self.pattern_detector.market_context.get('regime', {})
            if not self.risk_manager.should_trade(self.account_balance, market_regime):
                logging.info("Risk manager blocked trading")
                return
            
            # 4. Calculate position size with enhancements
            position_size = self.risk_manager.calculate_enhanced_position_size(
                account_balance=self.account_balance,
                entry_price=best_signal['entry_price'],
                stop_loss_price=best_signal['stop_loss'],
                pattern_confidence=best_signal['confidence'],
                market_regime=market_regime,
                win_streak=self.risk_manager.win_streak
            )
            
            if position_size <= 0:
                logging.info("Position size calculation resulted in 0")
                return
            
            # 5. Execute trade
            self._execute_trade(best_signal, position_size, market_data)
            
            # 6. Log performance
            self._log_performance()
            
        except Exception as e:
            logging.error(f"Error in trading cycle: {e}")
    
    def _execute_trade(self, signal: Dict, position_size: float, market_data: pd.DataFrame):
        """Execute a trade with enhanced tracking"""
        try:
            # Simulate trade execution (replace with real API calls)
            trade_value = position_size * signal['entry_price']
            estimated_fee = trade_value * 0.001  # 0.1% fee estimate
            
            trade_details = {
                'timestamp': datetime.now(),
                'symbol': self.config['symbol'],
                'action': signal['action'],
                'price': signal['entry_price'],
                'size': position_size,
                'value': trade_value,
                'fees': estimated_fee,
                'pattern': signal['pattern'],
                'strategy': signal['strategy'],
                'confidence': signal['confidence'],
                'stop_loss': signal['stop_loss'],
                'take_profit': signal['take_profit'],
                'risk_reward': signal.get('risk_reward', 0),
                'atr_value': signal.get('atr_value', 0)
            }
            
            # Update account balance (simulated)
            if self.config['paper_trading']:
                # In paper trading, we simulate PnL
                # In real trading, you'd wait for actual exit
                pass
            
            # Log trade
            self.risk_manager.log_trade(trade_details)
            self.trade_history.append(trade_details)
            
            logging.info(f"TRADE EXECUTED: {signal['action']} {position_size:.4f} "
                        f"at ${signal['entry_price']:.2f}")
            logging.info(f"   Strategy: {signal['strategy']}")
            logging.info(f"   Confidence: {signal['confidence']}%")
            logging.info(f"   Stop Loss: ${signal['stop_loss']:.2f}")
            logging.info(f"   Take Profit: ${signal['take_profit']:.2f}")
            logging.info(f"   Risk/Reward: {signal.get('risk_reward', 0):.2f}:1")
            
        except Exception as e:
            logging.error(f"Trade execution error: {e}")
    
    def _log_performance(self):
        """Log current performance statistics"""
        stats = self.risk_manager.get_performance_stats()
        
        logging.info("PERFORMANCE SUMMARY:")
        logging.info(f"   Total Trades: {stats['total_trades']}")
        logging.info(f"   Win Rate: {stats.get('win_rate', 0):.1%}")
        logging.info(f"   Total PnL: ${stats['total_pnl']:.2f}")
        logging.info(f"   Average Trade: ${stats.get('avg_trade', 0):.2f}")
        logging.info(f"   Current Win Streak: {stats['current_win_streak']}")
        logging.info(f"   Largest Win: ${stats['largest_win']:.2f}")
        logging.info(f"   Largest Loss: ${stats['largest_loss']:.2f}")
    
    def get_bot_status(self) -> Dict:
        """Get current bot status for monitoring"""
        return {
            'account_balance': self.account_balance,
            'active_positions': len(self.active_positions),
            'total_trades': len(self.trade_history),
            'performance': self.risk_manager.get_performance_stats(),
            'market_context': self.pattern_detector.market_context,
            'last_update': datetime.now()
        }

# Example usage
if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('trading_bot.log'),
            logging.StreamHandler()
        ]
    )
    
    # Initialize bot
    bot = EnhancedTradingBot()
    
    # Simulated market data (replace with real data feed)
    def get_market_data():
        # This would connect to your data source
        # Returning dummy data for example
        return pd.DataFrame({
            'open': [50000, 50200, 50100, 50300],
            'high': [50500, 50400, 50300, 50600],
            'low': [49900, 50000, 49950, 50100],
            'close': [50200, 50100, 50300, 50500],
            'volume': [1000, 1200, 800, 1500]
        })
    
    # Main trading loop
    try:
        while True:
            market_data = get_market_data()
            bot.run_trading_cycle(market_data)
            
            # Wait before next cycle (e.g., 5 minutes for 5m timeframe)
            time.sleep(300)
            
    except KeyboardInterrupt:
        logging.info("Trading bot stopped by user")
    except Exception as e:
        logging.error(f"Bot crashed: {e}")