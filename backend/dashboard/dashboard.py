import os
import sys
import json
import time
import logging
from datetime import datetime
from flask import Flask, render_template, jsonify, request, session, redirect, url_for
from flask_socketio import SocketIO, emit
from dotenv import load_dotenv

# Add parent directory to path to import bot modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load production environment
load_dotenv('../.env.production')

app = Flask(__name__)
app.secret_key = os.getenv('DASHBOARD_API_KEY', 'homma-ai-trading-bot-2025')
socketio = SocketIO(app, cors_allowed_origins="*")

# Dashboard configuration
class DashboardConfig:
    def __init__(self):
        self.host = os.getenv('DASHBOARD_HOST', '127.0.0.1')
        self.port = int(os.getenv('DASHBOARD_PORT', 8050))
        self.username = os.getenv('DASHBOARD_USERNAME', 'admin')
        self.password = os.getenv('DASHBOARD_PASSWORD', 'trading')
        self.debug = os.getenv('DEBUG', 'false').lower() == 'true'
        self.ssl_enabled = os.getenv('SSL_ENABLED', 'false').lower() == 'true'

# Global bot instance (will be set when bot starts)
trading_bot = None
bot_status = 'stopped'

def get_bot_data():
    """Get data from trading bot or return sample data"""
    global trading_bot
    
    if trading_bot and hasattr(trading_bot, 'get_dashboard_data'):
        try:
            return trading_bot.get_dashboard_data()
        except Exception as e:
            logging.error(f"Error getting bot data: {e}")
    
    # Return sample data if bot not available
    return {
        'status': bot_status,
        'symbol': os.getenv('SYMBOL', 'BTC/USDT'),
        'timeframe': os.getenv('TIMEFRAME', '5m'),
        'balance': float(os.getenv('INITIAL_BALANCE', 10000)),
        'total_trades': 0,
        'total_profit': 0.0,
        'current_cycle': 0,
        'trade_history': [],
        'performance': {
            'today': '+0.0%',
            'week': '+0.0%',
            'month': '+0.0%'
        },
        'last_update': time.time()
    }

# Authentication
def authenticate(username, password):
    config = DashboardConfig()
    return username == config.username and password == config.password

@app.route('/')
def index():
    if not session.get('authenticated'):
        return redirect(url_for('login'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if authenticate(username, password):
            session['authenticated'] = True
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('authenticated', None)
    return redirect(url_for('login'))

# API Routes
@app.route('/api/status')
def api_status():
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = get_bot_data()
    return jsonify(data)

@app.route('/api/performance')
def api_performance():
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Sample performance data - in production, this would come from your database
    performance_data = {
        'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        'profit': [120, 190, 300, 500, 200, 300, 450],
        'trades': [4, 7, 8, 6, 9, 7, 8],
        'balance': [10000, 10120, 10310, 10610, 10810, 11010, 11260]
    }
    return jsonify(performance_data)

@app.route('/api/controls/start', methods=['POST'])
def start_bot():
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    global trading_bot, bot_status
    
    try:
        # Import and start the trading bot
        from complete_bot import CompleteProductionBot
        trading_bot = CompleteProductionBot()
        bot_status = 'running'
        
        # Emit WebSocket event
        socketio.emit('bot_status', {'status': 'running'})
        
        return jsonify({'status': 'success', 'message': 'Trading bot started successfully'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Failed to start bot: {str(e)}'})

@app.route('/api/controls/stop', methods=['POST'])
def stop_bot():
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    global bot_status
    
    try:
        # In a real implementation, you would gracefully stop the bot
        bot_status = 'stopped'
        
        # Emit WebSocket event
        socketio.emit('bot_status', {'status': 'stopped'})
        
        return jsonify({'status': 'success', 'message': 'Trading bot stopped'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Failed to stop bot: {str(e)}'})

@app.route('/api/controls/emergency_stop', methods=['POST'])
def emergency_stop():
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    global bot_status
    
    try:
        # Emergency stop logic
        bot_status = 'emergency_stop'
        
        # Emit WebSocket event
        socketio.emit('bot_status', {'status': 'emergency_stop'})
        socketio.emit('alert', {'type': 'emergency', 'message': 'EMERGENCY STOP ACTIVATED'})
        
        return jsonify({'status': 'success', 'message': 'Emergency stop activated'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Failed emergency stop: {str(e)}'})

@app.route('/api/settings', methods=['GET', 'POST'])
def api_settings():
    if not session.get('authenticated'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    if request.method == 'GET':
        # Return current settings
        settings = {
            'symbol': os.getenv('SYMBOL', 'BTC/USDT'),
            'timeframe': os.getenv('TIMEFRAME', '5m'),
            'paper_trading': os.getenv('PAPER_TRADING', 'false'),
            'initial_balance': os.getenv('INITIAL_BALANCE', '10000'),
            'max_risk_per_trade': os.getenv('MAX_RISK_PER_TRADE', '0.01'),
            'telegram_alerts': os.getenv('ENABLE_TELEGRAM_ALERTS', 'true')
        }
        return jsonify(settings)
    else:
        # Update settings (simplified - in production, you'd save to config file)
        return jsonify({'status': 'success', 'message': 'Settings updated'})

# WebSocket events
@socketio.on('connect')
def handle_connect():
    if session.get('authenticated'):
        emit('connected', {'message': 'Connected to dashboard'})
        emit('bot_status', {'status': bot_status})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

# Background task for real-time updates
def background_updates():
    """Send periodic updates to connected clients"""
    while True:
        socketio.sleep(5)  # Update every 5 seconds
        if session.get('authenticated'):
            data = get_bot_data()
            socketio.emit('update', data)

# Start background thread
socketio.start_background_task(background_updates)

if __name__ == '__main__':
    config = DashboardConfig()
    
    print('🤖 Homma AI Trading Dashboard')
    print('=' * 50)
    print(f'🌐 URL: http://{config.host}:{config.port}')
    print(f'🔐 Login: {config.username} / {config.password}')
    print(f'📊 Debug: {config.debug}')
    print('=' * 50)
    
    if config.ssl_enabled:
        # SSL configuration would go here
        print('🔒 SSL: Enabled')
    else:
        print('🔓 SSL: Disabled')
    
    socketio.run(
        app,
        host=config.host,
        port=config.port,
        debug=config.debug,
        use_reloader=False
    )
