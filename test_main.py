"""
SecuFi Admin Console Backend - Test Main Application
Simplified version to test basic functionality
"""

from flask import Flask, jsonify
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)
CORS(app)

@app.route('/api/health', methods=['GET'])
def health_check():
    """Simple health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "message": "SecuFi Admin Console Backend is running"
    })

@app.route('/api/info', methods=['GET'])
def api_info():
    """API information endpoint"""
    return jsonify({
        "name": "SecuFi Admin Console Backend",
        "version": "1.0.0",
        "description": "Agentic intelligence backend with AG-UI integration",
        "features": [
            "JWT Authentication",
            "Role-based Access Control",
            "Agentic Intelligence Framework",
            "Real-time WebSocket Support",
            "Document Processing Pipeline",
            "Gap Detection Engine",
            "Campaign Management",
            "Analytics & Insights"
        ]
    })

@app.route('/', methods=['GET'])
def root():
    """Root endpoint"""
    return jsonify({
        "message": "SecuFi Admin Console Backend API",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat(),
        "endpoints": {
            "health": "/api/health",
            "info": "/api/info"
        }
    })

if __name__ == '__main__':
    print("Starting SecuFi Admin Console Backend...")
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True,
        threaded=True
    )
