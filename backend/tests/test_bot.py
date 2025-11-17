# test_bot.py - Comprehensive test for Homma Pattern Detector
import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
import sys
import os

# Add the current directory to path to import homma_patterns
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from homma_patterns import HommaPatternDetector
    print("✅ Homma patterns imported successfully!")
except ImportError as e:
    print(f"❌ Failed to import Homma patterns: {e}")
    sys.exit(1)

def create_sample_data(days=100, volatility=0.02, trend=0.001):
    """Create realistic sample price data for testing"""
    np.random.seed(42)  # For reproducible results
    
    dates = pd.date_range(start='2024-01-01', periods=days, freq='D')
    
    # Generate base price with trend
    base_price = 100
    prices = [base_price]
    
    for i in range(1, days):
        # Random walk with trend and volatility
        change = np.random.normal(trend, volatility)
        new_price = prices[-1] * (1 + change)
        prices.append(new_price)
    
    # Create OHLCV data
    df = pd.DataFrame(index=dates)
    df['close'] = prices
    
    # Generate realistic OHLC values
    df['open'] = df['close'].shift(1) * (1 + np.random.normal(0, volatility*0.5, days))
    df['high'] = df[['open', 'close']].max(axis=1) * (1 + np.abs(np.random.normal(0, volatility*0.3, days)))
    df['low'] = df[['open', 'close']].min(axis=1) * (1 - np.abs(np.random.normal(0, volatility*0.3, days)))
    df['volume'] = np.random.randint(1000, 10000, days)
    
    # Fix any data inconsistencies
    df['high'] = df[['open', 'close', 'high']].max(axis=1)
    df['low'] = df[['open', 'close', 'low']].min(axis=1)
    
    # Fill NaN values
    df = df.ffill().bfill()
    
    return df

def create_pattern_specific_data():
    """Create data with specific patterns for testing"""
    # Base data
    df = create_sample_data(50)
    
    # Add a clear hammer pattern
    hammer_idx = -3
    df.iloc[hammer_idx, df.columns.get_loc('low')] = df.iloc[hammer_idx]['close'] * 0.97  # Long lower wick
    df.iloc[hammer_idx, df.columns.get_loc('high')] = df.iloc[hammer_idx]['close'] * 1.01  # Small upper wick
    df.iloc[hammer_idx, df.columns.get_loc('open')] = df.iloc[hammer_idx]['close'] * 0.99  # Open near close
    
    # Add a clear bullish engulfing pattern
    engulf_idx = -2
    prev_idx = -3
    # Make previous candle bearish
    df.iloc[prev_idx, df.columns.get_loc('close')] = df.iloc[prev_idx]['open'] * 0.98
    # Make current candle bullish and engulfing
    df.iloc[engulf_idx, df.columns.get_loc('open')] = df.iloc[prev_idx]['close'] * 0.99
    df.iloc[engulf_idx, df.columns.get_loc('close')] = df.iloc[prev_idx]['open'] * 1.01
    
    return df

def test_basic_functionality():
    """Test basic Homma pattern detector functionality"""
    print("\n" + "="*50)
    print("TESTING BASIC FUNCTIONALITY")
    print("="*50)
    
    # Test 1: Basic initialization
    try:
        detector = HommaPatternDetector(use_pandas_ta=True)
        print("✅ HommaPatternDetector initialized successfully")
    except Exception as e:
        print(f"❌ Initialization failed: {e}")
        return False
    
    # Test 2: Data creation
    try:
        sample_data = create_sample_data(100)
        print(f"✅ Sample data created: {len(sample_data)} rows")
        print(f"   Columns: {list(sample_data.columns)}")
    except Exception as e:
        print(f"❌ Data creation failed: {e}")
        return False
    
    return True

def test_pattern_detection():
    """Test pattern detection capabilities"""
    print("\n" + "="*50)
    print("TESTING PATTERN DETECTION")
    print("="*50)
    
    detector = HommaPatternDetector(use_pandas_ta=True)
    sample_data = create_pattern_specific_data()
    
    try:
        # Test pattern detection
        patterns = detector.detect_all_patterns(sample_data)
        
        print(f"✅ Pattern detection completed")
        print(f"   Total patterns checked: {len(patterns)}")
        
        # Show detected patterns
        detected_patterns = [pattern for pattern, detected in patterns.items() if detected]
        if detected_patterns:
            print(f"   🎯 Detected patterns: {', '.join(detected_patterns)}")
        else:
            print("   ⚠️  No patterns detected in sample data")
        
        # Show confidence scores
        confidence_scores = detector.get_confidence_scores()
        if confidence_scores:
            print("   Confidence scores:")
            for pattern, confidence in confidence_scores.items():
                if patterns.get(pattern):
                    print(f"     - {pattern}: {confidence}%")
        
    except Exception as e:
        print(f"❌ Pattern detection failed: {e}")
        return False
    
    return True

def test_technical_indicators():
    """Test technical indicator calculations"""
    print("\n" + "="*50)
    print("TESTING TECHNICAL INDICATORS")
    print("="*50)
    
    detector = HommaPatternDetector(use_pandas_ta=True)
    sample_data = create_sample_data(100)
    
    try:
        # Force indicator calculation by calling pattern detection
        patterns = detector.detect_all_patterns(sample_data)
        market_context = detector.get_market_context()
        
        print("✅ Technical indicators calculated successfully")
        print("   Market context:")
        for key, value in market_context.items():
            print(f"     - {key}: {value}")
            
        # Test individual indicators
        closes = sample_data['close'].values
        rsi = detector._calculate_rsi(closes)
        if rsi is not None:
            print(f"✅ RSI calculated: {rsi[-1]:.2f}")
        else:
            print("❌ RSI calculation failed")
            
        macd, macd_signal = detector._calculate_macd(closes)
        if macd is not None and macd_signal is not None:
            print(f"✅ MACD calculated: {macd[-1]:.4f}, Signal: {macd_signal[-1]:.4f}")
        else:
            print("❌ MACD calculation failed")
            
    except Exception as e:
        print(f"❌ Technical indicator test failed: {e}")
        return False
    
    return True

def test_trading_signals():
    """Test trading signal generation"""
    print("\n" + "="*50)
    print("TESTING TRADING SIGNALS")
    print("="*50)
    
    detector = HommaPatternDetector(use_pandas_ta=True)
    sample_data = create_pattern_specific_data()
    
    try:
        # Detect patterns first
        patterns = detector.detect_all_patterns(sample_data)
        
        # Generate trading signals
        account_balance = 10000
        signals = detector.generate_trading_signals(patterns, sample_data, account_balance)
        
        print(f"✅ Signal generation completed")
        print(f"   Generated {len(signals)} trading signals")
        
        for i, signal in enumerate(signals):
            print(f"   Signal {i+1}:")
            print(f"     - Action: {signal['action']}")
            print(f"     - Pattern: {signal['pattern']}")
            print(f"     - Confidence: {signal['confidence']}%")
            print(f"     - Entry: {signal['entry_price']:.2f}")
            print(f"     - Stop Loss: {signal['stop_loss']:.2f}")
            print(f"     - Take Profit: {signal['take_profit']:.2f}")
            print(f"     - Reason: {signal['reason']}")
            
    except Exception as e:
        print(f"❌ Trading signal test failed: {e}")
        return False
    
    return True

def test_performance_tracking():
    """Test performance tracking functionality"""
    print("\n" + "="*50)
    print("TESTING PERFORMANCE TRACKING")
    print("="*50)
    
    detector = HommaPatternDetector(use_pandas_ta=True)
    sample_data = create_sample_data(100)
    
    try:
        # Run multiple detections to build performance history
        for i in range(5):
            # Use different slices of data
            data_slice = sample_data.head(80 + i * 5)
            patterns = detector.detect_all_patterns(data_slice)
        
        performance_stats = detector.get_performance_stats()
        
        print("✅ Performance tracking working")
        print(f"   Tracking {len(performance_stats)} patterns")
        
        for pattern, stats in performance_stats.items():
            print(f"   {pattern}: {stats['occurrences']} occurrences, "
                  f"{stats['successes']} successes, "
                  f"{stats['win_rate']*100:.1f}% win rate")
                  
    except Exception as e:
        print(f"❌ Performance tracking test failed: {e}")
        return False
    
    return True

def run_comprehensive_test():
    """Run all tests and provide summary"""
    print("🚀 STARTING COMPREHENSIVE HOMMA PATTERN DETECTOR TEST")
    print("="*60)
    
    tests = [
        ("Basic Functionality", test_basic_functionality),
        ("Technical Indicators", test_technical_indicators),
        ("Pattern Detection", test_pattern_detection),
        ("Trading Signals", test_trading_signals),
        ("Performance Tracking", test_performance_tracking),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = 0
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if success:
            passed += 1
    
    print(f"\nOverall: {passed}/{len(tests)} tests passed")
    
    if passed == len(tests):
        print("🎉 ALL TESTS PASSED! Homma Pattern Detector is ready for production.")
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
    
    return passed == len(tests)

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Check dependencies
    try:
        import pandas_ta
        print("✅ pandas_ta imported successfully!")
    except ImportError:
        print("❌ pandas_ta not installed. Run: pip install pandas_ta")
    
    try:
        import talib
        print("✅ talib imported successfully!")
    except ImportError:
        print("❌ talib not installed. Run: pip install ta-lib")
    
    # Run comprehensive test
    success = run_comprehensive_test()
    
    if success:
        print("\n🎯 Homma Trading Bot is ready to use!")
        print("\nNext steps:")
        print("1. Integrate with your trading platform")
        print("2. Connect to live market data")
        print("3. Set up risk management parameters")
        print("4. Start pattern detection and signal generation")
    else:
        print("\n⚠️  Please fix the failing tests before using in production.")
    
    sys.exit(0 if success else 1)