# simple_test.py
import os
import sys

print("Current directory:", os.getcwd())
print("Files in directory:")
for file in os.listdir('.'):
    if file.endswith('.py'):
        print(f"  - {file}")

try:
    from homma_patterns import HommaPatternDetector
    print("✅ SUCCESS: HommaPatternDetector imported successfully!")
    
    # Test basic functionality
    detector = HommaPatternDetector()
    print("✅ HommaPatternDetector instantiated successfully!")
    
except ImportError as e:
    print(f"❌ FAILED: {e}")