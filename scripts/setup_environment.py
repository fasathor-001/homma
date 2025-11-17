import os
import sqlite3
import json
from datetime import datetime

def setup_environment():
    """Initialize the production environment"""
    print("🔧 Setting up production environment...")
    
    # Create database
    conn = sqlite3.connect('data/trading.db')
    cursor = conn.cursor()
    
    # Create trades table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            symbol TEXT NOT NULL,
            action TEXT NOT NULL,
            entry_price REAL NOT NULL,
            size REAL NOT NULL,
            pnl REAL,
            confidence INTEGER,
            pattern TEXT,
            status TEXT,
            stop_loss REAL,
            take_profit REAL
        )
    ''')
    
    # Create performance table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            total_trades INTEGER,
            winning_trades INTEGER,
            total_pnl REAL,
            win_rate REAL,
            account_balance REAL
        )
    ''')
    
    # Create system_logs table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS system_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            level TEXT NOT NULL,
            message TEXT NOT NULL,
            source TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    
    # Create default configuration
    config = {
        'production': {
            'environment': 'production',
            'version': '1.0.0',
            'setup_complete': True,
            'first_run': datetime.now().isoformat()
        }
    }
    
    os.makedirs('config', exist_ok=True)
    with open('config/production.yaml', 'w') as f:
        import yaml
        yaml.dump(config, f)
    
    print("✅ Environment setup completed successfully!")

if __name__ == "__main__":
    setup_environment()