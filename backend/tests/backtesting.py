# backtesting.py
import yfinance as yf
import pandas as pd
from homma_patterns import HommaPatternDetector
from datetime import datetime, timedelta

class Backtester:
    def __init__(self, initial_balance=10000):
        self.detector = HommaPatternDetector()
        self.initial_balance = initial_balance
        self.results = []
    
    def run_backtest(self, symbol, start_date, end_date):
        """Run backtest for a specific period"""
        data = yf.download(symbol, start=start_date, end=end_date)
        
        if data.empty:
            print(f"No data for {symbol}")
            return
        
        balance = self.initial_balance
        positions = 0
        trades = []
        
        # Simulate trading day by day
        for i in range(20, len(data)):
            current_data = data.iloc[:i+1]
            current_price = current_data.iloc[-1]['Close']
            
            # Detect patterns
            patterns = self.detector.detect_all_patterns(current_data)
            signals = self.detector.generate_trading_signals(patterns, current_data, balance)
            
            # Execute first signal
            if signals and positions == 0:
                signal = signals[0]
                if signal['action'] == 'BUY':
                    # Buy 1 share
                    positions = 1
                    entry_price = current_price
                    stop_loss = signal['stop_loss']
                    take_profit = signal['take_profit']
                    trade = {
                        'entry_date': current_data.index[-1],
                        'entry_price': entry_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'signal': signal['pattern']
                    }
                    trades.append(trade)
                    print(f"📈 BUY {symbol} at {entry_price:.2f}")
            
            # Check exit conditions
            elif positions > 0:
                current_trade = trades[-1]
                if current_price <= current_trade['stop_loss']:
                    # Stop loss hit
                    pnl = (current_price - current_trade['entry_price']) / current_trade['entry_price']
                    balance *= (1 + pnl)
                    print(f"🛑 STOP LOSS: {symbol} at {current_price:.2f} (PnL: {pnl*100:.2f}%)")
                    positions = 0
                elif current_price >= current_trade['take_profit']:
                    # Take profit hit
                    pnl = (current_price - current_trade['entry_price']) / current_trade['entry_price']
                    balance *= (1 + pnl)
                    print(f"🎯 TAKE PROFIT: {symbol} at {current_price:.2f} (PnL: {pnl*100:.2f}%)")
                    positions = 0
        
        final_return = (balance - self.initial_balance) / self.initial_balance * 100
        print(f"\n📊 BACKTEST RESULTS for {symbol}")
        print(f"   Initial Balance: ${self.initial_balance:,.2f}")
        print(f"   Final Balance: ${balance:,.2f}")
        print(f"   Total Return: {final_return:.2f}%")
        print(f"   Trades Executed: {len(trades)}")
        
        return {
            'symbol': symbol,
            'initial_balance': self.initial_balance,
            'final_balance': balance,
            'return_pct': final_return,
            'trades': len(trades)
        }

# Run backtest
backtester = Backtester()
results = backtester.run_backtest('AAPL', '2024-01-01', '2024-06-01')