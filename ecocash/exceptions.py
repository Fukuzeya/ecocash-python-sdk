"""
Custom exceptions for EcoCash SDK

Provides specific exception classes for different error scenarios.
"""

from typing import Optional, Dict, Any


class EcoCashException(Exception):
    """
    Base exception class for all EcoCash SDK exceptions.
    
    All SDK-specific exceptions inherit from this class, making it easy
    to catch all SDK-related errors with a single except clause.
    
    Attributes:
        message: Error message
        error_code: Optional error code from API
        response_data: Optional response data from API
        http_status: HTTP status code if applicable
    """
    
    def __init__(self, 
                 message: str, 
                 error_code: Optional[str] = None,
                 response_data: Optional[Dict[str, Any]] = None,
                 http_status: Optional[int] = None):
        """
        Initialize EcoCash exception.
        
        Args:
            message: Human-readable error message
            error_code: API error code if available
            response_data: Complete response data from API
            http_status: HTTP status code from response
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.response_data = response_data or {}
        self.http_status = http_status
    
    def __str__(self) -> str:
        """String representation of the exception."""
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message
    
    def __repr__(self) -> str:
        """Detailed representation for debugging."""
        return (f"{self.__class__.__name__}(message='{self.message}', "
                f"error_code='{self.error_code}', http_status={self.http_status})")


class AuthenticationError(EcoCashException):
    """
    Raised when authentication fails.
    
    This typically occurs when:
    - API key is invalid or expired
    - API key lacks necessary permissions
    - Request signature is invalid
    """
    pass


class ValidationError(EcoCashException):
    """
    Raised when request validation fails.
    
    This occurs when:
    - Required parameters are missing
    - Parameter values are invalid (wrong format, out of range, etc.)
    - Business logic validation fails
    """
    
    def __init__(self, message: str, field: Optional[str] = None, **kwargs):
        """
        Initialize validation error.
        
        Args:
            message: Error message
            field: The field that failed validation
            **kwargs: Additional arguments passed to parent
        """
        super().__init__(message, **kwargs)
        self.field = field


class PaymentError(EcoCashException):
    """
    Raised when a payment operation fails.
    
    This includes:
    - Insufficient funds
    - Invalid customer MSISDN
    - Payment processing failures
    - Timeout during payment processing
    """
    pass


class RefundError(EcoCashException):
    """
    Raised when a refund operation fails.
    
    This includes:
    - Original transaction not found
    - Refund amount exceeds original amount
    - Refund already processed
    - Invalid refund request
    """
    pass


class NetworkError(EcoCashException):
    """
    Raised when network-related errors occur.
    
    This includes:
    - Connection timeouts
    - DNS resolution failures
    - SSL/TLS errors
    - General connectivity issues
    """
    
    def __init__(self, message: str, original_error: Optional[Exception] = None, **kwargs):
        """
        Initialize network error.
        
        Args:
            message: Error message
            original_error: The original exception that caused this error
            **kwargs: Additional arguments passed to parent
        """
        super().__init__(message, **kwargs)
        self.original_error = original_error


class RateLimitError(EcoCashException):
    """
    Raised when API rate limits are exceeded.
    
    Attributes:
        retry_after: Seconds to wait before retrying (if provided by API)
        limit: The rate limit that was exceeded
        remaining: Remaining requests in current window
        reset_time: When the rate limit resets
    """
    
    def __init__(self, 
                 message: str,
                 retry_after: Optional[int] = None,
                 limit: Optional[int] = None,
                 remaining: Optional[int] = None,
                 reset_time: Optional[int] = None,
                 **kwargs):
        """
        Initialize rate limit error.
        
        Args:
            message: Error message
            retry_after: Seconds to wait before retrying
            limit: The rate limit that was exceeded
            remaining: Remaining requests in current window
            reset_time: Unix timestamp when limit resets
            **kwargs: Additional arguments passed to parent
        """
        super().__init__(message, **kwargs)
        self.retry_after = retry_after
        self.limit = limit
        self.remaining = remaining
        self.reset_time = reset_time


class TransactionNotFoundError(EcoCashException):
    """
    Raised when a transaction lookup fails to find the transaction.
    
    This occurs when:
    - Transaction ID/reference is invalid
    - Transaction is too old and no longer in the system
    - Wrong environment (looking for production transaction in sandbox)
    """
    
    def __init__(self, reference: str, **kwargs):
        """
        Initialize transaction not found error.
        
        Args:
            reference: The transaction reference that was not found
            **kwargs: Additional arguments passed to parent
        """
        message = f"Transaction with reference '{reference}' not found"
        super().__init__(message, **kwargs)
        self.reference = reference


class ConfigurationError(EcoCashException):
    """
    Raised when there's a configuration issue.
    
    This includes:
    - Missing required configuration
    - Invalid configuration values
    - Environment mismatch
    """
    pass


class TimeoutError(EcoCashException):
    """
    Raised when an operation times out.
    
    This is different from NetworkError as it specifically indicates
    that the operation took too long to complete.
    """
    pass


def get_exception_for_status_code(status_code: int, 
                                  message: str,
                                  response_data: Optional[Dict] = None) -> EcoCashException:
    """
    Get appropriate exception class based on HTTP status code.
    
    Args:
        status_code: HTTP status code
        message: Error message
        response_data: Response data from API
        
    Returns:
        Appropriate exception instance
    """
    from .enums import HTTPStatus
    
    status_map = {
        HTTPStatus.UNAUTHORIZED: AuthenticationError,
        HTTPStatus.FORBIDDEN: AuthenticationError,
        HTTPStatus.BAD_REQUEST: ValidationError,
        HTTPStatus.NOT_FOUND: TransactionNotFoundError,
        HTTPStatus.TOO_MANY_REQUESTS: RateLimitError,
        HTTPStatus.REQUEST_FAILED: PaymentError,
        HTTPStatus.CONFLICT: PaymentError,
        HTTPStatus.SERVER_ERROR: NetworkError,
    }
    
    exception_class = status_map.get(HTTPStatus(status_code), EcoCashException)
    
    # Special handling for rate limit errors
    if exception_class == RateLimitError and response_data:
        return RateLimitError(
            message=message,
            retry_after=response_data.get('retry_after'),
            limit=response_data.get('limit'),
            remaining=response_data.get('remaining'),
            reset_time=response_data.get('reset_time'),
            response_data=response_data,
            http_status=status_code
        )
    
    return exception_class(
        message=message,
        response_data=response_data,
        http_status=status_code
    )