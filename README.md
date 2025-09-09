# EcoCash Python SDK

[![Python Version](https://img.shields.io/pypi/pyversions/ecocash-python-sdk)](https://github.com/Fukuzeya/ecocash-python-sdk/)
[![License](https://img.shields.io/github/license/yourusername/ecocash-python-sdk)](https://github.com/Fukuzeya/ecocash-python-sdk/blob/main/LICENSE)
[![Build Status](https://img.shields.io/github/actions/workflow/status/Fukuzeya/ecocash-python-sdk/tests.yml)](https://github.com/yourusername/ecocash-python-sdk/actions)
[![Coverage](https://img.shields.io/codecov/c/github/Fukuzeya/ecocash-python-sdk)](https://codecov.io/gh/Fukuzeya/ecocash-python-sdk)

Python SDK for seamless integration with the EcoCash Open API, enabling secure mobile money transactions in Zimbabwe.

## Features

✨ **Complete API Coverage** - Support for payments, refunds, and transaction lookups  
🔐 **Secure** - Built-in request signing and SSL verification  
⚡ **Fast & Reliable** - Automatic retries with exponential backoff  
🧪 **Well Tested** - Comprehensive test suite with high coverage  
📝 **Fully Typed** - Complete type hints for better IDE support  
🛠️ **Developer Friendly** - Clear documentation and helpful error messages  

## Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Usage Examples](#usage-examples)
  - [Making Payments](#making-payments)
  - [Processing Refunds](#processing-refunds)
  - [Transaction Lookups](#transaction-lookups)
- [Error Handling](#error-handling)
- [Testing](#testing)
- [API Reference](#api-reference)
- [Contributing](#contributing)
- [License](#license)

## Installation

### Using pip

```bash
pip install ecocash-python-sdk
```

### Using poetry

```bash
poetry add ecocash-python-sdk
```

### Development Installation

```bash
git clone https://github.com/Fukuzeya/ecocash-python-sdk.git
cd ecocash-python-sdk
pip install -e ".[dev]"
```

## Quick Start

```python
from ecocash import EcoCashClient

# Initialize the client
client = EcoCashClient(
    api_key="your-api-key-here",
    environment="sandbox"  # or "production"
)

# Make a payment
response = client.make_payment(
    customer_msisdn="263774222475",
    amount=10.50,
    currency="USD",
    reason="Payment for Order #12345"
)

if response.is_successful:
    print(f"Payment successful! Reference: {response.ecocash_reference}")
else:
    print(f"Payment failed: {response.response_message}")
```

## Configuration

### Basic Configuration

```python
from ecocash import EcoCashClient, Environment

client = EcoCashClient(
    api_key="your-api-key",
    environment=Environment.SANDBOX,
    timeout=30,  # Request timeout in seconds
    max_retries=3,  # Maximum retry attempts
    debug=True  # Enable debug logging
)
```

### Environment Variables

You can configure the SDK using environment variables:

```bash
export ECOCASH_API_KEY="your-api-key"
export ECOCASH_ENVIRONMENT="sandbox"
export ECOCASH_TIMEOUT="30"
export ECOCASH_MAX_RETRIES="3"
export ECOCASH_DEBUG="true"
```

Then initialize the client:

```python
from ecocash import EcoCashClient

client = EcoCashClient.from_env()
```

### Configuration File

Create a `.env` file in your project root:

```env
ECOCASH_API_KEY=your-api-key
ECOCASH_ENVIRONMENT=sandbox
ECOCASH_TIMEOUT=30
ECOCASH_MAX_RETRIES=3
ECOCASH_DEBUG=false
```

## Usage Examples

### Making Payments

```python
from ecocash import EcoCashClient, Currency
from decimal import Decimal

client = EcoCashClient(api_key="your-api-key")

# Simple payment
response = client.make_payment(
    customer_msisdn="263774222475",
    amount=25.50,
    currency=Currency.USD,
    reason="Monthly subscription"
)

# Payment with custom reference
response = client.make_payment(
    customer_msisdn="263774222475",
    amount=Decimal("100.00"),
    currency="ZiG",
    reason="Invoice #INV-2024-001",
    source_reference="581af738-f459-4629-a72e-8388e0acdb5e"
)

# Payment with callback URL
response = client.make_payment(
    customer_msisdn="263774222475",
    amount=50.00,
    currency=Currency.USD,
    reason="Product purchase",
    callback_url="https://your-domain.com/payment-callback"
)

# Check payment status
if response.is_successful:
    print(f"✅ Payment successful!")
    print(f"EcoCash Reference: {response.ecocash_reference}")
    print(f"Transaction ID: {response.source_reference}")
    print(f"Amount: {response.currency} {response.amount}")
else:
    print(f"❌ Payment failed: {response.response_message}")
```

### Processing Refunds

```python
# Refund a transaction
refund_response = client.process_refund(
    original_transaction_reference="581af738-f459-4629-a72e-8388e0acdb5e",
    source_mobile_number="263774222475",
    amount=10.50,
    currency="USD",
    client_name="Your Business Name",
    reason="Customer requested refund"
)

if refund_response.is_successful:
    print(f"✅ Refund processed successfully")
    print(f"Refund Reference: {refund_response.ecocash_reference}")
else:
    print(f"❌ Refund failed: {refund_response.response_message}")

# Partial refund
refund_response = client.process_refund(
    original_transaction_reference="581af738-f459-4629-a72e-8388e0acdb5e",
    source_mobile_number="263774222475",
    amount=5.00,  # Partial refund amount
    currency="USD",
    client_name="Your Business Name",
    reason="Partial refund for damaged item"
)
```

### Transaction Lookups

```python
# Look up a transaction
lookup_response = client.lookup_transaction(
    source_reference="581af738-f459-4629-a72e-8388e0acdb5e",
    source_mobile_number="263774222475"
)

print(f"Transaction Status: {lookup_response.status}")
print(f"Amount: {lookup_response.transaction_currency} {lookup_response.transaction_amount}")
print(f"EcoCash Reference: {lookup_response.ecocash_reference}")
print(f"Transaction Date: {lookup_response.transaction_date_time}")

# Check if transaction was successful
if lookup_response.is_successful:
    print("✅ Transaction was successful")
else:
    print("❌ Transaction was not successful")
```

## Error Handling

The SDK provides specific exception types for different error scenarios:

```python
from ecocash import (
    EcoCashClient,
    ValidationError,
    PaymentError,
    RefundError,
    NetworkError,
    RateLimitError,
    AuthenticationError,
    TransactionNotFoundError
)

client = EcoCashClient(api_key="your-api-key")

try:
    response = client.make_payment(
        customer_msisdn="263774222475",
        amount=10.50,
        currency="USD",
        reason="Payment"
    )
except ValidationError as e:
    print(f"Validation error: {e.message}")
    print(f"Field: {e.field}")
except AuthenticationError as e:
    print(f"Authentication failed: {e.message}")
    print(f"Check your API key")
except PaymentError as e:
    print(f"Payment failed: {e.message}")
    print(f"Error code: {e.error_code}")
except RateLimitError as e:
    print(f"Rate limit exceeded: {e.message}")
    print(f"Retry after: {e.retry_after} seconds")
except NetworkError as e:
    print(f"Network error: {e.message}")
    print(f"Original error: {e.original_error}")
except EcoCashException as e:
    # Catch all SDK exceptions
    print(f"Error: {e.message}")
```

### Handling Rate Limits

```python
import time
from ecocash import EcoCashClient, RateLimitError

client = EcoCashClient(api_key="your-api-key")

def make_payment_with_retry(client, **kwargs):
    max_attempts = 3
    
    for attempt in range(max_attempts):
        try:
            return client.make_payment(**kwargs)
        except RateLimitError as e:
            if attempt < max_attempts - 1 and e.retry_after:
                print(f"Rate limited. Waiting {e.retry_after} seconds...")
                time.sleep(e.retry_after)
            else:
                raise
```

## Testing

### Sandbox Testing

The SDK supports sandbox testing with special test credentials:

```python
# Initialize client in sandbox mode
client = EcoCashClient(
    api_key="your-sandbox-api-key",
    environment="sandbox"
)

# Use test PIN codes for sandbox
# Valid sandbox PINs: "0000", "1234", "9999"

# Test successful payment
response = client.make_payment(
    customer_msisdn="263774222475",
    amount=10.00,
    currency="USD",
    reason="Test payment"
)
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=ecocash

# Run specific test file
pytest tests/test_client.py

# Run with verbose output
pytest -v

# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration
```

### Writing Tests

```python
import pytest
from unittest.mock import Mock, patch
from ecocash import EcoCashClient

def test_payment_success():
    client = EcoCashClient(api_key="test-key")
    
    with patch.object(client, '_make_request') as mock_request:
        mock_request.return_value = {
            'sourceReference': '581af738-f459-4629-a72e-8388e0acdb5e',
            'transactionStatus': 'COMPLETED',
            'amount': 10.50,
            'currency': 'USD',
            'responseMessage': 'Success',
            'ecocashReference': 'MP240213.1412.A01664'
        }
        
        response = client.make_payment(
            customer_msisdn="263774222475",
            amount=10.50,
            currency="USD",
            reason="Test payment"
        )
        
        assert response.is_successful
        assert response.amount == Decimal("10.50")
```

## Advanced Usage

### Context Manager

```python
from ecocash import EcoCashClient

# Automatically handles session cleanup
with EcoCashClient(api_key="your-api-key") as client:
    response = client.make_payment(
        customer_msisdn="263774222475",
        amount=10.50,
        currency="USD",
        reason="Payment"
    )
```

### Custom Logging

```python
import logging
from ecocash import EcoCashClient

# Configure custom logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

client = EcoCashClient(
    api_key="your-api-key",
    debug=True
)
```

### Async Support (Coming Soon)

```python
# Future async support
import asyncio
from ecocash.async_client import AsyncEcoCashClient

async def process_payment():
    async with AsyncEcoCashClient(api_key="your-api-key") as client:
        response = await client.make_payment(
            customer_msisdn="263774222475",
            amount=10.50,
            currency="USD",
            reason="Payment"
        )
        return response

# Run async function
response = asyncio.run(process_payment())
```

## API Reference

### Client Methods

| Method | Description | Parameters | Returns |
|--------|-------------|------------|---------|
| `make_payment()` | Process a payment | `customer_msisdn`, `amount`, `currency`, `reason`, `source_reference`, `callback_url` | `PaymentResponse` |
| `process_refund()` | Process a refund | `original_transaction_reference`, `source_mobile_number`, `amount`, `currency`, `client_name`, `reason` | `RefundResponse` |
| `lookup_transaction()` | Look up transaction | `source_reference`, `source_mobile_number` | `TransactionLookupResponse` |
| `health_check()` | Check API status | None | `bool` |

### Response Objects

#### PaymentResponse

- `source_reference`: Transaction reference
- `transaction_status`: Transaction status
- `amount`: Transaction amount
- `currency`: Transaction currency
- `ecocash_reference`: EcoCash reference
- `response_message`: Response message
- `is_successful`: Check if payment was successful

#### RefundResponse

- Same as `PaymentResponse`

#### TransactionLookupResponse

- `customer_msisdn`: Customer phone number
- `reference`: Transaction reference
- `ecocash_reference`: EcoCash reference
- `status`: Transaction status
- `transaction_date_time`: Transaction timestamp
- `transaction_amount`: Transaction amount
- `transaction_currency`: Transaction currency
- `is_successful`: Check if transaction was successful

## Best Practices

1. **Always validate phone numbers** before making requests
2. **Use Decimal for amounts** to avoid floating-point precision issues
3. **Implement proper error handling** for all API calls
4. **Store transaction references** for future lookups and refunds
5. **Use environment variables** for API keys
6. **Enable debug mode** only in development
7. **Implement idempotency** by using unique source references
8. **Log all transactions** for audit purposes

## Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

```bash
# Fork the repository
# Create your feature branch
git checkout -b feature/amazing-feature

# Make your changes and commit
git commit -m 'Add amazing feature'

# Push to your branch
git push origin feature/amazing-feature

# Open a Pull Request
```

## Support

- 📧 Email: samsonfukuzeya123@gmail.com
- 💬 Discord: [Join our community](https://discord.gg/example)
- 📖 Documentation: [Wiki](https://github.com/Fukuzeya/ecocash-python-sdk/wiki)
- 🐛 Issues: [GitHub Issues](https://github.com/Fukuzeya/ecocash-python-sdk/issues)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- EcoCash for providing the API
- All contributors who have helped improve this SDK
- The Python community for excellent tools and libraries

---

**Note**: This SDK is not officially affiliated with EcoCash. It's a community-driven project to simplify EcoCash API integration for Python developers.