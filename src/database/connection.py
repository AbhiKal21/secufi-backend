"""
SecuFi Admin Console - Database Connection Management
SQLAlchemy database connection and session management
"""

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from src.config import get_settings, DatabaseConfig
from src.models.database import Base


logger = logging.getLogger(__name__)


class DatabaseManager:
    """Database connection and session manager"""
    
    def __init__(self):
        self.settings = get_settings()
        self.engine = None
        self.SessionLocal = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize database engine and session factory"""
        database_url = DatabaseConfig.get_database_url(self.settings)
        engine_config = DatabaseConfig.get_engine_config(self.settings)
        
        # Handle SQLite for development/testing
        if database_url.startswith('sqlite'):
            engine_config.update({
                'poolclass': StaticPool,
                'connect_args': {'check_same_thread': False}
            })
        
        self.engine = create_engine(database_url, **engine_config)
        
        # Add connection event listeners
        self._add_event_listeners()
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        
        logger.info(f"Database initialized: {database_url}")
    
    def _add_event_listeners(self):
        """Add SQLAlchemy event listeners"""
        
        @event.listens_for(self.engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            """Set SQLite pragmas for better performance"""
            if 'sqlite' in str(self.engine.url):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA synchronous=NORMAL")
                cursor.execute("PRAGMA cache_size=1000")
                cursor.execute("PRAGMA temp_store=MEMORY")
                cursor.close()
        
        @event.listens_for(self.engine, "before_cursor_execute")
        def receive_before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
            """Log SQL queries in debug mode"""
            if self.settings.debug and self.settings.database_echo:
                logger.debug(f"SQL: {statement}")
                if parameters:
                    logger.debug(f"Parameters: {parameters}")
    
    def create_tables(self):
        """Create all database tables"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise
    
    def drop_tables(self):
        """Drop all database tables (use with caution)"""
        try:
            Base.metadata.drop_all(bind=self.engine)
            logger.warning("All database tables dropped")
        except Exception as e:
            logger.error(f"Failed to drop database tables: {e}")
            raise
    
    def get_session(self) -> Session:
        """Get database session"""
        return self.SessionLocal()
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations"""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def health_check(self) -> bool:
        """Check database connection health"""
        try:
            with self.session_scope() as session:
                session.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    def get_connection_info(self) -> dict:
        """Get database connection information"""
        return {
            "url": str(self.engine.url).replace(self.engine.url.password or '', '***'),
            "driver": self.engine.dialect.name,
            "pool_size": self.engine.pool.size(),
            "checked_out": self.engine.pool.checkedout(),
            "overflow": self.engine.pool.overflow(),
            "checked_in": self.engine.pool.checkedin()
        }


# Global database manager instance
db_manager = DatabaseManager()


def get_db() -> Session:
    """Dependency to get database session"""
    session = db_manager.get_session()
    try:
        yield session
    finally:
        session.close()


def init_database():
    """Initialize database with tables and default data"""
    try:
        # Create tables
        db_manager.create_tables()
        
        # Insert default data
        _insert_default_data()
        
        logger.info("Database initialization completed")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise


def _insert_default_data():
    """Insert default system data"""
    from src.models.database import Role, User, SystemSetting, FeatureFlag
    from src.services.auth_service import AuthService
    
    with db_manager.session_scope() as session:
        auth_service = AuthService(session)
        
        # Check if default roles exist
        existing_roles = session.query(Role).filter(Role.is_system_role == True).count()
        if existing_roles > 0:
            logger.info("Default roles already exist, skipping insertion")
            return
        
        # Create default roles
        default_roles = [
            {
                "name": "Admin Superuser",
                "description": "Full system access with all permissions",
                "permissions": {"*": ["*"]},
                "is_system_role": True
            },
            {
                "name": "Senior Analyst",
                "description": "Advanced operations with customer management access",
                "permissions": {
                    "cases": ["read", "write", "delete"],
                    "customers": ["read", "write"],
                    "gaps": ["read", "write"],
                    "documents": ["read", "write"],
                    "campaigns": ["read", "write"]
                },
                "is_system_role": True
            },
            {
                "name": "Ops Analyst",
                "description": "Standard operations analyst with case management",
                "permissions": {
                    "cases": ["read", "write"],
                    "customers": ["read"],
                    "gaps": ["read"],
                    "documents": ["read"]
                },
                "is_system_role": True
            },
            {
                "name": "Compliance Officer",
                "description": "Privacy and compliance oversight permissions",
                "permissions": {
                    "privacy": ["read", "write"],
                    "audit": ["read"],
                    "compliance": ["read", "write"],
                    "cases": ["read"]
                },
                "is_system_role": True
            },
            {
                "name": "Data Analyst",
                "description": "Analytics and insights access only",
                "permissions": {
                    "insights": ["read"],
                    "cohorts": ["read", "write"],
                    "experiments": ["read"],
                    "analytics": ["read"]
                },
                "is_system_role": True
            }
        ]
        
        created_roles = []
        for role_data in default_roles:
            role = Role(**role_data)
            session.add(role)
            created_roles.append(role)
        
        session.flush()  # Get IDs for roles
        
        # Create default admin user
        admin_users = session.query(User).join(User.user_roles).join(Role).filter(
            Role.name == "Admin Superuser"
        ).count()
        
        if admin_users == 0:
            admin_user = User(
                email="admin@secufi.com",
                password_hash=auth_service.hash_password("SecuFi@Admin123"),
                first_name="System",
                last_name="Administrator",
                is_active=True,
                is_verified=True
            )
            session.add(admin_user)
            session.flush()
            
            # Assign admin role
            admin_role = next(role for role in created_roles if role.name == "Admin Superuser")
            auth_service.assign_role_to_user(admin_user.id, admin_role.id, admin_user.id)
        
        # Create default system settings
        default_settings = [
            {
                "setting_key": "max_file_size",
                "setting_value": 52428800,  # 50MB
                "description": "Maximum file upload size in bytes"
            },
            {
                "setting_key": "session_timeout",
                "setting_value": 3600,  # 1 hour
                "description": "Session timeout in seconds"
            },
            {
                "setting_key": "max_login_attempts",
                "setting_value": 5,
                "description": "Maximum failed login attempts before lockout"
            },
            {
                "setting_key": "agent_timeout",
                "setting_value": 30,
                "description": "Agent response timeout in seconds"
            },
            {
                "setting_key": "default_pagination_size",
                "setting_value": 25,
                "description": "Default number of items per page"
            }
        ]
        
        for setting_data in default_settings:
            existing = session.query(SystemSetting).filter(
                SystemSetting.setting_key == setting_data["setting_key"]
            ).first()
            
            if not existing:
                setting = SystemSetting(**setting_data)
                session.add(setting)
        
        # Create default feature flags
        default_flags = [
            {
                "flag_name": "agent_suggestions",
                "description": "Enable AI agent suggestions in UI",
                "is_enabled": True
            },
            {
                "flag_name": "real_time_updates",
                "description": "Enable real-time WebSocket updates",
                "is_enabled": True
            },
            {
                "flag_name": "advanced_analytics",
                "description": "Enable advanced analytics features",
                "is_enabled": False
            },
            {
                "flag_name": "multi_agent_workflows",
                "description": "Enable multi-agent workflow orchestration",
                "is_enabled": True
            },
            {
                "flag_name": "automated_nudges",
                "description": "Enable automated nudge campaigns",
                "is_enabled": False
            }
        ]
        
        admin_user_id = session.query(User).filter(User.email == "admin@secufi.com").first().id
        
        for flag_data in default_flags:
            existing = session.query(FeatureFlag).filter(
                FeatureFlag.flag_name == flag_data["flag_name"]
            ).first()
            
            if not existing:
                flag = FeatureFlag(
                    created_by=admin_user_id,
                    **flag_data
                )
                session.add(flag)
        
        logger.info("Default system data inserted successfully")


# Database utilities
def reset_database():
    """Reset database (drop and recreate all tables)"""
    logger.warning("Resetting database - all data will be lost!")
    db_manager.drop_tables()
    init_database()


def backup_database(backup_path: str):
    """Create database backup (implementation depends on database type)"""
    # This would be implemented based on the specific database being used
    logger.info(f"Database backup functionality not implemented for {db_manager.engine.dialect.name}")


def get_database_stats() -> dict:
    """Get database statistics"""
    with db_manager.session_scope() as session:
        from src.models.database import (
            User, Customer, Case, Document, Gap, Campaign, Agent
        )
        
        stats = {
            "total_users": session.query(User).count(),
            "active_users": session.query(User).filter(User.is_active == True).count(),
            "total_customers": session.query(Customer).count(),
            "active_cases": session.query(Case).filter(Case.status.in_(['open', 'in_progress'])).count(),
            "pending_documents": session.query(Document).filter(Document.status == 'uploaded').count(),
            "open_gaps": session.query(Gap).filter(Gap.status == 'open').count(),
            "active_campaigns": session.query(Campaign).filter(Campaign.status == 'active').count(),
            "active_agents": session.query(Agent).filter(Agent.is_active == True).count(),
            "database_health": db_manager.health_check(),
            "connection_info": db_manager.get_connection_info()
        }
        
        return stats
