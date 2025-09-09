"""
Enumerations for EcoCash SDK
Provides type-safe enumerations for currencies, environments, and statuses.
"""

from enum import Enum


class Environment(str, Enum):
    """
    Environment enumeration for API endpoints.
    
    Attributes:
        SANDBOX: Test environment for development
        PRODUCTION: Live environment for real transactions
    """
    SANDBOX = "sandbox"
    PRODUCTION = "production"
    
    def __str__(self):
        return self.value


class Currency(str, Enum):
    """
    Supported currencies for EcoCash transactions.
    
    Based on the API documentation, supports USD and ZiG currencies.
    """
    USD = "USD"
    ZIG = "ZiG"
    
    def __str__(self):
        return self.value
    
    @classmethod
    def is_valid(cls, value: str) -> bool:
        """Check if a currency value is valid."""
        return value in cls._value2member_map_


class TransactionStatus(str, Enum):
    """
    Transaction status enumeration.
    
    Represents possible states of a transaction in the EcoCash system.
    """
    SUCCESS = "SUCCESS"
    COMPLETED = "COMPLETED"
    PENDING = "PENDING"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    REVERSED = "REVERSED"
    
    def __str__(self):
        return self.value
    
    @property
    def is_successful(self) -> bool:
        """Check if the status represents a successful transaction."""
        return self in (TransactionStatus.SUCCESS, TransactionStatus.COMPLETED)
    
    @property
    def is_final(self) -> bool:
        """Check if the status represents a final state."""
        return self != TransactionStatus.PENDING


class HTTPStatus(int, Enum):
    """
    HTTP status codes as documented in the EcoCash API.
    """
    OK = 200
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    REQUEST_FAILED = 402
    FORBIDDEN = 403
    NOT_FOUND = 404
    CONFLICT = 409
    TOO_MANY_REQUESTS = 429
    SERVER_ERROR = 500
    
    @property
    def is_success(self) -> bool:
        """Check if status code represents success."""
        return 200 <= self.value < 300
    
    @property
    def is_client_error(self) -> bool:
        """Check if status code represents client error."""
        return 400 <= self.value < 500
    
    @property
    def is_server_error(self) -> bool:
        """Check if status code represents server error."""
        return self.value >= 500
