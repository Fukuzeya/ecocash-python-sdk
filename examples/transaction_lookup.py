"""
Transaction lookup example

Demonstrates how to look up transaction status and details.
"""

import os
import sys
from datetime import datetime, timedelta

from ecocash.exceptions import TransactionNotFoundError

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ecocash import EcoCashClient


def lookup_single_transaction(client, reference, phone_number):
    """Look up a single transaction."""
    
    print(f"Looking up transaction: {reference}")
    
    try:
        response = client.lookup_transaction(
            source_reference=reference,
            source_mobile_number=phone_number
        )
        
        print("✅ Transaction found!")
        print(f"   Status: {response.status}")
        print(f"   Amount: {response.transaction_currency} {response.transaction_amount}")
        print(f"   EcoCash Reference: {response.ecocash_reference}")
        print(f"   Date/Time: {response.transaction_date_time}")
        print(f"   Customer: {response.customer_msisdn}")
        
        # Check if successful
        if response.is_successful:
            print("   ✓ Transaction was successful")
        else:
            print("   ✗ Transaction was not successful")
        
        return response
        
    except TransactionNotFoundError as e:
        print(f"❌ Transaction not found: {e.reference}")
        return None
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return None


def batch_lookup_transactions(client, transactions):
    """Look up multiple transactions in batch."""
    
    print(f"Looking up {len(transactions)} transactions...")
    print("=" * 50)
    
    results = {
        'found': [],
        'not_found': [],
        'successful': [],
        'failed': []
    }
    
    for ref, phone in transactions:
        print(f"\n📋 Transaction: {ref[:8]}...")
        response = lookup_single_transaction(client, ref, phone)
        
        if response:
            results['found'].append(response)
            if response.is_successful:
                results['successful'].append(response)
            else:
                results['failed'].append(response)
        else:
            results['not_found'].append(ref)
        
        print("-" * 30)
    
    # Print summary
    print("\n" + "=" * 50)
    print("LOOKUP SUMMARY")
    print("=" * 50)
    print(f"✓ Found: {len(results['found'])} transactions")
    print(f"✗ Not Found: {len(results['not_found'])} transactions")
    print(f"✓ Successful: {len(results['successful'])} transactions")
    print(f"✗ Failed: {len(results['failed'])} transactions")
    
    # Calculate total amounts
    if results['successful']:
        total_successful = sum(t.transaction_amount for t in results['successful'])
        print(f"\n💰 Total Successful Amount: {results['successful'][0].transaction_currency} {total_successful}")
    
    return results


def monitor_transaction_status(client, reference, phone_number, max_attempts=5, delay=2):
    """
    Monitor a transaction status until it's complete or max attempts reached.
    
    Useful for pending transactions.
    """
    import time
    
    print(f"Monitoring transaction: {reference}")
    print(f"Max attempts: {max_attempts}, Delay: {delay}s")
    print("=" * 50)
    
    for attempt in range(1, max_attempts + 1):
        print(f"\n🔍 Attempt {attempt}/{max_attempts}")
        
        try:
            response = client.lookup_transaction(reference, phone_number)
            
            print(f"   Status: {response.status}")
            
            # Check if transaction is in final state
            if response.status in ['SUCCESS', 'COMPLETED', 'FAILED', 'CANCELLED']:
                print(f"   ✓ Transaction reached final state: {response.status}")
                return response
            
            print(f"   ⏳ Transaction still pending...")
            
        except TransactionNotFoundError:
            print("   ❌ Transaction not found yet...")
        
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
        
        if attempt < max_attempts:
            print(f"   Waiting {delay} seconds before next attempt...")
            time.sleep(delay)
    
    print("\n❌ Max attempts reached. Transaction status unknown.")
    return None


def main():
    """Run transaction lookup examples."""
    
    # Initialize client
    api_key = os.getenv('ECOCASH_API_KEY', 'your-sandbox-api-key')
    client = EcoCashClient(api_key=api_key, environment='sandbox')
    
    print("=" * 50)
    print("TRANSACTION LOOKUP EXAMPLES")
    print("=" * 50)
    
    # Example 1: Single transaction lookup
    print("\n📋 Example 1: Single Transaction Lookup")
    print("-" * 30)
    lookup_single_transaction(
        client,
        "581af738-f459-4629-a72e-8388e0acdb5e",
        "263778081286"
    )
    
    # Example 2: Batch lookup
    print("\n📋 Example 2: Batch Transaction Lookup")
    print("-" * 30)
    
    # Sample transactions (replace with actual data)
    transactions = [
        ("581af738-f459-4629-a72e-8388e0acdb5e", "263778081286"),
        ("a1b2c3d4-e5f6-7890-abcd-ef1234567890", "263774222476"),
        ("12345678-90ab-cdef-1234-567890abcdef", "263778081286"),
    ]
    
    batch_results = batch_lookup_transactions(client, transactions)
    
    # Example 3: Monitor pending transaction
    print("\n📋 Example 3: Monitor Pending Transaction")
    print("-" * 30)
    monitor_transaction_status(
        client,
        "pending-transaction-reference",
        "263774222475",
        max_attempts=3,
        delay=5
    )
    
    # Clean up
    client.close()


if __name__ == "__main__":
    main()