"""
SecuFi Admin Console - Validation Utilities
Request validation and data sanitization utilities
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Type, Union
from uuid import UUID

from flask import Request
from pydantic import BaseModel, ValidationError


class ValidationException(Exception):
    """Custom validation exception"""
    def __init__(self, errors: List[Dict]):
        self.errors = errors
        super().__init__(f"Validation failed: {len(errors)} errors")


def validate_request_json(request: Request, model: Type[BaseModel]) -> BaseModel:
    """Validate request JSON against Pydantic model"""
    try:
        data = request.get_json()
        if data is None:
            raise ValidationException([{
                "field": "body",
                "message": "Request body must be valid JSON",
                "value": None
            }])
        
        return model(**data)
    
    except ValidationError as e:
        errors = []
        for error in e.errors():
            field = ".".join(str(loc) for loc in error["loc"])
            errors.append({
                "field": field,
                "message": error["msg"],
                "value": error.get("input")
            })
        raise ValidationException(errors)
    
    except Exception as e:
        raise ValidationException([{
            "field": "body",
            "message": f"Invalid request data: {str(e)}",
            "value": None
        }])


def validate_uuid(value: str, field_name: str = "id") -> UUID:
    """Validate UUID string"""
    try:
        return UUID(value)
    except (ValueError, TypeError):
        raise ValidationException([{
            "field": field_name,
            "message": "Invalid UUID format",
            "value": value
        }])


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_phone(phone: str) -> bool:
    """Validate phone number format"""
    # Remove all non-digit characters
    digits_only = re.sub(r'\D', '', phone)
    
    # Check if it's a valid length (10-15 digits)
    return 10 <= len(digits_only) <= 15


def validate_password_strength(password: str) -> List[str]:
    """Validate password strength and return list of issues"""
    issues = []
    
    if len(password) < 8:
        issues.append("Password must be at least 8 characters long")
    
    if len(password) > 128:
        issues.append("Password must be no more than 128 characters long")
    
    if not re.search(r'[A-Z]', password):
        issues.append("Password must contain at least one uppercase letter")
    
    if not re.search(r'[a-z]', password):
        issues.append("Password must contain at least one lowercase letter")
    
    if not re.search(r'\d', password):
        issues.append("Password must contain at least one digit")
    
    if not re.search(r'[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', password):
        issues.append("Password must contain at least one special character")
    
    # Check for common patterns
    if re.search(r'(.)\1{2,}', password):
        issues.append("Password should not contain repeated characters")
    
    if re.search(r'(012|123|234|345|456|567|678|789|890)', password):
        issues.append("Password should not contain sequential numbers")
    
    if re.search(r'(abc|bcd|cde|def|efg|fgh|ghi|hij|ijk|jkl|klm|lmn|mno|nop|opq|pqr|qrs|rst|stu|tuv|uvw|vwx|wxy|xyz)', password.lower()):
        issues.append("Password should not contain sequential letters")
    
    return issues


def validate_file_upload(file_data: Dict) -> List[str]:
    """Validate file upload data"""
    issues = []
    
    if not file_data.get('filename'):
        issues.append("Filename is required")
    
    if not file_data.get('content_type'):
        issues.append("Content type is required")
    
    file_size = file_data.get('size', 0)
    max_size = 50 * 1024 * 1024  # 50MB
    
    if file_size > max_size:
        issues.append(f"File size exceeds maximum limit of {max_size // (1024*1024)}MB")
    
    # Validate file extension
    filename = file_data.get('filename', '')
    allowed_extensions = {
        'pdf', 'doc', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'gif',
        'csv', 'xlsx', 'xls', 'json', 'xml'
    }
    
    if '.' in filename:
        extension = filename.rsplit('.', 1)[1].lower()
        if extension not in allowed_extensions:
            issues.append(f"File type '{extension}' is not allowed")
    else:
        issues.append("File must have a valid extension")
    
    return issues


def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
    """Sanitize string input"""
    if not isinstance(value, str):
        return str(value)
    
    # Remove leading/trailing whitespace
    sanitized = value.strip()
    
    # Remove null bytes
    sanitized = sanitized.replace('\x00', '')
    
    # Limit length if specified
    if max_length and len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    return sanitized


def sanitize_html(value: str) -> str:
    """Basic HTML sanitization"""
    # Remove potentially dangerous HTML tags
    dangerous_tags = [
        'script', 'iframe', 'object', 'embed', 'form', 'input',
        'button', 'textarea', 'select', 'option', 'link', 'meta'
    ]
    
    sanitized = value
    for tag in dangerous_tags:
        pattern = rf'<{tag}[^>]*>.*?</{tag}>'
        sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE | re.DOTALL)
        
        # Also remove self-closing tags
        pattern = rf'<{tag}[^>]*/?>'
        sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
    
    return sanitized


def validate_date_range(start_date: datetime, end_date: datetime) -> List[str]:
    """Validate date range"""
    issues = []
    
    if start_date >= end_date:
        issues.append("Start date must be before end date")
    
    # Check if dates are not too far in the future
    max_future_date = datetime.utcnow().replace(year=datetime.utcnow().year + 10)
    
    if start_date > max_future_date or end_date > max_future_date:
        issues.append("Dates cannot be more than 10 years in the future")
    
    # Check if dates are not too far in the past
    min_past_date = datetime.utcnow().replace(year=1900)
    
    if start_date < min_past_date or end_date < min_past_date:
        issues.append("Dates cannot be before year 1900")
    
    return issues


def validate_pagination_params(page: int, page_size: int) -> List[str]:
    """Validate pagination parameters"""
    issues = []
    
    if page < 1:
        issues.append("Page number must be at least 1")
    
    if page_size < 1:
        issues.append("Page size must be at least 1")
    
    if page_size > 100:
        issues.append("Page size cannot exceed 100")
    
    return issues


def validate_search_query(query: str) -> List[str]:
    """Validate search query"""
    issues = []
    
    if len(query) < 2:
        issues.append("Search query must be at least 2 characters long")
    
    if len(query) > 100:
        issues.append("Search query cannot exceed 100 characters")
    
    # Check for potentially dangerous patterns
    dangerous_patterns = [
        r'<script',
        r'javascript:',
        r'vbscript:',
        r'onload=',
        r'onerror=',
        r'onclick='
    ]
    
    for pattern in dangerous_patterns:
        if re.search(pattern, query, re.IGNORECASE):
            issues.append("Search query contains invalid characters")
            break
    
    return issues


def validate_json_structure(data: Dict, required_fields: List[str]) -> List[str]:
    """Validate JSON structure has required fields"""
    issues = []
    
    for field in required_fields:
        if field not in data:
            issues.append(f"Required field '{field}' is missing")
        elif data[field] is None:
            issues.append(f"Required field '{field}' cannot be null")
    
    return issues


def validate_enum_value(value: str, allowed_values: List[str], field_name: str) -> List[str]:
    """Validate enum value"""
    issues = []
    
    if value not in allowed_values:
        issues.append(f"Invalid value for {field_name}. Allowed values: {', '.join(allowed_values)}")
    
    return issues


def validate_numeric_range(value: Union[int, float], min_val: Optional[Union[int, float]] = None, 
                          max_val: Optional[Union[int, float]] = None, field_name: str = "value") -> List[str]:
    """Validate numeric value is within range"""
    issues = []
    
    if min_val is not None and value < min_val:
        issues.append(f"{field_name} must be at least {min_val}")
    
    if max_val is not None and value > max_val:
        issues.append(f"{field_name} cannot exceed {max_val}")
    
    return issues


def validate_array_length(arr: List, min_length: Optional[int] = None, 
                         max_length: Optional[int] = None, field_name: str = "array") -> List[str]:
    """Validate array length"""
    issues = []
    
    if min_length is not None and len(arr) < min_length:
        issues.append(f"{field_name} must contain at least {min_length} items")
    
    if max_length is not None and len(arr) > max_length:
        issues.append(f"{field_name} cannot contain more than {max_length} items")
    
    return issues


def validate_permissions_format(permissions: Dict[str, List[str]]) -> List[str]:
    """Validate permissions dictionary format"""
    issues = []
    
    valid_actions = ['read', 'write', 'delete', 'create', 'update', '*']
    
    for resource, actions in permissions.items():
        if not isinstance(actions, list):
            issues.append(f"Actions for resource '{resource}' must be a list")
            continue
        
        for action in actions:
            if action not in valid_actions:
                issues.append(f"Invalid action '{action}' for resource '{resource}'")
    
    return issues


def validate_metadata_format(metadata: Dict) -> List[str]:
    """Validate metadata dictionary format"""
    issues = []
    
    # Check for maximum nesting depth
    def check_depth(obj, current_depth=0, max_depth=5):
        if current_depth > max_depth:
            return False
        
        if isinstance(obj, dict):
            return all(check_depth(v, current_depth + 1, max_depth) for v in obj.values())
        elif isinstance(obj, list):
            return all(check_depth(item, current_depth + 1, max_depth) for item in obj)
        
        return True
    
    if not check_depth(metadata):
        issues.append("Metadata nesting depth cannot exceed 5 levels")
    
    # Check for maximum size (approximate)
    import json
    try:
        json_str = json.dumps(metadata)
        if len(json_str) > 10000:  # 10KB limit
            issues.append("Metadata size cannot exceed 10KB")
    except (TypeError, ValueError):
        issues.append("Metadata must be JSON serializable")
    
    return issues


# =============================================
# CUSTOM VALIDATORS
# =============================================

class CustomValidators:
    """Collection of custom validation functions"""
    
    @staticmethod
    def validate_case_priority(priority: str) -> bool:
        """Validate case priority value"""
        valid_priorities = ['low', 'medium', 'high', 'critical']
        return priority.lower() in valid_priorities
    
    @staticmethod
    def validate_case_status(status: str) -> bool:
        """Validate case status value"""
        valid_statuses = ['open', 'in_progress', 'pending_customer', 'resolved', 'closed']
        return status.lower() in valid_statuses
    
    @staticmethod
    def validate_customer_segment(segment: str) -> bool:
        """Validate customer segment value"""
        valid_segments = ['basic', 'standard', 'premium', 'vip']
        return segment.lower() in valid_segments
    
    @staticmethod
    def validate_kyc_status(status: str) -> bool:
        """Validate KYC status value"""
        valid_statuses = ['pending', 'in_progress', 'completed', 'rejected']
        return status.lower() in valid_statuses
    
    @staticmethod
    def validate_campaign_channel(channel: str) -> bool:
        """Validate campaign channel value"""
        valid_channels = ['whatsapp', 'email', 'sms', 'push']
        return channel.lower() in valid_channels
    
    @staticmethod
    def validate_agent_type(agent_type: str) -> bool:
        """Validate agent type value"""
        valid_types = [
            'ParserAgent', 'GapAgent', 'NudgeAgent', 'AuditAgent',
            'AnalyticsAgent', 'EmergencyAgent'
        ]
        return agent_type in valid_types
    
    @staticmethod
    def validate_document_type(doc_type: str) -> bool:
        """Validate document type value"""
        valid_types = [
            'passport', 'license', 'utility_bill', 'bank_statement',
            'tax_form', 'identity_proof', 'address_proof', 'income_proof'
        ]
        return doc_type.lower() in valid_types


def get_validation_summary(errors: List[str]) -> Dict[str, Any]:
    """Get validation summary from error list"""
    return {
        "is_valid": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors
    }
