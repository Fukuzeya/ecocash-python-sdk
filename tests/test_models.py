"""
Test suite for data models
Tests for request and response models.
"""

import pytest
from decimal import Decimal
from uuid import uuid4

from ecocash.models import (
    PaymentRequest,
    PaymentResponse,
    RefundRequest,
    RefundResponse,
    TransactionLookupRequest,
    TransactionLookupResponse
)
from ecocash.enums import Currency, TransactionStatus
from ecocash.exceptions import ValidationError


class TestPaymentRequest:
    """Test cases for PaymentRequest model."""
    
    def test_payment_request_creation(self):
        """Test creating a payment request."""
        request = PaymentRequest(
            customer_msisdn="263774222475",
            amount=10.50,
            currency=Currency.USD,
            reason="Test payment"
        )
        
        assert request.customer_msisdn == "263774222475"
        assert request.amount == Decimal("10.50")
        assert request.currency == Currency.USD
        assert request.reason == "Test payment"
        assert request.source_reference is not None
        assert request.callback_url is None
    
    def test_payment_request_with_custom_reference(self):
        """Test payment request with custom reference."""
        ref = str(uuid4())
        request = PaymentRequest(
            customer_msisdn="263774222475",
            amount=25.00,
            currency="ZiG",
            reason="Test",
            source_reference=ref
        )
        
        assert request.source_reference == ref
        assert request.currency == Currency.ZIG
    
    def test_payment_request_validation_valid(self):
        """Test validation with valid data."""
        request = PaymentRequest(
            customer_msisdn="263774222475",
            amount=10.50,
            currency=Currency.USD,
            reason="Test payment"
        )
        
        # Should not raise
        request.validate()
    
    def test_payment_request_validation_invalid_msisdn(self):
        """Test validation with invalid MSISDN."""
        request = PaymentRequest(
            customer_msisdn="invalid",
            amount=10.50,
            currency=Currency.USD,
            reason="Test"
        )
        
        with pytest.raises(ValidationError, match="Invalid MSISDN format"):
            request.validate()
    
    def test_payment_request_validation_invalid_amount(self):
        """Test validation with invalid amount."""
        request = PaymentRequest(
            customer_msisdn="263774222475",
            amount=-10,
            currency=Currency.USD,
            reason="Test"
        )
        
        with pytest.raises(ValidationError, match="Invalid amount"):
            request.validate()
    
    def test_payment_request_to_api_dict(self):
        """Test converting request to API format."""
        request = PaymentRequest(
            customer_msisdn="263774222475",
            amount=10.50,
            currency=Currency.USD,
            reason="Test payment",
            source_reference="581af738-f459-4629-a72e-8388e0acdb5e"
        )
        
        api_dict = request.to_api_dict()
        
        assert api_dict == {
            "customerMsisdn": "263774222475",
            "amount": 10.50,
            "reason": "Test payment",
            "currency": "USD",
            "sourceReference": "581af738-f459-4629-a72e-8388e0acdb5e"
        }


class TestPaymentResponse:
    """Test cases for PaymentResponse model."""
    
    def test_payment_response_from_api(self):
        """Test creating response from API data."""
        api_data = {
            'sourceReference': '581af738-f459-4629-a72e-8388e0acdb5e',
            'transactionStatus': 'COMPLETED',
            'amount': 10.50,
            'currency': 'USD',
            'responseMessage': 'Success',
            'ecocashReference': 'MP240213.1412.A01664',
            'sourceMobileNumber': '263774222475'
        }
        
        response = PaymentResponse.from_api_response(api_data)
        
        assert response.source_reference == "581af738-f459-4629-a72e-8388e0acdb5e"
        assert response.transaction_status == TransactionStatus.COMPLETED
        assert response.amount == Decimal("10.50")
        assert response.currency == Currency.USD
        assert response.ecocash_reference == "MP240213.1412.A01664"
        assert response.is_successful
    
    def test_payment_response_is_successful(self):
        """Test is_successful property."""
        # Successful status
        response = PaymentResponse(
            source_reference="ref",
            transaction_status=TransactionStatus.SUCCESS,
            amount=10.50,
            currency=Currency.USD,
            response_message="Success",
            ecocash_reference="eco-ref"
        )
        assert response.is_successful
        
        # Failed status
        response.transaction_status = TransactionStatus.FAILED
        assert not response.is_successful


class TestTransactionLookupResponse:
    """Test cases for TransactionLookupResponse model."""
    
    def test_lookup_response_from_api(self):
        """Test creating lookup response from API data."""
        api_data = {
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
        
        response = TransactionLookupResponse.from_api_response(api_data)
        
        assert response.customer_msisdn == "263774222475"
        assert response.reference == "581af738-f459-4629-a72e-8388e0acdb5e"
        assert response.ecocash_reference == "MP240213.1412.A01664"
        assert response.status == TransactionStatus.SUCCESS
        assert response.transaction_amount == Decimal("10.50")
        assert response.transaction_currency == "USD"
        assert response.is_successful


# tests/test_validators.py
"""
Test suite for validators

Tests for validation functions.
"""

import pytest
from decimal import Decimal
from uuid import uuid4

from ecocash.validators import (
    validate_msisdn,
    format_msisdn,
    validate_amount,
    validate_uuid,
    validate_currency,
    validate_url
)


class TestMsisdnValidation:
    """Test cases for MSISDN validation."""
    
    def test_validate_msisdn_valid(self):
        """Test valid MSISDN formats."""
        assert validate_msisdn("263774222475") is True
        assert validate_msisdn("263712345678") is True
        assert validate_msisdn("263787654321") is True
    
    def test_validate_msisdn_invalid(self):
        """Test invalid MSISDN formats."""
        assert validate_msisdn("0774222475") is False
        assert validate_msisdn("+263774222475") is False
        assert validate_msisdn("774222475") is False
        assert validate_msisdn("26377422247") is False  # Too short
        assert validate_msisdn("2637742224755") is False  # Too long
        assert validate_msisdn("") is False
        assert validate_msisdn(None) is False
    
    def test_format_msisdn(self):
        """Test MSISDN formatting."""
        assert format_msisdn("0774222475") == "263774222475"
        assert format_msisdn("+263774222475") == "263774222475"
        assert format_msisdn("00263774222475") == "263774222475"
        assert format_msisdn("774222475") == "263774222475"
        assert format_msisdn("263774222475") == "263774222475"
        
        # Invalid formats
        assert format_msisdn("invalid") is None
        assert format_msisdn("") is None
        assert format_msisdn(None) is None


class TestAmountValidation:
    """Test cases for amount validation."""
    
    def test_validate_amount_valid(self):
        """Test valid amounts."""
        assert validate_amount(10.50) is True
        assert validate_amount(Decimal("10.50")) is True
        assert validate_amount("10.50") is True
        assert validate_amount(1) is True
        assert validate_amount(0.01) is True
        assert validate_amount(999999.99) is True
    
    def test_validate_amount_invalid(self):
        """Test invalid amounts."""
        assert validate_amount(0) is False
        assert validate_amount(-10) is False
        assert validate_amount(10.555) is False  # Too many decimals
        assert validate_amount(1000001) is False  # Too large
        assert validate_amount("invalid") is False
        assert validate_amount(None) is False


class TestUuidValidation:
    """Test cases for UUID validation."""
    
    def test_validate_uuid_valid(self):
        """Test valid UUID formats."""
        assert validate_uuid("581af738-f459-4629-a72e-8388e0acdb5e") is True
        assert validate_uuid(str(uuid4())) is True
        assert validate_uuid(uuid4()) is True
    
    def test_validate_uuid_invalid(self):
        """Test invalid UUID formats."""
        assert validate_uuid("invalid-uuid") is False
        assert validate_uuid("581af738-f459-4629-a72e") is False
        assert validate_uuid("") is False
        assert validate_uuid(None) is False
        assert validate_uuid(123) is False


class TestCurrencyValidation:
    """Test cases for currency validation."""
    
    def test_validate_currency_valid(self):
        """Test valid currencies."""
        assert validate_currency("USD") is True
        assert validate_currency("ZiG") is True
    
    def test_validate_currency_invalid(self):
        """Test invalid currencies."""
        assert validate_currency("EUR") is False
        assert validate_currency("GBP") is False
        assert validate_currency("") is False


class TestUrlValidation:
    """Test cases for URL validation."""
    
    def test_validate_url_valid(self):
        """Test valid URLs."""
        assert validate_url("https://example.com") is True
        assert validate_url("http://example.com") is True
        assert validate_url("https://example.com/path") is True
        assert validate_url("https://example.com:8080/path") is True
        assert validate_url("http://localhost:3000") is True
    
    def test_validate_url_invalid(self):
        """Test invalid URLs."""
        assert validate_url("example.com") is False
        assert validate_url("ftp://example.com") is False
        assert validate_url("") is False
        assert validate_url(None) is False