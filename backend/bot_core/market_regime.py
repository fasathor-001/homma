import pandas as pd
import numpy as np
import logging
from typing import Dict

class MarketRegimeDetector:
    """
    Detect market regimes: volatility, trend strength, market sessions
    """
    
    def __init__(self):
        self.regime_history = []
        logging.info("Market Regime Detector initialized")
    
    def detect_regime(self, df: pd.DataFrame) -> Dict:
        """Detect current market regime"""
        if len(df) < 50:
            return {'volatility': 'unknown', 'trend_strength': 'unknown'}
        
        # Volatility regime
        volatility_regime = self._detect_volatility_regime(df)
        
        # Trend strength
        trend_strength = self._detect_trend_strength(df)
        
        # Market condition
        market_condition = self._detect_market_condition(df)
        
        regime = {
            'volatility': volatility_regime,
            'trend_strength': trend_strength,
            'market_condition': market_condition,
            'session': self._detect_market_session()
        }
        
        self.regime_history.append(regime)
        if len(self.regime_history) > 100:
            self.regime_history.pop(0)
        
        logging.info(f"Market Regime: {volatility_regime} volatility, {trend_strength} trend")
        return regime
    
    def _detect_volatility_regime(self, df: pd.DataFrame) -> str:
        """Detect volatility regime: low, normal, high, extreme"""
        returns = df['close'].pct_change().dropna()
        
        if len(returns) < 20:
            return "unknown"
        
        volatility = returns.rolling(20).std().iloc[-1]
        
        # Classify based on volatility levels
        if volatility < 0.005: return "low"
        elif volatility < 0.015: return "normal" 
        elif volatility < 0.03: return "high"
        else: return "extreme"
    
    def _detect_trend_strength(self, df: pd.DataFrame) -> str:
        """Detect trend strength: ranging, weak, strong"""
        if len(df) < 50:
            return "unknown"
        
        # Use ADX for trend strength
        adx = self._calculate_adx(df)
        
        if adx < 20: return "ranging"
        elif adx < 40: return "weak"
        else: return "strong"
    
    def _detect_market_condition(self, df: pd.DataFrame) -> str:
        """Detect overall market condition"""
        trend_strength = self._detect_trend_strength(df)
        volatility = self._detect_volatility_regime(df)
        
        if trend_strength == "ranging" and volatility == "low":
            return "consolidating"
        elif trend_strength == "strong" and volatility == "normal":
            return "trending_healthy"
        elif volatility == "high":
            return "volatile"
        elif trend_strength == "strong" and volatility == "high":
            return "trending_volatile"
        else:
            return "mixed"
    
    def _calculate_adx(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate Average Directional Index"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        # Calculate +DM and -DM
        plus_dm = high.diff()
        minus_dm = low.diff().abs()
        
        plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0)
        minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0)
        
        # Calculate True Range
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = np.maximum(np.maximum(tr1, tr2), tr3)
        
        atr = tr.rolling(period).mean()
        
        # Calculate +DI and -DI
        plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
        
        # Calculate ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(period).mean()
        
        return adx.iloc[-1] if not adx.empty else 0.0
    
    def _detect_market_session(self) -> str:
        """Detect current market session"""
        hour = pd.Timestamp.now().hour  # UTC
        
        if 0 <= hour < 8: return "asian"
        elif 8 <= hour < 16: return "london"
        elif 16 <= hour < 24: return "new_york"
        return "unknown"
    
    def get_optimal_strategy_for_regime(self, regime: Dict) -> str:
        """Suggest optimal strategy for current regime"""
        volatility = regime.get('volatility', 'unknown')
        trend_strength = regime.get('trend_strength', 'unknown')
        
        if trend_strength == "strong" and volatility == "normal":
            return "trend_following"
        elif volatility == "high" and trend_strength == "ranging":
            return "mean_reversion"
        elif trend_strength == "ranging" and volatility == "low":
            return "breakout"
        else:
            return "cautious"