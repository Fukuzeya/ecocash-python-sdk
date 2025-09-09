"""
Advanced usage examples
Demonstrates advanced features and patterns with the EcoCash SDK.
"""

import os
import sys
import json
import asyncio
import logging
from decimal import Decimal
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from typing import List, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ecocash import (
    EcoCashClient,
    Currency,
    PaymentRequest,
    EcoCashException,
    RateLimitError
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PaymentProcessor:
    """
    Advanced payment processor with features like:
    - Batch processing
    - Retry logic
    - Transaction logging
    - Error recovery
    """
    
    def __init__(self, api_key: str, environment: str = 'sandbox'):
        """Initialize payment processor."""
        self.client = EcoCashClient(api_key=api_key, environment=environment)
        self.transaction_log = []
        self.failed_transactions = []
    
    def process_single_payment(self, 
                              msisdn: str, 
                              amount: Decimal, 
                              reason: str) -> dict:
        """Process a single payment with error handling."""
        
        result = {
            'msisdn': msisdn,
            'amount': str(amount),
            'reason': reason,
            'status': 'pending',
            'reference': None,
            'error': None,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            response = self.client.make_payment(
                customer_msisdn=msisdn,
                amount=amount,
                currency=Currency.USD,
                reason=reason
            )
            
            if response.is_successful:
                result['status'] = 'success'
                result['reference'] = response.ecocash_reference
                logger.info(f"✅ Payment successful for {msisdn}: {response.ecocash_reference}")
            else:
                result['status'] = 'failed'
                result['error'] = response.response_message
                logger.warning(f"❌ Payment failed for {msisdn}: {response.response_message}")
                
        except RateLimitError as e:
            result['status'] = 'rate_limited'
            result['error'] = str(e)
            logger.error(f"🚫 Rate limited for {msisdn}: {e}")
            # Could implement retry with backoff here
            
        except EcoCashException as e:
            result['status'] = 'error'
            result['error'] = str(e)
            logger.error(f"❌ Error processing payment for {msisdn}: {e}")
            
        except Exception as e:
            result['status'] = 'error'
            result['error'] = f"Unexpected error: {str(e)}"
            logger.error(f"💥 Unexpected error for {msisdn}: {e}")
        
        # Log transaction
        self.transaction_log.append(result)
        
        if result['status'] != 'success':
            self.failed_transactions.append(result)
        
        return result
    
    def process_batch_payments(self, 
                              payments: List[Tuple[str, Decimal, str]], 
                              max_workers: int = 5) -> List[dict]:
        """
        Process multiple payments in parallel.
        
        Args:
            payments: List of (msisdn, amount, reason) tuples
            max_workers: Maximum number of parallel workers
            
        Returns:
            List of payment results
        """
        
        logger.info(f"Processing batch of {len(payments)} payments...")
        
        results = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            
            for msisdn, amount, reason in payments:
                future = executor.submit(
                    self.process_single_payment,
                    msisdn, amount, reason
                )
                futures.append(future)
            
            # Collect results
            for future in futures:
                try:
                    result = future.result(timeout=30)
                    results.append(result)
                except Exception as e:
                    logger.error(f"Failed to get result: {e}")
                    results.append({
                        'status': 'error',
                        'error': str(e)
                    })
        
        # Print summary
        successful = sum(1 for r in results if r['status'] == 'success')
        failed = sum(1 for r in results if r['status'] != 'success')
        
        logger.info(f"Batch processing complete: {successful} successful, {failed} failed")
        
        return results
    
    def retry_failed_transactions(self, max_retries: int = 3) -> List[dict]:
        """Retry failed transactions with exponential backoff."""
        
        if not self.failed_transactions:
            logger.info("No failed transactions to retry")
            return []
        
        logger.info(f"Retrying {len(self.failed_transactions)} failed transactions...")
        
        retry_results = []
        
        for transaction in self.failed_transactions[:]:  # Copy list
            retries = 0
            success = False
            
            while retries < max_retries and not success:
                retries += 1
                logger.info(f"Retry {retries}/{max_retries} for {transaction['msisdn']}")
                
                # Exponential backoff
                if retries > 1:
                    import time
                    delay = 2 ** (retries - 1)
                    logger.info(f"Waiting {delay} seconds before retry...")
                    time.sleep(delay)
                
                result = self.process_single_payment(
                    transaction['msisdn'],
                    Decimal(transaction['amount']),
                    transaction['reason']
                )
                
                if result['status'] == 'success':
                    success = True
                    self.failed_transactions.remove(transaction)
                    logger.info(f"✅ Retry successful for {transaction['msisdn']}")
                
                retry_results.append(result)
        
        return retry_results
    
    def save_transaction_log(self, filename: str = 'transaction_log.json'):
        """Save transaction log to file."""
        
        with open(filename, 'w') as f:
            json.dump(self.transaction_log, f, indent=2, default=str)
        
        logger.info(f"Transaction log saved to {filename}")
    
    def generate_report(self) -> dict:
        """Generate a summary report of all transactions."""
        
        total = len(self.transaction_log)
        successful = sum(1 for t in self.transaction_log if t['status'] == 'success')
        failed = sum(1 for t in self.transaction_log if t['status'] == 'failed')
        errors = sum(1 for t in self.transaction_log if t['status'] == 'error')
        
        total_amount = sum(
            Decimal(t['amount']) 
            for t in self.transaction_log 
            if t['status'] == 'success'
        )
        
        report = {
            'summary': {
                'total_transactions': total,
                'successful': successful,
                'failed': failed,
                'errors': errors,
                'success_rate': f"{(successful/total*100):.2f}%" if total > 0 else "0%",
                'total_amount_processed': str(total_amount)
            },
            'transactions': self.transaction_log
        }
        
        return report
    
    def close(self):
        """Clean up resources."""
        self.client.close()


def example_batch_processing():
    """Example of batch payment processing."""
    
    # Sample payment data (replace with actual data)
    payments = [
        ("263778081286", Decimal("10.50"), "Payment 1"),
        ("263774222476", Decimal("25.00"), "Payment 2"),
        ("263774222477", Decimal("15.75"), "Payment 3"),
        ("263774222478", Decimal("30.00"), "Payment 4"),
        ("263774222479", Decimal("5.50"), "Payment 5"),
    ]
    
    # Initialize processor
    api_key = os.getenv('ECOCASH_API_KEY', 'your-sandbox-api-key')
    processor = PaymentProcessor(api_key=api_key)
    
    try:
        # Process payments in batch
        results = processor.process_batch_payments(payments, max_workers=3)
        
        # Retry failed transactions
        if processor.failed_transactions:
            processor.retry_failed_transactions(max_retries=2)
        
        # Generate and print report
        report = processor.generate_report()
        
        print("\n" + "=" * 50)
        print("PAYMENT PROCESSING REPORT")
        print("=" * 50)
        print(f"Total Transactions: {report['summary']['total_transactions']}")
        print(f"Successful: {report['summary']['successful']}")
        print(f"Failed: {report['summary']['failed']}")
        print(f"Errors: {report['summary']['errors']}")
        print(f"Success Rate: {report['summary']['success_rate']}")
        print(f"Total Amount: USD {report['summary']['total_amount_processed']}")
        
        # Save log
        processor.save_transaction_log()
        
    finally:
        processor.close()


def example_webhook_handler():
    """Example webhook handler for payment callbacks."""
    
    from flask import Flask, request, jsonify
    
    app = Flask(__name__)
    
    @app.route('/payment-callback', methods=['POST'])
    def payment_callback():
        """Handle payment status callbacks from EcoCash."""
        
        try:
            # Parse callback data
            data = request.json
            
            logger.info(f"Received callback: {data}")
            
            # Extract important fields
            transaction_ref = data.get('transactionReference')
            status = data.get('transactionStatus')
            amount = data.get('amount')
            
            # Process based on status
            if status == 'COMPLETED':
                # Update database, send confirmation email, etc.
                logger.info(f"Payment confirmed: {transaction_ref}")
                # TODO: Implement your business logic here
                
            elif status == 'FAILED':
                # Handle failed payment
                logger.warning(f"Payment failed: {transaction_ref}")
                # TODO: Implement failure handling
                
            else:
                logger.info(f"Payment status: {status} for {transaction_ref}")
            
            # Return success response
            return jsonify({'status': 'received'}), 200
            
        except Exception as e:
            logger.error(f"Error processing callback: {e}")
            return jsonify({'error': 'Processing failed'}), 500
    
    # Run webhook server
    app.run(host='0.0.0.0', port=5000, debug=True)


def main():
    """Run advanced usage examples."""
    
    print("=" * 50)
    print("ADVANCED USAGE EXAMPLES")
    print("=" * 50)
    
    # Run batch processing example
    print("\n📋 Batch Payment Processing")
    print("-" * 30)
    example_batch_processing()
    
    # Note: Uncomment to run webhook server
    # print("\n📋 Webhook Handler")
    # print("-" * 30)
    # example_webhook_handler()


if __name__ == "__main__":
    main()