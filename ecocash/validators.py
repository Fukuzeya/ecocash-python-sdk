"""
Validators for EcoCash SDK

Provides validation functions for common data types and formats.
"""

import re
from decimal import Decimal, InvalidOperation
from typing import Union, Optional
from uuid import UUID


# Zimbabwe phone number regex pattern
# Format: 263XXXXXXXXX (country code + 9 digits)
MSISDN_PATTERN = re.compile(r'^263\d{9}$')

# UUID pattern for transaction references
UUID_PATTERN = re.compile(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
)


def validate_msisdn(msisdn: str) -> bool:
    """
    Validate Zimbabwe phone number format.
    
    Expected format: 263XXXXXXXXX (12 digits total)
    
    Args:
        msisdn: Phone number to validate
        
    Returns:
        True if valid, False otherwise
        
    Examples:
        >>> validate_msisdn("263774222475")
        True
        >>> validate_msisdn("0774222475")
        False
        >>> validate_msisdn("+263774222475")
        False
    """
    if not msisdn or not isinstance(msisdn, str):
        return False
    
    # Remove any spaces or dashes
    cleaned = msisdn.replace(" ", "").replace("-", "")
    
    # Check if it matches the pattern
    return bool(MSISDN_PATTERN.match(cleaned))


def format_msisdn(msisdn: str) -> Optional[str]:
    """
    Format phone number to EcoCash expected format.
    
    Attempts to convert various phone number formats to 263XXXXXXXXX format.
    
    Args:
        msisdn: Phone number in various formats
        
    Returns:
        Formatted phone number or None if invalid
        
    Examples:
        >>> format_msisdn("0774222475")
        "263774222475"
        >>> format_msisdn("+263774222475")
        "263774222475"
        >>> format_msisdn("774222475")
        "263774222475"
    """
    if not msisdn or not isinstance(msisdn, str):
        return None
    
    # Clean the number
    cleaned = re.sub(r'[^\d+]', '', msisdn)
    
    # Handle different formats
    if cleaned.startswith('+263'):
        cleaned = cleaned[1:]  # Remove the +
    elif cleaned.startswith('00263'):
        cleaned = cleaned[2:]  # Remove the 00
    elif cleaned.startswith('0'):
        cleaned = '263' + cleaned[1:]  # Replace 0 with 263
    elif len(cleaned) == 9 and not cleaned.startswith('263'):
        cleaned = '263' + cleaned  # Add 263 prefix
    
    # Validate the final format
    if validate_msisdn(cleaned):
        return cleaned
    
    return None


def validate_amount(amount: Union[float, Decimal, str]) -> bool:
    """
    Validate transaction amount.
    
    Amount must be:
    - Positive (greater than 0)
    - Not more than 2 decimal places
    - Within reasonable limits (configurable)
    """
    try:
        # Convert to Decimal for precise validation
        decimal_amount = Decimal(str(amount))
        
        # Check if positive
        if decimal_amount <= 0:
            return False
        
        # Check decimal places (max 2)
        if decimal_amount.as_tuple().exponent < -2:
            return False
        
        # Check reasonable limits (example: max 1,000,000)
        if decimal_amount > Decimal('1000000'):
            return False
        
        return True
    except (ValueError, TypeError, InvalidOperation):
        return False


def validate_uuid(value: Union[str, UUID]) -> bool:
    """
    Validate UUID format.
    
    Args:
        value: UUID string or UUID object to validate
        
    Returns:
        True if valid UUID, False otherwise
        
    Examples:
        >>> validate_uuid("581af738-f459-4629-a72e-8388e0acdb5e")
        True
        >>> validate_uuid("invalid-uuid")
        False
    """
    if isinstance(value, UUID):
        return True
    
    if not value or not isinstance(value, str):
        return False
    
    # Check with regex first (faster)
    if not UUID_PATTERN.match(value):
        return False
    
    # Try to create UUID object for final validation
    try:
        UUID(value)
        return True
    except (ValueError, TypeError):
        return False


def validate_currency(currency: str) -> bool:
    """
    Validate currency code.
    
    Args:
        currency: Currency code to validate
        
    Returns:
        True if valid, False otherwise
    """
    from .enums import Currency
    
    return Currency.is_valid(currency)


def validate_url(url: str) -> bool:
    """
    Validate URL format.
    
    Args:
        url: URL to validate
        
    Returns:
        True if valid URL, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    # Basic URL validation
    url_pattern = re.compile(
        r'^https?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE
    )
    
    return bool(url_pattern.match(url))