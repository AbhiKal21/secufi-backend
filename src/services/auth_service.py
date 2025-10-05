"""
SecuFi Admin Console - Authentication & Authorization Service
Comprehensive JWT-based authentication with role-based access control
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from uuid import UUID

import bcrypt
import jwt
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.config import get_settings, SecurityConfig
from src.models.database import User, Role, UserRole, RefreshToken
from src.schemas.auth_schemas import (
    UserCreate, UserLogin, UserResponse, TokenResponse,
    PasswordReset, PasswordChange, RoleCreate, RoleResponse
)


class AuthenticationError(Exception):
    """Custom authentication error"""
    pass


class AuthorizationError(Exception):
    """Custom authorization error"""
    pass


class AuthService:
    """Comprehensive authentication and authorization service"""
    
    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()
        self.jwt_config = SecurityConfig.get_jwt_config(self.settings)
    
    # =============================================
    # PASSWORD MANAGEMENT
    # =============================================
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    @staticmethod
    def generate_secure_token() -> str:
        """Generate cryptographically secure token"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def hash_token(token: str) -> str:
        """Hash token for secure storage"""
        return hashlib.sha256(token.encode()).hexdigest()
    
    # =============================================
    # JWT TOKEN MANAGEMENT
    # =============================================
    
    def create_access_token(self, user_id: UUID, additional_claims: Optional[Dict] = None) -> str:
        """Create JWT access token"""
        now = datetime.utcnow()
        expire = now + timedelta(minutes=self.jwt_config["access_token_expire_minutes"])
        
        payload = {
            "sub": str(user_id),
            "iat": now,
            "exp": expire,
            "type": "access"
        }
        
        if additional_claims:
            payload.update(additional_claims)
        
        return jwt.encode(
            payload,
            self.jwt_config["secret_key"],
            algorithm=self.jwt_config["algorithm"]
        )
    
    def create_refresh_token(self, user_id: UUID, device_info: Optional[Dict] = None) -> Tuple[str, RefreshToken]:
        """Create refresh token and store in database"""
        token = self.generate_secure_token()
        token_hash = self.hash_token(token)
        
        expire_date = datetime.utcnow() + timedelta(days=self.jwt_config["refresh_token_expire_days"])
        
        refresh_token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expire_date,
            device_info=device_info or {}
        )
        
        self.db.add(refresh_token)
        self.db.commit()
        
        return token, refresh_token
    
    def verify_access_token(self, token: str) -> Dict:
        """Verify and decode JWT access token"""
        try:
            payload = jwt.decode(
                token,
                self.jwt_config["secret_key"],
                algorithms=[self.jwt_config["algorithm"]]
            )
            
            if payload.get("type") != "access":
                raise AuthenticationError("Invalid token type")
            
            return payload
        
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.InvalidTokenError:
            raise AuthenticationError("Invalid token")
    
    def verify_refresh_token(self, token: str) -> Optional[RefreshToken]:
        """Verify refresh token against database"""
        token_hash = self.hash_token(token)
        
        refresh_token = self.db.query(RefreshToken).filter(
            RefreshToken.token_hash == token_hash,
            RefreshToken.is_revoked == False,
            RefreshToken.expires_at > datetime.utcnow()
        ).first()
        
        return refresh_token
    
    def revoke_refresh_token(self, token: str) -> bool:
        """Revoke refresh token"""
        token_hash = self.hash_token(token)
        
        refresh_token = self.db.query(RefreshToken).filter(
            RefreshToken.token_hash == token_hash
        ).first()
        
        if refresh_token:
            refresh_token.is_revoked = True
            refresh_token.revoked_at = datetime.utcnow()
            self.db.commit()
            return True
        
        return False
    
    def revoke_all_user_tokens(self, user_id: UUID) -> int:
        """Revoke all refresh tokens for a user"""
        count = self.db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked == False
        ).update({
            "is_revoked": True,
            "revoked_at": datetime.utcnow()
        })
        
        self.db.commit()
        return count
    
    # =============================================
    # USER MANAGEMENT
    # =============================================
    
    def create_user(self, user_data: UserCreate, created_by: Optional[UUID] = None) -> User:
        """Create new user with hashed password"""
        # Check if user already exists
        existing_user = self.db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            raise AuthenticationError("User with this email already exists")
        
        # Hash password
        hashed_password = self.hash_password(user_data.password)
        
        # Create user
        user = User(
            email=user_data.email,
            password_hash=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            created_by=created_by
        )
        
        try:
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
            return user
        except IntegrityError:
            self.db.rollback()
            raise AuthenticationError("Failed to create user")
    
    def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password"""
        user = self.db.query(User).filter(
            User.email == email,
            User.is_active == True
        ).first()
        
        if not user or not self.verify_password(password, user.password_hash):
            return None
        
        # Update last login
        user.last_login = datetime.utcnow()
        self.db.commit()
        
        return user
    
    def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(
            User.id == user_id,
            User.is_active == True
        ).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(
            User.email == email,
            User.is_active == True
        ).first()
    
    def update_user_password(self, user_id: UUID, old_password: str, new_password: str) -> bool:
        """Update user password"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        if not self.verify_password(old_password, user.password_hash):
            raise AuthenticationError("Invalid current password")
        
        user.password_hash = self.hash_password(new_password)
        user.updated_at = datetime.utcnow()
        self.db.commit()
        
        return True
    
    def reset_user_password(self, email: str, new_password: str) -> bool:
        """Reset user password (admin function)"""
        user = self.get_user_by_email(email)
        if not user:
            raise AuthenticationError("User not found")
        
        user.password_hash = self.hash_password(new_password)
        user.updated_at = datetime.utcnow()
        self.db.commit()
        
        return True
    
    def deactivate_user(self, user_id: UUID, deactivated_by: UUID) -> bool:
        """Deactivate user account"""
        user = self.get_user_by_id(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        user.is_active = False
        user.updated_by = deactivated_by
        user.updated_at = datetime.utcnow()
        self.db.commit()
        
        # Revoke all tokens
        self.revoke_all_user_tokens(user_id)
        
        return True
    
    # =============================================
    # ROLE MANAGEMENT
    # =============================================
    
    def create_role(self, role_data: RoleCreate, created_by: UUID) -> Role:
        """Create new role"""
        existing_role = self.db.query(Role).filter(Role.name == role_data.name).first()
        if existing_role:
            raise AuthorizationError("Role with this name already exists")
        
        role = Role(
            name=role_data.name,
            description=role_data.description,
            permissions=role_data.permissions
        )
        
        try:
            self.db.add(role)
            self.db.commit()
            self.db.refresh(role)
            return role
        except IntegrityError:
            self.db.rollback()
            raise AuthorizationError("Failed to create role")
    
    def get_role_by_id(self, role_id: UUID) -> Optional[Role]:
        """Get role by ID"""
        return self.db.query(Role).filter(Role.id == role_id).first()
    
    def get_role_by_name(self, name: str) -> Optional[Role]:
        """Get role by name"""
        return self.db.query(Role).filter(Role.name == name).first()
    
    def get_all_roles(self) -> List[Role]:
        """Get all roles"""
        return self.db.query(Role).all()
    
    def assign_role_to_user(self, user_id: UUID, role_id: UUID, assigned_by: UUID) -> UserRole:
        """Assign role to user"""
        # Check if assignment already exists
        existing = self.db.query(UserRole).filter(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id
        ).first()
        
        if existing:
            raise AuthorizationError("User already has this role")
        
        user_role = UserRole(
            user_id=user_id,
            role_id=role_id,
            assigned_by=assigned_by
        )
        
        try:
            self.db.add(user_role)
            self.db.commit()
            self.db.refresh(user_role)
            return user_role
        except IntegrityError:
            self.db.rollback()
            raise AuthorizationError("Failed to assign role")
    
    def remove_role_from_user(self, user_id: UUID, role_id: UUID) -> bool:
        """Remove role from user"""
        user_role = self.db.query(UserRole).filter(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id
        ).first()
        
        if user_role:
            self.db.delete(user_role)
            self.db.commit()
            return True
        
        return False
    
    def get_user_roles(self, user_id: UUID) -> List[Role]:
        """Get all roles for a user"""
        return self.db.query(Role).join(UserRole).filter(
            UserRole.user_id == user_id
        ).all()
    
    def get_user_permissions(self, user_id: UUID) -> Dict[str, List[str]]:
        """Get aggregated permissions for a user"""
        roles = self.get_user_roles(user_id)
        permissions = {}
        
        for role in roles:
            for resource, actions in role.permissions.items():
                if resource not in permissions:
                    permissions[resource] = set()
                
                if isinstance(actions, list):
                    permissions[resource].update(actions)
                elif actions == "*":
                    permissions[resource] = {"*"}
        
        # Convert sets back to lists
        return {resource: list(actions) for resource, actions in permissions.items()}
    
    # =============================================
    # AUTHORIZATION CHECKS
    # =============================================
    
    def check_permission(self, user_id: UUID, resource: str, action: str) -> bool:
        """Check if user has specific permission"""
        permissions = self.get_user_permissions(user_id)
        
        # Check for wildcard permissions
        if "*" in permissions and "*" in permissions["*"]:
            return True
        
        # Check resource-specific permissions
        if resource in permissions:
            resource_permissions = permissions[resource]
            return "*" in resource_permissions or action in resource_permissions
        
        return False
    
    def require_permission(self, user_id: UUID, resource: str, action: str) -> None:
        """Require specific permission or raise exception"""
        if not self.check_permission(user_id, resource, action):
            raise AuthorizationError(f"Insufficient permissions for {action} on {resource}")
    
    def check_role(self, user_id: UUID, role_name: str) -> bool:
        """Check if user has specific role"""
        roles = self.get_user_roles(user_id)
        return any(role.name == role_name for role in roles)
    
    def require_role(self, user_id: UUID, role_name: str) -> None:
        """Require specific role or raise exception"""
        if not self.check_role(user_id, role_name):
            raise AuthorizationError(f"Role '{role_name}' required")
    
    def is_admin(self, user_id: UUID) -> bool:
        """Check if user is admin"""
        return self.check_role(user_id, "Admin Superuser")
    
    def require_admin(self, user_id: UUID) -> None:
        """Require admin role or raise exception"""
        if not self.is_admin(user_id):
            raise AuthorizationError("Admin privileges required")
    
    # =============================================
    # LOGIN/LOGOUT FLOWS
    # =============================================
    
    def login(self, login_data: UserLogin, device_info: Optional[Dict] = None) -> TokenResponse:
        """Complete login flow with token generation"""
        user = self.authenticate_user(login_data.email, login_data.password)
        if not user:
            raise AuthenticationError("Invalid email or password")
        
        # Get user roles and permissions
        roles = self.get_user_roles(user.id)
        permissions = self.get_user_permissions(user.id)
        
        # Create tokens
        access_token = self.create_access_token(
            user.id,
            additional_claims={
                "email": user.email,
                "roles": [role.name for role in roles]
            }
        )
        
        refresh_token, _ = self.create_refresh_token(user.id, device_info)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=self.jwt_config["access_token_expire_minutes"] * 60,
            user=UserResponse(
                id=user.id,
                email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                phone=user.phone,
                avatar_url=user.avatar_url,
                is_active=user.is_active,
                is_verified=user.is_verified,
                last_login=user.last_login,
                roles=[role.name for role in roles],
                permissions=permissions
            )
        )
    
    def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        """Refresh access token using refresh token"""
        token_record = self.verify_refresh_token(refresh_token)
        if not token_record:
            raise AuthenticationError("Invalid or expired refresh token")
        
        user = self.get_user_by_id(token_record.user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        # Get user roles and permissions
        roles = self.get_user_roles(user.id)
        permissions = self.get_user_permissions(user.id)
        
        # Create new access token
        access_token = self.create_access_token(
            user.id,
            additional_claims={
                "email": user.email,
                "roles": [role.name for role in roles]
            }
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,  # Keep same refresh token
            token_type="bearer",
            expires_in=self.jwt_config["access_token_expire_minutes"] * 60,
            user=UserResponse(
                id=user.id,
                email=user.email,
                first_name=user.first_name,
                last_name=user.last_name,
                phone=user.phone,
                avatar_url=user.avatar_url,
                is_active=user.is_active,
                is_verified=user.is_verified,
                last_login=user.last_login,
                roles=[role.name for role in roles],
                permissions=permissions
            )
        )
    
    def logout(self, refresh_token: str) -> bool:
        """Logout user by revoking refresh token"""
        return self.revoke_refresh_token(refresh_token)
    
    def logout_all_devices(self, user_id: UUID) -> int:
        """Logout user from all devices"""
        return self.revoke_all_user_tokens(user_id)
    
    # =============================================
    # UTILITY METHODS
    # =============================================
    
    def cleanup_expired_tokens(self) -> int:
        """Clean up expired refresh tokens"""
        count = self.db.query(RefreshToken).filter(
            RefreshToken.expires_at < datetime.utcnow()
        ).delete()
        
        self.db.commit()
        return count
    
    def get_active_sessions(self, user_id: UUID) -> List[RefreshToken]:
        """Get active sessions for user"""
        return self.db.query(RefreshToken).filter(
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked == False,
            RefreshToken.expires_at > datetime.utcnow()
        ).all()
    
    def get_user_stats(self, user_id: UUID) -> Dict:
        """Get user statistics"""
        user = self.get_user_by_id(user_id)
        if not user:
            return {}
        
        active_sessions = len(self.get_active_sessions(user_id))
        roles = self.get_user_roles(user_id)
        
        return {
            "user_id": user_id,
            "email": user.email,
            "active_sessions": active_sessions,
            "roles_count": len(roles),
            "last_login": user.last_login,
            "created_at": user.created_at,
            "is_verified": user.is_verified
        }
