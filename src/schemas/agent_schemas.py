"""
SecuFi Admin Console - Pydantic AI Agent Schemas
Schema-first agent design for AG-UI protocol compliance
"""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, validator
from enum import Enum


# =============================================
# CORE AG-UI PROTOCOL SCHEMAS
# =============================================

class ObservationType(str, Enum):
    """Types of observations that can be sent to agents"""
    CASE_OPENED = "case_opened"
    CASE_UPDATED = "case_updated"
    CASE_ASSIGNED = "case_assigned"
    DOCUMENT_UPLOADED = "document_uploaded"
    DOCUMENT_PARSED = "document_parsed"
    DOCUMENT_FAILED = "document_failed"
    GAP_DETECTED = "gap_detected"
    GAP_RESOLVED = "gap_resolved"
    CUSTOMER_CREATED = "customer_created"
    CUSTOMER_UPDATED = "customer_updated"
    CAMPAIGN_CREATED = "campaign_created"
    CAMPAIGN_SENT = "campaign_sent"
    USER_LOGIN = "user_login"
    SYSTEM_ALERT = "system_alert"
    COMPLIANCE_VIOLATION = "compliance_violation"
    EMERGENCY_REQUEST = "emergency_request"


class CommandType(str, Enum):
    """Types of commands that agents can propose"""
    CREATE_CASE = "create_case"
    UPDATE_CASE = "update_case"
    ASSIGN_CASE = "assign_case"
    CLOSE_CASE = "close_case"
    SEND_NUDGE = "send_nudge"
    SCHEDULE_FOLLOWUP = "schedule_followup"
    CREATE_CAMPAIGN = "create_campaign"
    PROCESS_DOCUMENT = "process_document"
    RETRY_PARSING = "retry_parsing"
    ESCALATE_ISSUE = "escalate_issue"
    APPROVE_REQUEST = "approve_request"
    REJECT_REQUEST = "reject_request"
    GENERATE_REPORT = "generate_report"
    TRIGGER_PLAYBOOK = "trigger_playbook"
    SEND_ALERT = "send_alert"
    UPDATE_CUSTOMER = "update_customer"
    CREATE_GAP = "create_gap"
    RESOLVE_GAP = "resolve_gap"


class ResponseType(str, Enum):
    """Types of responses that agents can provide"""
    SUGGESTION = "suggestion"
    ANALYSIS = "analysis"
    ALERT = "alert"
    CONFIRMATION = "confirmation"
    ERROR = "error"
    PROGRESS_UPDATE = "progress_update"
    COMPLETION = "completion"
    RECOMMENDATION = "recommendation"


class CommandStatus(str, Enum):
    """Status of agent commands"""
    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AgentType(str, Enum):
    """Types of agents in the system"""
    PARSER_AGENT = "ParserAgent"
    GAP_AGENT = "GapAgent"
    NUDGE_AGENT = "NudgeAgent"
    AUDIT_AGENT = "AuditAgent"
    ANALYTICS_AGENT = "AnalyticsAgent"
    EMERGENCY_AGENT = "EmergencyAgent"
    TEMPLATE_AGENT = "TemplateAgent"
    FEATURE_FLAG_AGENT = "FeatureFlagAgent"


# =============================================
# BASE AG-UI PROTOCOL MODELS
# =============================================

class AGObservation(BaseModel):
    """Base observation model for AG-UI protocol"""
    observation_id: str = Field(default_factory=lambda: f"obs_{uuid4().hex[:8]}")
    observation_type: ObservationType
    agent_type: AgentType
    context: Dict[str, Any] = Field(default_factory=dict)
    payload: Dict[str, Any]
    source_user_id: Optional[UUID] = None
    source_entity_type: Optional[str] = None
    source_entity_id: Optional[UUID] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


class AGCommand(BaseModel):
    """Base command model for AG-UI protocol"""
    command_id: str = Field(default_factory=lambda: f"cmd_{uuid4().hex[:8]}")
    observation_id: Optional[str] = None
    agent_type: AgentType
    command_type: CommandType
    command_payload: Dict[str, Any]
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    requires_approval: bool = True
    status: CommandStatus = CommandStatus.PROPOSED
    reasoning: Optional[str] = None
    estimated_impact: Optional[str] = None
    risk_level: Literal["low", "medium", "high"] = "medium"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


class AGResponse(BaseModel):
    """Base response model for AG-UI protocol"""
    response_id: str = Field(default_factory=lambda: f"resp_{uuid4().hex[:8]}")
    observation_id: Optional[str] = None
    command_id: Optional[str] = None
    agent_type: AgentType
    response_type: ResponseType
    message: str
    data: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    success: bool = True
    error_details: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        use_enum_values = True


# =============================================
# PLAYBOOK SCHEMAS
# =============================================

class PlaybookStepAction(str, Enum):
    """Available playbook step actions"""
    ASSEMBLE_PACKET = "assemble_packet"
    DRAFT_NUDGE = "draft_nudge"
    SEND_NUDGE = "send_nudge"
    SCHEDULE_FOLLOWUP = "schedule_followup"
    PROCESS_DOCUMENT = "process_document"
    UPDATE_CASE = "update_case"
    NOTIFY_USER = "notify_user"
    WAIT_FOR_RESPONSE = "wait_for_response"
    ESCALATE = "escalate"
    COMPLETE_CASE = "complete_case"


class PlaybookStep(BaseModel):
    """Individual step in a playbook"""
    id: str
    name: str
    action: PlaybookStepAction
    inputs: Dict[str, Any] = Field(default_factory=dict)
    outputs: Dict[str, Any] = Field(default_factory=dict)
    require_approval: bool = True
    timeout_seconds: Optional[int] = None
    retry_count: int = 0
    max_retries: int = 3
    conditions: Optional[Dict[str, Any]] = None
    
    class Config:
        use_enum_values = True


class Playbook(BaseModel):
    """Complete playbook definition"""
    playbook_id: str
    name: str
    description: Optional[str] = None
    version: str = "1.0"
    category: Optional[str] = None
    steps: List[PlaybookStep]
    trigger_conditions: Optional[Dict[str, Any]] = None
    success_criteria: Optional[Dict[str, Any]] = None
    is_active: bool = True
    created_by: UUID
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PlaybookExecution(BaseModel):
    """Playbook execution instance"""
    execution_id: str = Field(default_factory=lambda: f"exec_{uuid4().hex[:8]}")
    playbook_id: str
    customer_id: Optional[UUID] = None
    case_id: Optional[UUID] = None
    status: Literal["running", "completed", "failed", "cancelled"] = "running"
    current_step: int = 1
    total_steps: int
    execution_context: Dict[str, Any] = Field(default_factory=dict)
    started_by: UUID
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error_details: Optional[Dict[str, Any]] = None


# =============================================
# AGENT-SPECIFIC SCHEMAS
# =============================================

class ParserAgentObservation(AGObservation):
    """Parser Agent specific observation"""
    agent_type: Literal[AgentType.PARSER_AGENT] = AgentType.PARSER_AGENT
    
    @validator('observation_type')
    def validate_observation_type(cls, v):
        valid_types = [
            ObservationType.DOCUMENT_UPLOADED,
            ObservationType.DOCUMENT_FAILED,
            ObservationType.SYSTEM_ALERT
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid observation type for ParserAgent: {v}")
        return v


class ParserAgentCommand(AGCommand):
    """Parser Agent specific command"""
    agent_type: Literal[AgentType.PARSER_AGENT] = AgentType.PARSER_AGENT
    
    @validator('command_type')
    def validate_command_type(cls, v):
        valid_types = [
            CommandType.PROCESS_DOCUMENT,
            CommandType.RETRY_PARSING,
            CommandType.ESCALATE_ISSUE,
            CommandType.CREATE_CASE
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid command type for ParserAgent: {v}")
        return v


class GapAgentObservation(AGObservation):
    """Gap Agent specific observation"""
    agent_type: Literal[AgentType.GAP_AGENT] = AgentType.GAP_AGENT
    
    @validator('observation_type')
    def validate_observation_type(cls, v):
        valid_types = [
            ObservationType.CUSTOMER_CREATED,
            ObservationType.CUSTOMER_UPDATED,
            ObservationType.DOCUMENT_PARSED,
            ObservationType.GAP_DETECTED
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid observation type for GapAgent: {v}")
        return v


class GapAgentCommand(AGCommand):
    """Gap Agent specific command"""
    agent_type: Literal[AgentType.GAP_AGENT] = AgentType.GAP_AGENT
    
    @validator('command_type')
    def validate_command_type(cls, v):
        valid_types = [
            CommandType.CREATE_GAP,
            CommandType.RESOLVE_GAP,
            CommandType.SEND_NUDGE,
            CommandType.TRIGGER_PLAYBOOK
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid command type for GapAgent: {v}")
        return v


class NudgeAgentObservation(AGObservation):
    """Nudge Agent specific observation"""
    agent_type: Literal[AgentType.NUDGE_AGENT] = AgentType.NUDGE_AGENT
    
    @validator('observation_type')
    def validate_observation_type(cls, v):
        valid_types = [
            ObservationType.GAP_DETECTED,
            ObservationType.CAMPAIGN_CREATED,
            ObservationType.CUSTOMER_UPDATED
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid observation type for NudgeAgent: {v}")
        return v


class NudgeAgentCommand(AGCommand):
    """Nudge Agent specific command"""
    agent_type: Literal[AgentType.NUDGE_AGENT] = AgentType.NUDGE_AGENT
    
    @validator('command_type')
    def validate_command_type(cls, v):
        valid_types = [
            CommandType.SEND_NUDGE,
            CommandType.CREATE_CAMPAIGN,
            CommandType.SCHEDULE_FOLLOWUP
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid command type for NudgeAgent: {v}")
        return v


class AuditAgentObservation(AGObservation):
    """Audit Agent specific observation"""
    agent_type: Literal[AgentType.AUDIT_AGENT] = AgentType.AUDIT_AGENT
    
    @validator('observation_type')
    def validate_observation_type(cls, v):
        valid_types = [
            ObservationType.USER_LOGIN,
            ObservationType.CASE_UPDATED,
            ObservationType.COMPLIANCE_VIOLATION,
            ObservationType.EMERGENCY_REQUEST
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid observation type for AuditAgent: {v}")
        return v


class AuditAgentCommand(AGCommand):
    """Audit Agent specific command"""
    agent_type: Literal[AgentType.AUDIT_AGENT] = AgentType.AUDIT_AGENT
    
    @validator('command_type')
    def validate_command_type(cls, v):
        valid_types = [
            CommandType.SEND_ALERT,
            CommandType.ESCALATE_ISSUE,
            CommandType.APPROVE_REQUEST,
            CommandType.REJECT_REQUEST
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid command type for AuditAgent: {v}")
        return v


# =============================================
# AGENT CONTEXT SCHEMAS
# =============================================

class AgentContext(BaseModel):
    """Base context for agent operations"""
    user_id: Optional[UUID] = None
    session_id: Optional[str] = None
    customer_id: Optional[UUID] = None
    case_id: Optional[UUID] = None
    partner_id: Optional[UUID] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CaseContext(AgentContext):
    """Context specific to case operations"""
    case_type: Optional[str] = None
    case_priority: Optional[str] = None
    case_status: Optional[str] = None
    assigned_to: Optional[UUID] = None
    due_date: Optional[datetime] = None


class CustomerContext(AgentContext):
    """Context specific to customer operations"""
    customer_segment: Optional[str] = None
    kyc_status: Optional[str] = None
    risk_profile: Optional[str] = None
    aum: Optional[float] = None
    last_activity: Optional[datetime] = None


class DocumentContext(AgentContext):
    """Context specific to document operations"""
    document_type: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    parser_version: Optional[str] = None
    confidence_score: Optional[float] = None


# =============================================
# AGENT CONFIGURATION SCHEMAS
# =============================================

class AgentConfiguration(BaseModel):
    """Base agent configuration"""
    agent_type: AgentType
    name: str
    description: Optional[str] = None
    version: str = "1.0"
    is_active: bool = True
    timeout_seconds: int = 30
    max_retries: int = 3
    confidence_threshold: float = 0.7
    model_config: Dict[str, Any] = Field(default_factory=dict)
    custom_config: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True


class ParserAgentConfig(AgentConfiguration):
    """Parser Agent specific configuration"""
    agent_type: Literal[AgentType.PARSER_AGENT] = AgentType.PARSER_AGENT
    supported_formats: List[str] = ["pdf", "doc", "docx", "txt", "jpg", "png"]
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    ocr_enabled: bool = True
    language_detection: bool = True


class GapAgentConfig(AgentConfiguration):
    """Gap Agent specific configuration"""
    agent_type: Literal[AgentType.GAP_AGENT] = AgentType.GAP_AGENT
    gap_types: List[str] = ["nominee_missing", "tax_document", "kyc_incomplete"]
    severity_threshold: float = 0.8
    auto_resolution: bool = False
    cohort_analysis: bool = True


class NudgeAgentConfig(AgentConfiguration):
    """Nudge Agent specific configuration"""
    agent_type: Literal[AgentType.NUDGE_AGENT] = AgentType.NUDGE_AGENT
    channels: List[str] = ["whatsapp", "email", "sms", "push"]
    personalization: bool = True
    a_b_testing: bool = True
    send_time_optimization: bool = True


# =============================================
# WEBSOCKET EVENT SCHEMAS
# =============================================

class WebSocketEvent(BaseModel):
    """Base WebSocket event schema"""
    event_type: str
    event_id: str = Field(default_factory=lambda: f"evt_{uuid4().hex[:8]}")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: Dict[str, Any] = Field(default_factory=dict)
    user_id: Optional[UUID] = None
    session_id: Optional[str] = None


class AgentEventUpdate(WebSocketEvent):
    """Agent event update for real-time UI"""
    event_type: Literal["agent_event"] = "agent_event"
    agent_type: AgentType
    observation_id: Optional[str] = None
    command_id: Optional[str] = None
    response_id: Optional[str] = None
    status: str
    message: str


class CaseEventUpdate(WebSocketEvent):
    """Case event update for real-time UI"""
    event_type: Literal["case_event"] = "case_event"
    case_id: UUID
    case_status: str
    assigned_to: Optional[UUID] = None
    priority: Optional[str] = None


class SystemEventUpdate(WebSocketEvent):
    """System event update for real-time UI"""
    event_type: Literal["system_event"] = "system_event"
    severity: Literal["info", "warning", "error", "critical"] = "info"
    component: str
    message: str
