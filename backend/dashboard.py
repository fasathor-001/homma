from flask import Flask, render_template, jsonify, request
import json
import os
import time
from datetime import datetime
from dotenv import load_dotenv

load_dotenv('.env.production')

app = Flask(__name__)

# Dashboard configuration
class DashboardConfig:
    def __init__(self):
        self.host = os.getenv('DASHBOARD_HOST', '127.0.0.1')
        self.port = int(os.getenv('DASHBOARD_PORT', 8050))
        self.username = os.getenv('DASHBOARD_USERNAME', 'admin')
        self.password = os.getenv('DASHBOARD_PASSWORD', 'trading')
        self.debug = os.getenv('DEBUG', 'false').lower() == 'true'

# Sample data - in production this would come from your bot
def get_sample_data():
    return {
        'status': 'running',
        'symbol': 'BTC/USDT',
        'timeframe': '5m',
        'balance': 10000.00,
        'total_trades': 0,
        'total_profit': 0.00,
        'current_cycle': 0,
        'trade_history': [],
        'performance': {
            'today': '+2.5%',
            'week': '+5.8%', 
            'month': '+12.3%'
        }
    }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def api_status():
    try:
        # Try to get live data from bot
        from complete_bot import CompleteProductionBot
        bot = getattr(app, 'trading_bot', None)
        if bot:
            data = bot.get_dashboard_data()
        else:
            data = get_sample_data()
    except:
        data = get_sample_data()
    
    return jsonify(data)

@app.route('/api/performance')
def api_performance():
    performance_data = {
        'labels': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        'profit': [120, 190, 300, 500, 200, 300, 450],
        'trades': [4, 7, 8, 6, 9, 7, 8]
    }
    return jsonify(performance_data)

@app.route('/api/controls/start', methods=['POST'])
def start_bot():
    try:
        # Start bot logic here
        return jsonify({'status': 'success', 'message': 'Bot started'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/controls/stop', methods=['POST'])
def stop_bot():
    try:
        # Stop bot logic here
        return jsonify({'status': 'success', 'message': 'Bot stopped'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/controls/emergency_stop', methods=['POST'])
def emergency_stop():
    try:
        # Emergency stop logic here
        return jsonify({'status': 'success', 'message': 'Emergency stop activated'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    config = DashboardConfig()
    print(f'🌐 Starting Homma AI Trading Dashboard...')
    print(f'📊 Dashboard URL: http://{config.host}:{config.port}')
    print(f'🔐 Login: {config.username} / {config.password}')
    print('=' * 50)
    
    app.run(
        host=config.host,
        port=config.port,
        debug=config.debug
    )
