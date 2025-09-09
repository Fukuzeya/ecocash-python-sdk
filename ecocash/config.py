"""
Configuration management for EcoCash SDK
Handles environment-specific configurations, API endpoints, and settings.
"""

import os
from typing import Dict, Optional
from dataclasses import dataclass
from .enums import Environment


@dataclass
class APIConfig:
    """
    Configuration class for API settings.
    
    Attributes:
        base_url: The base URL for API requests
        timeout: Request timeout in seconds
        max_retries: Maximum number of retry attempts
        retry_delay: Delay between retries in seconds
        verify_ssl: Whether to verify SSL certificates
        debug: Enable debug mode for detailed logging
    """
    base_url: str
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    verify_ssl: bool = True
    debug: bool = False


class Config:
    """
    Main configuration class for EcoCash SDK.
    
    This class manages environment-specific configurations and provides
    methods to retrieve appropriate settings based on the environment.
    """
    
    # API Base URLs for different environments
    API_ENDPOINTS = {
        Environment.SANDBOX: "https://developers.ecocash.co.zw/api/ecocash_pay",
        Environment.PRODUCTION: "https://developers.ecocash.co.zw/api/ecocash_pay"
    }
    
    # Endpoint paths for different operations
    PATHS = {
        'payment': {
            Environment.SANDBOX: "/api/v2/payment/instant/c2b/sandbox",
            Environment.PRODUCTION: "/api/v2/payment/instant/c2b/live"
        },
        'refund': {
            Environment.SANDBOX: "/api/v2/refund/instant/c2b/sandbox",
            Environment.PRODUCTION: "/api/v2/refund/instant/c2b/live"
        },
        'lookup': {
            Environment.SANDBOX: "/api/v1/transaction/c2b/status/sandbox",
            Environment.PRODUCTION: "/api/v1/transaction/c2b/status/live"
        }
    }
    
    # Sandbox test PIN codes
    SANDBOX_PINS = ["0000", "1234", "9999"]
    
    def __init__(self, 
                 api_key: str,
                 environment: Environment = Environment.SANDBOX,
                 timeout: int = 30,
                 max_retries: int = 3,
                 retry_delay: float = 1.0,
                 verify_ssl: bool = True,
                 debug: bool = False):
        """
        Initialize configuration.
        
        Args:
            api_key: EcoCash API key for authentication
            environment: Target environment (sandbox or production)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts for failed requests
            retry_delay: Delay between retry attempts
            verify_ssl: Whether to verify SSL certificates
            debug: Enable debug mode for detailed logging
            
        Raises:
            ValueError: If api_key is empty or invalid
        """
        if not api_key or not api_key.strip():
            raise ValueError("API key is required and cannot be empty")
            
        self.api_key = api_key.strip()
        self.environment = environment
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.verify_ssl = verify_ssl
        self.debug = debug
        
        # Set base URL based on environment
        self.base_url = self.API_ENDPOINTS.get(environment)
        
        # Allow environment variable override for base URL (useful for testing)
        custom_url = os.getenv('ECOCASH_API_BASE_URL')
        if custom_url:
            self.base_url = custom_url
    
    def get_endpoint(self, operation: str) -> str:
        """
        Get the full endpoint URL for a specific operation.
        
        Args:
            operation: The operation type ('payment', 'refund', 'lookup')
            
        Returns:
            Full endpoint URL
            
        Raises:
            ValueError: If operation is not supported
        """
        if operation not in self.PATHS:
            raise ValueError(f"Unsupported operation: {operation}")
            
        path = self.PATHS[operation].get(self.environment)
        if not path:
            raise ValueError(f"No path configured for {operation} in {self.environment.value}")
            
        return f"{self.base_url}{path}"
    
    def get_headers(self) -> Dict[str, str]:
        """
        Get default headers for API requests.
        
        Returns:
            Dictionary of HTTP headers
        """
        return {
            'X-API-KEY': self.api_key,
            'Content-Type': 'application/json',
            'User-Agent': f'EcoCash-Python-SDK/1.0.0 Python'
        }
    
    def is_sandbox(self) -> bool:
        """Check if currently in sandbox environment."""
        return self.environment == Environment.SANDBOX
    
    def is_production(self) -> bool:
        """Check if currently in production environment."""
        return self.environment == Environment.PRODUCTION
    
    @classmethod
    def from_env(cls, environment: Optional[Environment] = None) -> 'Config':
        """
        Create configuration from environment variables.
        
        Environment variables:
            ECOCASH_API_KEY: API key for authentication
            ECOCASH_ENVIRONMENT: Environment (sandbox/production)
            ECOCASH_TIMEOUT: Request timeout
            ECOCASH_MAX_RETRIES: Maximum retry attempts
            ECOCASH_DEBUG: Enable debug mode
            
        Args:
            environment: Override environment if specified
            
        Returns:
            Config instance
            
        Raises:
            ValueError: If required environment variables are missing
        """
        api_key = os.getenv('ECOCASH_API_KEY')
        if not api_key:
            raise ValueError("ECOCASH_API_KEY environment variable is required")
        
        env_str = os.getenv('ECOCASH_ENVIRONMENT', 'sandbox').lower()
        if environment is None:
            environment = Environment.PRODUCTION if env_str == 'production' else Environment.SANDBOX
        
        return cls(
            api_key=api_key,
            environment=environment,
            timeout=int(os.getenv('ECOCASH_TIMEOUT', '30')),
            max_retries=int(os.getenv('ECOCASH_MAX_RETRIES', '3')),
            debug=os.getenv('ECOCASH_DEBUG', '').lower() in ('true', '1', 'yes')
        )