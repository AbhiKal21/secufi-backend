"""
SecuFi Admin Console - Authentication Middleware
JWT token validation and user context injection
"""

import logging
from functools import wraps
from typing import Callable, Optional
from uuid import UUID

from flask import request, jsonify, g, current_app
from sqlalchemy.orm import Session

from src.config import get_settings
from src.models.database import User
from src.services.auth_service import AuthService, AuthenticationError, AuthorizationError
from src.database.connection import get_db


logger = logging.getLogger(__name__)


class AuthMiddleware:
    """Authentication middleware for Flask applications"""
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize middleware with Flask app"""
        app.before_request(self.before_request)
        app.teardown_appcontext(self.teardown_db)
    
    def before_request(self):
        """Process request before route handler"""
        # Skip auth for certain endpoints
        if self._should_skip_auth():
            return
        
        # Extract and validate token
        token = self._extract_token()
        if not token:
            return self._unauthorized_response("Missing authorization token")
        
        try:
            # Get database session
            db = get_db()
            auth_service = AuthService(db)
            
            # Verify token and get user
            payload = auth_service.verify_access_token(token)
            user_id = UUID(payload["sub"])
            
            user = auth_service.get_user_by_id(user_id)
            if not user:
                return self._unauthorized_response("User not found")
            
            # Store user context in Flask g
            g.current_user = user
            g.current_user_id = user.id
            g.auth_service = auth_service
            g.db = db
            
        except AuthenticationError as e:
            return self._unauthorized_response(str(e))
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return self._unauthorized_response("Authentication failed")
    
    def teardown_db(self, exception):
        """Clean up database session"""
        db = getattr(g, 'db', None)
        if db is not None:
            db.close()
    
    def _should_skip_auth(self) -> bool:
        """Check if authentication should be skipped for this endpoint"""
        skip_paths = [
            '/api/auth/login',
            '/api/auth/register',
            '/api/auth/refresh',
            '/api/health',
            '/api/docs',
            '/api/openapi.json',
            '/',
            '/static'
        ]
        
        path = request.path
        return any(path.startswith(skip_path) for skip_path in skip_paths)
    
    def _extract_token(self) -> Optional[str]:
        """Extract JWT token from request headers"""
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None
        
        try:
            scheme, token = auth_header.split(' ', 1)
            if scheme.lower() != 'bearer':
                return None
            return token
        except ValueError:
            return None
    
    def _unauthorized_response(self, message: str):
        """Return unauthorized response"""
        return jsonify({
            "success": False,
            "error": {
                "error": "unauthorized",
                "message": message
            }
        }), 401


# =============================================
# AUTHENTICATION DECORATORS
# =============================================

def require_auth(f: Callable) -> Callable:
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not hasattr(g, 'current_user') or not g.current_user:
            return jsonify({
                "success": False,
                "error": {
                    "error": "unauthorized",
                    "message": "Authentication required"
                }
            }), 401
        return f(*args, **kwargs)
    return decorated_function


def require_permission(resource: str, action: str):
    """Decorator to require specific permission"""
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, 'current_user') or not g.current_user:
                return jsonify({
                    "success": False,
                    "error": {
                        "error": "unauthorized",
                        "message": "Authentication required"
                    }
                }), 401
            
            try:
                auth_service = getattr(g, 'auth_service')
                auth_service.require_permission(g.current_user_id, resource, action)
                return f(*args, **kwargs)
            except AuthorizationError as e:
                return jsonify({
                    "success": False,
                    "error": {
                        "error": "forbidden",
                        "message": str(e)
                    }
                }), 403
            except Exception as e:
                logger.error(f"Permission check error: {e}")
                return jsonify({
                    "success": False,
                    "error": {
                        "error": "internal_error",
                        "message": "Permission check failed"
                    }
                }), 500
        
        return decorated_function
    return decorator


def require_role(role_name: str):
    """Decorator to require specific role"""
    def decorator(f: Callable) -> Callable:
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not hasattr(g, 'current_user') or not g.current_user:
                return jsonify({
                    "success": False,
                    "error": {
                        "error": "unauthorized",
                        "message": "Authentication required"
                    }
                }), 401
            
            try:
                auth_service = getattr(g, 'auth_service')
                auth_service.require_role(g.current_user_id, role_name)
                return f(*args, **kwargs)
            except AuthorizationError as e:
                return jsonify({
                    "success": False,
                    "error": {
                        "error": "forbidden",
                        "message": str(e)
                    }
                }), 403
            except Exception as e:
                logger.error(f"Role check error: {e}")
                return jsonify({
                    "success": False,
                    "error": {
                        "error": "internal_error",
                        "message": "Role check failed"
                    }
                }), 500
        
        return decorated_function
    return decorator


def require_admin(f: Callable) -> Callable:
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not hasattr(g, 'current_user') or not g.current_user:
            return jsonify({
                "success": False,
                "error": {
                    "error": "unauthorized",
                    "message": "Authentication required"
                }
            }), 401
        
        try:
            auth_service = getattr(g, 'auth_service')
            auth_service.require_admin(g.current_user_id)
            return f(*args, **kwargs)
        except AuthorizationError as e:
            return jsonify({
                "success": False,
                "error": {
                    "error": "forbidden",
                    "message": str(e)
                }
            }), 403
        except Exception as e:
            logger.error(f"Admin check error: {e}")
            return jsonify({
                "success": False,
                "error": {
                    "error": "internal_error",
                    "message": "Admin check failed"
                }
            }), 500
    
    return decorated_function


def optional_auth(f: Callable) -> Callable:
    """Decorator for optional authentication (user context if available)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = AuthMiddleware()._extract_token()
        if token:
            try:
                db = get_db()
                auth_service = AuthService(db)
                
                payload = auth_service.verify_access_token(token)
                user_id = UUID(payload["sub"])
                
                user = auth_service.get_user_by_id(user_id)
                if user:
                    g.current_user = user
                    g.current_user_id = user.id
                    g.auth_service = auth_service
                    g.db = db
            except Exception:
                # Ignore authentication errors for optional auth
                pass
        
        return f(*args, **kwargs)
    return decorated_function


# =============================================
# UTILITY FUNCTIONS
# =============================================

def get_current_user() -> Optional[User]:
    """Get current authenticated user"""
    return getattr(g, 'current_user', None)


def get_current_user_id() -> Optional[UUID]:
    """Get current authenticated user ID"""
    return getattr(g, 'current_user_id', None)


def get_auth_service() -> Optional[AuthService]:
    """Get authentication service instance"""
    return getattr(g, 'auth_service', None)


def check_permission(resource: str, action: str) -> bool:
    """Check if current user has permission"""
    auth_service = get_auth_service()
    user_id = get_current_user_id()
    
    if not auth_service or not user_id:
        return False
    
    try:
        return auth_service.check_permission(user_id, resource, action)
    except Exception:
        return False


def check_role(role_name: str) -> bool:
    """Check if current user has role"""
    auth_service = get_auth_service()
    user_id = get_current_user_id()
    
    if not auth_service or not user_id:
        return False
    
    try:
        return auth_service.check_role(user_id, role_name)
    except Exception:
        return False


def is_admin() -> bool:
    """Check if current user is admin"""
    return check_role("Admin Superuser")


# =============================================
# RATE LIMITING MIDDLEWARE
# =============================================

class RateLimitMiddleware:
    """Rate limiting middleware"""
    
    def __init__(self, app=None, redis_client=None):
        self.app = app
        self.redis_client = redis_client
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize rate limiting with Flask app"""
        app.before_request(self.check_rate_limit)
    
    def check_rate_limit(self):
        """Check rate limit for current request"""
        if not self.redis_client:
            return  # Skip if Redis not available
        
        # Skip rate limiting for certain endpoints
        if self._should_skip_rate_limit():
            return
        
        # Get client identifier (IP or user ID)
        client_id = self._get_client_id()
        
        # Check rate limit
        if self._is_rate_limited(client_id):
            return jsonify({
                "success": False,
                "error": {
                    "error": "rate_limit_exceeded",
                    "message": "Too many requests. Please try again later."
                }
            }), 429
    
    def _should_skip_rate_limit(self) -> bool:
        """Check if rate limiting should be skipped"""
        skip_paths = ['/api/health', '/static']
        path = request.path
        return any(path.startswith(skip_path) for skip_path in skip_paths)
    
    def _get_client_id(self) -> str:
        """Get client identifier for rate limiting"""
        user_id = get_current_user_id()
        if user_id:
            return f"user:{user_id}"
        return f"ip:{request.remote_addr}"
    
    def _is_rate_limited(self, client_id: str) -> bool:
        """Check if client is rate limited"""
        try:
            settings = get_settings()
            key = f"rate_limit:{client_id}"
            
            # Get current count
            current = self.redis_client.get(key)
            if current is None:
                # First request
                self.redis_client.setex(key, 60, 1)  # 1 minute window
                return False
            
            current = int(current)
            if current >= settings.rate_limit_per_minute:
                return True
            
            # Increment counter
            self.redis_client.incr(key)
            return False
            
        except Exception as e:
            logger.error(f"Rate limiting error: {e}")
            return False  # Allow request if rate limiting fails
