import pandas as pd
import numpy as np
import logging

class MarketDataFetcher:
    def __init__(self):
        logging.info("✅ Market Data Fetcher initialized")
    
    def fetch_ohlcv(self, symbol="BTC/USDT", timeframe="5m", limit=100):
        # Generate simple simulated data with guaranteed structure
        np.random.seed(int(pd.Timestamp.now().timestamp()))
        
        base_price = 50000
        data = []
        for i in range(limit):
            open_price = base_price + np.random.normal(0, 100)
            close_price = open_price + np.random.normal(0, 200)
            high = max(open_price, close_price) + abs(np.random.normal(0, 50))
            low = min(open_price, close_price) - abs(np.random.normal(0, 50))
            
            data.append({
                "open": open_price,
                "high": high,
                "low": low,
                "close": close_price,
                "volume": np.random.uniform(1000, 5000)
            })
        
        df = pd.DataFrame(data)
        logging.info(f"📊 Generated {len(df)} candles for {symbol}")
        return df
