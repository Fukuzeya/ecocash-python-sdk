"""
Refund example

Demonstrates how to process refunds for previous transactions.
"""

import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ecocash import EcoCashClient, Currency, RefundError


def process_full_refund(client, transaction_ref, phone_number, amount):
    """Process a full refund for a transaction."""
    
    print(f"Processing full refund for transaction: {transaction_ref}")
    
    try:
        response = client.process_refund(
            original_transaction_reference=transaction_ref,
            source_mobile_number=phone_number,
            amount=amount,
            currency=Currency.USD,
            client_name="My Business",
            reason="Customer requested full refund"
        )
        
        if response.is_successful:
            print("✅ Full refund processed successfully")
            print(f"   Refund Reference: {response.ecocash_reference}")
            print(f"   Amount Refunded: {response.currency} {response.amount}")
            return response
        else:
            print(f"❌ Refund failed: {response.response_message}")
            return None
            
    except RefundError as e:
        print(f"❌ Refund Error: {e.message}")
        return None


def process_partial_refund(client, transaction_ref, phone_number, original_amount, refund_amount):
    """Process a partial refund for a transaction."""
    
    print(f"Processing partial refund of {refund_amount} from {original_amount}")
    
    if refund_amount > original_amount:
        print("❌ Error: Refund amount cannot exceed original amount")
        return None
    
    try:
        response = client.process_refund(
            original_transaction_reference=transaction_ref,
            source_mobile_number=phone_number,
            amount=refund_amount,
            currency=Currency.USD,
            client_name="My Business",
            reason=f"Partial refund - customer kept some items"
        )
        
        if response.is_successful:
            print("✅ Partial refund processed successfully")
            print(f"   Refund Reference: {response.ecocash_reference}")
            print(f"   Amount Refunded: {response.currency} {response.amount}")
            print(f"   Remaining: {response.currency} {original_amount - refund_amount}")
            return response
        else:
            print(f"❌ Refund failed: {response.response_message}")
            return None
            
    except RefundError as e:
        print(f"❌ Refund Error: {e.message}")
        return None


def main():
    """Run refund examples."""
    
    # Initialize client
    api_key = os.getenv('ECOCASH_API_KEY', 'your-sandbox-api-key')
    client = EcoCashClient(api_key=api_key, environment='sandbox')
    
    # Example transaction details (replace with actual values)
    transaction_ref = "581af738-f459-4629-a72e-8388e0acdb5e"
    phone_number = "263778081286"
    original_amount = Decimal("100.00")
    
    print("=" * 50)
    print("REFUND PROCESSING EXAMPLES")
    print("=" * 50)
    
    # Example 1: Full refund
    print("\n📋 Example 1: Full Refund")
    print("-" * 30)
    process_full_refund(client, transaction_ref, phone_number, original_amount)
    
    # Example 2: Partial refund
    print("\n📋 Example 2: Partial Refund")
    print("-" * 30)
    partial_amount = Decimal("25.00")
    process_partial_refund(client, transaction_ref, phone_number, original_amount, partial_amount)
    
    # Example 3: Multiple partial refunds
    print("\n📋 Example 3: Multiple Partial Refunds")
    print("-" * 30)
    refund_amounts = [Decimal("10.00"), Decimal("15.00"), Decimal("5.00")]
    total_refunded = Decimal("0.00")
    
    for i, amount in enumerate(refund_amounts, 1):
        print(f"\nRefund #{i}:")
        response = process_partial_refund(
            client, transaction_ref, phone_number, 
            original_amount, amount
        )
        if response:
            total_refunded += amount
    
    print(f"\n📊 Total Refunded: USD {total_refunded}")
    print(f"📊 Remaining Balance: USD {original_amount - total_refunded}")
    
    # Clean up
    client.close()


if __name__ == "__main__":
    main()
