"""
EcoCash Python SDK

SDK for integrating with EcoCash Open API.
Supports payments, refunds, and transaction lookups in both sandbox and production environments.

Basic usage:
    >>> from ecocash import EcoCashClient
    >>> client = EcoCashClient(api_key="your-api-key", environment="sandbox")
    >>> response = client.make_payment(
    ...     customer_msisdn="263778081286",
    ...     amount=10.50,
    ...     currency="USD",
    ...     reason="Payment for services"
    ... )
"""

from .client import EcoCashClient
from .exceptions import (
    EcoCashException,
    AuthenticationError,
    ValidationError,
    PaymentError,
    RefundError,
    NetworkError,
    RateLimitError
)
from .models import (
    PaymentRequest,
    PaymentResponse,
    RefundRequest,
    RefundResponse,
    TransactionLookupRequest,
    TransactionLookupResponse
)
from .enums import Currency, Environment, TransactionStatus

from .__version__ import (
    __title__,
    __description__,
    __version__,
    __author__,
    __author_email__,
    __license__,
    __url__
)

__all__ = [
    # Client
    'EcoCashClient',
    
    # Exceptions
    'EcoCashException',
    'AuthenticationError',
    'ValidationError',
    'PaymentError',
    'RefundError',
    'NetworkError',
    'RateLimitError',
    
    # Models
    'PaymentRequest',
    'PaymentResponse',
    'RefundRequest',
    'RefundResponse',
    'TransactionLookupRequest',
    'TransactionLookupResponse',
    
    # Enums
    'Currency',
    'Environment',
    'TransactionStatus',
]
