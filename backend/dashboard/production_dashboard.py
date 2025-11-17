from flask import Flask, render_template
from flask_socketio import SocketIO
from flask_cors import CORS
import os

# Import API components
from api_routes import api_bp
from socket_events import setup_socket_events
from dashboard_config import Config

def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Enable CORS for frontend communication
    CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000"])
    
    # Initialize Socket.IO
    socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
    
    # Register API routes
    app.register_blueprint(api_bp)
    
    # Setup Socket.IO events
    setup_socket_events(socketio)
    
    # Serve React build in production
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_react_app(path):
        if path != "" and os.path.exists(app.static_folder + '/' + path):
            return send_from_directory(app.static_folder, path)
        else:
            return send_from_directory(app.static_folder, 'index.html')
    
    return app, socketio

# App instance
app, socketio = create_app()

if __name__ == '__main__':
    print("🚀 Starting Homma Trading Bot Dashboard...")
    socketio.run(app, host='0.0.0.0', port=8000, debug=True)