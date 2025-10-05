"""
SecuFi Admin Console Backend - Configuration Management
Comprehensive configuration for agentic intelligence system
"""

import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application Configuration
    app_name: str = "SecuFi Admin Console Backend"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # Security Configuration
    secret_key: str = Field(default="secufi-admin-console-secret-key-change-in-production", env="SECRET_KEY")
    jwt_secret_key: str = Field(default="jwt-secret-key-change-in-production", env="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7
    
    # Database Configuration
    database_url: str = Field(
        default="postgresql://secufi:secufi123@localhost:5432/secufi_admin",
        env="DATABASE_URL"
    )
    database_echo: bool = Field(default=False, env="DATABASE_ECHO")
    
    # Redis Configuration (for caching and Celery)
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    redis_cache_ttl: int = 3600  # 1 hour default cache TTL
    
    # Celery Configuration (for background tasks)
    celery_broker_url: str = Field(default="redis://localhost:6379/1", env="CELERY_BROKER_URL")
    celery_result_backend: str = Field(default="redis://localhost:6379/2", env="CELERY_RESULT_BACKEND")
    
    # Agent Configuration
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    agent_timeout_seconds: int = 30
    agent_max_retries: int = 3
    agent_default_model: str = "gpt-4"
    
    # WebSocket Configuration
    websocket_cors_origins: list = ["http://localhost:3000", "http://localhost:5173", "http://localhost:5174"]
    
    # File Upload Configuration
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    upload_folder: str = "uploads"
    allowed_extensions: set = {
        'pdf', 'doc', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'gif',
        'csv', 'xlsx', 'xls', 'json', 'xml'
    }
    
    # Email Configuration (for notifications)
    smtp_server: Optional[str] = Field(default=None, env="SMTP_SERVER")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_username: Optional[str] = Field(default=None, env="SMTP_USERNAME")
    smtp_password: Optional[str] = Field(default=None, env="SMTP_PASSWORD")
    smtp_use_tls: bool = True
    
    # WhatsApp Configuration
    whatsapp_api_url: Optional[str] = Field(default=None, env="WHATSAPP_API_URL")
    whatsapp_api_token: Optional[str] = Field(default=None, env="WHATSAPP_API_TOKEN")
    
    # SMS Configuration
    sms_api_url: Optional[str] = Field(default=None, env="SMS_API_URL")
    sms_api_key: Optional[str] = Field(default=None, env="SMS_API_KEY")
    
    # Push Notification Configuration
    push_notification_key: Optional[str] = Field(default=None, env="PUSH_NOTIFICATION_KEY")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Rate Limiting Configuration
    rate_limit_per_minute: int = 100
    rate_limit_per_hour: int = 1000
    
    # CORS Configuration
    cors_origins: list = [
        "http://localhost:3000",
        "http://localhost:5173", 
        "http://localhost:5174",
        "https://secufi-admin.com"
    ]
    
    # Pagination Configuration
    default_page_size: int = 25
    max_page_size: int = 100
    
    # Agent-Specific Configuration
    parser_agent_config: dict = {
        "model": "gpt-4",
        "temperature": 0.1,
        "max_tokens": 2000,
        "timeout": 30
    }
    
    gap_agent_config: dict = {
        "model": "gpt-4",
        "temperature": 0.2,
        "max_tokens": 1500,
        "confidence_threshold": 0.8
    }
    
    nudge_agent_config: dict = {
        "model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 1000,
        "personalization_enabled": True
    }
    
    audit_agent_config: dict = {
        "model": "gpt-4",
        "temperature": 0.0,
        "max_tokens": 1000,
        "strict_mode": True
    }
    
    analytics_agent_config: dict = {
        "model": "gpt-4",
        "temperature": 0.3,
        "max_tokens": 2000,
        "analysis_depth": "comprehensive"
    }
    
    emergency_agent_config: dict = {
        "model": "gpt-4",
        "temperature": 0.0,
        "max_tokens": 500,
        "escalation_enabled": True
    }

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings"""
    return Settings()


# Database Configuration Classes
class DatabaseConfig:
    """Database configuration and connection settings"""
    
    @staticmethod
    def get_database_url(settings: Settings) -> str:
        """Get formatted database URL"""
        return settings.database_url
    
    @staticmethod
    def get_engine_config(settings: Settings) -> dict:
        """Get SQLAlchemy engine configuration"""
        return {
            "echo": settings.database_echo,
            "pool_size": 10,
            "max_overflow": 20,
            "pool_pre_ping": True,
            "pool_recycle": 3600,
        }


class AgentConfig:
    """Agent configuration management"""
    
    @staticmethod
    def get_agent_config(agent_type: str, settings: Settings) -> dict:
        """Get configuration for specific agent type"""
        config_map = {
            "parser": settings.parser_agent_config,
            "gap": settings.gap_agent_config,
            "nudge": settings.nudge_agent_config,
            "audit": settings.audit_agent_config,
            "analytics": settings.analytics_agent_config,
            "emergency": settings.emergency_agent_config,
        }
        
        base_config = {
            "api_key": settings.openai_api_key,
            "timeout": settings.agent_timeout_seconds,
            "max_retries": settings.agent_max_retries,
        }
        
        agent_specific = config_map.get(agent_type, {})
        return {**base_config, **agent_specific}


class SecurityConfig:
    """Security and authentication configuration"""
    
    @staticmethod
    def get_jwt_config(settings: Settings) -> dict:
        """Get JWT configuration"""
        return {
            "secret_key": settings.jwt_secret_key,
            "algorithm": settings.jwt_algorithm,
            "access_token_expire_minutes": settings.jwt_access_token_expire_minutes,
            "refresh_token_expire_days": settings.jwt_refresh_token_expire_days,
        }
    
    @staticmethod
    def get_cors_config(settings: Settings) -> dict:
        """Get CORS configuration"""
        return {
            "allow_origins": settings.cors_origins,
            "allow_credentials": True,
            "allow_methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            "allow_headers": ["*"],
        }


class IntegrationConfig:
    """External service integration configuration"""
    
    @staticmethod
    def get_messaging_config(settings: Settings) -> dict:
        """Get messaging service configuration"""
        return {
            "whatsapp": {
                "api_url": settings.whatsapp_api_url,
                "api_token": settings.whatsapp_api_token,
            },
            "sms": {
                "api_url": settings.sms_api_url,
                "api_key": settings.sms_api_key,
            },
            "email": {
                "smtp_server": settings.smtp_server,
                "smtp_port": settings.smtp_port,
                "username": settings.smtp_username,
                "password": settings.smtp_password,
                "use_tls": settings.smtp_use_tls,
            },
            "push": {
                "api_key": settings.push_notification_key,
            }
        }


# Environment-specific configurations
DEVELOPMENT_CONFIG = {
    "debug": True,
    "database_echo": True,
    "log_level": "DEBUG",
}

PRODUCTION_CONFIG = {
    "debug": False,
    "database_echo": False,
    "log_level": "INFO",
}

TESTING_CONFIG = {
    "debug": True,
    "database_echo": False,
    "log_level": "DEBUG",
    "database_url": "sqlite:///test.db",
}


def get_config_by_environment(environment: str) -> dict:
    """Get configuration based on environment"""
    config_map = {
        "development": DEVELOPMENT_CONFIG,
        "production": PRODUCTION_CONFIG,
        "testing": TESTING_CONFIG,
    }
    return config_map.get(environment, DEVELOPMENT_CONFIG)
