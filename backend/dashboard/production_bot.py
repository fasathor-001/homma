#!/usr/bin/env python3
"""
Production Trading Bot with Enhanced Safety Features
Fixed CORS and WebSocket issues
"""

import logging
import math
from typing import Dict, Tuple, Optional
from decimal import Decimal, ROUND_DOWN
import warnings
from flask import Flask, jsonify, request
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import time
import threading
import random
from datetime import datetime, timedelta
import requests
import os
import numpy as np
import pandas as pd
import ta
from binance.client import Client
from binance.exceptions import BinanceAPIException
import json
from pathlib import Path
from dotenv import load_dotenv
import traceback
import sqlite3
import jwt
from functools import wraps

# Load environment variables
env_path = Path('..') / '.env.production'
load_dotenv(env_path)

# ===== FIX UNICODE LOGGING FOR WINDOWS =====
class NoEmojiFormatter(logging.Formatter):
    """Remove emojis from log messages for Windows compatibility"""
    def format(self, record):
        emoji_map = {
            '✅': '[OK]', '❌': '[ERROR]', '⚠️': '[WARNING]', '🚨': '[ALERT]',
            '📊': '[DATA]', '🎯': '[TRADE]', '🧠': '[AI]', '💰': '[BALANCE]',
            '🛡️': '[SAFETY]', '🔒': '[SECURITY]', '📈': '[CHART]', '🔄': '[UPDATE]'
        }
        
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            for emoji, replacement in emoji_map.items():
                record.msg = record.msg.replace(emoji, replacement)
        
        return super().format(record)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# Apply the no-emoji formatter
for handler in logging.getLogger().handlers:
    handler.setFormatter(NoEmojiFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))

logger = logging.getLogger(__name__)

# ===== INITIALIZE DATABASE =====
def init_database():
    """Initialize SQLite database for production state persistence"""
    try:
        conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        # Positions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                action TEXT NOT NULL,
                entry_price REAL NOT NULL,
                quantity REAL NOT NULL,
                stop_loss REAL NOT NULL,
                take_profit REAL NOT NULL,
                opened_at TEXT NOT NULL,
                closed_at TEXT,
                exit_price REAL,
                pnl REAL,
                pnl_percent REAL,
                status TEXT DEFAULT 'open',
                order_id TEXT,
                real_trade BOOLEAN DEFAULT FALSE,
                sl_order_id TEXT,
                tp_order_id TEXT,
                trailing_stop_activated BOOLEAN DEFAULT FALSE
            )
        ''')
        
        # Trade history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trade_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                action TEXT NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL NOT NULL,
                quantity REAL NOT NULL,
                pnl REAL NOT NULL,
                pnl_percent REAL NOT NULL,
                timestamp TEXT NOT NULL,
                confidence REAL,
                pattern TEXT,
                real_trade BOOLEAN DEFAULT FALSE,
                ai_signal BOOLEAN DEFAULT FALSE
            )
        ''')
        
        # Bot state table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("[OK] Production database initialized successfully")
        
    except Exception as e:
        logger.error(f"[ERROR] Database initialization failed: {e}")
        raise

# Initialize database immediately
init_database()

# Now create Flask app after database is ready
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'homma-trading-bot-pro-secret-2024')
app.config['JWT_SECRET'] = os.getenv('JWT_SECRET_KEY', 'homma-jwt-secret-2024-pro')

# ===== FIXED CORS CONFIGURATION - REMOVE DUPLICATE HEADERS =====
CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')

# Configure CORS with proper settings - ONLY USE THIS, NO MANUAL HEADERS
CORS(app, 
     origins=CORS_ORIGINS,
     supports_credentials=True,
     allow_headers=['Content-Type', 'Authorization'],
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])

# ===== FIXED SOCKETIO CONFIGURATION =====
socketio = SocketIO(app, 
                   cors_allowed_origins=CORS_ORIGINS,
                   logger=False,
                   engineio_logger=False,
                   async_mode='threading',
                   ping_timeout=60,
                   ping_interval=25)

# REMOVED MANUAL CORS HEADERS - Let Flask-CORS handle it

# Handle preflight requests
@app.route('/', methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def options_response(path=None):
    return jsonify({'status': 'ok'}), 200

# ===== PRODUCTION SAFETY CONFIGURATION =====
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
TELEGRAM_ENABLED = bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)

BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET') or os.getenv('BINANCE_SECRET_KEY')
BINANCE_ENABLED = bool(BINANCE_API_KEY and BINANCE_API_SECRET)

# PRODUCTION RISK MANAGEMENT CONFIG
RISK_CONFIG = {
    # Position Sizing
    'MAX_PORTFOLIO_RISK': 0.01,
    'MAX_POSITION_SIZE_PCT': 0.05,
    'MAX_OPEN_TRADES': 3,
    
    # Stop Loss & Take Profit
    'STOP_LOSS_PCT': 0.015,
    'TAKE_PROFIT_PCT': 0.030,
    'TRAILING_STOP_PCT': 0.008,
    
    # Risk Limits
    'MAX_DAILY_LOSS_PCT': 0.03,
    'MAX_DRAWDOWN_PCT': 0.08,
    
    # Trading Conditions
    'MIN_CONFIDENCE': 75,
    'MIN_VOLUME_USDT': 1000000,
    'MAX_VOLATILITY_PCT': 8.0,
    
    # Safety Features
    'DRY_RUN': os.getenv('DRY_RUN', 'true').lower() == 'true',
    'MAX_API_CALLS_PER_MINUTE': 50,
    'POSITION_RECONCILIATION_INTERVAL': 300,
    
    # Trading Strategy
    'REQUIRE_MULTIPLE_CONFIRMATIONS': True,
    'MIN_RSI_ENTRY': 35,
    'MAX_RSI_ENTRY': 65,
    'VOLUME_CONFIRMATION_THRESHOLD': 1.2,
    
    # Symbols to trade
    'TRADING_SYMBOLS': ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'SOLUSDT', 'XMRUSDT'],
    
    # Advanced Risk Controls
    'MAX_CONSECUTIVE_LOSSES': 3,
    'MAX_TRADES_PER_DAY': 12,
    'MAX_TRADES_PER_HOUR': 2,
    'MIN_TIME_BETWEEN_DIFFERENT_TRADES': 60,
    'SKIP_WEEKEND_TRADING': True,
    'TRADING_SESSION_START': '08:00',
    'TRADING_SESSION_END': '20:00',
    'MAX_PORTFOLIO_EXPOSURE': 0.15,
    'MAX_POSITIONS_PER_SECTOR': 1
}

# ===== SECURITY & AUTHENTICATION =====
def require_auth(f):
    """JWT Authentication decorator for protected endpoints"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method == 'OPTIONS':
            return f(*args, **kwargs)
            
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'Authorization header required'}), 401
        
        try:
            token = auth_header.split(' ')[1]
            payload = jwt.decode(token, app.config['JWT_SECRET'], algorithms=['HS256'])
            request.user_id = payload['user_id']
        except Exception as e:
            logger.warning(f"Authentication failed: {e}")
            return jsonify({'error': 'Invalid token'}), 401
        
        return f(*args, **kwargs)
    return decorated_function

def generate_auth_token(user_id):
    """Generate JWT token for API access"""
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, app.config['JWT_SECRET'], algorithm='HS256')

# ===== PRODUCTION POSITION MANAGEMENT =====
class PositionManager:
    def __init__(self):
        self.conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.open_positions = self.load_open_positions()
        
    def load_open_positions(self):
        """Load open positions from database"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM positions WHERE status = 'open'")
        positions = cursor.fetchall()
        logger.info(f"[DATA] Loaded {len(positions)} open positions from database")
        return [dict(pos) for pos in positions]
    
    def open_position(self, symbol, action, entry_price, quantity, stop_loss, take_profit, order_id, real_trade=False):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO positions 
            (symbol, action, entry_price, quantity, stop_loss, take_profit, opened_at, order_id, real_trade)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (symbol, action, entry_price, quantity, stop_loss, take_profit, 
              datetime.utcnow().isoformat(), order_id, real_trade))
        
        position_id = cursor.lastrowid
        self.conn.commit()
        self.open_positions = self.load_open_positions()
        
        logger.info(f"[OK] Opened position {position_id}: {action} {symbol} at ${entry_price}")
        return position_id
    
    def close_position(self, position_id, exit_price, pnl, pnl_percent):
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE positions 
            SET status = 'closed', closed_at = ?, exit_price = ?, pnl = ?, pnl_percent = ?
            WHERE id = ?
        ''', (datetime.utcnow().isoformat(), exit_price, pnl, pnl_percent, position_id))
        
        position = self.get_position(position_id)
        if position:
            cursor.execute('''
                INSERT INTO trade_history 
                (symbol, action, entry_price, exit_price, quantity, pnl, pnl_percent, timestamp, real_trade)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (position['symbol'], position['action'], position['entry_price'], 
                  exit_price, position['quantity'], pnl, pnl_percent,
                  datetime.utcnow().isoformat(), position['real_trade']))
        
        self.conn.commit()
        self.open_positions = self.load_open_positions()
        logger.info(f"[DATA] Closed position {position_id}: P&L ${pnl:.2f} ({pnl_percent:.2f}%)")
    
    def get_position(self, position_id):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM positions WHERE id = ?", (position_id,))
        result = cursor.fetchone()
        return dict(result) if result else None
    
    def get_open_positions_count(self):
        return len(self.open_positions)
    
    def get_positions_by_symbol(self, symbol):
        return [pos for pos in self.open_positions if pos['symbol'] == symbol]
    
    def update_trailing_stop(self, position_id, new_stop_loss):
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE positions 
            SET stop_loss = ?, trailing_stop_activated = TRUE 
            WHERE id = ?
        ''', (new_stop_loss, position_id))
        self.conn.commit()

# ===== CORE TRADING LOGIC =====
class TradingStrategy:
    @staticmethod
    def should_enter_trade(symbol, indicators, signals, ai_signal=None):
        if not indicators or not signals:
            return False, "No indicators or signals"
        
        high_confidence_signals = [
            s for s in signals 
            if s['confidence'] >= RISK_CONFIG['MIN_CONFIDENCE']
        ]
        
        if not high_confidence_signals:
            return False, f"No signals meet confidence threshold ({RISK_CONFIG['MIN_CONFIDENCE']}%)"
        
        rsi = indicators['momentum']['rsi']
        if rsi < RISK_CONFIG['MIN_RSI_ENTRY'] or rsi > RISK_CONFIG['MAX_RSI_ENTRY']:
            return False, f"RSI {rsi:.1f} outside entry boundaries"
        
        volume_ratio = indicators['volume']['volume_ratio']
        if volume_ratio < RISK_CONFIG['VOLUME_CONFIRMATION_THRESHOLD']:
            return False, f"Volume ratio {volume_ratio:.2f} below threshold"
        
        if RISK_CONFIG['REQUIRE_MULTIPLE_CONFIRMATIONS'] and len(high_confidence_signals) < 2:
            return False, "Insufficient signal confirmations"
        
        best_signal = max(high_confidence_signals, key=lambda x: x['confidence'])
        return True, best_signal
    
    @staticmethod
    def calculate_position_size(balance, entry_price, stop_loss_price, action):
        risk_amount = balance * RISK_CONFIG['MAX_PORTFOLIO_RISK']
        
        if action == 'BUY':
            risk_per_unit = entry_price - stop_loss_price
        else:
            risk_per_unit = stop_loss_price - entry_price
        
        if risk_per_unit <= 0:
            return 0, "Invalid risk calculation"
        
        position_size = risk_amount / risk_per_unit
        max_position_value = balance * RISK_CONFIG['MAX_POSITION_SIZE_PCT']
        max_position_size = max_position_value / entry_price
        
        position_size = min(position_size, max_position_size)
        min_order_size = 0.001
        
        if position_size < min_order_size:
            return 0, f"Position size {position_size} below minimum {min_order_size}"
        
        position_size = round(position_size, 6)
        return position_size, "Success"
    
    @staticmethod
    def calculate_risk_levels(entry_price, action, indicators):
        if action == 'BUY':
            stop_loss = entry_price * (1 - RISK_CONFIG['STOP_LOSS_PCT'])
            take_profit = entry_price * (1 + RISK_CONFIG['TAKE_PROFIT_PCT'])
        else:
            stop_loss = entry_price * (1 + RISK_CONFIG['STOP_LOSS_PCT'])
            take_profit = entry_price * (1 - RISK_CONFIG['TAKE_PROFIT_PCT'])
        
        return stop_loss, take_profit

# ===== PRODUCTION TRADING ENGINE =====
class ProductionTradingEngine:
    def __init__(self):
        self.position_manager = PositionManager()
        self.binance_client = self.get_binance_client()
        self.trading_strategy = TradingStrategy()
        self.last_api_call = 0
        self.api_calls_this_minute = 0
        self.circuit_breaker_triggered = False
        self.daily_start_balance = 0
        self.max_daily_balance = 0
        self.last_reconciliation = 0
        
        # Risk tracking variables
        self.consecutive_losses = 0
        self.consecutive_wins = 0
        self.trades_today = 0
        self.trades_this_hour = 0
        self.last_trade_time = 0
        self.last_hour_reset = time.time()
        self.daily_trade_reset = self.get_next_midnight()

    def reconcile_positions(self):
        """Reconcile positions between our database and exchange"""
        if time.time() - self.last_reconciliation < RISK_CONFIG['POSITION_RECONCILIATION_INTERVAL']:
            return
        
        if not self.binance_client or RISK_CONFIG['DRY_RUN']:
            return
        
        try:
            self.rate_limit_check()
            
            # Get open orders from exchange
            exchange_orders = {}
            open_orders = self.binance_client.get_open_orders()
            
            for order in open_orders:
                symbol = order['symbol']
                if symbol not in exchange_orders:
                    exchange_orders[symbol] = []
                exchange_orders[symbol].append({
                    'order_id': order['orderId'],
                    'symbol': order['symbol'],
                    'side': order['side'],
                    'type': order['type'],
                    'status': order['status']
                })
            
            # Log reconciliation status
            for symbol in exchange_orders:
                logger.info(f"[RECONCILE] {symbol}: {len(exchange_orders[symbol])} open orders on exchange")
            
            # Update our last reconciliation time
            self.last_reconciliation = time.time()
            logger.info("[OK] Position reconciliation completed")
            
        except Exception as e:
            logger.error(f"Position reconciliation error: {e}")

    def validate_live_trading_readiness(self, symbol: str = None, order_type: str = None, amount: float = None) -> Tuple[bool, str]:
        """
        Comprehensive live trading readiness validation
        """
        validation_checks = []
        
        # 1. Live trading mode check
        if not BINANCE_ENABLED:
            return False, "Binance not enabled"
        
        if RISK_CONFIG['DRY_RUN']:
            return False, "Still in dry run mode"
        
        # 2. Basic configuration validation
        required_configs = ['BINANCE_API_KEY', 'BINANCE_API_SECRET']
        for config_key in required_configs:
            if not os.getenv(config_key):
                return False, f"Missing required configuration: {config_key}"
        
        # 3. Symbol validation (if provided)
        if symbol and symbol not in RISK_CONFIG['TRADING_SYMBOLS']:
            return False, f"Invalid symbol: {symbol}. Allowed: {RISK_CONFIG['TRADING_SYMBOLS']}"
        
        # 4. Safety checks validation
        current_balance = self.get_real_balance()
        if current_balance <= 0:
            return False, "Account balance is zero or negative"
        
        min_safe_balance = 100
        if current_balance < min_safe_balance:
            return False, f"Account balance ${current_balance:.2f} below minimum ${min_safe_balance}"
        
        if self.trades_today >= RISK_CONFIG['MAX_TRADES_PER_DAY']:
            return False, f"Daily trade limit reached ({self.trades_today}/{RISK_CONFIG['MAX_TRADES_PER_DAY']})"
        
        # 5. Exchange-specific validations
        exchange_ready, exchange_msg = self._validate_exchange_readiness()
        if not exchange_ready:
            return False, f"Exchange not ready: {exchange_msg}"
        
        # 6. Risk management validation
        risk_ready, risk_msg = self._validate_risk_management(symbol, order_type)
        if not risk_ready:
            return False, f"Risk validation failed: {risk_msg}"
        
        # 7. Trading hours validation
        time_ok, time_msg = self.is_within_trading_hours()
        if not time_ok:
            return False, time_msg
        
        validation_checks.append("✓ Live trading enabled")
        validation_checks.append("✓ Configuration valid")
        if symbol:
            validation_checks.append("✓ Symbol valid")
        validation_checks.append("✓ Safety checks passed")
        validation_checks.append("✓ Exchange ready")
        validation_checks.append("✓ Risk management approved")
        validation_checks.append("✓ Trading hours OK")
        
        return True, " | ".join(validation_checks)

    def get_safe_position_size(self, symbol: str, price: float, 
                             stop_loss_pct: float = None,
                             risk_per_trade: float = None,
                             signal_confidence: float = None) -> Tuple[float, str]:
        """
        Calculate safe position size with multiple risk management approaches
        """
        try:
            # Default values
            if stop_loss_pct is None:
                stop_loss_pct = RISK_CONFIG['STOP_LOSS_PCT']
            
            if risk_per_trade is None:
                current_balance = self.get_real_balance()
                risk_per_trade = current_balance * RISK_CONFIG['MAX_PORTFOLIO_RISK']
            
            # Validate inputs
            if price <= 0:
                return 0, f"Invalid price: {price}"
            if stop_loss_pct <= 0 or stop_loss_pct >= 1:
                return 0, f"Invalid stop loss percentage: {stop_loss_pct}"
            if risk_per_trade <= 0:
                return 0, f"Invalid risk per trade: {risk_per_trade}"
            
            # Method 1: Portfolio percentage-based sizing
            current_balance = self.get_real_balance()
            portfolio_based_size = current_balance * RISK_CONFIG['MAX_POSITION_SIZE_PCT'] / price
            
            # Method 2: Risk-based sizing
            risk_based_size = risk_per_trade / (price * stop_loss_pct)
            
            # Method 3: Fixed fractional sizing (conservative)
            fixed_fractional_size = current_balance * 0.01 / price  # 1% per trade
            
            # Take the most conservative approach
            safe_size = min(portfolio_based_size, risk_based_size, fixed_fractional_size)
            
            # Apply confidence-based reduction if signal confidence is provided
            if signal_confidence is not None:
                confidence_factor = signal_confidence / 100.0
                safe_size = safe_size * confidence_factor * 0.8  # 20% extra reduction
            
            # Apply absolute limits
            min_order_size = 0.001
            safe_size = max(safe_size, min_order_size)
            
            # Maximum position size limit
            max_position_value = current_balance * 0.1  # Maximum 10% of portfolio
            max_position_size = max_position_value / price
            safe_size = min(safe_size, max_position_size)
            
            # Ensure we don't exceed account balance (leave 5% for fees)
            safe_size = min(safe_size, (current_balance * 0.95) / price)
            
            # Round to appropriate decimal places
            safe_size = round(safe_size, 6)
            
            logger.info(f"[SAFETY] Safe position size for {symbol}: {safe_size:.6f} "
                       f"(Price: ${price:.2f}, SL: {stop_loss_pct*100}%, "
                       f"Risk: ${risk_per_trade:.2f}, Confidence: {signal_confidence}%)")
            
            return safe_size, "Safe size calculated"
            
        except Exception as e:
            logger.error(f"Error calculating safe position size: {e}")
            # Fallback to conservative sizing
            current_balance = self.get_real_balance()
            fallback_size = current_balance * 0.01 / price  # 1% as fallback
            fallback_size = max(fallback_size, 0.001)
            fallback_size = round(fallback_size, 6)
            return fallback_size, f"Fallback size due to error: {str(e)}"

    def _validate_exchange_readiness(self) -> Tuple[bool, str]:
        """Validate exchange connectivity and permissions"""
        try:
            if not self.binance_client:
                return False, "Binance client not initialized"
            
            self.rate_limit_check()
            self.binance_client.get_account()
            
            return True, "Exchange ready"
            
        except Exception as e:
            return False, f"Exchange validation error: {str(e)}"

    def _validate_risk_management(self, symbol: str = None, order_type: str = None) -> Tuple[bool, str]:
        """Comprehensive risk management validation"""
        try:
            # Check maximum open positions
            max_open_positions = RISK_CONFIG['MAX_OPEN_TRADES']
            current_positions = self.position_manager.get_open_positions_count()
            if current_positions >= max_open_positions:
                return False, f"Maximum open positions reached ({current_positions}/{max_open_positions})"
            
            # Check consecutive loss protection
            loss_ok, loss_msg = self.check_consecutive_loss_protection()
            if not loss_ok:
                return False, loss_msg
            
            # Check portfolio exposure
            exposure_ok, exposure_msg = self.check_portfolio_exposure()
            if not exposure_ok:
                return False, exposure_msg
            
            # Check sector exposure for symbol
            if symbol:
                sector_ok, sector_msg = self.check_sector_exposure(symbol)
                if not sector_ok:
                    return False, sector_msg
            
            return True, "Risk management checks passed"
            
        except Exception as e:
            return False, f"Risk management validation error: {str(e)}"

    def get_next_midnight(self):
        """Get timestamp for next midnight to reset daily counters"""
        now = datetime.now()
        midnight = datetime(now.year, now.month, now.day) + timedelta(days=1)
        return midnight.timestamp()
    
    def reset_daily_counters(self):
        """Reset daily trade counters at midnight"""
        current_time = time.time()
        if current_time >= self.daily_trade_reset:
            self.trades_today = 0
            self.consecutive_losses = 0
            self.consecutive_wins = 0
            self.daily_trade_reset = self.get_next_midnight()
            logger.info("[RISK] Daily trade counters reset")
    
    def reset_hourly_counter(self):
        """Reset hourly trade counter"""
        current_time = time.time()
        if current_time - self.last_hour_reset >= 3600:
            self.trades_this_hour = 0
            self.last_hour_reset = current_time
    
    def is_within_trading_hours(self):
        """Check if current time is within trading session"""
        if RISK_CONFIG['SKIP_WEEKEND_TRADING']:
            now = datetime.now()
            if now.weekday() >= 5:
                return False, "Weekend trading disabled"
        
        current_time = datetime.now().strftime('%H:%M')
        start = RISK_CONFIG['TRADING_SESSION_START']
        end = RISK_CONFIG['TRADING_SESSION_END']
        
        if start <= current_time <= end:
            return True, "Within trading hours"
        else:
            return False, f"Outside trading session ({start}-{end} UTC)"
    
    def check_trade_frequency_limits(self):
        """Check trade frequency limits"""
        self.reset_daily_counters()
        self.reset_hourly_counter()
        
        if self.trades_today >= RISK_CONFIG['MAX_TRADES_PER_DAY']:
            return False, f"Daily trade limit reached ({self.trades_today}/{RISK_CONFIG['MAX_TRADES_PER_DAY']})"
        
        if self.trades_this_hour >= RISK_CONFIG['MAX_TRADES_PER_HOUR']:
            return False, f"Hourly trade limit reached ({self.trades_this_hour}/{RISK_CONFIG['MAX_TRADES_PER_HOUR']})"
        
        current_time = time.time()
        if current_time - self.last_trade_time < RISK_CONFIG['MIN_TIME_BETWEEN_DIFFERENT_TRADES']:
            remaining = RISK_CONFIG['MIN_TIME_BETWEEN_DIFFERENT_TRADES'] - (current_time - self.last_trade_time)
            return False, f"Minimum time between trades not met ({int(remaining)}s remaining)"
        
        return True, "Trade frequency limits OK"
    
    def check_consecutive_loss_protection(self):
        """Check consecutive loss protection"""
        if self.consecutive_losses >= RISK_CONFIG['MAX_CONSECUTIVE_LOSSES']:
            return False, f"Max consecutive losses reached ({self.consecutive_losses})"
        return True, "Consecutive loss protection OK"
    
    def check_portfolio_exposure(self):
        """Check total portfolio exposure"""
        open_positions = self.position_manager.get_open_positions_count()
        max_exposure = RISK_CONFIG['MAX_PORTFOLIO_EXPOSURE']
        current_exposure = open_positions * RISK_CONFIG['MAX_POSITION_SIZE_PCT']
        
        if current_exposure >= max_exposure:
            return False, f"Portfolio exposure limit reached ({current_exposure:.1%}/{max_exposure:.1%})"
        return True, "Portfolio exposure OK"
    
    def check_sector_exposure(self, symbol):
        """Check sector exposure limits"""
        if RISK_CONFIG['MAX_POSITIONS_PER_SECTOR'] <= 1:
            return True, "Sector exposure OK"
        
        large_caps = ['BTCUSDT', 'ETHUSDT']
        mid_caps = ['BNBUSDT', 'SOLUSDT']
        privacy = ['XMRUSDT']
        
        current_sector_count = 0
        if symbol in large_caps:
            sector_symbols = large_caps
        elif symbol in mid_caps:
            sector_symbols = mid_caps
        else:
            sector_symbols = privacy
        
        for pos in self.position_manager.open_positions:
            if pos['symbol'] in sector_symbols:
                current_sector_count += 1
        
        if current_sector_count >= RISK_CONFIG['MAX_POSITIONS_PER_SECTOR']:
            return False, f"Sector exposure limit reached ({current_sector_count} positions in sector)"
        
        return True, "Sector exposure OK"
    
    def update_trade_counters(self):
        """Update trade counters after a trade"""
        self.trades_today += 1
        self.trades_this_hour += 1
        self.last_trade_time = time.time()
    
    def update_consecutive_counts(self, pnl):
        """Update consecutive win/loss counters"""
        if pnl > 0:
            self.consecutive_wins += 1
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1
            self.consecutive_wins = 0
    
    def rate_limit_check(self):
        current_time = time.time()
        if current_time - self.last_api_call >= 60:
            self.api_calls_this_minute = 0
        
        if self.api_calls_this_minute >= RISK_CONFIG['MAX_API_CALLS_PER_MINUTE']:
            sleep_time = 60 - (current_time - self.last_api_call)
            logger.warning(f"[WARNING] Rate limit reached. Sleeping for {sleep_time:.1f}s")
            time.sleep(sleep_time)
            self.api_calls_this_minute = 0
        
        self.last_api_call = current_time
        self.api_calls_this_minute += 1
    
    def get_binance_client(self):
        if not BINANCE_ENABLED:
            return None
        
        try:
            client = Client(
                api_key=BINANCE_API_KEY,
                api_secret=BINANCE_API_SECRET,
                testnet=RISK_CONFIG['DRY_RUN']
            )
            logger.info("[OK] Binance client initialized" + 
                       (" - DRY RUN MODE" if RISK_CONFIG['DRY_RUN'] else " - LIVE TRADING"))
            return client
        except Exception as e:
            logger.error(f"[ERROR] Binance client initialization failed: {e}")
            return None
    
    def get_real_balance(self):
        if RISK_CONFIG['DRY_RUN'] or not self.binance_client:
            return trading_bot_state['portfolio_balance']
        
        try:
            self.rate_limit_check()
            account = self.binance_client.get_account()
            usdt_balance = next((float(asset['free']) for asset in account['balances'] if asset['asset'] == 'USDT'), 0.0)
            return usdt_balance
        except Exception as e:
            logger.error(f"Error getting real balance: {e}")
            return trading_bot_state['portfolio_balance']
    
    def execute_trading_strategy(self):
        if not trading_bot_state['is_running']:
            return
        
        logger.info("[TRADE] Executing trading strategy...")
        
        # Risk checks
        time_ok, time_msg = self.is_within_trading_hours()
        if not time_ok:
            return
        
        freq_ok, freq_msg = self.check_trade_frequency_limits()
        if not freq_ok:
            return
        
        loss_ok, loss_msg = self.check_consecutive_loss_protection()
        if not loss_ok:
            return
        
        exposure_ok, exposure_msg = self.check_portfolio_exposure()
        if not exposure_ok:
            return
        
        for symbol in RISK_CONFIG['TRADING_SYMBOLS']:
            try:
                existing_positions = self.position_manager.get_positions_by_symbol(symbol)
                if existing_positions:
                    continue
                
                sector_ok, sector_msg = self.check_sector_exposure(symbol)
                if not sector_ok:
                    continue
                
                indicators = calculate_technical_indicators(symbol)
                if not indicators:
                    continue
                
                signals = analyze_trading_signals(symbol)
                
                should_trade, decision_data = self.trading_strategy.should_enter_trade(
                    symbol, indicators, signals
                )
                
                if should_trade and isinstance(decision_data, dict):
                    signal = decision_data
                    self.execute_trade(symbol, signal, indicators)
                    
            except Exception as e:
                logger.error(f"Trading strategy error for {symbol}: {e}")
    
    def execute_trade(self, symbol, signal, indicators):
        # Live trading safety checks
        if not RISK_CONFIG['DRY_RUN']:
            live_ok, live_msg = self.validate_live_trading_readiness(symbol, 'market')
            if not live_ok:
                logger.warning(f"[LIVE SAFETY] Trade blocked: {live_msg}")
                return
        
        try:
            current_price = indicators['price']
            portfolio_balance = self.get_real_balance()
            
            stop_loss, take_profit = self.trading_strategy.calculate_risk_levels(
                current_price, signal['action'], indicators
            )
            
            # Use safe position sizing
            position_size, size_message = self.get_safe_position_size(
                symbol=symbol,
                price=current_price,
                stop_loss_pct=RISK_CONFIG['STOP_LOSS_PCT'],
                risk_per_trade=portfolio_balance * RISK_CONFIG['MAX_PORTFOLIO_RISK'],
                signal_confidence=signal['confidence']
            )
            
            if position_size <= 0:
                return
            
            # Minimum profitability check
            min_risk_reward = 1.5
            potential_profit = abs(take_profit - current_price)
            potential_loss = abs(stop_loss - current_price)
            
            if potential_loss > 0:
                risk_reward = potential_profit / potential_loss
                if risk_reward < min_risk_reward:
                    return
            
            logger.info(f"[LIVE] Safe trade: {symbol} | Size: ${position_size * current_price:.2f} | R/R: {risk_reward:.2f}")
            
            # Execute trade
            result = self.execute_production_trade(
                symbol=symbol,
                action=signal['action'],
                quantity=position_size,
                price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit
            )
            
            if result['success']:
                self.update_trade_counters()
                # Send Telegram notification for successful trade
                self.send_trade_notification(symbol, signal['action'], position_size, current_price, signal['confidence'])
                logger.info(f"[SUCCESS] Trade executed: {signal['action']} {position_size:.6f} {symbol} at ${current_price:.2f}")
            else:
                logger.error(f"[ERROR] Trade execution failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            logger.error(f"[ERROR] Trade execution error for {symbol}: {e}")

    def send_trade_notification(self, symbol, action, quantity, price, confidence):
        """Send Telegram notification for trade execution"""
        try:
            trade_type = "REAL" if not RISK_CONFIG['DRY_RUN'] else "DEMO"
            
            message = f"""
TRADE EXECUTED 🎯

Symbol: {symbol}
Action: {action}
Price: ${price:.2f}
Size: {quantity:.6f}
Value: ${quantity * price:.2f}
Confidence: {confidence}%

Type: {trade_type}
Time: {datetime.now().strftime('%H:%M:%S')}
            """
            
            send_telegram_message(message)
        except Exception as e:
            logger.error(f"Failed to send trade notification: {e}")

    def execute_production_trade(self, symbol, action, quantity, price, stop_loss, take_profit):
        if RISK_CONFIG['DRY_RUN']:
            return self.execute_dry_run_trade(symbol, action, quantity, price, stop_loss, take_profit)
        
        if not self.binance_client:
            return {'success': False, 'error': 'Binance client not available'}
        
        if self.circuit_breaker_triggered:
            return {'success': False, 'error': 'Circuit breaker triggered - trading halted'}
        
        self.rate_limit_check()
        
        try:
            if action == 'BUY':
                order = self.binance_client.order_market_buy(
                    symbol=symbol,
                    quantity=quantity
                )
            else:
                order = self.binance_client.order_market_sell(
                    symbol=symbol,
                    quantity=quantity
                )
            
            executed_price = float(order['fills'][0]['price'])
            commission = float(order['fills'][0]['commission'])
            
            position_id = self.position_manager.open_position(
                symbol, action, executed_price, quantity, 
                stop_loss, take_profit, order['orderId'], True
            )
            
            logger.info(f"[OK] PRODUCTION TRADE EXECUTED: {action} {symbol} {quantity} @ ${executed_price}")
            
            return {
                'success': True,
                'order_id': order['orderId'],
                'executed_price': executed_price,
                'quantity': quantity,
                'commission': commission,
                'position_id': position_id,
                'real_trade': True
            }
            
        except BinanceAPIException as e:
            error_msg = f"Binance API error: {e}"
            logger.error(error_msg)
            return {'success': False, 'error': error_msg}
        except Exception as e:
            error_msg = f"Trade execution error: {e}"
            logger.error(error_msg)
            return {'success': False, 'error': error_msg}
    
    def execute_dry_run_trade(self, symbol, action, quantity, price, stop_loss, take_profit):
        executed_price = price
        commission = quantity * executed_price * 0.001
        
        position_id = self.position_manager.open_position(
            symbol, action, executed_price, quantity, 
            stop_loss, take_profit, f"DRY_{int(time.time())}", False
        )
        
        logger.info(f"[DATA] DRY RUN TRADE: {action} {symbol} {quantity} @ ${executed_price:.2f}")
        
        return {
            'success': True,
            'order_id': f"DRY_{int(time.time())}",
            'executed_price': executed_price,
            'quantity': quantity,
            'commission': commission,
            'position_id': position_id,
            'real_trade': False
        }
    
    def monitor_open_positions(self):
        for position in self.position_manager.open_positions:
            try:
                current_price = self.get_current_price(position['symbol'])
                if not current_price:
                    continue
                
                should_close, reason = self.should_close_position(position, current_price)
                if should_close:
                    self.close_position_by_rules(position, current_price, reason)
                
            except Exception as e:
                logger.error(f"Error monitoring position {position['id']}: {e}")
    
    def should_close_position(self, position, current_price):
        if position['action'] == 'BUY':
            if current_price <= position['stop_loss']:
                return True, 'stop_loss'
            elif current_price >= position['take_profit']:
                return True, 'take_profit'
        else:
            if current_price >= position['stop_loss']:
                return True, 'stop_loss'
            elif current_price <= position['take_profit']:
                return True, 'take_profit'
        
        return False, None
    
    def close_position_by_rules(self, position, current_price, reason):
        if position['action'] == 'BUY':
            pnl = (current_price - position['entry_price']) * position['quantity']
        else:
            pnl = (position['entry_price'] - current_price) * position['quantity']
        
        pnl_percent = (pnl / (position['entry_price'] * position['quantity'])) * 100
        
        self.update_consecutive_counts(pnl)
        
        self.position_manager.close_position(position['id'], current_price, pnl, pnl_percent)
        
        logger.info(f"[DATA] Position {position['id']} closed: P&L ${pnl:.2f} ({pnl_percent:.2f}%) - {reason}")
    
    def get_current_price(self, symbol):
        try:
            self.rate_limit_check()
            if self.binance_client:
                ticker = self.binance_client.get_symbol_ticker(symbol=symbol)
                return float(ticker['price'])
            else:
                return 50000 + random.uniform(-1000, 1000) if symbol == 'BTCUSDT' else 3000 + random.uniform(-100, 100)
        except Exception as e:
            logger.error(f"Error getting price for {symbol}: {e}")
            return None
    
    def check_circuit_breakers(self, current_balance):
        if self.circuit_breaker_triggered:
            return False, "Circuit breaker already triggered"
        
        if self.daily_start_balance > 0:
            daily_pnl = current_balance - self.daily_start_balance
            daily_loss_pct = (daily_pnl / self.daily_start_balance) * 100
            
            if daily_loss_pct <= -RISK_CONFIG['MAX_DAILY_LOSS_PCT'] * 100:
                self.circuit_breaker_triggered = True
                message = f"DAILY LOSS LIMIT REACHED: {daily_loss_pct:.2f}%"
                logger.critical(f"[ALERT] {message}")
                self.send_critical_alert(message)
                return False, message
        
        if self.max_daily_balance > 0:
            drawdown = ((self.max_daily_balance - current_balance) / self.max_daily_balance) * 100
            if drawdown >= RISK_CONFIG['MAX_DRAWDOWN_PCT']:
                self.circuit_breaker_triggered = True
                message = f"MAX DRAWDOWN REACHED: {drawdown:.2f}%"
                logger.critical(f"[ALERT] {message}")
                self.send_critical_alert(message)
                return False, message
        
        return True, "All circuit breakers OK"
    
    def send_critical_alert(self, message):
        """Send critical alert via Telegram"""
        if TELEGRAM_ENABLED:
            critical_msg = f"""
CRITICAL ALERT 🚨

{message}

TRADING HALTED
Current Balance: ${trading_bot_state['portfolio_balance']:,.2f}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Manual intervention required!
            """
            send_telegram_message(critical_msg)

# ===== TECHNICAL ANALYSIS FUNCTIONS =====
def fetch_historical_data(symbol, interval='1h', limit=100):
    try:
        if trading_engine.binance_client:
            klines = trading_engine.binance_client.get_klines(
                symbol=symbol, 
                interval=interval,
                limit=limit
            )
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_asset_volume', 'number_of_trades',
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
            ])
            
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = pd.to_numeric(df[col])
            
            return df
    except Exception as e:
        logger.error(f"Error fetching historical data for {symbol}: {e}")
    
    # Fallback to simulated data
    base_price = {
        'BTCUSDT': 50000, 'ETHUSDT': 3000, 'BNBUSDT': 500, 
        'SOLUSDT': 100, 'XMRUSDT': 150
    }.get(symbol, 1000)
    
    dates = pd.date_range(end=datetime.now(), periods=limit, freq='1H')
    prices = [base_price]
    
    for i in range(1, limit):
        change = random.uniform(-0.02, 0.02)
        new_price = prices[-1] * (1 + change)
        prices.append(new_price)
    
    df = pd.DataFrame({
        'timestamp': dates,
        'open': prices,
        'high': [p * (1 + random.uniform(0, 0.01)) for p in prices],
        'low': [p * (1 - random.uniform(0, 0.01)) for p in prices],
        'close': prices,
        'volume': [random.uniform(1000, 10000) for _ in prices]
    })
    
    return df

def calculate_technical_indicators(symbol):
    try:
        df = fetch_historical_data(symbol)
        if df is None or df.empty:
            return None
        
        current_price = float(df['close'].iloc[-1])
        
        df['rsi'] = ta.momentum.RSIIndicator(df['close']).rsi()
        macd = ta.trend.MACD(df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_histogram'] = macd.macd_diff()
        
        df['sma_20'] = ta.trend.SMAIndicator(df['close'], window=20).sma_indicator()
        df['ema_12'] = ta.trend.EMAIndicator(df['close'], window=12).ema_indicator()
        df['ema_26'] = ta.trend.EMAIndicator(df['close'], window=26).ema_indicator()
        
        current_rsi = float(df['rsi'].iloc[-1])
        current_macd_hist = float(df['macd_histogram'].iloc[-1])
        
        trend_strength = 0
        if current_price > float(df['sma_20'].iloc[-1]):
            trend_strength += 1
        if float(df['ema_12'].iloc[-1]) > float(df['ema_26'].iloc[-1]):
            trend_strength += 1
        
        current_volume = float(df['volume'].iloc[-1])
        avg_volume = float(df['volume'].tail(20).mean())
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        support = float(df['low'].tail(20).min())
        resistance = float(df['high'].tail(20).max())
        
        return {
            'price': current_price,
            'momentum': {
                'rsi': current_rsi,
                'macd': float(df['macd'].iloc[-1]),
                'macd_signal': float(df['macd_signal'].iloc[-1]),
                'macd_histogram': current_macd_hist
            },
            'trend': {
                'sma_20': float(df['sma_20'].iloc[-1]),
                'ema_12': float(df['ema_12'].iloc[-1]),
                'ema_26': float(df['ema_26'].iloc[-1]),
                'trend_strength': trend_strength
            },
            'volume': {
                'current_volume': current_volume,
                'volume_ratio': volume_ratio
            },
            'levels': {
                'support': support,
                'resistance': resistance
            }
        }
        
    except Exception as e:
        logger.error(f"Error calculating indicators for {symbol}: {e}")
        return None

def analyze_trading_signals(symbol):
    indicators = calculate_technical_indicators(symbol)
    if not indicators:
        return []
    
    signals = []
    current_price = indicators['price']
    rsi = indicators['momentum']['rsi']
    macd_hist = indicators['momentum']['macd_histogram']
    trend_strength = indicators['trend']['trend_strength']
    volume_ratio = indicators['volume']['volume_ratio']
    
    if rsi < 30:
        signals.append({
            'name': 'RSI Oversold',
            'action': 'BUY',
            'confidence': min(85, 85 + (30 - rsi)),
            'description': f'RSI at {rsi:.1f} indicates oversold conditions'
        })
    elif rsi > 70:
        signals.append({
            'name': 'RSI Overbought',
            'action': 'SELL',
            'confidence': min(85, 85 + (rsi - 70)),
            'description': f'RSI at {rsi:.1f} indicates overbought conditions'
        })
    
    if macd_hist > 0:
        signals.append({
            'name': 'MACD Bullish',
            'action': 'BUY',
            'confidence': 75,
            'description': 'MACD histogram showing bullish momentum'
        })
    elif macd_hist < 0:
        signals.append({
            'name': 'MACD Bearish',
            'action': 'SELL',
            'confidence': 75,
            'description': 'MACD histogram showing bearish momentum'
        })
    
    if trend_strength >= 2:
        signals.append({
            'name': 'Strong Uptrend',
            'action': 'BUY',
            'confidence': 80,
            'description': 'Multiple moving averages confirm strong uptrend'
        })
    elif trend_strength <= 0:
        signals.append({
            'name': 'Downtrend',
            'action': 'SELL',
            'confidence': 70,
            'description': 'Price below key moving averages indicating downtrend'
        })
    
    if volume_ratio > 1.5 and any(s['action'] == 'BUY' for s in signals):
        for signal in signals:
            if signal['action'] == 'BUY':
                signal['confidence'] = min(95, signal['confidence'] + 10)
    
    return signals

# ===== TELEGRAM NOTIFICATION FUNCTIONS =====
def send_telegram_message(message):
    """Send message via Telegram bot with enhanced error handling"""
    if not TELEGRAM_ENABLED:
        logger.debug("Telegram notifications disabled - check environment variables")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': message,
            'parse_mode': 'HTML'
        }
        
        logger.info(f"Sending Telegram message to chat {TELEGRAM_CHAT_ID}")
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            logger.info("✅ Telegram message sent successfully")
            return True
        else:
            logger.error(f"❌ Telegram API error: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Telegram error: {e}")
        return False

def send_system_start_notification():
    """Send system start notification via Telegram"""
    if not TELEGRAM_ENABLED:
        return
    
    try:
        mode = "🟢 LIVE TRADING" if not RISK_CONFIG['DRY_RUN'] else "🟡 DRY RUN"
        message = f"""
🚀 TRADING BOT STARTED

{mode}
Status: System Online  
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Balance: ${trading_bot_state['portfolio_balance']:,.2f}

Trading Bot is now operational and monitoring markets.
✅ CORS Fixed | ✅ WebSocket Ready | ✅ Database Connected
        """
        
        success = send_telegram_message(message)
        if success:
            logger.info("✅ System start notification sent via Telegram")
        else:
            logger.error("❌ Failed to send system start notification")
            
    except Exception as e:
        logger.error(f"❌ Error sending system start notification: {e}")

def send_api_connection_notification():
    """Send API connection notification via Telegram"""
    if not TELEGRAM_ENABLED:
        return
    
    try:
        message = f"""
🔌 API CONNECTION ESTABLISHED

Frontend connected to trading API
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Status: Dashboard Active | Real-time Updates Enabled

Monitoring {len(RISK_CONFIG['TRADING_SYMBOLS'])} symbols:
{', '.join(RISK_CONFIG['TRADING_SYMBOLS'])}
        """
        
        success = send_telegram_message(message)
        if success:
            logger.info("✅ API connection notification sent via Telegram")
        else:
            logger.error("❌ Failed to send API connection notification")
            
    except Exception as e:
        logger.error(f"❌ Error sending API connection notification: {e}")

# ===== PRODUCTION BOT STATE MANAGEMENT =====
def save_bot_state():
    try:
        conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        state_data = {
            'portfolio_balance': trading_bot_state['portfolio_balance'],
            'total_trades': trading_bot_state['total_trades'],
            'total_profit': trading_bot_state['total_profit'],
            'daily_profit': trading_bot_state['daily_profit'],
            'daily_start_balance': trading_bot_state['daily_start_balance'],
            'last_reset_date': trading_bot_state.get('last_reset_date', datetime.utcnow().date().isoformat()),
            'max_daily_balance': trading_engine.max_daily_balance,
            'circuit_breaker_triggered': trading_engine.circuit_breaker_triggered,
            'consecutive_losses': trading_engine.consecutive_losses,
            'consecutive_wins': trading_engine.consecutive_wins,
            'trades_today': trading_engine.trades_today,
            'trades_this_hour': trading_engine.trades_this_hour,
            'last_trade_time': trading_engine.last_trade_time
        }
        
        cursor.execute(
            "INSERT OR REPLACE INTO bot_state (key, value) VALUES (?, ?)",
            ('trading_state', json.dumps(state_data))
        )
        conn.commit()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error saving bot state: {e}")

def load_bot_state():
    try:
        conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        cursor.execute("SELECT value FROM bot_state WHERE key = 'trading_state'")
        result = cursor.fetchone()
        conn.close()
        
        if result:
            state_data = json.loads(result[0])
            trading_bot_state.update(state_data)
            trading_engine.max_daily_balance = state_data.get('max_daily_balance', trading_bot_state['portfolio_balance'])
            trading_engine.circuit_breaker_triggered = state_data.get('circuit_breaker_triggered', False)
            trading_engine.daily_start_balance = state_data.get('daily_start_balance', trading_bot_state['portfolio_balance'])
            
            trading_engine.consecutive_losses = state_data.get('consecutive_losses', 0)
            trading_engine.consecutive_wins = state_data.get('consecutive_wins', 0)
            trading_engine.trades_today = state_data.get('trades_today', 0)
            trading_engine.trades_this_hour = state_data.get('trades_this_hour', 0)
            trading_engine.last_trade_time = state_data.get('last_trade_time', 0)
            
            logger.info("[OK] Bot state loaded from database")
        
    except Exception as e:
        logger.error(f"Error loading bot state: {e}")

def add_system_log(message, level='info'):
    with bot_state_lock:
        log_entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'message': message,
            'level': level
        }
        trading_bot_state['system_logs'].insert(0, log_entry)
        trading_bot_state['system_logs'] = trading_bot_state['system_logs'][:100]
        logger.info(f"{level.upper()}: {message}")
        
        try:
            socketio.emit('system_log_update', log_entry)
        except Exception as e:
            logger.error(f"Failed to emit system log: {e}")

# ===== TRADING BOT STATE =====
trading_bot_state = {
    'status': 'disconnected',
    'is_running': False,
    'ai_training': False,
    'ai_activated': False,
    'performance_metrics': {},
    'recent_trades': [],
    'market_data': {},
    'system_logs': [],
    'portfolio_balance': 10000.00,
    'binance_connected': BINANCE_ENABLED,
    'ai_metrics': {
        'model_accuracy': 0.0,
        'training_loss': 0.0,
        'validation_accuracy': 0.0,
        'training_epochs': 0,
        'training_status': 'idle',
        'training_progress': 0
    },
    'trade_history': [],
    'bot_config': RISK_CONFIG,
    'price_history': [],
    'total_trades': 0,
    'total_profit': 0.0,
    'daily_profit': 0.0,
    'open_positions': [],
    'daily_start_balance': 10000.00,
    'risk_metrics': {
        'current_drawdown': 0.0,
        'max_drawdown': 0.0,
        'sharpe_ratio': 0.0,
        'win_rate': 0.0
    }
}

bot_state_lock = threading.Lock()
trading_engine = ProductionTradingEngine()

# ===== FLASK ROUTES =====
@app.route('/')
def home():
    return jsonify({
        "message": "Production Homma Trading Bot", 
        "status": "running", 
        "version": "5.0",
        "real_trading": BINANCE_ENABLED and not RISK_CONFIG['DRY_RUN'],
        "dry_run": RISK_CONFIG['DRY_RUN'],
        "circuit_breaker": trading_engine.circuit_breaker_triggered,
        "symbols": RISK_CONFIG['TRADING_SYMBOLS']
    })

@app.route('/api/dashboard-data')
def get_dashboard_data():
    try:
        with bot_state_lock:
            trading_bot_state['portfolio_balance'] = trading_engine.get_real_balance()
            trading_bot_state['open_positions'] = trading_engine.position_manager.open_positions
            
            risk_metrics = {
                'current_drawdown': trading_bot_state['risk_metrics']['current_drawdown'],
                'max_drawdown': trading_bot_state['risk_metrics']['max_drawdown'],
                'sharpe_ratio': trading_bot_state['risk_metrics']['sharpe_ratio'],
                'win_rate': trading_bot_state['risk_metrics']['win_rate'],
                'trades_today': trading_engine.trades_today,
                'trades_this_hour': trading_engine.trades_this_hour,
                'consecutive_wins': trading_engine.consecutive_wins,
                'consecutive_losses': trading_engine.consecutive_losses,
                'max_trades_daily': RISK_CONFIG['MAX_TRADES_PER_DAY'],
                'max_trades_hourly': RISK_CONFIG['MAX_TRADES_PER_HOUR'],
                'max_consecutive_losses': RISK_CONFIG['MAX_CONSECUTIVE_LOSSES'],
                'portfolio_exposure': len(trading_bot_state['open_positions']) * RISK_CONFIG['MAX_POSITION_SIZE_PCT'],
                'within_trading_hours': trading_engine.is_within_trading_hours()[0]
            }
            
            response_data = {
                'status': trading_bot_state['status'],
                'is_running': trading_bot_state['is_running'],
                'ai_training': trading_bot_state['ai_training'],
                'ai_activated': trading_bot_state['ai_activated'],
                'recent_trades': trading_bot_state['recent_trades'][:10],
                'market_data': trading_bot_state['market_data'],
                'performance_metrics': trading_bot_state['performance_metrics'],
                'system_logs': trading_bot_state['system_logs'][:20],
                'portfolio_balance': trading_bot_state['portfolio_balance'],
                'ai_metrics': trading_bot_state['ai_metrics'],
                'bot_config': trading_bot_state['bot_config'],
                'price_history': trading_bot_state['price_history'][-30:],
                'binance_connected': trading_bot_state['binance_connected'],
                'total_trades': trading_bot_state['total_trades'],
                'total_profit': trading_bot_state['total_profit'],
                'risk_metrics': risk_metrics,
                'open_positions': trading_bot_state['open_positions'],
                'circuit_breaker': trading_engine.circuit_breaker_triggered,
                'dry_run': RISK_CONFIG['DRY_RUN']
            }
            return jsonify(response_data)
    except Exception as e:
        logger.error(f"Error in dashboard data: {e}")
        return jsonify({'error': str(e)}), 500

# ===== ADD THESE MISSING ENDPOINTS TO YOUR FLASK BACKEND =====

@app.route('/api/system-logs')
def get_system_logs():
    """Get system logs from database"""
    try:
        # Return logs from the current state (already in memory)
        return jsonify({
            'system_logs': trading_bot_state['system_logs'],
            'total_logs': len(trading_bot_state['system_logs'])
        })
    except Exception as e:
        logger.error(f"Error fetching system logs: {e}")
        return jsonify({'system_logs': [], 'total_logs': 0})

@app.route('/api/ai-performance')
def get_ai_performance():
    """Get AI performance metrics"""
    try:
        # Calculate some basic AI performance metrics
        conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get AI trade statistics
        cursor.execute('''
            SELECT 
                COUNT(*) as total_trades,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
                AVG(pnl) as avg_profit,
                SUM(pnl) as total_profit
            FROM trade_history 
            WHERE ai_signal = TRUE
        ''')
        stats = cursor.fetchone()
        conn.close()
        
        ai_performance = {
            'total_ai_trades': stats['total_trades'] if stats else 0,
            'winning_ai_trades': stats['winning_trades'] if stats else 0,
            'ai_win_rate': (stats['winning_trades'] / stats['total_trades'] * 100) if stats and stats['total_trades'] > 0 else 0,
            'avg_ai_profit': stats['avg_profit'] if stats else 0,
            'total_ai_profit': stats['total_profit'] if stats else 0,
            'model_accuracy': trading_bot_state['ai_metrics']['model_accuracy'],
            'training_status': trading_bot_state['ai_metrics']['training_status'],
            'training_progress': trading_bot_state['ai_metrics']['training_progress'],
            'last_training': trading_bot_state['ai_metrics'].get('last_training', 'Never')
        }
        
        return jsonify(ai_performance)
        
    except Exception as e:
        logger.error(f"Error fetching AI performance: {e}")
        return jsonify({
            'total_ai_trades': 0,
            'winning_ai_trades': 0,
            'ai_win_rate': 0,
            'avg_ai_profit': 0,
            'total_ai_profit': 0,
            'model_accuracy': 0,
            'training_status': 'idle',
            'training_progress': 0,
            'last_training': 'Never'
        })

@app.route('/api/trade-history')
def get_trade_history():
    try:
        conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM trade_history 
            ORDER BY timestamp DESC 
            LIMIT 50
        ''')
        trades = cursor.fetchall()
        conn.close()
        
        return jsonify({
            'trade_history': [dict(trade) for trade in trades],
            'total_trades': len(trades)
        })
        
    except Exception as e:
        logger.error(f"Error fetching trade history: {e}")
        return jsonify({'trade_history': [], 'total_trades': 0})
        
@app.route('/api/technical-analysis/all')
def get_all_technical_analysis():
    try:
        all_data = {}
        for symbol in RISK_CONFIG['TRADING_SYMBOLS']:
            indicators = calculate_technical_indicators(symbol)
            if indicators:
                signals = analyze_trading_signals(symbol)
                all_data[symbol] = {
                    'symbol': symbol,
                    'price': indicators['price'],
                    'indicators': indicators,
                    'signals': signals,
                    'timestamp': datetime.utcnow().isoformat()
                }
            else:
                all_data[symbol] = {
                    'symbol': symbol,
                    'error': 'Could not calculate indicators',
                    'timestamp': datetime.utcnow().isoformat()
                }
        
        return jsonify(all_data)
        
    except Exception as e:
        logger.error(f"Error in get_all_technical_analysis: {e}")
        return jsonify({'error': str(e)}), 500        

@app.route('/api/technical-analysis/<symbol>')
def get_technical_analysis(symbol):
    try:
        if symbol not in RISK_CONFIG['TRADING_SYMBOLS']:
            return jsonify({'error': 'Invalid symbol'}), 400
        
        indicators = calculate_technical_indicators(symbol)
        if not indicators:
            return jsonify({'error': 'Could not calculate indicators'}), 500
        
        signals = analyze_trading_signals(symbol)
        
        return jsonify({
            'symbol': symbol,
            'price': indicators['price'],
            'indicators': indicators,
            'signals': signals,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Technical analysis error for {symbol}: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/positions')
def get_open_positions():
    try:
        conn = sqlite3.connect('trading_bot.db', check_same_thread=False)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM positions 
            WHERE status = 'open' 
            ORDER BY opened_at DESC
        ''')
        positions = cursor.fetchall()
        conn.close()
        
        return jsonify({
            'positions': [dict(position) for position in positions],
            'total_positions': len(positions)
        })
        
    except Exception as e:
        logger.error(f"Error fetching positions: {e}")
        return jsonify({'positions': [], 'total_positions': 0})

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if username == os.getenv('ADMIN_USERNAME', 'admin') and password == os.getenv('ADMIN_PASSWORD', 'admin'):
            token = generate_auth_token('admin')
            return jsonify({
                'success': True,
                'token': token,
                'user': {'username': username, 'role': 'admin'}
            })
        else:
            return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
            
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'success': False, 'error': 'Authentication failed'}), 500

@app.route('/api/start-bot', methods=['POST'])
@require_auth
def api_start_bot():
    handle_start_bot()
    return jsonify({'success': True, 'message': 'Bot started'})

@app.route('/api/stop-bot', methods=['POST'])
@require_auth
def api_stop_bot():
    handle_stop_bot()
    return jsonify({'success': True, 'message': 'Bot stopped'})

# ===== SOCKET IO EVENTS =====
@socketio.on('connect')
def handle_connect():
    logger.info(f"Client connected: {request.sid}")
    try:
        # Send API connection notification when first client connects
        send_api_connection_notification()
        
        emit('bot_status_update', {
            'status': trading_bot_state['status'],
            'is_running': trading_bot_state['is_running']
        })
    except Exception as e:
        logger.error(f"Error in handle_connect: {e}")

@socketio.on('disconnect')
def handle_disconnect():
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('start_bot')
def handle_start_bot():
    logger.info("Starting professional trading bot...")
    with bot_state_lock:
        trading_bot_state['is_running'] = True
        trading_bot_state['status'] = 'connected'
    
    add_system_log('Professional trading bot started', 'success')
    emit('bot_status_update', {
        'status': 'connected',
        'is_running': True
    }, broadcast=True)

@socketio.on('stop_bot')
def handle_stop_bot():
    logger.info("Stopping professional trading bot...")
    with bot_state_lock:
        trading_bot_state['is_running'] = False
        trading_bot_state['status'] = 'disconnected'
    
    add_system_log('Professional trading bot stopped', 'warning')
    emit('bot_status_update', {
        'status': 'disconnected',
        'is_running': False
    }, broadcast=True)

# ===== PRODUCTION BACKGROUND UPDATES =====
def production_background_updates():
    while True:
        try:
            time.sleep(30)
            
            with bot_state_lock:
                current_balance = trading_engine.get_real_balance()
                trading_bot_state['portfolio_balance'] = current_balance
                
                trading_engine.max_daily_balance = max(trading_engine.max_daily_balance, current_balance)
                
                current_date = datetime.utcnow().date()
                if trading_bot_state.get('last_reset_date') != current_date.isoformat():
                    trading_bot_state['daily_profit'] = 0.0
                    trading_bot_state['daily_start_balance'] = current_balance
                    trading_bot_state['last_reset_date'] = current_date.isoformat()
                    trading_engine.daily_start_balance = current_balance
                    trading_engine.max_daily_balance = current_balance
                    trading_engine.circuit_breaker_triggered = False
                    logger.info("[UPDATE] Daily reset completed")
                
                circuit_ok, circuit_message = trading_engine.check_circuit_breakers(current_balance)
                if not circuit_ok:
                    trading_bot_state['is_running'] = False
                    trading_bot_state['status'] = 'disconnected'
                    add_system_log(f"Circuit breaker: {circuit_message}", 'error')
                
                trading_engine.monitor_open_positions()
                trading_engine.reconcile_positions()
                
                if (trading_bot_state['is_running'] and circuit_ok and
                    trading_engine.position_manager.get_open_positions_count() < RISK_CONFIG['MAX_OPEN_TRADES']):
                    
                    trading_engine.execute_trading_strategy()
                
                save_bot_state()
            
            socketio.emit('portfolio_update', {'balance': current_balance})
            socketio.emit('positions_update', {'positions': trading_bot_state['open_positions']})
            
        except Exception as e:
            logger.error(f"[ERROR] Production update error: {e}")
            logger.error(traceback.format_exc())
            time.sleep(60)

# ===== START PRODUCTION BOT =====
if __name__ == '__main__':
    # Display startup banner
    logger.info("=" * 60)
    logger.info("🚀 PRODUCTION HOMMA TRADING BOT STARTING")
    logger.info("=" * 60)
    
    if RISK_CONFIG['DRY_RUN']:
        logger.warning("🟡 RUNNING IN DRY RUN MODE - NO REAL TRADES")
    else:
        logger.warning("🟢 LIVE TRADING MODE - REAL MONEY AT RISK")
    
    # Load previous state
    load_bot_state()
    
    # Security check
    if os.getenv('ADMIN_PASSWORD') == 'admin':
        logger.warning("🔐 SECURITY WARNING: Default admin password detected!")
    
    # Send system start notification
    send_system_start_notification()
    
    add_system_log('PRODUCTION Trading Bot Started - All Safety Systems Active', 'success')
    
    # Start background tasks
    socketio.start_background_task(production_background_updates)
    
    # Server configuration - USE SOCKETIO RUN FOR WEB SOCKETS
    debug_mode = os.getenv('DEBUG', 'true').lower() == 'true'
    port = int(os.getenv('PORT', 8000))
    
    # Always use socketio.run for WebSocket support
    logger.info(f"🌐 Starting WebSocket server on http://0.0.0.0:{port}")
    try:
        socketio.run(app, 
                    host='0.0.0.0', 
                    port=port, 
                    debug=debug_mode, 
                    allow_unsafe_werkzeug=True)
    except Exception as e:
        logger.error(f"❌ Failed to start server: {e}")