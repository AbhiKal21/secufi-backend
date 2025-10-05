"""
SecuFi Admin Console Backend - Main Application
Comprehensive agentic intelligence backend with AG-UI integration
"""

import logging
import os
import sys
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, request, jsonify, g
from flask_cors import CORS
import redis

from src.config import get_settings, SecurityConfig
from src.database.connection import init_database, db_manager
from src.middleware.auth_middleware import AuthMiddleware, RateLimitMiddleware
from src.api.v1.auth_routes import auth_bp
from src.utils.response_utils import success_response, error_response


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app():
    """Create and configure Flask application"""
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
    
    # Load configuration
    settings = get_settings()
    app.config['SECRET_KEY'] = settings.secret_key
    app.config['DEBUG'] = settings.debug
    
    # Configure CORS
    cors_config = SecurityConfig.get_cors_config(settings)
    CORS(app, **cors_config)
    
    # Initialize Redis (optional)
    redis_client = None
    try:
        redis_client = redis.from_url(settings.redis_url)
        redis_client.ping()
        logger.info("Redis connected successfully")
    except Exception as e:
        logger.warning(f"Redis connection failed: {e}")
    
    # Initialize middleware
    auth_middleware = AuthMiddleware(app)
    if redis_client:
        rate_limit_middleware = RateLimitMiddleware(app, redis_client)
    
    # Initialize database
    try:
        init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        # Continue without database for now
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    
    # Add request ID middleware
    @app.before_request
    def add_request_id():
        """Add unique request ID for tracing"""
        import uuid
        g.request_id = str(uuid.uuid4())[:8]
    
    # Add request logging
    @app.before_request
    def log_request():
        """Log incoming requests"""
        if not request.path.startswith('/static'):
            logger.info(f"[{g.request_id}] {request.method} {request.path} - {request.remote_addr}")
    
    @app.after_request
    def log_response(response):
        """Log outgoing responses"""
        if not request.path.startswith('/static'):
            logger.info(f"[{g.request_id}] Response: {response.status_code}")
        return response
    
    # Error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return error_response(
            error="bad_request",
            message="Bad request",
            status_code=400,
            request_id=getattr(g, 'request_id', None)
        )
    
    @app.errorhandler(401)
    def unauthorized(error):
        return error_response(
            error="unauthorized",
            message="Authentication required",
            status_code=401,
            request_id=getattr(g, 'request_id', None)
        )
    
    @app.errorhandler(403)
    def forbidden(error):
        return error_response(
            error="forbidden",
            message="Insufficient permissions",
            status_code=403,
            request_id=getattr(g, 'request_id', None)
        )
    
    @app.errorhandler(404)
    def not_found(error):
        return error_response(
            error="not_found",
            message="Resource not found",
            status_code=404,
            request_id=getattr(g, 'request_id', None)
        )
    
    @app.errorhandler(429)
    def rate_limit_exceeded(error):
        return error_response(
            error="rate_limit_exceeded",
            message="Too many requests",
            status_code=429,
            request_id=getattr(g, 'request_id', None)
        )
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return error_response(
            error="internal_error",
            message="Internal server error",
            status_code=500,
            request_id=getattr(g, 'request_id', None)
        )
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Application health check"""
        try:
            # Check database connection
            db_healthy = db_manager.health_check()
            
            # Check Redis connection
            redis_healthy = False
            if redis_client:
                try:
                    redis_client.ping()
                    redis_healthy = True
                except:
                    pass
            
            health_status = {
                "status": "healthy" if db_healthy else "unhealthy",
                "timestamp": datetime.utcnow().isoformat(),
                "version": "1.0.0",
                "environment": settings.environment,
                "services": {
                    "database": "healthy" if db_healthy else "unhealthy",
                    "redis": "healthy" if redis_healthy else "not_configured",
                    "authentication": "healthy"
                }
            }
            
            status_code = 200 if db_healthy else 503
            return success_response(
                data=health_status,
                status_code=status_code
            )
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return error_response(
                error="health_check_failed",
                message="Health check failed",
                status_code=500
            )
    
    # API info endpoint
    @app.route('/api/info', methods=['GET'])
    def api_info():
        """API information endpoint"""
        return success_response(data={
            "name": "SecuFi Admin Console Backend",
            "version": "1.0.0",
            "description": "Agentic intelligence backend with AG-UI integration",
            "environment": settings.environment,
            "features": [
                "JWT Authentication",
                "Role-based Access Control",
                "Agentic Intelligence Framework",
                "Real-time WebSocket Support",
                "Document Processing Pipeline",
                "Gap Detection Engine",
                "Campaign Management",
                "Analytics & Insights"
            ],
            "endpoints": {
                "authentication": "/api/v1/auth",
                "health": "/api/health",
                "info": "/api/info"
            }
        })
    
    # Root endpoint - serve frontend
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        """Serve frontend application"""
        static_folder_path = app.static_folder
        if static_folder_path is None:
            return jsonify({
                "message": "SecuFi Admin Console Backend API",
                "version": "1.0.0",
                "documentation": "/api/info"
            })
        
        # Serve static files
        if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
            from flask import send_from_directory
            return send_from_directory(static_folder_path, path)
        else:
            # Serve index.html for SPA routing
            index_path = os.path.join(static_folder_path, 'index.html')
            if os.path.exists(index_path):
                from flask import send_from_directory
                return send_from_directory(static_folder_path, 'index.html')
            else:
                return jsonify({
                    "message": "SecuFi Admin Console Backend API",
                    "version": "1.0.0",
                    "status": "running",
                    "timestamp": datetime.utcnow().isoformat()
                })
    
    logger.info(f"SecuFi Admin Console Backend initialized - Environment: {settings.environment}")
    return app


# Create application instance
app = create_app()


if __name__ == '__main__':
    settings = get_settings()
    
    # Run development server
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=settings.debug,
        threaded=True
    )
