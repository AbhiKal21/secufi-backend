"""
SecuFi Admin Console - Authentication API Routes
Comprehensive authentication and authorization endpoints
"""

import logging
from datetime import datetime
from typing import Dict, List
from uuid import UUID

from flask import Blueprint, request, jsonify, g
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.middleware.auth_middleware import (
    require_auth, require_admin, require_permission, optional_auth,
    get_current_user, get_current_user_id, get_auth_service
)
from src.schemas.auth_schemas import (
    UserCreate, UserLogin, UserUpdate, UserResponse, TokenResponse,
    PasswordChange, PasswordReset, RoleCreate, RoleUpdate,
    UserRoleAssignment, PermissionCheck, BulkPermissionCheck,
    PaginationParams, AuthStatsResponse
)
from src.services.auth_service import AuthService, AuthenticationError, AuthorizationError
from src.utils.response_utils import success_response, error_response, paginated_response
from src.utils.validation_utils import validate_request_json


logger = logging.getLogger(__name__)

# Create blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')


# =============================================
# AUTHENTICATION ENDPOINTS
# =============================================

@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        # Validate request data
        data = validate_request_json(request, UserLogin)
        
        # Get database session
        db = next(get_db())
        auth_service = AuthService(db)
        
        # Extract device info from request
        device_info = {
            "user_agent": request.headers.get('User-Agent', ''),
            "ip_address": request.remote_addr,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Perform login
        token_response = auth_service.login(data, device_info)
        
        logger.info(f"User logged in successfully: {data.email}")
        return success_response(
            data=token_response.dict(),
            message="Login successful"
        )
        
    except AuthenticationError as e:
        logger.warning(f"Login failed: {e}")
        return error_response(
            error="authentication_failed",
            message=str(e),
            status_code=401
        )
    except Exception as e:
        logger.error(f"Login error: {e}")
        return error_response(
            error="internal_error",
            message="Login failed due to internal error",
            status_code=500
        )


@auth_bp.route('/refresh', methods=['POST'])
def refresh_token():
    """Refresh access token endpoint"""
    try:
        data = request.get_json()
        if not data or 'refresh_token' not in data:
            return error_response(
                error="invalid_request",
                message="Refresh token is required",
                status_code=400
            )
        
        db = next(get_db())
        auth_service = AuthService(db)
        
        token_response = auth_service.refresh_access_token(data['refresh_token'])
        
        return success_response(
            data=token_response.dict(),
            message="Token refreshed successfully"
        )
        
    except AuthenticationError as e:
        return error_response(
            error="authentication_failed",
            message=str(e),
            status_code=401
        )
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        return error_response(
            error="internal_error",
            message="Token refresh failed",
            status_code=500
        )


@auth_bp.route('/logout', methods=['POST'])
@require_auth
def logout():
    """User logout endpoint"""
    try:
        data = request.get_json() or {}
        refresh_token = data.get('refresh_token')
        logout_all = data.get('logout_all_devices', False)
        
        auth_service = get_auth_service()
        user_id = get_current_user_id()
        
        if logout_all:
            count = auth_service.logout_all_devices(user_id)
            message = f"Logged out from {count} devices"
        elif refresh_token:
            success = auth_service.logout(refresh_token)
            message = "Logged out successfully" if success else "Logout failed"
        else:
            return error_response(
                error="invalid_request",
                message="Refresh token is required for logout",
                status_code=400
            )
        
        return success_response(message=message)
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        return error_response(
            error="internal_error",
            message="Logout failed",
            status_code=500
        )


@auth_bp.route('/register', methods=['POST'])
@require_permission('users', 'create')
def register():
    """User registration endpoint (admin only)"""
    try:
        data = validate_request_json(request, UserCreate)
        
        db = next(get_db())
        auth_service = AuthService(db)
        current_user_id = get_current_user_id()
        
        user = auth_service.create_user(data, created_by=current_user_id)
        
        user_response = UserResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
            is_verified=user.is_verified,
            last_login=user.last_login,
            created_at=user.created_at,
            roles=[],
            permissions={}
        )
        
        logger.info(f"User registered successfully: {user.email}")
        return success_response(
            data=user_response.dict(),
            message="User registered successfully",
            status_code=201
        )
        
    except AuthenticationError as e:
        return error_response(
            error="registration_failed",
            message=str(e),
            status_code=400
        )
    except Exception as e:
        logger.error(f"Registration error: {e}")
        return error_response(
            error="internal_error",
            message="Registration failed",
            status_code=500
        )


# =============================================
# USER MANAGEMENT ENDPOINTS
# =============================================

@auth_bp.route('/me', methods=['GET'])
@require_auth
def get_current_user_info():
    """Get current user information"""
    try:
        user = get_current_user()
        auth_service = get_auth_service()
        
        roles = auth_service.get_user_roles(user.id)
        permissions = auth_service.get_user_permissions(user.id)
        
        user_response = UserResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
            is_verified=user.is_verified,
            last_login=user.last_login,
            created_at=user.created_at,
            roles=[role.name for role in roles],
            permissions=permissions
        )
        
        return success_response(data=user_response.dict())
        
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to get user information",
            status_code=500
        )


@auth_bp.route('/me', methods=['PUT'])
@require_auth
def update_current_user():
    """Update current user information"""
    try:
        data = validate_request_json(request, UserUpdate)
        
        user = get_current_user()
        db = next(get_db())
        
        # Update user fields
        for field, value in data.dict(exclude_unset=True).items():
            setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        db.commit()
        
        return success_response(message="User information updated successfully")
        
    except Exception as e:
        logger.error(f"Update user error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to update user information",
            status_code=500
        )


@auth_bp.route('/change-password', methods=['POST'])
@require_auth
def change_password():
    """Change user password"""
    try:
        data = validate_request_json(request, PasswordChange)
        
        auth_service = get_auth_service()
        user_id = get_current_user_id()
        
        auth_service.update_user_password(
            user_id,
            data.current_password,
            data.new_password
        )
        
        # Revoke all refresh tokens to force re-login
        auth_service.revoke_all_user_tokens(user_id)
        
        logger.info(f"Password changed for user: {user_id}")
        return success_response(message="Password changed successfully")
        
    except AuthenticationError as e:
        return error_response(
            error="password_change_failed",
            message=str(e),
            status_code=400
        )
    except Exception as e:
        logger.error(f"Password change error: {e}")
        return error_response(
            error="internal_error",
            message="Password change failed",
            status_code=500
        )


@auth_bp.route('/users', methods=['GET'])
@require_permission('users', 'read')
def list_users():
    """List all users with pagination"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = min(request.args.get('page_size', 25, type=int), 100)
        search = request.args.get('search', '')
        
        db = next(get_db())
        auth_service = AuthService(db)
        
        # Build query
        from src.models.database import User
        query = db.query(User)
        
        if search:
            query = query.filter(
                (User.first_name.ilike(f'%{search}%')) |
                (User.last_name.ilike(f'%{search}%')) |
                (User.email.ilike(f'%{search}%'))
            )
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        users = query.offset((page - 1) * page_size).limit(page_size).all()
        
        # Build response
        user_responses = []
        for user in users:
            roles = auth_service.get_user_roles(user.id)
            user_responses.append(UserResponse(
                id=user.id,
                email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                phone=user.phone,
                avatar_url=user.avatar_url,
                is_active=user.is_active,
                is_verified=user.is_verified,
                last_login=user.last_login,
                created_at=user.created_at,
                roles=[role.name for role in roles],
                permissions={}
            ))
        
        return paginated_response(
            data=[user.dict() for user in user_responses],
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"List users error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to list users",
            status_code=500
        )


@auth_bp.route('/users/<uuid:user_id>', methods=['GET'])
@require_permission('users', 'read')
def get_user(user_id: UUID):
    """Get specific user by ID"""
    try:
        db = next(get_db())
        auth_service = AuthService(db)
        
        user = auth_service.get_user_by_id(user_id)
        if not user:
            return error_response(
                error="user_not_found",
                message="User not found",
                status_code=404
            )
        
        roles = auth_service.get_user_roles(user.id)
        permissions = auth_service.get_user_permissions(user.id)
        
        user_response = UserResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
            is_verified=user.is_verified,
            last_login=user.last_login,
            created_at=user.created_at,
            roles=[role.name for role in roles],
            permissions=permissions
        )
        
        return success_response(data=user_response.dict())
        
    except Exception as e:
        logger.error(f"Get user error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to get user",
            status_code=500
        )


@auth_bp.route('/users/<uuid:user_id>/deactivate', methods=['POST'])
@require_permission('users', 'delete')
def deactivate_user(user_id: UUID):
    """Deactivate user account"""
    try:
        auth_service = get_auth_service()
        current_user_id = get_current_user_id()
        
        # Prevent self-deactivation
        if user_id == current_user_id:
            return error_response(
                error="invalid_operation",
                message="Cannot deactivate your own account",
                status_code=400
            )
        
        success = auth_service.deactivate_user(user_id, current_user_id)
        if not success:
            return error_response(
                error="user_not_found",
                message="User not found",
                status_code=404
            )
        
        logger.info(f"User deactivated: {user_id} by {current_user_id}")
        return success_response(message="User deactivated successfully")
        
    except Exception as e:
        logger.error(f"Deactivate user error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to deactivate user",
            status_code=500
        )


# =============================================
# ROLE MANAGEMENT ENDPOINTS
# =============================================

@auth_bp.route('/roles', methods=['GET'])
@require_permission('roles', 'read')
def list_roles():
    """List all roles"""
    try:
        auth_service = get_auth_service()
        roles = auth_service.get_all_roles()
        
        role_responses = [
            {
                "id": role.id,
                "name": role.name,
                "description": role.description,
                "permissions": role.permissions,
                "is_system_role": role.is_system_role,
                "created_at": role.created_at,
                "updated_at": role.updated_at
            }
            for role in roles
        ]
        
        return success_response(data={"roles": role_responses, "total": len(roles)})
        
    except Exception as e:
        logger.error(f"List roles error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to list roles",
            status_code=500
        )


@auth_bp.route('/roles', methods=['POST'])
@require_admin
def create_role():
    """Create new role (admin only)"""
    try:
        data = validate_request_json(request, RoleCreate)
        
        auth_service = get_auth_service()
        current_user_id = get_current_user_id()
        
        role = auth_service.create_role(data, current_user_id)
        
        return success_response(
            data={
                "id": role.id,
                "name": role.name,
                "description": role.description,
                "permissions": role.permissions,
                "is_system_role": role.is_system_role,
                "created_at": role.created_at
            },
            message="Role created successfully",
            status_code=201
        )
        
    except AuthorizationError as e:
        return error_response(
            error="role_creation_failed",
            message=str(e),
            status_code=400
        )
    except Exception as e:
        logger.error(f"Create role error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to create role",
            status_code=500
        )


@auth_bp.route('/users/<uuid:user_id>/roles', methods=['POST'])
@require_permission('users', 'write')
def assign_role_to_user(user_id: UUID):
    """Assign role to user"""
    try:
        data = request.get_json()
        if not data or 'role_id' not in data:
            return error_response(
                error="invalid_request",
                message="Role ID is required",
                status_code=400
            )
        
        role_id = UUID(data['role_id'])
        auth_service = get_auth_service()
        current_user_id = get_current_user_id()
        
        user_role = auth_service.assign_role_to_user(user_id, role_id, current_user_id)
        
        logger.info(f"Role {role_id} assigned to user {user_id} by {current_user_id}")
        return success_response(message="Role assigned successfully")
        
    except AuthorizationError as e:
        return error_response(
            error="role_assignment_failed",
            message=str(e),
            status_code=400
        )
    except Exception as e:
        logger.error(f"Assign role error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to assign role",
            status_code=500
        )


@auth_bp.route('/users/<uuid:user_id>/roles/<uuid:role_id>', methods=['DELETE'])
@require_permission('users', 'write')
def remove_role_from_user(user_id: UUID, role_id: UUID):
    """Remove role from user"""
    try:
        auth_service = get_auth_service()
        current_user_id = get_current_user_id()
        
        # Prevent removing admin role from self
        if user_id == current_user_id:
            admin_role = auth_service.get_role_by_name("Admin Superuser")
            if admin_role and role_id == admin_role.id:
                return error_response(
                    error="invalid_operation",
                    message="Cannot remove admin role from your own account",
                    status_code=400
                )
        
        success = auth_service.remove_role_from_user(user_id, role_id)
        if not success:
            return error_response(
                error="role_not_found",
                message="Role assignment not found",
                status_code=404
            )
        
        logger.info(f"Role {role_id} removed from user {user_id} by {current_user_id}")
        return success_response(message="Role removed successfully")
        
    except Exception as e:
        logger.error(f"Remove role error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to remove role",
            status_code=500
        )


# =============================================
# PERMISSION CHECK ENDPOINTS
# =============================================

@auth_bp.route('/check-permission', methods=['POST'])
@require_auth
def check_permission():
    """Check if current user has specific permission"""
    try:
        data = validate_request_json(request, PermissionCheck)
        
        auth_service = get_auth_service()
        user_id = get_current_user_id()
        
        has_permission = auth_service.check_permission(user_id, data.resource, data.action)
        
        return success_response(data={
            "resource": data.resource,
            "action": data.action,
            "granted": has_permission
        })
        
    except Exception as e:
        logger.error(f"Check permission error: {e}")
        return error_response(
            error="internal_error",
            message="Permission check failed",
            status_code=500
        )


@auth_bp.route('/check-permissions', methods=['POST'])
@require_auth
def check_permissions():
    """Check multiple permissions for current user"""
    try:
        data = validate_request_json(request, BulkPermissionCheck)
        
        auth_service = get_auth_service()
        user_id = get_current_user_id()
        
        results = []
        for perm in data.permissions:
            has_permission = auth_service.check_permission(user_id, perm.resource, perm.action)
            results.append({
                "resource": perm.resource,
                "action": perm.action,
                "granted": has_permission
            })
        
        return success_response(data={
            "results": results,
            "user_id": user_id
        })
        
    except Exception as e:
        logger.error(f"Check permissions error: {e}")
        return error_response(
            error="internal_error",
            message="Permissions check failed",
            status_code=500
        )


# =============================================
# SESSION MANAGEMENT ENDPOINTS
# =============================================

@auth_bp.route('/sessions', methods=['GET'])
@require_auth
def list_user_sessions():
    """List active sessions for current user"""
    try:
        auth_service = get_auth_service()
        user_id = get_current_user_id()
        
        sessions = auth_service.get_active_sessions(user_id)
        
        session_data = [
            {
                "id": session.id,
                "device_info": session.device_info,
                "created_at": session.created_at,
                "expires_at": session.expires_at
            }
            for session in sessions
        ]
        
        return success_response(data={
            "sessions": session_data,
            "total": len(sessions)
        })
        
    except Exception as e:
        logger.error(f"List sessions error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to list sessions",
            status_code=500
        )


# =============================================
# STATISTICS ENDPOINTS
# =============================================

@auth_bp.route('/stats', methods=['GET'])
@require_permission('analytics', 'read')
def get_auth_stats():
    """Get authentication statistics"""
    try:
        from src.database.connection import get_database_stats
        
        db_stats = get_database_stats()
        
        stats = AuthStatsResponse(
            total_users=db_stats.get('total_users', 0),
            active_users=db_stats.get('active_users', 0),
            verified_users=0,  # Would need to implement verification system
            total_roles=5,  # Default system roles
            active_sessions=0,  # Would need to count from refresh tokens
            failed_logins_24h=0,  # Would need audit log implementation
            successful_logins_24h=0  # Would need audit log implementation
        )
        
        return success_response(data=stats.dict())
        
    except Exception as e:
        logger.error(f"Get auth stats error: {e}")
        return error_response(
            error="internal_error",
            message="Failed to get authentication statistics",
            status_code=500
        )


# =============================================
# HEALTH CHECK ENDPOINT
# =============================================

@auth_bp.route('/health', methods=['GET'])
def health_check():
    """Authentication service health check"""
    try:
        from src.database.connection import db_manager
        
        db_healthy = db_manager.health_check()
        
        return success_response(data={
            "status": "healthy" if db_healthy else "unhealthy",
            "database_connected": db_healthy,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return error_response(
            error="health_check_failed",
            message="Health check failed",
            status_code=500
        )
