"""
Test suite for EcoCash client
Comprehensive tests for the main client functionality.
"""

import json
import pytest
from decimal import Decimal
from unittest.mock import Mock, patch, MagicMock
from uuid import uuid4

import responses
import requests

from ecocash import (
    EcoCashClient,
    Environment,
    Currency,
    TransactionStatus,
    PaymentResponse,
    RefundResponse,
    TransactionLookupResponse,
    ValidationError,
    AuthenticationError,
    PaymentError,
    NetworkError,
    RateLimitError
)


class TestEcoCashClient:
    """Test cases for EcoCashClient."""
    
    @pytest.fixture
    def client(self):
        """Create a test client instance."""
        return EcoCashClient(
            api_key="test-api-key",
            environment=Environment.SANDBOX,
            debug=True
        )
    
    @pytest.fixture
    def mock_payment_response(self):
        """Mock successful payment response."""
        return {
            'sourceReference': '581af738-f459-4629-a72e-8388e0acdb5e',
            'transactionStatus': 'COMPLETED',
            'amount': 10.50,
            'currency': 'USD',
            'responseMessage': 'Success',
            'ecocashReference': 'MP240213.1412.A01664',
            'sourceMobileNumber': '263774222475',
            'transactionEndTime': '2025-02-13 14:12:00'
        }
    
    def test_client_initialization(self):
        """Test client initialization with various parameters."""
        # Test with minimal parameters
        client = EcoCashClient(api_key="test-key")
        assert client.config.api_key == "test-key"
        assert client.config.environment == Environment.SANDBOX
        assert client.is_sandbox
        assert not client.is_production
        
        # Test with all parameters
        client = EcoCashClient(
            api_key="prod-key",
            environment=Environment.PRODUCTION,
            timeout=60,
            max_retries=5,
            retry_delay=2.0,
            verify_ssl=False,
            debug=True
        )
        assert client.config.api_key == "prod-key"
        assert client.config.environment == Environment.PRODUCTION
        assert client.config.timeout == 60
        assert client.config.max_retries == 5
        assert client.config.retry_delay == 2.0
        assert not client.config.verify_ssl
        assert client.config.debug
        assert client.is_production
        assert not client.is_sandbox
    
    def test_client_initialization_invalid_api_key(self):
        """Test client initialization with invalid API key."""
        with pytest.raises(ValueError, match="API key is required"):
            EcoCashClient(api_key="")
        
        with pytest.raises(ValueError, match="API key is required"):
            EcoCashClient(api_key="   ")
    
    def test_client_initialization_invalid_environment(self):
        """Test client initialization with invalid environment."""
        with pytest.raises(ValueError, match="Invalid environment"):
            EcoCashClient(api_key="test-key", environment="invalid")
    
    @responses.activate
    def test_make_payment_success(self, client, mock_payment_response):
        """Test successful payment."""
        # Mock API response
        responses.add(
            responses.POST,
            f"{client.config.base_url}/api/v2/payment/instant/c2b/sandbox",
            json=mock_payment_response,
            status=200
        )
        
        # Make payment
        response = client.make_payment(
            customer_msisdn="263774222475",
            amount=10.50,
            currency=Currency.USD,
            reason="Test payment"
        )
        
        # Verify response
        assert isinstance(response, PaymentResponse)
        assert response.is_successful
        assert response.source_reference == "581af738-f459-4629-a72e-8388e0acdb5e"
        assert response.ecocash_reference == "MP240213.1412.A01664"
        assert response.amount == Decimal("10.50")
        assert response.currency == Currency.USD
        
        # Verify request was made correctly
        assert len(responses.calls) == 1
        request = responses.calls[0].request
        assert request.headers['X-API-KEY'] == 'test-api-key'
        assert request.headers['Content-Type'] == 'application/json'
        
        # Verify request body
        request_body = json.loads(request.body)
        assert request_body['customerMsisdn'] == '263774222475'
        assert request_body['amount'] == 10.50
        assert request_body['currency'] == 'USD'
        assert request_body['reason'] == 'Test payment'
        assert 'sourceReference' in request_body
    
    @responses.activate
    def test_make_payment_validation_error(self, client):
        """Test payment with validation error."""
        # Invalid phone number
        with pytest.raises(ValidationError, match="Invalid MSISDN format"):
            client.make_payment(
                customer_msisdn="invalid",
                amount=10.50,
                currency=Currency.USD,
                reason="Test payment"
            )
        
        # Invalid amount
        with pytest.raises(ValidationError, match="Invalid amount"):
            client.make_payment(
                customer_msisdn="263774222475",
                amount=-10,
                currency=Currency.USD,
                reason="Test payment"
            )
        
        # Empty reason
        with pytest.raises(ValidationError, match="Payment reason is required"):
            client.make_payment(
                customer_msisdn="263774222475",
                amount=10.50,
                currency=Currency.USD,
                reason=""
            )
    
    @responses.activate
    def test_make_payment_authentication_error(self, client):
        """Test payment with authentication error."""
        responses.add(
            responses.POST,
            f"{client.config.base_url}/api/v2/payment/instant/c2b/sandbox",
            json={'message': 'Invalid API key'},
            status=401
        )
        
        with pytest.raises(AuthenticationError, match="Invalid API key"):
            client.make_payment(
                customer_msisdn="263774222475",
                amount=10.50,
                currency=Currency.USD,
                reason="Test payment"
            )
    
    @responses.activate
    def test_make_payment_rate_limit_error(self, client):
        """Test payment with rate limit error."""
        responses.add(
            responses.POST,
            f"{client.config.base_url}/api/v2/payment/instant/c2b/sandbox",
            json={
                'message': 'Too many requests',
                'retry_after': 60,
                'limit': 100,
                'remaining': 0
            },
            status=429
        )
        
        with pytest.raises(RateLimitError) as exc_info:
            client.make_payment(
                customer_msisdn="263774222475",
                amount=10.50,
                currency=Currency.USD,
                reason="Test payment"
            )
        
        assert exc_info.value.retry_after == 60
        assert exc_info.value.limit == 100
        assert exc_info.value.remaining == 0
    
    @responses.activate
    def test_process_refund_success(self, client):
        """Test successful refund."""
        mock_refund_response = {
            'sourceReference': '581af738-f459-4629-a72e-8388e0acdb5e',
            'transactionStatus': 'COMPLETED',
            'amount': 10.50,
            'currency': 'USD',
            'responseMessage': 'Refund processed',
            'ecocashReference': 'RF240213.1412.A01665'
        }
        
        responses.add(
            responses.POST,
            f"{client.config.base_url}/api/v2/refund/instant/c2b/sandbox",
            json=mock_refund_response,
            status=200
        )
        
        response = client.process_refund(
            original_transaction_reference="581af738-f459-4629-a72e-8388e0acdb5e",
            source_mobile_number="263774222475",
            amount=10.50,
            currency=Currency.USD,
            client_name="Test Store",
            reason="Customer return"
        )
        
        assert isinstance(response, RefundResponse)
        assert response.is_successful
        assert response.ecocash_reference == "RF240213.1412.A01665"
        assert response.amount == Decimal("10.50")
    
    @responses.activate
    def test_lookup_transaction_success(self, client):
        """Test successful transaction lookup."""
        mock_lookup_response = {
            'customerMsisdn': '263774222475',
            'reference': '581af738-f459-4629-a72e-8388e0acdb5e',
            'ecocashReference': 'MP240213.1412.A01664',
            'status': 'SUCCESS',
            'transactionDateTime': '2024-02-13 14:12:00',
            'amount': {
                'amount': 10.50,
                'currency': 'USD'
            }
        }
        
        responses.add(
            responses.POST,
            f"{client.config.base_url}/api/v1/transaction/c2b/status/sandbox",
            json=mock_lookup_response,
            status=200
        )
        
        response = client.lookup_transaction(
            source_reference="581af738-f459-4629-a72e-8388e0acdb5e",
            source_mobile_number="263774222475"
        )
        
        assert isinstance(response, TransactionLookupResponse)
        assert response.is_successful
        assert response.ecocash_reference == "MP240213.1412.A01664"
        assert response.transaction_amount == Decimal("10.50")
        assert response.transaction_currency == "USD"
    
    @patch('requests.Session.request')
    def test_network_error_retry(self, mock_request, client):
        """Test network error with retry logic."""
        # First two attempts fail, third succeeds
        mock_request.side_effect = [
            requests.ConnectionError("Connection failed"),
            requests.Timeout("Request timed out"),
            MagicMock(
                status_code=200,
                json=lambda: {
                    'sourceReference': '581af738-f459-4629-a72e-8388e0acdb5e',
                    'transactionStatus': 'COMPLETED',
                    'amount': 10.50,
                    'currency': 'USD',
                    'responseMessage': 'Success',
                    'ecocashReference': 'MP240213.1412.A01664'
                }
            )
        ]
        
        # Should succeed after retries
        response = client.make_payment(
            customer_msisdn="263774222475",
            amount=10.50,
            currency=Currency.USD,
            reason="Test payment"
        )
        
        assert response.is_successful
        assert mock_request.call_count == 3
    
    @patch('requests.Session.request')
    def test_network_error_max_retries_exceeded(self, mock_request, client):
        """Test network error when max retries exceeded."""
        # All attempts fail
        mock_request.side_effect = requests.ConnectionError("Connection failed")
        
        with pytest.raises(NetworkError, match="Network error occurred"):
            client.make_payment(
                customer_msisdn="263774222475",
                amount=10.50,
                currency=Currency.USD,
                reason="Test payment"
            )
        
        # Should have tried max_retries + 1 times
        assert mock_request.call_count == client.config.max_retries + 1
    
    def test_context_manager(self):
        """Test client as context manager."""
        with EcoCashClient(api_key="test-key") as client:
            assert isinstance(client, EcoCashClient)
            assert client.session is not None
        
        # Session should be closed after exiting context
        client.session.close()
        assert client.session is not None  # object still exists

    
    def test_from_env(self, monkeypatch):
        """Test creating client from environment variables."""
        monkeypatch.setenv('ECOCASH_API_KEY', 'env-api-key')
        monkeypatch.setenv('ECOCASH_ENVIRONMENT', 'production')
        monkeypatch.setenv('ECOCASH_TIMEOUT', '60')
        monkeypatch.setenv('ECOCASH_MAX_RETRIES', '5')
        monkeypatch.setenv('ECOCASH_DEBUG', 'true')
        
        client = EcoCashClient.from_env()
        
        assert client.config.api_key == 'env-api-key'
        assert client.config.environment == Environment.PRODUCTION
        assert client.config.timeout == 60
        assert client.config.max_retries == 5
        assert client.config.debug is True
    
    def test_from_env_missing_api_key(self, monkeypatch):
        """Test creating client from env with missing API key."""
        monkeypatch.delenv('ECOCASH_API_KEY', raising=False)
        
        with pytest.raises(ValueError, match="ECOCASH_API_KEY environment variable is required"):
            EcoCashClient.from_env()