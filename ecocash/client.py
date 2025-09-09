"""
Main client class for EcoCash SDK
Provides the primary interface for interacting with the EcoCash API.
"""

import json
import logging
import time
from decimal import Decimal
from typing import Dict, Any, Optional, Union
from uuid import UUID

import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

from .config import Config
from .enums import Environment, Currency, HTTPStatus
from .exceptions import (
    EcoCashException,
    NetworkError,
    ValidationError,
    get_exception_for_status_code
)
from .models import (
    PaymentRequest,
    PaymentResponse,
    RefundRequest,
    RefundResponse,
    TransactionLookupRequest,
    TransactionLookupResponse
)
from .utils import (
    generate_uuid,
    mask_sensitive_data,
    exponential_backoff,
    sanitize_phone_number
)
from .validators import validate_msisdn, validate_amount


class EcoCashClient:
    """
    Main client for interacting with EcoCash API.
    
    This client provides methods for:
    - Making payments (C2B transactions)
    - Processing refunds
    - Looking up transaction status
    - Managing API configuration
    
    Example:
        >>> client = EcoCashClient(api_key="your-api-key")
        >>> response = client.make_payment(
        ...     customer_msisdn="263774222475",
        ...     amount=10.50,
        ...     currency="USD",
        ...     reason="Payment for services"
        ... )
        >>> if response.is_successful:
        ...     print(f"Payment successful! Reference: {response.ecocash_reference}")
    """
    
    def __init__(self,
                 api_key: str,
                 environment: Union[str, Environment] = Environment.SANDBOX,
                 timeout: int = 30,
                 max_retries: int = 3,
                 retry_delay: float = 1.0,
                 verify_ssl: bool = True,
                 debug: bool = False):
        """
        Initialize EcoCash client.
        
        Args:
            api_key: API key for authentication
            environment: Target environment ('sandbox' or 'production')
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            retry_delay: Base delay between retries in seconds
            verify_ssl: Whether to verify SSL certificates
            debug: Enable debug logging
            
        Raises:
            ValueError: If api_key is invalid or environment is not supported
        """
        # Convert string environment to enum if needed
        if isinstance(environment, str):
            try:
                environment = Environment(environment.lower())
            except ValueError:
                raise ValueError(f"Invalid environment: {environment}. Must be 'sandbox' or 'production'")
        
        # Initialize configuration
        self.config = Config(
            api_key=api_key,
            environment=environment,
            timeout=timeout,
            max_retries=max_retries,
            retry_delay=retry_delay,
            verify_ssl=verify_ssl,
            debug=debug
        )
        
        # Set up logging
        self.logger = logging.getLogger('ecocash.client')
        if debug:
            self.logger.setLevel(logging.DEBUG)
        
        # Initialize session with retry strategy
        self.session = self._create_session()
        
        self.logger.info(f"EcoCash client initialized for {environment.value} environment")
    
    def _create_session(self) -> requests.Session:
        """
        Create HTTP session with retry strategy.
        
        Returns:
            Configured requests Session
        """
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=self.config.max_retries,
            backoff_factor=self.config.retry_delay,
            status_forcelist=[408, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update(self.config.get_headers())
        
        return session
    
    def _make_request(self,
                     method: str,
                     endpoint: str,
                     data: Optional[Dict[str, Any]] = None,
                     **kwargs) -> Dict[str, Any]:
        """
        Make HTTP request to API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            data: Request data
            **kwargs: Additional request parameters
            
        Returns:
            Response data as dictionary
            
        Raises:
            NetworkError: If network error occurs
            EcoCashException: If API returns error response
        """
        url = self.config.get_endpoint(endpoint)
        
        # Log request (with sensitive data masked)
        if self.config.debug:
            self.logger.debug(f"Making {method} request to {url}")
            if data:
                self.logger.debug(f"Request data: {mask_sensitive_data(data)}")
        
        # Prepare request parameters
        request_kwargs = {
            'timeout': self.config.timeout,
            'verify': self.config.verify_ssl,
            **kwargs
        }
        
        if data:
            request_kwargs['json'] = data
        
        # Make request with retries
        last_exception = None
        for attempt in range(self.config.max_retries + 1):
            try:
                response = self.session.request(method, url, **request_kwargs)
                
                # Log response
                if self.config.debug:
                    self.logger.debug(f"Response status: {response.status_code}")
                    self.logger.debug(f"Response data: {mask_sensitive_data(response.json() if response.text else {})}")
                
                # Check for HTTP errors
                if response.status_code >= 400:
                    error_data = {}
                    try:
                        error_data = response.json()
                    except json.JSONDecodeError:
                        pass
                    
                    # Get appropriate exception class
                    exception = get_exception_for_status_code(
                        response.status_code,
                        error_data.get('message', response.text),
                        error_data
                    )
                    raise exception
                
                # Parse and return response
                try:
                    return response.json()
                except json.JSONDecodeError:
                    return {'raw_response': response.text}
                    
            except requests.RequestException as e:
                last_exception = NetworkError(
                    f"Network error occurred: {str(e)}",
                    original_error=e
                )
                
                if attempt < self.config.max_retries:
                    delay = exponential_backoff(attempt, self.config.retry_delay)
                    self.logger.warning(f"Request failed (attempt {attempt + 1}), retrying in {delay}s...")
                    time.sleep(delay)
                else:
                    self.logger.error(f"Request failed after {self.config.max_retries + 1} attempts")
                    raise last_exception
        
        if last_exception:
            raise last_exception
    
    def make_payment(self,
                    customer_msisdn: str,
                    amount: Union[float, Decimal],
                    currency: Union[str, Currency],
                    reason: str,
                    source_reference: Optional[str] = None,
                    callback_url: Optional[str] = None) -> PaymentResponse:
        """
        Process a customer-to-business payment.
        
        Args:
            customer_msisdn: Customer's phone number (263XXXXXXXXX format)
            amount: Payment amount
            currency: Payment currency (USD or ZiG)
            reason: Description/reason for payment
            source_reference: Unique transaction reference (auto-generated if not provided)
            callback_url: Optional URL for transaction status callbacks
            
        Returns:
            PaymentResponse object with transaction details
            
        Raises:
            ValidationError: If input validation fails
            PaymentError: If payment processing fails
            NetworkError: If network error occurs
            
        Example:
            >>> response = client.make_payment(
            ...     customer_msisdn="263774222475",
            ...     amount=10.50,
            ...     currency="USD",
            ...     reason="Payment for order #12345"
            ... )
            >>> print(f"Transaction reference: {response.ecocash_reference}")
        """
        # Sanitize phone number
        customer_msisdn = sanitize_phone_number(customer_msisdn)
        
        # Create payment request
        payment_request = PaymentRequest(
            customer_msisdn=customer_msisdn,
            amount=amount,
            currency=currency,
            reason=reason,
            source_reference=source_reference or generate_uuid(),
            callback_url=callback_url
        )
        
        # Validate request
        payment_request.validate()
        
        self.logger.info(f"Processing payment for {mask_sensitive_data({'msisdn': customer_msisdn})}")
        
        # Make API request
        response_data = self._make_request(
            'POST',
            'payment',
            data=payment_request.to_api_dict()
        )
        
        # Parse response
        payment_response = PaymentResponse.from_api_response(response_data)
        
        if payment_response.is_successful:
            self.logger.info(f"Payment successful: {payment_response.ecocash_reference}")
        else:
            self.logger.warning(f"Payment failed: {payment_response.response_message}")
        
        return payment_response
    
    def process_refund(self,
                      original_transaction_reference: str,
                      source_mobile_number: str,
                      amount: Union[float, Decimal],
                      currency: Union[str, Currency],
                      client_name: str,
                      reason: str,
                      refund_correlator: Optional[str] = None) -> RefundResponse:
        """
        Process a refund for a previous transaction.
        
        Args:
            original_transaction_reference: Original payment transaction reference
            source_mobile_number: Customer's phone number
            amount: Refund amount (must not exceed original amount)
            currency: Refund currency
            client_name: Client/merchant name
            reason: Reason for the refund
            refund_correlator: Unique refund identifier (auto-generated if not provided)
            
        Returns:
            RefundResponse object with refund details
            
        Raises:
            ValidationError: If input validation fails
            RefundError: If refund processing fails
            NetworkError: If network error occurs
            
        Example:
            >>> response = client.process_refund(
            ...     original_transaction_reference="581af738-f459-4629-a72e-8388e0acdb5e",
            ...     source_mobile_number="263774222475",
            ...     amount=10.50,
            ...     currency="USD",
            ...     client_name="My Store",
            ...     reason="Customer return"
            ... )
        """
        # Sanitize phone number
        source_mobile_number = sanitize_phone_number(source_mobile_number)
        
        # Create refund request
        refund_request = RefundRequest(
            original_ecocash_transaction_reference=original_transaction_reference,
            refund_correlator=refund_correlator or generate_uuid(),
            source_mobile_number=source_mobile_number,
            amount=amount,
            client_name=client_name,
            currency=currency,
            reason_for_refund=reason
        )
        
        # Validate request
        refund_request.validate()
        
        self.logger.info(f"Processing refund for transaction: {original_transaction_reference}")
        
        # Make API request
        response_data = self._make_request(
            'POST',
            'refund',
            data=refund_request.to_api_dict()
        )
        
        # Parse response
        refund_response = RefundResponse.from_api_response(response_data)
        
        if refund_response.is_successful:
            self.logger.info(f"Refund successful: {refund_response.ecocash_reference}")
        else:
            self.logger.warning(f"Refund failed: {refund_response.response_message}")
        
        return refund_response
    
    def lookup_transaction(self,
                          source_reference: str,
                          source_mobile_number: str) -> TransactionLookupResponse:
        """
        Look up a transaction by reference.
        
        Args:
            source_reference: Transaction reference (UUID format)
            source_mobile_number: Customer's phone number
            
        Returns:
            TransactionLookupResponse object with transaction details
            
        Raises:
            ValidationError: If input validation fails
            TransactionNotFoundError: If transaction not found
            NetworkError: If network error occurs
            
        Example:
            >>> response = client.lookup_transaction(
            ...     source_reference="581af738-f459-4629-a72e-8388e0acdb5e",
            ...     source_mobile_number="263774222475"
            ... )
            >>> print(f"Transaction status: {response.status}")
        """
        # Sanitize phone number
        source_mobile_number = sanitize_phone_number(source_mobile_number)
        
        # Create lookup request
        lookup_request = TransactionLookupRequest(
            source_mobile_number=source_mobile_number,
            source_reference=source_reference
        )
        
        # Validate request
        lookup_request.validate()
        
        self.logger.info(f"Looking up transaction: {source_reference}")
        
        # Make API request
        response_data = self._make_request(
            'POST',
            'lookup',
            data=lookup_request.to_api_dict()
        )
        
        # Parse response
        lookup_response = TransactionLookupResponse.from_api_response(response_data)
        
        self.logger.info(f"Transaction found with status: {lookup_response.status}")
        
        return lookup_response
    
    def health_check(self) -> bool:
        """
        Check if the API is accessible.
        
        Performs a lightweight check to verify API connectivity.
        
        Returns:
            True if API is accessible, False otherwise
        """
        try:
            # Try to lookup a dummy transaction (will fail but confirms API is up)
            self.lookup_transaction(
                source_reference=generate_uuid(),
                source_mobile_number="263774222475"
            )
        except EcoCashException:
            # API responded (even with error), so it's accessible
            return True
        except NetworkError:
            # Network error means API is not accessible
            return False
        
        return True
    
    @property
    def is_sandbox(self) -> bool:
        """Check if client is in sandbox mode."""
        return self.config.is_sandbox()
    
    @property
    def is_production(self) -> bool:
        """Check if client is in production mode."""
        return self.config.is_production()
    
    def set_debug(self, enabled: bool):
        """
        Enable or disable debug mode.
        
        Args:
            enabled: True to enable debug mode, False to disable
        """
        self.config.debug = enabled
        if enabled:
            self.logger.setLevel(logging.DEBUG)
        else:
            self.logger.setLevel(logging.INFO)
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close session."""
        self.session.close()
    
    def close(self):
        """Close the HTTP session."""
        self.session.close()
    
    @classmethod
    def from_env(cls) -> 'EcoCashClient':
        """
        Create client from environment variables.
        
        Required environment variables:
            ECOCASH_API_KEY: API key for authentication
            
        Optional environment variables:
            ECOCASH_ENVIRONMENT: 'sandbox' or 'production' (default: sandbox)
            ECOCASH_TIMEOUT: Request timeout in seconds (default: 30)
            ECOCASH_MAX_RETRIES: Maximum retry attempts (default: 3)
            ECOCASH_DEBUG: Enable debug mode (default: false)
            
        Returns:
            Configured EcoCashClient instance
            
        Raises:
            ValueError: If required environment variables are missing
        """
        config = Config.from_env()
        return cls(
            api_key=config.api_key,
            environment=config.environment,
            timeout=config.timeout,
            max_retries=config.max_retries,
            retry_delay=config.retry_delay,
            verify_ssl=config.verify_ssl,
            debug=config.debug
        )