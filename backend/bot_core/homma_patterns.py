# homma_patterns.py
import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple, Any
import talib  # For fallback technical indicators
import pandas_ta as ta

class HommaPatternDetector:
    """
    Production-grade Homma pattern detection with enhanced features
    Uses pandas_ta as primary technical indicator library with talib fallbacks
    """
    
    def __init__(self, use_pandas_ta: bool = True):
        """
        Initialize Homma Pattern Detector
        
        Args:
            use_pandas_ta: If True, use pandas_ta for indicators, else use talib
        """
        self.pattern_history = []
        self.confidence_scores = {}
        self.market_context = {}
        self.performance_tracking = {}
        self.use_pandas_ta = use_pandas_ta
        
        # Advanced indicators cache
        self.indicators = {
            'rsi': None,
            'macd': None,
            'macd_signal': None,
            'bollinger_bands': None,
            'atr': None
        }
        
        logging.info(f"Homma Pattern Detector initialized (Production) - Using {'pandas_ta' if use_pandas_ta else 'talib'}")

    # Technical Indicator Calculations
    def _calculate_rsi(self, closes: np.ndarray, period: int = 14) -> Optional[np.ndarray]:
        """Calculate RSI using preferred library"""
        if len(closes) < period:
            return None
        
        if self.use_pandas_ta:
            return self._calculate_rsi_pandas_ta(closes, period)
        else:
            return self._calculate_rsi_talib(closes, period)
    
    def _calculate_rsi_pandas_ta(self, closes: np.ndarray, period: int = 14) -> Optional[np.ndarray]:
        """Calculate RSI using pandas_ta"""
        try:
            rsi_series = ta.rsi(pd.Series(closes), length=period)
            return rsi_series.values if rsi_series is not None else None
        except Exception as e:
            logging.warning(f"pandas_ta RSI calculation failed: {e}, falling back to talib")
            return self._calculate_rsi_talib(closes, period)
    
    def _calculate_rsi_talib(self, closes: np.ndarray, period: int = 14) -> Optional[np.ndarray]:
        """Calculate RSI using talib"""
        try:
            return talib.RSI(closes, timeperiod=period)
        except Exception as e:
            logging.error(f"talib RSI calculation failed: {e}")
            return None

    def _calculate_macd(self, closes: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Calculate MACD using preferred library"""
        if len(closes) < slow:
            return None, None
        
        if self.use_pandas_ta:
            return self._calculate_macd_pandas_ta(closes, fast, slow, signal)
        else:
            return self._calculate_macd_talib(closes, fast, slow, signal)
    
    def _calculate_macd_pandas_ta(self, closes: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Calculate MACD using pandas_ta"""
        try:
            macd_data = ta.macd(pd.Series(closes), fast=fast, slow=slow, signal=signal)
            if macd_data is None:
                return None, None
            
            # Handle different column naming conventions in pandas_ta
            macd_line = macd_data.get(f'MACD_{fast}_{slow}_{signal}')
            if macd_line is None:
                macd_line = macd_data.get('MACD_12_26_9')  # Default column name
            
            signal_line = macd_data.get(f'MACDs_{fast}_{slow}_{signal}')
            if signal_line is None:
                signal_line = macd_data.get('MACDs_12_26_9')  # Default column name
            
            return macd_line.values, signal_line.values
        except Exception as e:
            logging.warning(f"pandas_ta MACD calculation failed: {e}, falling back to talib")
            return self._calculate_macd_talib(closes, fast, slow, signal)
    
    def _calculate_macd_talib(self, closes: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Calculate MACD using talib"""
        try:
            macd, macd_signal, _ = talib.MACD(closes, fastperiod=fast, slowperiod=slow, signalperiod=signal)
            return macd, macd_signal
        except Exception as e:
            logging.error(f"talib MACD calculation failed: {e}")
            return None, None

    def _calculate_bollinger_bands(self, closes: np.ndarray, period: int = 20, std_dev: float = 2.0) -> Optional[Dict[str, np.ndarray]]:
        """Calculate Bollinger Bands using preferred library"""
        if len(closes) < period:
            return None
        
        if self.use_pandas_ta:
            return self._calculate_bollinger_bands_pandas_ta(closes, period, std_dev)
        else:
            return self._calculate_bollinger_bands_talib(closes, period, std_dev)
    
    def _calculate_bollinger_bands_pandas_ta(self, closes: np.ndarray, period: int = 20, std_dev: float = 2.0) -> Optional[Dict[str, np.ndarray]]:
        """Calculate Bollinger Bands using pandas_ta"""
        try:
            bb_data = ta.bbands(pd.Series(closes), length=period, std=std_dev)
            if bb_data is None:
                return None
            
            # Handle different column naming conventions
            upper = bb_data.get(f'BBU_{period}_{std_dev}')
            if upper is None:
                upper = bb_data.get('BBU_20_2.0')  # Default column name
            
            middle = bb_data.get(f'BBM_{period}_{std_dev}')
            if middle is None:
                middle = bb_data.get('BBM_20_2.0')  # Default column name
            
            lower = bb_data.get(f'BBL_{period}_{std_dev}')
            if lower is None:
                lower = bb_data.get('BBL_20_2.0')  # Default column name
            
            return {
                'upper': upper.values,
                'middle': middle.values,
                'lower': lower.values
            }
        except Exception as e:
            logging.warning(f"pandas_ta Bollinger Bands calculation failed: {e}, falling back to talib")
            return self._calculate_bollinger_bands_talib(closes, period, std_dev)
    
    def _calculate_bollinger_bands_talib(self, closes: np.ndarray, period: int = 20, std_dev: float = 2.0) -> Optional[Dict[str, np.ndarray]]:
        """Calculate Bollinger Bands using talib"""
        try:
            upper, middle, lower = talib.BBANDS(closes, timeperiod=period, nbdevup=std_dev, nbdevdn=std_dev)
            return {'upper': upper, 'middle': middle, 'lower': lower}
        except Exception as e:
            logging.error(f"talib Bollinger Bands calculation failed: {e}")
            return None

    def _calculate_atr(self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> Optional[np.ndarray]:
        """Calculate ATR using preferred library"""
        if len(highs) < period:
            return None
        
        if self.use_pandas_ta:
            return self._calculate_atr_pandas_ta(highs, lows, closes, period)
        else:
            return self._calculate_atr_talib(highs, lows, closes, period)
    
    def _calculate_atr_pandas_ta(self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> Optional[np.ndarray]:
        """Calculate ATR using pandas_ta"""
        try:
            atr_series = ta.atr(pd.Series(highs), pd.Series(lows), pd.Series(closes), length=period)
            return atr_series.values if atr_series is not None else None
        except Exception as e:
            logging.warning(f"pandas_ta ATR calculation failed: {e}, falling back to talib")
            return self._calculate_atr_talib(highs, lows, closes, period)
    
    def _calculate_atr_talib(self, highs: np.ndarray, lows: np.ndarray, closes: np.ndarray, period: int = 14) -> Optional[np.ndarray]:
        """Calculate ATR using talib"""
        try:
            return talib.ATR(highs, lows, closes, timeperiod=period)
        except Exception as e:
            logging.error(f"talib ATR calculation failed: {e}")
            return None

    def detect_all_patterns(self, df: pd.DataFrame) -> Dict[str, bool]:
        """Detect all Homma patterns with production enhancements"""
        if len(df) < 20:
            logging.warning("Insufficient data for pattern detection")
            return {}
        
        # Update advanced market context
        self._update_advanced_context(df)
        
        patterns = {}
        current = df.iloc[-1]
        prev = df.iloc[-2]
        prev2 = df.iloc[-3] if len(df) > 2 else None
        
        # Core pattern detection
        patterns.update(self._detect_marubozu_patterns(current))
        patterns.update(self._detect_reversal_patterns(current, df))
        patterns.update(self._detect_engulfing_patterns(current, prev))
        patterns.update(self._detect_harami_patterns(current, prev))
        patterns.update(self._detect_doji_patterns(current))
        patterns.update(self._detect_sakata_patterns(df))
        
        # Calculate production-grade confidence
        self._calculate_production_confidence(patterns, df)
        
        # Track pattern performance
        self._track_pattern_performance(patterns)
        
        # Log detected patterns
        detected = [f"{k}({self.confidence_scores.get(k, 0)}%)" 
                   for k, v in patterns.items() if v]
        if detected:
            logging.info(f"🎯 Patterns detected: {', '.join(detected)}")
        
        return patterns
    
    def _update_advanced_context(self, df: pd.DataFrame):
        """Update advanced market context with technical indicators"""
        if len(df) < 50:
            return
        
        closes = df['close'].values
        highs = df['high'].values
        lows = df['low'].values
        
        # Calculate advanced indicators
        self.indicators['rsi'] = self._calculate_rsi(closes)
        self.indicators['macd'], self.indicators['macd_signal'] = self._calculate_macd(closes)
        self.indicators['bollinger_bands'] = self._calculate_bollinger_bands(closes)
        self.indicators['atr'] = self._calculate_atr(highs, lows, closes)
        
        # Market regime detection
        trend_strength = self._calculate_trend_strength(closes)
        volatility_regime = self._calculate_volatility_regime(closes)
        
        # Safely get indicator values
        rsi_value = 50
        if self.indicators['rsi'] is not None and len(self.indicators['rsi']) > 0:
            rsi_value = self.indicators['rsi'][-1]
        
        macd_histogram = 0
        if (self.indicators['macd'] is not None and self.indicators['macd_signal'] is not None and
            len(self.indicators['macd']) > 0 and len(self.indicators['macd_signal']) > 0):
            macd_histogram = self.indicators['macd'][-1] - self.indicators['macd_signal'][-1]
        
        atr_value = 0
        if self.indicators['atr'] is not None and len(self.indicators['atr']) > 0:
            atr_value = self.indicators['atr'][-1]
        
        self.market_context = {
            'trend': self._get_trend_direction(df),
            'trend_strength': trend_strength,
            'volatility_regime': volatility_regime,
            'rsi': rsi_value,
            'macd_histogram': macd_histogram,
            'atr': atr_value,
            'bb_position': self._calculate_bb_position(closes[-1], self.indicators['bollinger_bands']),
            'volume_trend': self._calculate_volume_trend(df)
        }
    
    def _detect_marubozu_patterns(self, candle: pd.Series) -> Dict[str, bool]:
        """Detect marubozu patterns"""
        patterns = {}
        
        # Bullish marubozu
        patterns['marubozu_bullish'] = self._is_marubozu(candle, bullish=True)
        
        # Bearish marubozu  
        patterns['marubozu_bearish'] = self._is_marubozu(candle, bullish=False)
        
        return patterns
    
    def _is_marubozu(self, candle: pd.Series, bullish: bool = True, threshold: float = 0.02) -> bool:
        """Enhanced marubozu detection"""
        body_size = abs(candle['close'] - candle['open'])
        total_range = candle['high'] - candle['low']
        
        if total_range == 0:
            return False
        
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        
        # Check wick size
        wick_condition = (upper_wick / total_range < threshold and 
                         lower_wick / total_range < threshold)
        
        # Check body size (should be significant)
        body_condition = body_size / total_range > 0.7
        
        if bullish:
            return (wick_condition and body_condition and 
                   candle['close'] > candle['open'])
        else:
            return (wick_condition and body_condition and 
                   candle['close'] < candle['open'])
    
    def _detect_reversal_patterns(self, candle: pd.Series, df: pd.DataFrame) -> Dict[str, bool]:
        """Detect reversal patterns (hammer, shooting star)"""
        patterns = {}
        
        patterns['tonkachi'] = self._detect_hammer(candle, df)
        patterns['nagare_boshi'] = self._detect_shooting_star(candle, df)
        patterns['inverted_hammer'] = self._detect_inverted_hammer(candle, df)
        
        return patterns
    
    def _detect_hammer(self, candle: pd.Series, df: pd.DataFrame, min_wick_ratio: float = 2.0) -> bool:
        """Enhanced hammer detection"""
        body_size = abs(candle['close'] - candle['open'])
        total_range = candle['high'] - candle['low']
        
        if total_range == 0 or body_size == 0:
            return False
        
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        
        is_hammer = (lower_wick >= body_size * min_wick_ratio and 
                    upper_wick <= body_size * 0.5 and
                    body_size <= total_range * 0.3)
        
        # Context validation
        if is_hammer:
            trend = self._get_trend_direction(df)
            # Hammer should appear in downtrend
            return trend in ['downtrend', 'consolidating']
        
        return False
    
    def _detect_shooting_star(self, candle: pd.Series, df: pd.DataFrame, min_wick_ratio: float = 2.0) -> bool:
        """Enhanced shooting star detection"""
        body_size = abs(candle['close'] - candle['open'])
        total_range = candle['high'] - candle['low']
        
        if total_range == 0 or body_size == 0:
            return False
        
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        
        is_shooting_star = (upper_wick >= body_size * min_wick_ratio and 
                           lower_wick <= body_size * 0.5 and
                           body_size <= total_range * 0.3)
        
        # Context validation
        if is_shooting_star:
            trend = self._get_trend_direction(df)
            # Shooting star should appear in uptrend
            return trend in ['uptrend', 'consolidating']
        
        return False
    
    def _detect_inverted_hammer(self, candle: pd.Series, df: pd.DataFrame) -> bool:
        """Detect inverted hammer pattern"""
        body_size = abs(candle['close'] - candle['open'])
        total_range = candle['high'] - candle['low']
        
        if total_range == 0 or body_size == 0:
            return False
        
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        
        is_inverted_hammer = (upper_wick >= body_size * 2.0 and 
                             lower_wick <= body_size * 0.3 and
                             body_size <= total_range * 0.3)
        
        if is_inverted_hammer:
            trend = self._get_trend_direction(df)
            return trend in ['downtrend', 'consolidating']
        
        return False
    
    def _detect_engulfing_patterns(self, current: pd.Series, previous: pd.Series) -> Dict[str, bool]:
        """Detect engulfing patterns"""
        patterns = {}
        
        patterns['bullish_engulfing'] = self._is_bullish_engulfing(current, previous)
        patterns['bearish_engulfing'] = self._is_bearish_engulfing(current, previous)
        
        return patterns
    
    def _is_bullish_engulfing(self, current: pd.Series, previous: pd.Series) -> bool:
        """Enhanced bullish engulfing detection"""
        if (previous['close'] < previous['open'] and  # Previous bearish
            current['close'] > current['open'] and    # Current bullish
            current['open'] < previous['close'] and   # Opens below previous close
            current['close'] > previous['open']):     # Closes above previous open
            
            # Additional validation: current body should be larger
            current_body = abs(current['close'] - current['open'])
            previous_body = abs(previous['close'] - previous['open'])
            
            return current_body > previous_body * 1.2
        
        return False
    
    def _is_bearish_engulfing(self, current: pd.Series, previous: pd.Series) -> bool:
        """Enhanced bearish engulfing detection"""
        if (previous['close'] > previous['open'] and  # Previous bullish
            current['close'] < current['open'] and    # Current bearish
            current['open'] > previous['close'] and   # Opens above previous close
            current['close'] < previous['open']):     # Closes below previous open
            
            # Additional validation: current body should be larger
            current_body = abs(current['close'] - current['open'])
            previous_body = abs(previous['close'] - previous['open'])
            
            return current_body > previous_body * 1.2
        
        return False
    
    def _detect_harami_patterns(self, current: pd.Series, previous: pd.Series) -> Dict[str, bool]:
        """Detect harami patterns"""
        patterns = {}
        
        patterns['harami_bullish'] = self._is_harami_bullish(current, previous)
        patterns['harami_bearish'] = self._is_harami_bearish(current, previous)
        
        return patterns
    
    def _is_harami_bullish(self, current: pd.Series, previous: pd.Series) -> bool:
        """Bullish harami detection"""
        return (previous['close'] < previous['open'] and  # Previous bearish
                current['close'] > current['open'] and    # Current bullish
                current['high'] <= previous['high'] and
                current['low'] >= previous['low'] and
                current['open'] > previous['close'] and   # Opens within previous body
                current['close'] < previous['open'])
    
    def _is_harami_bearish(self, current: pd.Series, previous: pd.Series) -> bool:
        """Bearish harami detection"""
        return (previous['close'] > previous['open'] and  # Previous bullish
                current['close'] < current['open'] and    # Current bearish
                current['high'] <= previous['high'] and
                current['low'] >= previous['low'] and
                current['open'] < previous['close'] and   # Opens within previous body
                current['close'] > previous['open'])
    
    def _detect_doji_patterns(self, candle: pd.Series) -> Dict[str, bool]:
        """Detect doji patterns"""
        patterns = {}
        
        patterns['doji'] = self._is_doji(candle)
        patterns['dragonfly_doji'] = self._is_dragonfly_doji(candle)
        patterns['gravestone_doji'] = self._is_gravestone_doji(candle)
        patterns['long_legged_doji'] = self._is_long_legged_doji(candle)
        
        return patterns
    
    def _is_doji(self, candle: pd.Series, doji_ratio: float = 0.05) -> bool:
        """Doji detection"""
        body_size = abs(candle['close'] - candle['open'])
        total_range = candle['high'] - candle['low']
        
        if total_range == 0:
            return False
        
        return body_size <= total_range * doji_ratio
    
    def _is_dragonfly_doji(self, candle: pd.Series) -> bool:
        """Dragonfly doji detection"""
        if not self._is_doji(candle):
            return False
        
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        total_range = candle['high'] - candle['low']
        
        return (lower_wick >= total_range * 0.6 and 
                upper_wick <= total_range * 0.1)
    
    def _is_gravestone_doji(self, candle: pd.Series) -> bool:
        """Gravestone doji detection"""
        if not self._is_doji(candle):
            return False
        
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        total_range = candle['high'] - candle['low']
        
        return (upper_wick >= total_range * 0.6 and 
                lower_wick <= total_range * 0.1)
    
    def _is_long_legged_doji(self, candle: pd.Series) -> bool:
        """Long-legged doji detection"""
        if not self._is_doji(candle):
            return False
        
        upper_wick = candle['high'] - max(candle['open'], candle['close'])
        lower_wick = min(candle['open'], candle['close']) - candle['low']
        total_range = candle['high'] - candle['low']
        
        return (upper_wick >= total_range * 0.3 and 
                lower_wick >= total_range * 0.3)
    
    def _detect_sakata_patterns(self, df: pd.DataFrame) -> Dict[str, bool]:
        """Detect Sakata 5 Method patterns"""
        patterns = {}
        
        if len(df) < 50:
            return patterns
        
        patterns['sanzan'] = self._detect_three_mountains(df)
        patterns['sansen'] = self._detect_three_rivers(df)
        patterns['sanpe_age'] = self._detect_three_rising_soldiers(df)
        patterns['sanpe_sagaru'] = self._detect_three_falling_soldiers(df)
        
        return patterns
    
    def _detect_three_mountains(self, df: pd.DataFrame, lookback: int = 50) -> bool:
        """Three mountains pattern (triple top)"""
        highs = df['high'].tail(lookback)
        
        # Find three distinct peaks
        peaks = []
        for i in range(2, len(highs)-2):
            if (highs.iloc[i] > highs.iloc[i-1] and 
                highs.iloc[i] > highs.iloc[i-2] and
                highs.iloc[i] > highs.iloc[i+1] and
                highs.iloc[i] > highs.iloc[i+2]):
                peaks.append(highs.iloc[i])
        
        if len(peaks) >= 3:
            recent_peaks = peaks[-3:]
            avg_peak = np.mean(recent_peaks)
            deviation = np.std(recent_peaks) / avg_peak if avg_peak != 0 else 1
            return deviation < 0.02  # Peaks within 2% of each other
        
        return False
    
    def _detect_three_rivers(self, df: pd.DataFrame, lookback: int = 50) -> bool:
        """Three rivers pattern (triple bottom)"""
        lows = df['low'].tail(lookback)
        
        # Find three distinct troughs
        troughs = []
        for i in range(2, len(lows)-2):
            if (lows.iloc[i] < lows.iloc[i-1] and 
                lows.iloc[i] < lows.iloc[i-2] and
                lows.iloc[i] < lows.iloc[i+1] and
                lows.iloc[i] < lows.iloc[i+2]):
                troughs.append(lows.iloc[i])
        
        if len(troughs) >= 3:
            recent_troughs = troughs[-3:]
            avg_trough = np.mean(recent_troughs)
            deviation = np.std(recent_troughs) / avg_trough if avg_trough != 0 else 1
            return deviation < 0.02  # Troughs within 2% of each other
        
        return False
    
    def _detect_three_rising_soldiers(self, df: pd.DataFrame) -> bool:
        """Three rising soldiers pattern"""
        if len(df) < 4:
            return False
        
        current = df.iloc[-1]
        prev1 = df.iloc[-2]
        prev2 = df.iloc[-3]
        prev3 = df.iloc[-4]
        
        return (prev3['close'] > prev3['open'] and
                prev2['close'] > prev2['open'] and
                prev1['close'] > prev1['open'] and
                prev2['close'] > prev3['close'] and
                prev1['close'] > prev2['close'] and
                current['close'] > prev1['close'])
    
    def _detect_three_falling_soldiers(self, df: pd.DataFrame) -> bool:
        """Three falling soldiers pattern"""
        if len(df) < 4:
            return False
        
        current = df.iloc[-1]
        prev1 = df.iloc[-2]
        prev2 = df.iloc[-3]
        prev3 = df.iloc[-4]
        
        return (prev3['close'] < prev3['open'] and
                prev2['close'] < prev2['open'] and
                prev1['close'] < prev1['open'] and
                prev2['close'] < prev3['close'] and
                prev1['close'] < prev2['close'] and
                current['close'] < prev1['close'])
    
    def _calculate_production_confidence(self, patterns: Dict[str, bool], df: pd.DataFrame):
        """Calculate production-grade confidence scores"""
        for pattern_name, detected in patterns.items():
            if not detected:
                continue
                
            base_confidence = 50
            
            # Market context adjustments
            context = self.market_context
            
            # Trend alignment
            if context.get('trend') == 'uptrend' and 'bullish' in pattern_name:
                base_confidence += 20
            elif context.get('trend') == 'downtrend' and 'bearish' in pattern_name:
                base_confidence += 20
            elif context.get('trend') == 'consolidating':
                base_confidence += 5
            
            # RSI confirmation
            rsi = context.get('rsi', 50)
            if 'bullish' in pattern_name and rsi < 35:  # Oversold
                base_confidence += 15
            elif 'bearish' in pattern_name and rsi > 65:  # Overbought
                base_confidence += 15
            
            # Volume confirmation (if available)
            volume_trend = context.get('volume_trend')
            if volume_trend == 'increasing':
                base_confidence += 10
            
            # Pattern-specific adjustments
            if pattern_name in ['marubozu_bullish', 'marubozu_bearish']:
                base_confidence += 10  # Strong patterns
            elif pattern_name in ['doji', 'long_legged_doji']:
                base_confidence -= 5   # Weaker patterns
            
            # Historical performance adjustment
            historical_performance = self.performance_tracking.get(pattern_name, {})
            win_rate = historical_performance.get('win_rate', 0.5)
            base_confidence += (win_rate - 0.5) * 20  # Adjust based on historical win rate
            
            # Cap confidence
            final_confidence = max(10, min(95, base_confidence))
            self.confidence_scores[pattern_name] = final_confidence
    
    def _track_pattern_performance(self, patterns: Dict[str, bool]):
        """Track pattern performance for ML learning"""
        for pattern_name, detected in patterns.items():
            if pattern_name not in self.performance_tracking:
                self.performance_tracking[pattern_name] = {
                    'occurrences': 0,
                    'successes': 0,
                    'win_rate': 0.5
                }
            
            self.performance_tracking[pattern_name]['occurrences'] += 1
            
            # In production, you'd update successes based on actual trade outcomes
            # For now, we'll use a placeholder
            if self.confidence_scores.get(pattern_name, 0) > 70:
                self.performance_tracking[pattern_name]['successes'] += 1
            
            # Update win rate
            tracking = self.performance_tracking[pattern_name]
            if tracking['occurrences'] > 0:
                tracking['win_rate'] = tracking['successes'] / tracking['occurrences']
    
    def _calculate_trend_strength(self, closes: np.ndarray, period: int = 50) -> str:
        """Calculate trend strength using ADX or similar"""
        if len(closes) < period:
            return "unknown"
        
        # Simple trend strength based on slope
        x = np.arange(len(closes[-period:]))
        y = closes[-period:]
        slope = np.polyfit(x, y, 1)[0]
        
        price_change = (closes[-1] - closes[-period]) / closes[-period]
        
        if abs(price_change) > 0.1:  # 10% change
            return "strong"
        elif abs(price_change) > 0.05:  # 5% change
            return "moderate"
        else:
            return "weak"
    
    def _calculate_volatility_regime(self, closes: np.ndarray, period: int = 20) -> str:
        """Calculate volatility regime"""
        if len(closes) < period:
            return "unknown"
        
        returns = np.diff(closes) / closes[:-1]
        volatility = np.std(returns[-period:])
        
        if volatility > 0.03:
            return "high"
        elif volatility > 0.01:
            return "medium"
        else:
            return "low"
    
    def _calculate_bb_position(self, current_price: float, bb: Optional[Dict[str, np.ndarray]]) -> str:
        """Calculate position within Bollinger Bands"""
        if bb is None:
            return "middle"
        
        try:
            upper = bb['upper'][-1]
            lower = bb['lower'][-1]
            middle = bb['middle'][-1]
            
            if current_price > upper:
                return "above_upper"
            elif current_price < lower:
                return "below_lower"
            elif current_price > middle:
                return "upper_half"
            else:
                return "lower_half"
        except (IndexError, KeyError, TypeError):
            return "middle"
    
    def _calculate_volume_trend(self, df: pd.DataFrame, period: int = 5) -> str:
        """Calculate volume trend"""
        if 'volume' not in df.columns or len(df) < period:
            return "unknown"
        
        volumes = df['volume'].tail(period)
        if volumes.isna().all():
            return "unknown"
        
        # Simple volume trend
        current_volume = volumes.iloc[-1]
        avg_volume = volumes.mean()
        
        if current_volume > avg_volume * 1.5:
            return "high"
        elif current_volume > avg_volume * 1.2:
            return "increasing"
        else:
            return "normal"
    
    def _get_trend_direction(self, df: pd.DataFrame, period: int = 20) -> str:
        """Determine trend direction"""
        if len(df) < period:
            return "unknown"
        
        closes = df['close'].tail(period)
        price_change = (closes.iloc[-1] - closes.iloc[0]) / closes.iloc[0] * 100
        
        if price_change > 3:
            return "uptrend"
        elif price_change < -3:
            return "downtrend"
        else:
            return "consolidating"
    
    def generate_trading_signals(self, patterns: Dict[str, bool], df: pd.DataFrame, account_balance: float) -> List[Dict[str, Any]]:
        """Generate production trading signals"""
        signals = []
        
        if not patterns:
            return signals
        
        current_price = df.iloc[-1]['close']
        context = self.market_context
        
        # Strategy 1: Strong reversal with volume confirmation
        if (patterns.get('tonkachi') and 
            context.get('trend') == 'downtrend' and
            context.get('rsi', 50) < 40):
            
            stop_loss, take_profit = self._calculate_dynamic_stops(
                current_price, 'long', context.get('atr', 0)
            )
            
            signal = {
                'action': 'BUY',
                'pattern': 'tonkachi_reversal',
                'confidence': self.confidence_scores.get('tonkachi', 60),
                'entry_price': current_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': "Hammer pattern in downtrend with oversold RSI"
            }
            signals.append(signal)
        
        # Strategy 2: Bullish engulfing with trend alignment
        if (patterns.get('bullish_engulfing') and
            context.get('trend') in ['uptrend', 'consolidating'] and
            context.get('volume_trend') in ['high', 'increasing']):
            
            stop_loss, take_profit = self._calculate_dynamic_stops(
                current_price, 'long', context.get('atr', 0)
            )
            
            signal = {
                'action': 'BUY',
                'pattern': 'bullish_engulfing',
                'confidence': self.confidence_scores.get('bullish_engulfing', 65),
                'entry_price': current_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': "Bullish engulfing with volume confirmation"
            }
            signals.append(signal)
        
        # Strategy 3: Marubozu continuation
        if (patterns.get('marubozu_bullish') and
            context.get('trend') == 'uptrend' and
            context.get('bb_position') in ['upper_half', 'above_upper']):
            
            stop_loss, take_profit = self._calculate_dynamic_stops(
                current_price, 'long', context.get('atr', 0)
            )
            
            signal = {
                'action': 'BUY',
                'pattern': 'marubozu_continuation',
                'confidence': self.confidence_scores.get('marubozu_bullish', 70),
                'entry_price': current_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': "Strong marubozu in uptrend"
            }
            signals.append(signal)
        
        # Bearish strategies
        if (patterns.get('bearish_engulfing') and
            context.get('trend') == 'uptrend' and
            context.get('rsi', 50) > 65):
            
            stop_loss, take_profit = self._calculate_dynamic_stops(
                current_price, 'short', context.get('atr', 0)
            )
            
            signal = {
                'action': 'SELL',
                'pattern': 'bearish_engulfing',
                'confidence': self.confidence_scores.get('bearish_engulfing', 65),
                'entry_price': current_price,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'reason': "Bearish engulfing in overbought condition"
            }
            signals.append(signal)
        
        # Sort by confidence
        signals.sort(key=lambda x: x['confidence'], reverse=True)
        return signals
    
    def _calculate_dynamic_stops(self, entry_price: float, direction: str, atr: float, risk_reward_ratio: float = 2.0) -> Tuple[float, float]:
        """Calculate dynamic stop loss and take profit based on ATR"""
        if atr == 0:
            # Fallback to percentage-based stops
            if direction == 'long':
                stop_loss = entry_price * 0.98
                take_profit = entry_price * 1.04  # 2:1 risk-reward
            else:
                stop_loss = entry_price * 1.02
                take_profit = entry_price * 0.96
        else:
            # Use ATR for dynamic stops
            if direction == 'long':
                stop_loss = entry_price - (atr * 1.5)
                take_profit = entry_price + (atr * risk_reward_ratio * 1.5)
            else:
                stop_loss = entry_price + (atr * 1.5)
                take_profit = entry_price - (atr * risk_reward_ratio * 1.5)
        
        return stop_loss, take_profit

    def get_market_context(self) -> Dict[str, Any]:
        """Get current market context for analysis"""
        return self.market_context.copy()
    
    def get_confidence_scores(self) -> Dict[str, float]:
        """Get current pattern confidence scores"""
        return self.confidence_scores.copy()
    
    def get_performance_stats(self) -> Dict[str, Dict[str, float]]:
        """Get pattern performance statistics"""
        return self.performance_tracking.copy()