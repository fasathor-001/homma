import os
import yaml
from dotenv import load_dotenv
import logging
from typing import Dict, Any

def load_production_config() -> Dict[str, Any]:
    """
    Load production configuration with environment variables and YAML files
    """
    # Load environment variables
    load_dotenv('.env.production')
    
    # Security validation
    required_env_vars = [
        'BINANCE_API_KEY',
        'BINANCE_SECRET_KEY',
        'DASHBOARD_PASSWORD'
    ]
    
    missing_vars = [var for var in required_env_vars if not os.getenv(var)]
    if missing_vars:
        raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
    
    # Load YAML configuration
    config = {
        # API Configuration
        'api_key': os.getenv('BINANCE_API_KEY'),
        'secret_key': os.getenv('BINANCE_SECRET_KEY'),
        'testnet': os.getenv('BINANCE_TESTNET', 'false').lower() == 'true',
        
        # Trading Parameters
        'symbol': os.getenv('SYMBOL', 'BTC/USDT'),
        'timeframe': os.getenv('TIMEFRAME', '5m'),
        'paper_trading': os.getenv('PAPER_TRADING', 'false').lower() == 'true',
        'initial_balance': float(os.getenv('INITIAL_BALANCE', 10000)),
        
        # Risk Management
        'max_risk_per_trade': float(os.getenv('MAX_RISK_PER_TRADE', 0.01)),
        'max_daily_loss': float(os.getenv('MAX_DAILY_LOSS', 0.05)),
        'max_position_size': float(os.getenv('MAX_POSITION_SIZE', 0.1)),
        'min_equity_for_trading': float(os.getenv('MIN_EQUITY_FOR_TRADING', 1000)),
        'emergency_stop_threshold': float(os.getenv('EMERGENCY_STOP_THRESHOLD', -0.1)),
        'min_confidence': int(os.getenv('MIN_CONFIDENCE', 60)),
        'min_risk_reward': float(os.getenv('MIN_RISK_REWARD', 1.5)),
        
        # Trading Behavior
        'trading_interval': int(os.getenv('TRADING_INTERVAL', 60)),
        'close_positions_on_stop': os.getenv('CLOSE_POSITIONS_ON_STOP', 'true').lower() == 'true',
        'enable_short_trading': os.getenv('ENABLE_SHORT_TRADING', 'true').lower() == 'true',
        
        # Market Data
        'data_timeframes': ['5m', '15m', '1h', '4h'],
        'cache_ttl': int(os.getenv('CACHE_TTL', 30)),
        
        # Dashboard Configuration
        'dashboard_host': os.getenv('DASHBOARD_HOST', '0.0.0.0'),
        'dashboard_port': int(os.getenv('DASHBOARD_PORT', 8050)),
        'dashboard_username': os.getenv('DASHBOARD_USERNAME', 'admin'),
        'dashboard_password': os.getenv('DASHBOARD_PASSWORD'),
        
        # Notifications
        'telegram_bot_token': os.getenv('TELEGRAM_BOT_TOKEN'),
        'telegram_chat_id': os.getenv('TELEGRAM_CHAT_ID'),
        'enable_telegram_alerts': os.getenv('ENABLE_TELEGRAM_ALERTS', 'true').lower() == 'true',
        
        # System Configuration
        'log_level': os.getenv('LOG_LEVEL', 'INFO'),
        'debug': os.getenv('DEBUG', 'false').lower() == 'true',
        'max_threads': int(os.getenv('MAX_THREADS', 4)),
        
        # Backup & Recovery
        'auto_backup': os.getenv('AUTO_BACKUP', 'true').lower() == 'true',
        'backup_interval': int(os.getenv('BACKUP_INTERVAL', 3600)),
        'backup_retention_days': int(os.getenv('BACKUP_RETENTION_DAYS', 30))
    }
    
    # Load additional configuration from YAML files
    config.update(_load_yaml_config('config/production.yaml'))
    config.update(_load_yaml_config('config/trading.yaml'))
    config.update(_load_yaml_config('config/risk.yaml'))
    
    # Validate configuration
    _validate_config(config)
    
    logging.info("✅ Production configuration loaded successfully")
    return config

def _load_yaml_config(file_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file"""
    if not os.path.exists(file_path):
        return {}
    
    try:
        with open(file_path, 'r') as f:
            return yaml.safe_load(f) or {}
    except Exception as e:
        logging.warning(f"Could not load YAML config from {file_path}: {e}")
        return {}

def _validate_config(config: Dict[str, Any]):
    """Validate configuration values"""
    # Risk parameter validation
    if config['max_risk_per_trade'] > 0.05:
        logging.warning("Max risk per trade > 5% - consider lowering for safety")
        config['max_risk_per_trade'] = min(config['max_risk_per_trade'], 0.05)
    
    if config['max_daily_loss'] > 0.1:
        logging.warning("Max daily loss > 10% - consider lowering for safety")
        config['max_daily_loss'] = min(config['max_daily_loss'], 0.1)
    
    if config['max_position_size'] > 0.2:
        logging.warning("Max position size > 20% - consider lowering for safety")
        config['max_position_size'] = min(config['max_position_size'], 0.2)
    
    # Trading interval validation
    if config['trading_interval'] < 30:
        logging.warning("Trading interval < 30 seconds - may hit rate limits")
        config['trading_interval'] = max(config['trading_interval'], 30)

def get_dashboard_config() -> Dict[str, Any]:
    """Get dashboard-specific configuration"""
    return {
        'host': os.getenv('DASHBOARD_HOST', '0.0.0.0'),
        'port': int(os.getenv('DASHBOARD_PORT', 8050)),
        'username': os.getenv('DASHBOARD_USERNAME', 'admin'),
        'password': os.getenv('DASHBOARD_PASSWORD', 'homma_trading_2024!'),
        'debug': os.getenv('DEBUG', 'false').lower() == 'true',
        'ssl_enabled': os.getenv('SSL_ENABLED', 'false').lower() == 'true'
    }