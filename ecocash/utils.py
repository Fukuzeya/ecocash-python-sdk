"""
Utility functions for EcoCash SDK

Provides helper functions for common operations.
"""

import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional, Union
from uuid import uuid4


def generate_uuid() -> str:
    """
    Generate a new UUID string.
    
    Returns:
        UUID string in standard format
    """
    return str(uuid4())


def get_timestamp() -> str:
    """
    Get current timestamp in ISO format.
    
    Returns:
        ISO formatted timestamp string
    """
    return datetime.now(timezone.utc).isoformat()


def format_amount(amount: Union[float, Decimal]) -> str:
    """
    Format amount for display.
    
    Args:
        amount: Amount to format
        
    Returns:
        Formatted amount string with 2 decimal places
        
    Examples:
        >>> format_amount(10.5)
        "10.50"
        >>> format_amount(Decimal("10.00"))
        "10.00"
    """
    decimal_amount = Decimal(str(amount))
    return f"{decimal_amount:.2f}"


def parse_api_timestamp(timestamp_str: str) -> Optional[datetime]:
    """
    Parse timestamp from API response.
    
    Handles various timestamp formats returned by the API.
    
    Args:
        timestamp_str: Timestamp string from API
        
    Returns:
        datetime object or None if parsing fails
    """
    if not timestamp_str:
        return None
    
    # Common timestamp formats
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S.%fZ",
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(timestamp_str, fmt)
        except ValueError:
            continue
    
    # If no format matches, return None
    return None


def exponential_backoff(attempt: int, base_delay: float = 1.0, max_delay: float = 60.0) -> float:
    """
    Calculate exponential backoff delay.
    
    Used for retry logic with exponentially increasing delays.
    
    Args:
        attempt: Current attempt number (0-based)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        
    Returns:
        Delay in seconds
        
    Examples:
        >>> exponential_backoff(0)
        1.0
        >>> exponential_backoff(1)
        2.0
        >>> exponential_backoff(2)
        4.0
    """
    delay = base_delay * (2 ** attempt)
    return min(delay, max_delay)


def mask_sensitive_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mask sensitive data for logging.
    
    Replaces sensitive information with masked values to prevent
    exposure in logs.
    
    Args:
        data: Dictionary containing potentially sensitive data
        
    Returns:
        Dictionary with sensitive data masked
    """
    sensitive_fields = [
        'api_key', 'X-API-KEY', 'password', 'pin', 'secret',
        'customerMsisdn', 'sourceMobileNumber', 'source_mobile_number',
        'clientMerchantNumber', 'client_merchant_number'
    ]
    
    masked_data = data.copy()
    
    for key, value in masked_data.items():
        if any(field in key.lower() for field in ['api', 'key', 'secret', 'password', 'pin']):
            masked_data[key] = '***MASKED***'
        elif any(field in key for field in sensitive_fields):
            if isinstance(value, str) and len(value) > 4:
                # Show first 3 and last 2 characters
                masked_data[key] = f"{value[:3]}***{value[-2:]}"
            else:
                masked_data[key] = '***'
        elif isinstance(value, dict):
            masked_data[key] = mask_sensitive_data(value)
    
    return masked_data


def create_signature(data: Dict[str, Any], secret_key: str) -> str:
    """
    Create HMAC signature for request data.
    
    Used for request signing if required by the API.
    
    Args:
        data: Request data to sign
        secret_key: Secret key for signing
        
    Returns:
        Hex-encoded signature string
    """
    # Sort keys for consistent ordering
    sorted_data = json.dumps(data, sort_keys=True)
    
    # Create HMAC-SHA256 signature
    signature = hmac.new(
        secret_key.encode('utf-8'),
        sorted_data.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return signature


def verify_signature(data: Dict[str, Any], signature: str, secret_key: str) -> bool:
    """
    Verify HMAC signature.
    
    Args:
        data: Data that was signed
        signature: Signature to verify
        secret_key: Secret key used for signing
        
    Returns:
        True if signature is valid, False otherwise
    """
    expected_signature = create_signature(data, secret_key)
    return hmac.compare_digest(signature, expected_signature)


def setup_logging(level: str = "INFO", format_string: Optional[str] = None) -> logging.Logger:
    """
    Set up logging for the SDK.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        format_string: Custom format string for log messages
        
    Returns:
        Configured logger instance
    """
    if format_string is None:
        format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=format_string
    )
    
    return logging.getLogger('ecocash')


def retry_with_backoff(func, max_retries: int = 3, base_delay: float = 1.0):
    """
    Decorator for retrying functions with exponential backoff.
    
    Args:
        func: Function to wrap
        max_retries: Maximum number of retry attempts
        base_delay: Base delay between retries
        
    Returns:
        Wrapped function
    """
    def wrapper(*args, **kwargs):
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    delay = exponential_backoff(attempt, base_delay)
                    time.sleep(delay)
                else:
                    raise
        
        raise last_exception
    
    return wrapper


def sanitize_phone_number(phone: str) -> str:
    """
    Sanitize and format phone number.
    
    Args:
        phone: Phone number in any format
        
    Returns:
        Sanitized phone number or original if invalid
    """
    from .validators import format_msisdn
    
    formatted = format_msisdn(phone)
    return formatted if formatted else phone


def is_sandbox_pin(pin: str) -> bool:
    """
    Check if PIN is valid for sandbox environment.
    
    Args:
        pin: PIN to check
        
    Returns:
        True if valid sandbox PIN
    """
    from .config import Config
    return pin in Config.SANDBOX_PINS


def clean_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove None values from dictionary.
    
    Args:
        data: Dictionary to clean
        
    Returns:
        Dictionary with None values removed
    """
    return {k: v for k, v in data.items() if v is not None}