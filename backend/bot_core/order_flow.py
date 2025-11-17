import pandas as pd
import numpy as np
import logging
from typing import Dict, List

class OrderFlowAnalyzer:
    """
    Analyze order flow: liquidity pools, fair value gaps, market structure
    """
    
    def __init__(self):
        self.liquidity_levels = {}
        self.fair_value_gaps = []
        logging.info("Order Flow Analyzer initialized")
    
    def detect_liquidity_pools(self, df: pd.DataFrame) -> Dict:
        """Detect key liquidity levels and pools"""
        if len(df) < 100:
            return {}
        
        # Find recent highs and lows for liquidity
        recent_highs = self._find_swing_highs(df, window=5)
        recent_lows = self._find_swing_lows(df, window=5)
        
        # Find volume clusters
        volume_clusters = self._find_volume_clusters(df)
        
        # Detect fair value gaps
        fvgs = self._detect_fair_value_gaps(df)
        
        liquidity_pools = {
            'liquidity_above': recent_highs[-3:] if recent_highs else [],
            'liquidity_below': recent_lows[-3:] if recent_lows else [],
            'volume_clusters': volume_clusters,
            'fair_value_gaps': fvgs,
            'market_structure': self._analyze_market_structure(df)
        }
        
        return liquidity_pools
    
    def _find_swing_highs(self, df: pd.DataFrame, window: int = 5) -> List[float]:
        """Find swing highs (potential liquidity above)"""
        highs = []
        for i in range(window, len(df) - window):
            if all(df['high'].iloc[i] >= df['high'].iloc[i-j] for j in range(1, window+1)) and \
               all(df['high'].iloc[i] >= df['high'].iloc[i+j] for j in range(1, window+1)):
                highs.append(df['high'].iloc[i])
        return sorted(highs)
    
    def _find_swing_lows(self, df: pd.DataFrame, window: int = 5) -> List[float]:
        """Find swing lows (potential liquidity below)"""
        lows = []
        for i in range(window, len(df) - window):
            if all(df['low'].iloc[i] <= df['low'].iloc[i-j] for j in range(1, window+1)) and \
               all(df['low'].iloc[i] <= df['low'].iloc[i+j] for j in range(1, window+1)):
                lows.append(df['low'].iloc[i])
        return sorted(lows)
    
    def _find_volume_clusters(self, df: pd.DataFrame) -> Dict:
        """Find price levels with high volume concentration"""
        if len(df) < 20:
            return {}
        
        # Simple volume profile
        price_ranges = pd.cut(df['close'], bins=20)
        volume_by_price = df.groupby(price_ranges)['volume'].sum()
        
        high_volume_levels = volume_by_price.nlargest(3)
        
        return {
            'high_volume_nodes': high_volume_levels.index.tolist(),
            'low_volume_gaps': volume_by_price.nsmallest(3).index.tolist()
        }
    
    def _detect_fair_value_gaps(self, df: pd.DataFrame) -> List[Dict]:
        """Detect Fair Value Gaps (FVGs) for imbalance zones"""
        fvgs = []
        
        for i in range(2, len(df)):
            current = df.iloc[i]
            prev = df.iloc[i-1]
            prev2 = df.iloc[i-2]
            
            # Bullish FVG (gap up)
            if prev2['high'] < prev['low'] and current['low'] > prev2['high']:
                fvgs.append({
                    'type': 'bullish',
                    'zone_low': prev2['high'],
                    'zone_high': prev['low'],
                    'timestamp': df.index[i]
                })
            
            # Bearish FVG (gap down)
            elif prev2['low'] > prev['high'] and current['high'] < prev2['low']:
                fvgs.append({
                    'type': 'bearish', 
                    'zone_low': prev['high'],
                    'zone_high': prev2['low'],
                    'timestamp': df.index[i]
                })
        
        return fvgs[-5:]  # Return most recent 5 FVGs
    
    def _analyze_market_structure(self, df: pd.DataFrame) -> Dict:
        """Analyze market structure: higher highs/lows, breaks of structure"""
        if len(df) < 10:
            return {'trend': 'unknown', 'structure': 'unknown'}
        
        # Simple market structure analysis
        recent_high = df['high'].tail(5).max()
        recent_low = df['low'].tail(5).min()
        
        prev_high = df['high'].iloc[-10:-5].max()
        prev_low = df['low'].iloc[-10:-5].min()
        
        if recent_high > prev_high and recent_low > prev_low:
            return {'trend': 'bullish', 'structure': 'higher_highs_lows'}
        elif recent_high < prev_high and recent_low < prev_low:
            return {'trend': 'bearish', 'structure': 'lower_highs_lows'}
        else:
            return {'trend': 'ranging', 'structure': 'consolidation'}
    
    def should_trade_based_on_flow(self, signal: Dict, order_flow: Dict) -> bool:
        """Determine if trade should be taken based on order flow"""
        if not order_flow:
            return True
        
        action = signal.get('action')
        entry_price = signal.get('entry_price')
        
        if action == 'BUY':
            # Check if there's liquidity below for stops
            liquidity_below = order_flow.get('liquidity_below', [])
            if liquidity_below and any(level < entry_price for level in liquidity_below):
                return True
        
        elif action == 'SELL':
            # Check if there's liquidity above for stops
            liquidity_above = order_flow.get('liquidity_above', [])
            if liquidity_above and any(level > entry_price for level in liquidity_above):
                return True
        
        return False