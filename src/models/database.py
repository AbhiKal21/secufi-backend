"""
SecuFi Admin Console - SQLAlchemy Database Models
Comprehensive database models for agentic intelligence system
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4
from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, 
    JSON, String, Text, UniqueConstraint, Index, text
)
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, backref
from sqlalchemy.sql import func

Base = declarative_base()


# =============================================
# CORE AUTHENTICATION & USER MANAGEMENT
# =============================================

class User(Base):
    """User model with comprehensive profile information"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(20))
    avatar_url = Column(Text)
    is_active = Column(Boolean, default=True, index=True)
    is_verified = Column(Boolean, default=False)
    last_login = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    updated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Relationships
    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    created_cases = relationship("Case", foreign_keys="Case.created_by", back_populates="creator")
    assigned_cases = relationship("Case", foreign_keys="Case.assigned_to", back_populates="assignee")
    
    def __repr__(self):
        return f"<User(email='{self.email}', name='{self.first_name} {self.last_name}')>"


class Role(Base):
    """Role model for role-based access control"""
    __tablename__ = "roles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    permissions = Column(JSON, nullable=False, default={})
    is_system_role = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user_roles = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Role(name='{self.name}')>"


class UserRole(Base):
    """User role assignment model"""
    __tablename__ = "user_roles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Relationships
    user = relationship("User", back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")
    
    __table_args__ = (UniqueConstraint('user_id', 'role_id', name='unique_user_role'),)


class RefreshToken(Base):
    """JWT refresh token model"""
    __tablename__ = "refresh_tokens"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash = Column(String(255), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    is_revoked = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    revoked_at = Column(DateTime(timezone=True))
    device_info = Column(JSON)
    
    # Relationships
    user = relationship("User", back_populates="refresh_tokens")


# =============================================
# CUSTOMER MANAGEMENT
# =============================================

class Customer(Base):
    """Customer model with comprehensive 360-degree view"""
    __tablename__ = "customers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20))
    date_of_birth = Column(DateTime)
    gender = Column(String(20))
    address = Column(JSON)
    kyc_status = Column(String(50), default='pending', index=True)
    risk_profile = Column(String(50), default='moderate')
    segment = Column(String(50), default='standard', index=True)
    status = Column(String(50), default='active', index=True)
    aum = Column(Float, default=0.00)
    onboarding_date = Column(DateTime)
    last_activity = Column(DateTime(timezone=True))
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    documents = relationship("CustomerDocument", back_populates="customer", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="customer")
    gaps = relationship("Gap", back_populates="customer", cascade="all, delete-orphan")
    campaign_recipients = relationship("CampaignRecipient", back_populates="customer")
    cohort_members = relationship("CohortMember", back_populates="customer")
    
    def __repr__(self):
        return f"<Customer(customer_id='{self.customer_id}', name='{self.first_name} {self.last_name}')>"


class CustomerDocument(Base):
    """Customer document model for KYC and compliance"""
    __tablename__ = "customer_documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    document_type = Column(String(100), nullable=False, index=True)
    file_path = Column(Text, nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size = Column(Integer)
    mime_type = Column(String(100))
    status = Column(String(50), default='pending', index=True)
    verification_result = Column(JSON)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))
    processed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    # Relationships
    customer = relationship("Customer", back_populates="documents")
    processor = relationship("User", foreign_keys=[processed_by])


# =============================================
# PARTNER MANAGEMENT
# =============================================

class Partner(Base):
    """Partner model for relationship management"""
    __tablename__ = "partners"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    partner_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(String(100), nullable=False)
    status = Column(String(50), default='active')
    contact_email = Column(String(255))
    contact_phone = Column(String(20))
    integration_status = Column(String(50), default='pending')
    api_credentials = Column(JSON)
    sla_config = Column(JSON)
    revenue_share = Column(Float)
    onboarding_date = Column(DateTime)
    contract_start_date = Column(DateTime)
    contract_end_date = Column(DateTime)
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    metrics = relationship("PartnerMetric", back_populates="partner", cascade="all, delete-orphan")
    cases = relationship("Case", back_populates="partner")


class PartnerMetric(Base):
    """Partner performance metrics model"""
    __tablename__ = "partner_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    partner_id = Column(UUID(as_uuid=True), ForeignKey("partners.id", ondelete="CASCADE"), nullable=False)
    metric_date = Column(DateTime, nullable=False)
    total_customers = Column(Integer, default=0)
    active_customers = Column(Integer, default=0)
    new_customers = Column(Integer, default=0)
    total_aum = Column(Float, default=0.00)
    revenue_generated = Column(Float, default=0.00)
    sla_compliance_score = Column(Float)
    api_uptime = Column(Float)
    avg_response_time = Column(Integer)
    error_rate = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    partner = relationship("Partner", back_populates="metrics")


# =============================================
# CASE MANAGEMENT SYSTEM
# =============================================

class Case(Base):
    """Case model for operational workflow management"""
    __tablename__ = "cases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    case_id = Column(String(50), unique=True, nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    partner_id = Column(UUID(as_uuid=True), ForeignKey("partners.id"))
    title = Column(String(255), nullable=False)
    description = Column(Text)
    type = Column(String(100), nullable=False, index=True)
    priority = Column(String(50), default='medium', index=True)
    status = Column(String(50), default='open', index=True)
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    due_date = Column(DateTime(timezone=True))
    resolution_notes = Column(Text)
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    resolved_at = Column(DateTime(timezone=True))
    closed_at = Column(DateTime(timezone=True))
    
    # Relationships
    customer = relationship("Customer", back_populates="cases")
    partner = relationship("Partner", back_populates="cases")
    assignee = relationship("User", foreign_keys=[assigned_to], back_populates="assigned_cases")
    creator = relationship("User", foreign_keys=[created_by], back_populates="created_cases")
    timeline = relationship("CaseTimeline", back_populates="case", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="case")
    playbook_executions = relationship("PlaybookExecution", back_populates="case")


class CaseTimeline(Base):
    """Case timeline model for tracking all activities"""
    __tablename__ = "case_timeline"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    actor_type = Column(String(50), nullable=False)
    actor_id = Column(UUID(as_uuid=True))
    agent_type = Column(String(100))
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    case = relationship("Case", back_populates="timeline")


# =============================================
# DOCUMENT PROCESSING PIPELINE
# =============================================

class Document(Base):
    """Document model for processing pipeline"""
    __tablename__ = "documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    document_id = Column(String(50), unique=True, nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"))
    file_path = Column(Text, nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size = Column(Integer)
    mime_type = Column(String(100))
    document_type = Column(String(100), index=True)
    status = Column(String(50), default='uploaded', index=True)
    parser_version = Column(String(50))
    parsing_result = Column(JSON)
    confidence_score = Column(Float)
    error_details = Column(JSON)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    processed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    processed_at = Column(DateTime(timezone=True))
    
    # Relationships
    customer = relationship("Customer")
    case = relationship("Case", back_populates="documents")
    uploader = relationship("User", foreign_keys=[uploaded_by])
    processor = relationship("User", foreign_keys=[processed_by])
    queue_entry = relationship("DocumentQueue", back_populates="document", uselist=False)


class DocumentQueue(Base):
    """Document processing queue model"""
    __tablename__ = "document_queue"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    priority = Column(Integer, default=5, index=True)
    status = Column(String(50), default='queued', index=True)
    assigned_worker = Column(String(100))
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    document = relationship("Document", back_populates="queue_entry")


# =============================================
# GAP DETECTION & MANAGEMENT
# =============================================

class Gap(Base):
    """Gap model for customer gap detection"""
    __tablename__ = "gaps"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    gap_id = Column(String(50), unique=True, nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    gap_type = Column(String(100), nullable=False, index=True)
    severity = Column(String(50), default='medium')
    status = Column(String(50), default='open', index=True)
    description = Column(Text)
    detected_by = Column(String(100))
    detection_confidence = Column(Float)
    resolution_steps = Column(JSON)
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    due_date = Column(DateTime(timezone=True))
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    resolved_at = Column(DateTime(timezone=True))
    
    # Relationships
    customer = relationship("Customer", back_populates="gaps")
    assignee = relationship("User", foreign_keys=[assigned_to])
    resolutions = relationship("GapResolution", back_populates="gap", cascade="all, delete-orphan")


class GapResolution(Base):
    """Gap resolution tracking model"""
    __tablename__ = "gap_resolutions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    gap_id = Column(UUID(as_uuid=True), ForeignKey("gaps.id", ondelete="CASCADE"), nullable=False)
    action_taken = Column(String(255), nullable=False)
    resolution_method = Column(String(100))
    notes = Column(Text)
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    gap = relationship("Gap", back_populates="resolutions")
    resolver = relationship("User", foreign_keys=[resolved_by])


# =============================================
# CAMPAIGN & NUDGE MANAGEMENT
# =============================================

class Campaign(Base):
    """Campaign model for marketing and nudges"""
    __tablename__ = "campaigns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    type = Column(String(100), nullable=False)
    channel = Column(String(50), nullable=False, index=True)
    status = Column(String(50), default='draft', index=True)
    target_segment = Column(JSON)
    message_template = Column(JSON)
    send_schedule = Column(JSON)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    scheduled_at = Column(DateTime(timezone=True))
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    approver = relationship("User", foreign_keys=[approved_by])
    recipients = relationship("CampaignRecipient", back_populates="campaign", cascade="all, delete-orphan")


class CampaignRecipient(Base):
    """Campaign recipient and delivery tracking model"""
    __tablename__ = "campaign_recipients"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    campaign_id = Column(UUID(as_uuid=True), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), default='pending', index=True)
    sent_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))
    opened_at = Column(DateTime(timezone=True))
    clicked_at = Column(DateTime(timezone=True))
    replied_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    meta_data = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    campaign = relationship("Campaign", back_populates="recipients")
    customer = relationship("Customer", back_populates="campaign_recipients")


# =============================================
# PLAYBOOK & WORKFLOW AUTOMATION
# =============================================

class Playbook(Base):
    """Playbook model for automated workflows"""
    __tablename__ = "playbooks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    playbook_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))
    version = Column(String(20), default='1.0')
    is_active = Column(Boolean, default=True)
    workflow_definition = Column(JSON, nullable=False)
    trigger_conditions = Column(JSON)
    success_criteria = Column(JSON)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    approver = relationship("User", foreign_keys=[approved_by])
    executions = relationship("PlaybookExecution", back_populates="playbook")


class PlaybookExecution(Base):
    """Playbook execution model"""
    __tablename__ = "playbook_executions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    execution_id = Column(String(50), unique=True, nullable=False)
    playbook_id = Column(UUID(as_uuid=True), ForeignKey("playbooks.id"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"))
    status = Column(String(50), default='running')
    current_step = Column(Integer, default=1)
    total_steps = Column(Integer)
    execution_context = Column(JSON, default={})
    started_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    error_details = Column(JSON)
    
    # Relationships
    playbook = relationship("Playbook", back_populates="executions")
    customer = relationship("Customer")
    case = relationship("Case", back_populates="playbook_executions")
    starter = relationship("User", foreign_keys=[started_by])


# =============================================
# AGENTIC INTELLIGENCE FRAMEWORK
# =============================================

class Agent(Base):
    """Agent definition and configuration model"""
    __tablename__ = "agents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    agent_type = Column(String(100), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    version = Column(String(20), default='1.0')
    configuration = Column(JSON, nullable=False)
    schema_definition = Column(JSON, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    observations = relationship("AgentObservation", back_populates="agent")
    commands = relationship("AgentCommand", back_populates="agent")
    responses = relationship("AgentResponse", back_populates="agent")


class AgentObservation(Base):
    """Agent observation model"""
    __tablename__ = "agent_observations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    observation_id = Column(String(50), unique=True, nullable=False)
    agent_type = Column(String(100), ForeignKey("agents.agent_type"), nullable=False)
    observation_type = Column(String(100), nullable=False, index=True)
    context = Column(JSON, nullable=False)
    payload = Column(JSON, nullable=False)
    source_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    source_entity_type = Column(String(100))
    source_entity_id = Column(UUID(as_uuid=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    agent = relationship("Agent", back_populates="observations")
    source_user = relationship("User", foreign_keys=[source_user_id])
    commands = relationship("AgentCommand", back_populates="observation")
    responses = relationship("AgentResponse", back_populates="observation")


class AgentCommand(Base):
    """Agent command model"""
    __tablename__ = "agent_commands"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    command_id = Column(String(50), unique=True, nullable=False)
    observation_id = Column(UUID(as_uuid=True), ForeignKey("agent_observations.id"))
    agent_type = Column(String(100), ForeignKey("agents.agent_type"), nullable=False)
    command_type = Column(String(100), nullable=False, index=True)
    command_payload = Column(JSON, nullable=False)
    confidence_score = Column(Float)
    requires_approval = Column(Boolean, default=True)
    status = Column(String(50), default='proposed', index=True)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    executed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    approval_notes = Column(Text)
    execution_result = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True))
    executed_at = Column(DateTime(timezone=True))
    
    # Relationships
    agent = relationship("Agent", back_populates="commands")
    observation = relationship("AgentObservation", back_populates="commands")
    approver = relationship("User", foreign_keys=[approved_by])
    executor = relationship("User", foreign_keys=[executed_by])
    responses = relationship("AgentResponse", back_populates="command")


class AgentResponse(Base):
    """Agent response model"""
    __tablename__ = "agent_responses"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    response_id = Column(String(50), unique=True, nullable=False)
    observation_id = Column(UUID(as_uuid=True), ForeignKey("agent_observations.id"))
    command_id = Column(UUID(as_uuid=True), ForeignKey("agent_commands.id"))
    agent_type = Column(String(100), ForeignKey("agents.agent_type"), nullable=False)
    response_type = Column(String(100), nullable=False)
    message = Column(Text)
    data = Column(JSON)
    confidence_score = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    agent = relationship("Agent", back_populates="responses")
    observation = relationship("AgentObservation", back_populates="responses")
    command = relationship("AgentCommand", back_populates="responses")


# =============================================
# ANALYTICS & INSIGHTS
# =============================================

class Cohort(Base):
    """Cohort model for customer segmentation"""
    __tablename__ = "cohorts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cohort_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    criteria = Column(JSON, nullable=False)
    size = Column(Integer, default=0)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    is_dynamic = Column(Boolean, default=False)
    last_updated = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    members = relationship("CohortMember", back_populates="cohort", cascade="all, delete-orphan")


class CohortMember(Base):
    """Cohort membership model"""
    __tablename__ = "cohort_members"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    cohort_id = Column(UUID(as_uuid=True), ForeignKey("cohorts.id", ondelete="CASCADE"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    added_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    cohort = relationship("Cohort", back_populates="members")
    customer = relationship("Customer", back_populates="cohort_members")
    
    __table_args__ = (UniqueConstraint('cohort_id', 'customer_id', name='unique_cohort_member'),)


class Experiment(Base):
    """Experiment model for A/B testing"""
    __tablename__ = "experiments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    experiment_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    hypothesis = Column(Text)
    status = Column(String(50), default='draft')
    experiment_config = Column(JSON, nullable=False)
    success_metrics = Column(JSON)
    start_date = Column(DateTime(timezone=True))
    end_date = Column(DateTime(timezone=True))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])


# =============================================
# COMPLIANCE & AUDIT
# =============================================

class AuditLog(Base):
    """Audit log model for all system activities"""
    __tablename__ = "audit_log"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    event_id = Column(String(50), unique=True, nullable=False)
    event_type = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(100), index=True)
    entity_id = Column(UUID(as_uuid=True), index=True)
    actor_type = Column(String(50), nullable=False)
    actor_id = Column(UUID(as_uuid=True), index=True)
    action = Column(String(255), nullable=False)
    details = Column(JSON)
    ip_address = Column(INET)
    user_agent = Column(Text)
    session_id = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    actor = relationship("User", foreign_keys=[actor_id])


class PrivacyRequest(Base):
    """Privacy request model for GDPR compliance"""
    __tablename__ = "privacy_requests"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    request_id = Column(String(50), unique=True, nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    request_type = Column(String(100), nullable=False)
    status = Column(String(50), default='pending')
    description = Column(Text)
    requested_by = Column(String(255))
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    due_date = Column(DateTime(timezone=True))
    completion_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    # Relationships
    customer = relationship("Customer")
    assignee = relationship("User", foreign_keys=[assigned_to])


# =============================================
# SYSTEM CONFIGURATION
# =============================================

class FeatureFlag(Base):
    """Feature flag model for system configuration"""
    __tablename__ = "feature_flags"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    flag_name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    is_enabled = Column(Boolean, default=False)
    rollout_percentage = Column(Integer, default=0)
    target_users = Column(JSON)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])


class SystemSetting(Base):
    """System settings model"""
    __tablename__ = "system_settings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    setting_key = Column(String(100), unique=True, nullable=False)
    setting_value = Column(JSON, nullable=False)
    description = Column(Text)
    is_encrypted = Column(Boolean, default=False)
    updated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    updater = relationship("User", foreign_keys=[updated_by])


# =============================================
# DATABASE INDEXES
# =============================================

# Additional indexes for performance optimization
Index('idx_cases_customer_status', Case.customer_id, Case.status)
Index('idx_cases_assigned_priority', Case.assigned_to, Case.priority)
Index('idx_documents_customer_type', Document.customer_id, Document.document_type)
Index('idx_gaps_customer_status', Gap.customer_id, Gap.status)
Index('idx_campaign_recipients_campaign_status', CampaignRecipient.campaign_id, CampaignRecipient.status)
Index('idx_agent_observations_type_created', AgentObservation.observation_type, AgentObservation.created_at)
Index('idx_agent_commands_type_status', AgentCommand.command_type, AgentCommand.status)
Index('idx_audit_log_entity_actor', AuditLog.entity_type, AuditLog.entity_id, AuditLog.actor_id)
