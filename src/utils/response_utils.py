"""
SecuFi Admin Console - Response Utilities
Standardized API response formatting and utilities
"""

import math
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from flask import jsonify
from pydantic import BaseModel


class APIResponse(BaseModel):
    """Standard API response model"""
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    error: Optional[Dict[str, Any]] = None
    timestamp: datetime
    request_id: Optional[str] = None


class PaginatedResponse(BaseModel):
    """Paginated API response model"""
    success: bool = True
    data: List[Any]
    pagination: Dict[str, Any]
    message: Optional[str] = None
    timestamp: datetime


def success_response(
    data: Any = None,
    message: str = "Success",
    status_code: int = 200,
    request_id: Optional[str] = None
) -> tuple:
    """Create standardized success response"""
    response = APIResponse(
        success=True,
        data=data,
        message=message,
        timestamp=datetime.utcnow(),
        request_id=request_id
    )
    
    return jsonify(response.dict(exclude_none=True)), status_code


def error_response(
    error: str,
    message: str,
    status_code: int = 400,
    details: Optional[Dict] = None,
    request_id: Optional[str] = None
) -> tuple:
    """Create standardized error response"""
    error_data = {
        "error": error,
        "message": message
    }
    
    if details:
        error_data["details"] = details
    
    response = APIResponse(
        success=False,
        error=error_data,
        timestamp=datetime.utcnow(),
        request_id=request_id
    )
    
    return jsonify(response.dict(exclude_none=True)), status_code


def paginated_response(
    data: List[Any],
    total: int,
    page: int,
    page_size: int,
    message: str = "Success",
    request_id: Optional[str] = None
) -> tuple:
    """Create standardized paginated response"""
    total_pages = math.ceil(total / page_size) if page_size > 0 else 0
    
    pagination = {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1,
        "next_page": page + 1 if page < total_pages else None,
        "prev_page": page - 1 if page > 1 else None
    }
    
    response = PaginatedResponse(
        data=data,
        pagination=pagination,
        message=message,
        timestamp=datetime.utcnow()
    )
    
    return jsonify(response.dict(exclude_none=True)), 200


def validation_error_response(
    validation_errors: List[Dict],
    message: str = "Validation failed",
    request_id: Optional[str] = None
) -> tuple:
    """Create validation error response"""
    return error_response(
        error="validation_error",
        message=message,
        status_code=422,
        details={"validation_errors": validation_errors},
        request_id=request_id
    )


def not_found_response(
    resource: str = "Resource",
    resource_id: Optional[Union[str, UUID]] = None,
    request_id: Optional[str] = None
) -> tuple:
    """Create not found error response"""
    message = f"{resource} not found"
    if resource_id:
        message += f" (ID: {resource_id})"
    
    return error_response(
        error="not_found",
        message=message,
        status_code=404,
        request_id=request_id
    )


def unauthorized_response(
    message: str = "Authentication required",
    request_id: Optional[str] = None
) -> tuple:
    """Create unauthorized error response"""
    return error_response(
        error="unauthorized",
        message=message,
        status_code=401,
        request_id=request_id
    )


def forbidden_response(
    message: str = "Insufficient permissions",
    request_id: Optional[str] = None
) -> tuple:
    """Create forbidden error response"""
    return error_response(
        error="forbidden",
        message=message,
        status_code=403,
        request_id=request_id
    )


def conflict_response(
    message: str = "Resource conflict",
    request_id: Optional[str] = None
) -> tuple:
    """Create conflict error response"""
    return error_response(
        error="conflict",
        message=message,
        status_code=409,
        request_id=request_id
    )


def rate_limit_response(
    message: str = "Rate limit exceeded",
    retry_after: Optional[int] = None,
    request_id: Optional[str] = None
) -> tuple:
    """Create rate limit error response"""
    details = {}
    if retry_after:
        details["retry_after"] = retry_after
    
    return error_response(
        error="rate_limit_exceeded",
        message=message,
        status_code=429,
        details=details if details else None,
        request_id=request_id
    )


def internal_error_response(
    message: str = "Internal server error",
    request_id: Optional[str] = None
) -> tuple:
    """Create internal server error response"""
    return error_response(
        error="internal_error",
        message=message,
        status_code=500,
        request_id=request_id
    )


def service_unavailable_response(
    message: str = "Service temporarily unavailable",
    request_id: Optional[str] = None
) -> tuple:
    """Create service unavailable error response"""
    return error_response(
        error="service_unavailable",
        message=message,
        status_code=503,
        request_id=request_id
    )


# =============================================
# RESPONSE FORMATTERS
# =============================================

def format_user_response(user, roles=None, permissions=None) -> Dict:
    """Format user data for API response"""
    return {
        "id": str(user.id),
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "phone": user.phone,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "created_at": user.created_at.isoformat(),
        "roles": [role.name for role in roles] if roles else [],
        "permissions": permissions or {}
    }


def format_case_response(case) -> Dict:
    """Format case data for API response"""
    return {
        "id": str(case.id),
        "case_id": case.case_id,
        "customer_id": str(case.customer_id) if case.customer_id else None,
        "partner_id": str(case.partner_id) if case.partner_id else None,
        "title": case.title,
        "description": case.description,
        "type": case.type,
        "priority": case.priority,
        "status": case.status,
        "assigned_to": str(case.assigned_to) if case.assigned_to else None,
        "created_by": str(case.created_by),
        "due_date": case.due_date.isoformat() if case.due_date else None,
        "resolution_notes": case.resolution_notes,
        "metadata": case.metadata,
        "created_at": case.created_at.isoformat(),
        "updated_at": case.updated_at.isoformat(),
        "resolved_at": case.resolved_at.isoformat() if case.resolved_at else None,
        "closed_at": case.closed_at.isoformat() if case.closed_at else None
    }


def format_customer_response(customer) -> Dict:
    """Format customer data for API response"""
    return {
        "id": str(customer.id),
        "customer_id": customer.customer_id,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "phone": customer.phone,
        "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
        "gender": customer.gender,
        "address": customer.address,
        "kyc_status": customer.kyc_status,
        "risk_profile": customer.risk_profile,
        "segment": customer.segment,
        "status": customer.status,
        "aum": float(customer.aum) if customer.aum else 0.0,
        "onboarding_date": customer.onboarding_date.isoformat() if customer.onboarding_date else None,
        "last_activity": customer.last_activity.isoformat() if customer.last_activity else None,
        "metadata": customer.metadata,
        "created_at": customer.created_at.isoformat(),
        "updated_at": customer.updated_at.isoformat()
    }


def format_document_response(document) -> Dict:
    """Format document data for API response"""
    return {
        "id": str(document.id),
        "document_id": document.document_id,
        "customer_id": str(document.customer_id) if document.customer_id else None,
        "case_id": str(document.case_id) if document.case_id else None,
        "file_name": document.file_name,
        "file_size": document.file_size,
        "mime_type": document.mime_type,
        "document_type": document.document_type,
        "status": document.status,
        "parser_version": document.parser_version,
        "parsing_result": document.parsing_result,
        "confidence_score": float(document.confidence_score) if document.confidence_score else None,
        "error_details": document.error_details,
        "retry_count": document.retry_count,
        "max_retries": document.max_retries,
        "uploaded_by": str(document.uploaded_by) if document.uploaded_by else None,
        "processed_by": str(document.processed_by) if document.processed_by else None,
        "created_at": document.created_at.isoformat(),
        "updated_at": document.updated_at.isoformat(),
        "processed_at": document.processed_at.isoformat() if document.processed_at else None
    }


def format_gap_response(gap) -> Dict:
    """Format gap data for API response"""
    return {
        "id": str(gap.id),
        "gap_id": gap.gap_id,
        "customer_id": str(gap.customer_id),
        "gap_type": gap.gap_type,
        "severity": gap.severity,
        "status": gap.status,
        "description": gap.description,
        "detected_by": gap.detected_by,
        "detection_confidence": float(gap.detection_confidence) if gap.detection_confidence else None,
        "resolution_steps": gap.resolution_steps,
        "assigned_to": str(gap.assigned_to) if gap.assigned_to else None,
        "due_date": gap.due_date.isoformat() if gap.due_date else None,
        "metadata": gap.metadata,
        "created_at": gap.created_at.isoformat(),
        "updated_at": gap.updated_at.isoformat(),
        "resolved_at": gap.resolved_at.isoformat() if gap.resolved_at else None
    }


def format_campaign_response(campaign) -> Dict:
    """Format campaign data for API response"""
    return {
        "id": str(campaign.id),
        "campaign_id": campaign.campaign_id,
        "name": campaign.name,
        "description": campaign.description,
        "type": campaign.type,
        "channel": campaign.channel,
        "status": campaign.status,
        "target_segment": campaign.target_segment,
        "message_template": campaign.message_template,
        "send_schedule": campaign.send_schedule,
        "created_by": str(campaign.created_by),
        "approved_by": str(campaign.approved_by) if campaign.approved_by else None,
        "scheduled_at": campaign.scheduled_at.isoformat() if campaign.scheduled_at else None,
        "started_at": campaign.started_at.isoformat() if campaign.started_at else None,
        "completed_at": campaign.completed_at.isoformat() if campaign.completed_at else None,
        "metadata": campaign.metadata,
        "created_at": campaign.created_at.isoformat(),
        "updated_at": campaign.updated_at.isoformat()
    }


def format_agent_observation_response(observation) -> Dict:
    """Format agent observation data for API response"""
    return {
        "id": str(observation.id),
        "observation_id": observation.observation_id,
        "agent_type": observation.agent_type,
        "observation_type": observation.observation_type,
        "context": observation.context,
        "payload": observation.payload,
        "source_user_id": str(observation.source_user_id) if observation.source_user_id else None,
        "source_entity_type": observation.source_entity_type,
        "source_entity_id": str(observation.source_entity_id) if observation.source_entity_id else None,
        "created_at": observation.created_at.isoformat()
    }


def format_agent_command_response(command) -> Dict:
    """Format agent command data for API response"""
    return {
        "id": str(command.id),
        "command_id": command.command_id,
        "observation_id": str(command.observation_id) if command.observation_id else None,
        "agent_type": command.agent_type,
        "command_type": command.command_type,
        "command_payload": command.command_payload,
        "confidence_score": float(command.confidence_score) if command.confidence_score else None,
        "requires_approval": command.requires_approval,
        "status": command.status,
        "approved_by": str(command.approved_by) if command.approved_by else None,
        "executed_by": str(command.executed_by) if command.executed_by else None,
        "approval_notes": command.approval_notes,
        "execution_result": command.execution_result,
        "created_at": command.created_at.isoformat(),
        "approved_at": command.approved_at.isoformat() if command.approved_at else None,
        "executed_at": command.executed_at.isoformat() if command.executed_at else None
    }


# =============================================
# UTILITY FUNCTIONS
# =============================================

def serialize_datetime(dt: Optional[datetime]) -> Optional[str]:
    """Serialize datetime to ISO format string"""
    return dt.isoformat() if dt else None


def serialize_uuid(uuid_obj: Optional[UUID]) -> Optional[str]:
    """Serialize UUID to string"""
    return str(uuid_obj) if uuid_obj else None


def clean_dict(data: Dict) -> Dict:
    """Remove None values from dictionary"""
    return {k: v for k, v in data.items() if v is not None}


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    
    return f"{s} {size_names[i]}"


def calculate_percentage(part: int, total: int) -> float:
    """Calculate percentage with safe division"""
    if total == 0:
        return 0.0
    return round((part / total) * 100, 2)


def format_duration(seconds: int) -> str:
    """Format duration in human readable format"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes}m"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours}h"
    else:
        days = seconds // 86400
        return f"{days}d"
