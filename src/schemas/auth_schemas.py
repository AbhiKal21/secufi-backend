"""
SecuFi Admin Console - Authentication Schemas
Pydantic schemas for authentication and authorization
"""

from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, validator


# =============================================
# USER SCHEMAS
# =============================================

class UserBase(BaseModel):
    """Base user schema"""
    email: EmailStr
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)


class UserCreate(UserBase):
    """User creation schema"""
    password: str = Field(..., min_length=8, max_length=128)
    
    @validator('password')
    def validate_password(cls, v):
        """Validate password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        has_special = any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v)
        
        if not (has_upper and has_lower and has_digit and has_special):
            raise ValueError(
                'Password must contain at least one uppercase letter, '
                'one lowercase letter, one digit, and one special character'
            )
        
        return v


class UserUpdate(BaseModel):
    """User update schema"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    """User response schema"""
    id: UUID
    avatar_url: Optional[str] = None
    is_active: bool
    is_verified: bool
    last_login: Optional[datetime] = None
    created_at: datetime
    roles: List[str] = []
    permissions: Dict[str, List[str]] = {}
    
    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """User list response schema"""
    users: List[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# =============================================
# AUTHENTICATION SCHEMAS
# =============================================

class UserLogin(BaseModel):
    """User login schema"""
    email: EmailStr
    password: str = Field(..., min_length=1)
    remember_me: bool = False


class TokenResponse(BaseModel):
    """Token response schema"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: UserResponse


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema"""
    refresh_token: str = Field(..., min_length=1)


class LogoutRequest(BaseModel):
    """Logout request schema"""
    refresh_token: str = Field(..., min_length=1)
    logout_all_devices: bool = False


# =============================================
# PASSWORD MANAGEMENT SCHEMAS
# =============================================

class PasswordChange(BaseModel):
    """Password change schema"""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v
    
    @validator('new_password')
    def validate_new_password(cls, v):
        """Validate new password strength"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        has_special = any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v)
        
        if not (has_upper and has_lower and has_digit and has_special):
            raise ValueError(
                'Password must contain at least one uppercase letter, '
                'one lowercase letter, one digit, and one special character'
            )
        
        return v


class PasswordReset(BaseModel):
    """Password reset schema"""
    email: EmailStr
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    reset_token: Optional[str] = None
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'new_password' in values and v != values['new_password']:
            raise ValueError('Passwords do not match')
        return v


class PasswordResetRequest(BaseModel):
    """Password reset request schema"""
    email: EmailStr


# =============================================
# ROLE MANAGEMENT SCHEMAS
# =============================================

class RoleBase(BaseModel):
    """Base role schema"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    permissions: Dict[str, List[str]] = Field(default_factory=dict)


class RoleCreate(RoleBase):
    """Role creation schema"""
    pass


class RoleUpdate(BaseModel):
    """Role update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    permissions: Optional[Dict[str, List[str]]] = None


class RoleResponse(RoleBase):
    """Role response schema"""
    id: UUID
    is_system_role: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class RoleListResponse(BaseModel):
    """Role list response schema"""
    roles: List[RoleResponse]
    total: int


class UserRoleAssignment(BaseModel):
    """User role assignment schema"""
    user_id: UUID
    role_id: UUID


class UserRoleResponse(BaseModel):
    """User role response schema"""
    id: UUID
    user_id: UUID
    role_id: UUID
    assigned_at: datetime
    assigned_by: Optional[UUID] = None
    role: RoleResponse
    
    class Config:
        from_attributes = True


# =============================================
# PERMISSION SCHEMAS
# =============================================

class PermissionCheck(BaseModel):
    """Permission check schema"""
    resource: str = Field(..., min_length=1)
    action: str = Field(..., min_length=1)


class PermissionResponse(BaseModel):
    """Permission response schema"""
    resource: str
    action: str
    granted: bool
    reason: Optional[str] = None


class BulkPermissionCheck(BaseModel):
    """Bulk permission check schema"""
    permissions: List[PermissionCheck]


class BulkPermissionResponse(BaseModel):
    """Bulk permission response schema"""
    results: List[PermissionResponse]
    user_id: UUID


# =============================================
# SESSION MANAGEMENT SCHEMAS
# =============================================

class SessionInfo(BaseModel):
    """Session information schema"""
    id: UUID
    user_id: UUID
    device_info: Dict = Field(default_factory=dict)
    created_at: datetime
    expires_at: datetime
    is_current: bool = False


class SessionListResponse(BaseModel):
    """Session list response schema"""
    sessions: List[SessionInfo]
    total: int


class SessionRevokeRequest(BaseModel):
    """Session revoke request schema"""
    session_id: Optional[UUID] = None
    revoke_all: bool = False


# =============================================
# AUDIT SCHEMAS
# =============================================

class AuthAuditEvent(BaseModel):
    """Authentication audit event schema"""
    event_type: str  # login, logout, password_change, etc.
    user_id: Optional[UUID] = None
    email: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool
    error_message: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict = Field(default_factory=dict)


class AuthStatsResponse(BaseModel):
    """Authentication statistics response"""
    total_users: int
    active_users: int
    verified_users: int
    total_roles: int
    active_sessions: int
    failed_logins_24h: int
    successful_logins_24h: int


# =============================================
# ERROR SCHEMAS
# =============================================

class AuthError(BaseModel):
    """Authentication error schema"""
    error: str
    message: str
    details: Optional[Dict] = None


class ValidationError(BaseModel):
    """Validation error schema"""
    field: str
    message: str
    value: Optional[str] = None


class AuthErrorResponse(BaseModel):
    """Authentication error response schema"""
    success: bool = False
    error: AuthError
    validation_errors: Optional[List[ValidationError]] = None


# =============================================
# CONFIGURATION SCHEMAS
# =============================================

class AuthConfig(BaseModel):
    """Authentication configuration schema"""
    password_min_length: int = 8
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_digits: bool = True
    password_require_special: bool = True
    max_login_attempts: int = 5
    lockout_duration_minutes: int = 30
    session_timeout_minutes: int = 60
    refresh_token_expire_days: int = 7
    require_email_verification: bool = False
    allow_password_reset: bool = True


class SecuritySettings(BaseModel):
    """Security settings schema"""
    two_factor_enabled: bool = False
    password_expiry_days: Optional[int] = None
    force_password_change: bool = False
    allowed_ip_ranges: List[str] = []
    blocked_ip_addresses: List[str] = []
    rate_limit_enabled: bool = True
    rate_limit_requests_per_minute: int = 60


# =============================================
# UTILITY SCHEMAS
# =============================================

class HealthCheck(BaseModel):
    """Health check schema"""
    status: str = "healthy"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0.0"
    database_connected: bool = True
    redis_connected: bool = True


class PaginationParams(BaseModel):
    """Pagination parameters schema"""
    page: int = Field(1, ge=1)
    page_size: int = Field(25, ge=1, le=100)
    sort_by: Optional[str] = None
    sort_order: Optional[str] = Field("asc", regex="^(asc|desc)$")


class SearchParams(BaseModel):
    """Search parameters schema"""
    query: Optional[str] = None
    filters: Dict[str, str] = Field(default_factory=dict)
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
