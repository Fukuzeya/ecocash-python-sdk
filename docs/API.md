# EcoCash Python SDK - API Documentation

## Table of Contents

1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Authentication](#authentication)
4. [Client Configuration](#client-configuration)
5. [Core API Methods](#core-api-methods)
6. [Data Models](#data-models)
7. [Error Handling](#error-handling)
8. [Validators](#validators)
9. [Utilities](#utilities)
10. [Best Practices](#best-practices)
11. [Migration Guide](#migration-guide)

---

## Introduction

The EcoCash Python SDK provides a comprehensive, type-safe, and developer-friendly interface for integrating with the EcoCash Open API. This SDK abstracts the complexity of API interactions while providing full control over transaction processing.

### Key Features

- **Type Safety**: Full type hints for better IDE support and fewer runtime errors
- **Automatic Retries**: Built-in retry logic with exponential backoff
- **Comprehensive Error Handling**: Specific exception types for different error scenarios
- **Environment Support**: Seamless switching between sandbox and production
- **Validation**: Built-in validators for all input data
- **Logging**: Detailed logging for debugging and monitoring

---

## Installation

### Requirements

- Python 3.7 or higher
- `requests` library (installed automatically)

### Install from PyPI

```bash
pip install ecocash-python-sdk
```

### Install from Source

```bash
git clone https://github.com/Fukuzeya/ecocash-python-sdk-git
cd ecocash-python-sdk
pip install -e .
```

---

## Authentication

### API Key

All requests to the EcoCash API require an API key. You can obtain your API key by:

1. Creating an account at [EcoCash Developers Portal](https://developers.ecocash.co.zw)
2. Creating a new project
3. Copying the generated API key (generated only once)

### Setting up Authentication

```python
from ecocash import EcoCashClient

# Direct initialization
client = EcoCashClient(api_key="your-api-key")

# Using environment variables
import os
os.environ['ECOCASH_API_KEY'] = "your-api-key"
client = EcoCashClient.from_env()
```

---

## Client Configuration

### Configuration Options

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `api_key` | str | Required | Your EcoCash API key |
| `environment` | Environment | SANDBOX | Target environment (SANDBOX or PRODUCTION) |
| `timeout` | int | 30 | Request timeout in seconds |
| `max_retries` | int | 3 | Maximum number of retry attempts |
| `retry_delay` | float | 1.0 | Base delay between retries (exponential backoff) |
| `verify_ssl` | bool | True | Whether to verify SSL certificates |
| `debug` | bool | False | Enable debug logging |

### Configuration Examples

```python
from ecocash import EcoCashClient, Environment

# Basic configuration
client = EcoCashClient(
    api_key="your-api-key",
    environment=Environment.SANDBOX
)

# Advanced configuration
client = EcoCashClient(
    api_key="your-api-key",
    environment=Environment.PRODUCTION,
    timeout=60,
    max_retries=5,
    retry_delay=2.0,
    debug=True
)

# Configuration from environment variables
client = EcoCashClient.from_env()
```

---

## Core API Methods

### make_payment()

Process a customer-to-business (C2B) payment.

#### Signature

```python
def make_payment(
    customer_msisdn: str,
    amount: Union[float, Decimal],
    currency: Union[str, Currency],
    reason: str,
    source_reference: Optional[str] = None,
    callback_url: Optional[str] = None
) -> PaymentResponse
```

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `customer_msisdn` | str | Yes | Customer's phone number (263XXXXXXXXX format) |
| `amount` | float/Decimal | Yes | Payment amount (positive, max 2 decimal places) |
| `currency` | str/Currency | Yes | Currency code (USD or ZiG) |
| `reason` | str | Yes | Description/reason for payment |
| `source_reference` | str | No | Unique transaction reference (auto-generated if not provided) |
| `callback_url` | str | No | URL for transaction status callbacks |

#### Returns

`PaymentResponse` object containing:
- `source_reference`: Transaction reference
- `transaction_status`: Current status
- `amount`: Transaction amount
- `currency`: Transaction currency
- `ecocash_reference`: EcoCash reference
- `is_successful`: Boolean indicating success

#### Example

```python
response = client.make_payment(
    customer_msisdn="263774222475",
    amount=Decimal("25.50"),
    currency=Currency.USD,
    reason="Invoice #INV-2025-001"
)

if response.is_successful:
    print(f"Payment successful: {response.ecocash_reference}")
```

---

### process_refund()

Process a refund for a previous transaction.

#### Signature

```python
def process_refund(
    original_transaction_reference: str,
    source_mobile_number: str,
    amount: Union[float, Decimal],
    currency: Union[str, Currency],
    client_name: str,
    reason: str,
    refund_correlator: Optional[str] = None
) -> RefundResponse
```

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `original_transaction_reference` | str | Yes | Original payment reference (UUID format) |
| `source_mobile_number` | str | Yes | Customer's phone number |
| `amount` | float/Decimal | Yes | Refund amount (cannot exceed original) |
| `currency` | str/Currency | Yes | Currency code |
| `client_name` | str | Yes | Your business name |
| `reason` | str | Yes | Reason for refund |
| `refund_correlator` | str | No | Unique refund ID (auto-generated if not provided) |

#### Example

```python
response = client.process_refund(
    original_transaction_reference="581af738-f459-4629-a72e-8388e0acdb5e",
    source_mobile_number="263774222475",
    amount=10.50,
    currency="USD",
    client_name="My Store",
    reason="Product return"
)
```

---

### lookup_transaction()

Look up a transaction by reference.

#### Signature

```python
def lookup_transaction(
    source_reference: str,
    source_mobile_number: str
) -> TransactionLookupResponse
```

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `source_reference` | str | Yes | Transaction reference (UUID format) |
| `source_mobile_number` | str | Yes | Customer's phone number |

#### Example

```python
response = client.lookup_transaction(
    source_reference="581af738-f459-4629-a72e-8388e0acdb5e",
    source_mobile_number="263774222475"
)

print(f"Status: {response.status}")
print(f"Amount: {response.transaction_currency} {response.transaction_amount}")
```

---

## Data Models

### PaymentRequest

```python
@dataclass
class PaymentRequest:
    customer_msisdn: str
    amount: Union[float, Decimal]
    reason: str
    currency: Union[str, Currency]
    source_reference: Optional[str] = None
    callback_url: Optional[str] = None
```

### PaymentResponse

```python
@dataclass
class PaymentResponse:
    source_reference: str
    transaction_status: TransactionStatus
    amount: Decimal
    currency: Currency
    response_message: str
    ecocash_reference: str
    # ... additional optional fields
    
    @property
    def is_successful(self) -> bool:
        """Check if payment was successful."""
```

### TransactionLookupResponse

```python
@dataclass
class TransactionLookupResponse:
    customer_msisdn: str
    reference: str
    ecocash_reference: str
    status: TransactionStatus
    transaction_date_time: str
    amount: Dict[str, Any]
    
    @property
    def transaction_amount(self) -> Decimal:
        """Get transaction amount as Decimal."""
    
    @property
    def transaction_currency(self) -> str:
        """Get transaction currency."""
```

---

## Error Handling

### Exception Hierarchy

```
EcoCashException (base)
├── AuthenticationError
├── ValidationError
├── PaymentError
├── RefundError
├── NetworkError
├── RateLimitError
├── TransactionNotFoundError
├── ConfigurationError
└── TimeoutError
```

### Error Handling Examples

```python
from ecocash import (
    EcoCashClient,
    ValidationError,
    AuthenticationError,
    PaymentError,
    RateLimitError,
    NetworkError
)

try:
    response = client.make_payment(...)
    
except ValidationError as e:
    # Handle validation errors
    print(f"Invalid input: {e.message}")
    print(f"Field: {e.field}")
    
except AuthenticationError as e:
    # Handle authentication failures
    print(f"Authentication failed: {e.message}")
    
except RateLimitError as e:
    # Handle rate limiting
    print(f"Rate limited. Retry after: {e.retry_after} seconds")
    
except PaymentError as e:
    # Handle payment-specific errors
    print(f"Payment failed: {e.message}")
    print(f"Error code: {e.error_code}")
    
except NetworkError as e:
    # Handle network issues
    print(f"Network error: {e.message}")
    
except Exception as e:
    # Handle unexpected errors
    print(f"Unexpected error: {str(e)}")
```

---

## Validators

### Available Validators

| Function | Description | Example |
|----------|-------------|---------|
| `validate_msisdn(msisdn)` | Validate phone number format | `validate_msisdn("263774222475")` → `True` |
| `format_msisdn(msisdn)` | Format phone number to 263XXXXXXXXX | `format_msisdn("0774222475")` → `"263774222475"` |
| `validate_amount(amount)` | Validate transaction amount | `validate_amount(10.50)` → `True` |
| `validate_uuid(value)` | Validate UUID format | `validate_uuid("581af738...")` → `True` |
| `validate_currency(currency)` | Validate currency code | `validate_currency("USD")` → `True` |
| `validate_url(url)` | Validate URL format | `validate_url("https://...")` → `True` |

### Usage Example

```python
from ecocash.validators import validate_msisdn, format_msisdn

# Validate phone number
if not validate_msisdn(phone):
    phone = format_msisdn(phone)
    if not phone:
        raise ValueError("Invalid phone number")

# Use validated phone number
response = client.make_payment(customer_msisdn=phone, ...)
```

---

## Utilities

### Utility Functions

| Function | Description |
|----------|-------------|
| `generate_uuid()` | Generate a new UUID string |
| `get_timestamp()` | Get current ISO timestamp |
| `format_amount(amount)` | Format amount for display |
| `parse_api_timestamp(timestamp)` | Parse API timestamp |
| `exponential_backoff(attempt)` | Calculate backoff delay |
| `mask_sensitive_data(data)` | Mask sensitive information |
| `create_signature(data, key)` | Create HMAC signature |

### Usage Examples

```python
from ecocash.utils import generate_uuid, format_amount

# Generate unique reference
reference = generate_uuid()

# Format amount for display
display_amount = format_amount(Decimal("10.50"))  # "10.50"
```

---

## Best Practices

### 1. Use Decimal for Amounts

Always use `Decimal` for monetary amounts to avoid floating-point precision issues:

```python
from decimal import Decimal

# Good
amount = Decimal("10.50")

# Avoid
amount = 10.5  # Can lead to precision issues
```

### 2. Implement Idempotency

Use unique transaction references to prevent duplicate processing:

```python
import uuid

# Generate unique reference for each transaction
reference = str(uuid.uuid4())

# Store reference and check before processing
if not is_duplicate(reference):
    response = client.make_payment(
        source_reference=reference,
        ...
    )
```

### 3. Handle Rate Limits

Implement retry logic with exponential backoff:

```python
import time

def make_payment_with_retry(client, **kwargs):
    max_retries = 3
    
    for attempt in range(max_retries):
        try:
            return client.make_payment(**kwargs)
        except RateLimitError as e:
            if attempt < max_retries - 1 and e.retry_after:
                time.sleep(e.retry_after)
            else:
                raise
```

### 4. Log Transactions

Always log transaction attempts and results:

```python
import logging

logger = logging.getLogger(__name__)

try:
    response = client.make_payment(...)
    logger.info(f"Payment successful: {response.ecocash_reference}")
except Exception as e:
    logger.error(f"Payment failed: {str(e)}")
```

### 5. Validate Input Early

Validate all input before making API calls:

```python
from ecocash.validators import validate_msisdn, validate_amount

# Validate before processing
if not validate_msisdn(phone):
    raise ValueError("Invalid phone number")

if not validate_amount(amount):
    raise ValueError("Invalid amount")

# Process payment
response = client.make_payment(...)
```

### 6. Use Environment Variables

Never hardcode API keys:

```python
import os

# Good
api_key = os.getenv('ECOCASH_API_KEY')
client = EcoCashClient(api_key=api_key)

# Never do this
client = EcoCashClient(api_key="hardcoded-key")
```

### 7. Implement Webhooks

Use callbacks for reliable transaction status updates:

```python
response = client.make_payment(
    ...,
    callback_url="https://your-domain.com/payment-webhook"
)
```

---

## Migration Guide

### Migrating from Direct API Calls

If you're currently making direct HTTP requests to the EcoCash API, here's how to migrate:

#### Before (Direct API Calls)

```python
import requests

headers = {'X-API-KEY': 'your-key'}
data = {
    'customerMsisdn': '263774222475',
    'amount': 10.50,
    'currency': 'USD',
    'reason': 'Payment',
    'sourceReference': 'some-uuid'
}

response = requests.post(
    'https://developers.ecocash.co.zw/api/ecocash_pay/api/v2/payment/instant/c2b/sandbox',
    json=data,
    headers=headers
)
```

#### After (Using SDK)

```python
from ecocash import EcoCashClient

client = EcoCashClient(api_key='your-key')
response = client.make_payment(
    customer_msisdn='263774222475',
    amount=10.50,
    currency='USD',
    reason='Payment'
)
```

### Benefits of Migration

1. **Automatic retry logic** - No need to implement your own
2. **Type safety** - Catch errors at development time
3. **Built-in validation** - Input validation before API calls
4. **Better error handling** - Specific exception types
5. **Cleaner code** - Less boilerplate, more readable

---

## Support and Resources

### Documentation

- [GitHub Repository](https://github.com/Fukuzeya/ecocash-python-sdk)
- [API Reference](https://developers.ecocash.co.zw/docs)
- [Examples](https://github.com/Fukuzeya/ecocash-python-sdk/tree/main/examples)

### Getting Help

- **Issues**: [GitHub Issues](https://github.com/Fukuzeya/ecocash-python-sdk/issues)
- **Discussions**: [GitHub Discussions](https://github.com/Fukuzeya/ecocash-python-sdk/discussions)
- **Email**: samsonfukuzeya123@gmail.com

### Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### License

This SDK is distributed under the MIT License. See [LICENSE](LICENSE) for more information.

---

## Appendix

### Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `ECOCASH_API_KEY` | API key for authentication | Required |
| `ECOCASH_ENVIRONMENT` | Environment (sandbox/production) | sandbox |
| `ECOCASH_TIMEOUT` | Request timeout in seconds | 30 |
| `ECOCASH_MAX_RETRIES` | Maximum retry attempts | 3 |
| `ECOCASH_DEBUG` | Enable debug logging | false |
| `ECOCASH_API_BASE_URL` | Override base URL (for testing) | None |

### HTTP Status Codes

| Code | Description | SDK Exception |
|------|-------------|---------------|
| 200 | Success | None |
| 400 | Bad Request | ValidationError |
| 401 | Unauthorized | AuthenticationError |
| 402 | Request Failed | PaymentError |
| 403 | Forbidden | AuthenticationError |
| 404 | Not Found | TransactionNotFoundError |
| 409 | Conflict | PaymentError |
| 429 | Too Many Requests | RateLimitError |
| 500 | Server Error | NetworkError |

### Sandbox Test Credentials

For sandbox testing, use these PIN codes:
- `0000`
- `1234`
- `9999`

Test phone numbers should follow the format: `263XXXXXXXXX`

---

*Last Updated: 01 September 2025*
*SDK Version: 1.0.0*