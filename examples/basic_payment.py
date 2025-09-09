"""
Basic payment example

Demonstrates how to make a simple payment using the EcoCash SDK.
"""

import os
import sys
from decimal import Decimal
import traceback

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ecocash import EcoCashClient, Currency, ValidationError, PaymentError


def main():
    """Run basic payment example."""
    
    # Initialize client
    # In production, use environment variables for API key
    api_key = ''
    
    client = EcoCashClient(
        api_key=api_key,
        environment='sandbox',  # Use 'production' for live transactions
        debug=True  # Enable debug logging
    )
    
    try:
        # Make a payment
        print("🚀 Initiating payment...")
        
        response = client.make_payment(
            customer_msisdn="263778081286",  # Customer phone number
            amount=Decimal("10.50"),  # Use Decimal for precise amounts
            currency=Currency.USD,
            reason="Payment for Order #12345"
        )
        
        
        # Check if payment was successful
        if response.is_successful:
            print("✅ Payment successful!")
            print(f"   Transaction Reference: {response.source_reference}")
            print(f"   EcoCash Reference: {response.ecocash_reference}")
            print(f"   Amount: {response.currency} {response.amount}")
            print(f"   Status: {response.transaction_status}")
            
            # Save the reference for future lookups or refunds
            with open('payment_references.txt', 'a') as f:
                f.write(f"{response.source_reference},{response.ecocash_reference}\n")
        else:
            print(f"❌ Payment failed: {response.response_message}")
            print(f"   Status: {response.transaction_status}")
            
    except ValidationError as e:
        print(f"❌ Validation Error: {e.message}")
        if e.field:
            print(f"   Field: {e.field}")
            
    except PaymentError as e:
        print(f"❌ Payment Error: {e.message}")
        if e.error_code:
            print(f"   Error Code: {e.error_code}")
            
    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")
        traceback.print_exc()
    
    finally:
        # Clean up
        client.close()


if __name__ == "__main__":
    main()