#!/usr/bin/env python3
"""
Main entry point for the Homma Trading Bot Dashboard
"""

import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dashboard.production_dashboard import app, socketio

if __name__ == '__main__':
    print("🤖 Homma Trading Bot Dashboard Starting...")
    print("📊 Dashboard: http://localhost:8000")
    print("🔌 WebSocket: Ready for connections")
    
    # Start the application
    socketio.run(
        app, 
        host='0.0.0.0', 
        port=8000, 
        debug=False,  # Set to False in production
        allow_unsafe_werkzeug=True
    )