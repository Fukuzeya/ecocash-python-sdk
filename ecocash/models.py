"""
Data models for EcoCash SDK
Provides dataclasses for request and response objects with validation.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, Union
from uuid import UUID, uuid4

from .enums import Currency, TransactionStatus


@dataclass
class BaseModel:
    """
    Base model class with common functionality.
    
    Provides methods for serialization and validation that are
    inherited by all request and response models.
    """
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert model to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the model
        """
        data = {}
        for key, value in asdict(self).items():
            if value is not None:
                if isinstance(value, (UUID, Decimal)):
                    data[key] = str(value)
                elif isinstance(value, datetime):
                    data[key] = value.isoformat()
                elif hasattr(value, 'value'):  # Enum
                    data[key] = value.value
                else:
                    data[key] = value
        return data
    
    def validate(self) -> None:
        """
        Validate model data.
        
        This method should be overridden by subclasses to implement
        specific validation logic.
        
        Raises:
            ValidationError: If validation fails
        """
        pass


@dataclass
class PaymentRequest(BaseModel):
    """
    Payment request model for C2B transactions.
    
    Attributes:
        customer_msisdn: Customer's phone number (format: 263XXXXXXXXX)
        amount: Transaction amount (positive decimal)
        reason: Description/reason for payment
        currency: Transaction currency (USD or ZiG)
        source_reference: Unique transaction reference (UUID format)
        callback_url: Optional URL for transaction status callbacks
    """
    
    customer_msisdn: str
    amount: Union[float, Decimal]
    reason: str
    currency: Union[str, Currency]
    source_reference: Optional[Union[str, UUID]] = field(default_factory=lambda: str(uuid4()))
    callback_url: Optional[str] = None
    
    def __post_init__(self):
        """Post-initialization processing and validation."""
        # Convert amount to Decimal for precision
        if not isinstance(self.amount, Decimal):
            self.amount = Decimal(str(self.amount))
        
        # Convert currency to Currency enum if string
        if isinstance(self.currency, str):
            self.currency = Currency(self.currency)
        
        # Ensure source_reference is string
        if isinstance(self.source_reference, UUID):
            self.source_reference = str(self.source_reference)
        elif self.source_reference is None:
            self.source_reference = str(uuid4())
    
    def validate(self) -> None:
        """
        Validate payment request data.
        
        Raises:
            ValidationError: If validation fails
        """
        from .validators import validate_msisdn, validate_amount, validate_uuid
        from .exceptions import ValidationError
        
        # Validate MSISDN
        if not validate_msisdn(self.customer_msisdn):
            raise ValidationError(
                f"Invalid MSISDN format: {self.customer_msisdn}. "
                "Expected format: 263XXXXXXXXX",
                field="customer_msisdn"
            )
        
        # Validate amount
        if not validate_amount(self.amount):
            raise ValidationError(
                f"Invalid amount: {self.amount}. Amount must be positive.",
                field="amount"
            )
        
        # Validate source reference
        if not validate_uuid(self.source_reference):
            raise ValidationError(
                f"Invalid source reference: {self.source_reference}. "
                "Must be a valid UUID.",
                field="source_reference"
            )
        
        # Validate reason
        if not self.reason or not self.reason.strip():
            raise ValidationError(
                "Payment reason is required and cannot be empty.",
                field="reason"
            )
        
        # Validate callback URL if provided
        if self.callback_url:
            if not self.callback_url.startswith(('http://', 'https://')):
                raise ValidationError(
                    f"Invalid callback URL: {self.callback_url}. "
                    "Must be a valid HTTP(S) URL.",
                    field="callback_url"
                )
    
    def to_api_dict(self) -> Dict[str, Any]:
        """
        Convert to API request format.
        
        Returns:
            Dictionary formatted for API request
        """
        return {
            "customerMsisdn": self.customer_msisdn,
            "amount": float(self.amount),
            "reason": self.reason,
            "currency": str(self.currency),
            "sourceReference": self.source_reference
        }


@dataclass
class PaymentResponse(BaseModel):
    """
    Payment response model.
    
    Attributes:
        source_reference: Original transaction reference
        transaction_end_time: When transaction completed
        destination_reference_code: EcoCash reference code
        source_mobile_number: Customer's phone number
        transaction_status: Status of the transaction
        amount: Transaction amount
        destination_ecocash_reference: EcoCash transaction reference
        client_merchant_code: Merchant code
        client_merchant_number: Merchant phone number
        client_transaction_date: Transaction date
        description: Transaction description
        response_message: API response message
        currency: Transaction currency
        payment_amount: Amount paid
        ecocash_reference: EcoCash reference
        transaction_start_time: When transaction started
        callback_url: Callback URL if provided
    """
    
    source_reference: str
    transaction_status: Union[str, TransactionStatus]
    amount: Union[float, Decimal]
    currency: Union[str, Currency]
    response_message: str
    ecocash_reference: str
    
    # Optional fields
    transaction_end_time: Optional[str] = None
    destination_reference_code: Optional[str] = None
    source_mobile_number: Optional[str] = None
    destination_ecocash_reference: Optional[str] = None
    client_merchant_code: Optional[str] = None
    client_merchant_number: Optional[str] = None
    client_transaction_date: Optional[str] = None
    description: Optional[str] = None
    payment_amount: Optional[Union[float, Decimal]] = None
    transaction_start_time: Optional[str] = None
    callback_url: Optional[str] = None
    
    def __post_init__(self):
        """Post-initialization processing."""
        # Convert amount to Decimal
        if not isinstance(self.amount, Decimal):
            self.amount = Decimal(str(self.amount))
        
        if self.payment_amount and not isinstance(self.payment_amount, Decimal):
            self.payment_amount = Decimal(str(self.payment_amount))
        
        # Convert to enums if strings
        if isinstance(self.transaction_status, str):
            try:
                self.transaction_status = TransactionStatus(self.transaction_status)
            except ValueError:
                # Keep as string if not a valid enum value
                pass
        
        if isinstance(self.currency, str):
            try:
                self.currency = Currency(self.currency)
            except ValueError:
                # Keep as string if not a valid enum value
                pass
    
    @property
    def is_successful(self) -> bool:
        """Check if payment was successful."""
        if isinstance(self.transaction_status, TransactionStatus):
            return self.transaction_status.is_successful
        return self.transaction_status in ["SUCCESS", "COMPLETED"]
    
    # @classmethod
    # def from_api_response(cls, data: Dict[str, Any]) -> 'PaymentResponse':
    #     """
    #     Create PaymentResponse from API response data.
        
    #     Args:
    #         data: API response dictionary
            
    #     Returns:
    #         PaymentResponse instance
    #     """
    #     # Map API fields to model fields
    #     field_mapping = {
    #         'sourceReference': 'source_reference',
    #         'transactionEndTime': 'transaction_end_time',
    #         'destinationReferenceCode': 'destination_reference_code',
    #         'sourceMobileNumber': 'source_mobile_number',
    #         'transactionStatus': 'transaction_status',
    #         'destinationEcocashReference': 'destination_ecocash_reference',
    #         'clientMerchantCode': 'client_merchant_code',
    #         'clientMerchantNumber': 'client_merchant_number',
    #         'clienttransactionDate': 'client_transaction_date',
    #         'responseMessage': 'response_message',
    #         'paymentAmount': 'payment_amount',
    #         'ecocashReference': 'ecocash_reference',
    #         'transactionstartTime': 'transaction_start_time',
    #         'callbackUrl': 'callback_url'
    #     }
        
    #     # Transform API response to model fields
    #     model_data = {}
    #     for api_field, model_field in field_mapping.items():
    #         if api_field in data:
    #             model_data[model_field] = data[api_field]
        
    #     # Handle fields that don't need mapping
    #     for field in ['amount', 'currency', 'description']:
    #         if field in data:
    #             model_data[field] = data[field]
        
    #     return cls(**model_data)
    
    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'PaymentResponse':
        field_mapping = {
            'sourceReference': 'source_reference',
            'transactionEndTime': 'transaction_end_time',
            'destinationReferenceCode': 'destination_reference_code',
            'sourceMobileNumber': 'source_mobile_number',
            'transactionStatus': 'transaction_status',
            'destinationEcocashReference': 'destination_ecocash_reference',
            'clientMerchantCode': 'client_merchant_code',
            'clientMerchantNumber': 'client_merchant_number',
            'clientTransactionDate': 'client_transaction_date',
            'responseMessage': 'response_message',
            'paymentAmount': 'payment_amount',
            'ecocashReference': 'ecocash_reference',
            'transactionStartTime': 'transaction_start_time',
            'callbackUrl': 'callback_url',
            'amount': 'amount',
            'currency': 'currency',
            'description': 'description',
        }

        model_data = {}
        for api_field, model_field in field_mapping.items():
            if api_field in data:
                if 'amount' in data:
                    try:
                        model_data['amount'] = Decimal(str(data['amount']))
                    except Exception:
                        model_data['amount'] = Decimal("0.00")  # fallback

                model_data[model_field] = data[api_field]

        # 🔐 Ensure required fields exist, otherwise default
        required = ["source_reference", "transaction_status", "amount", "currency", "response_message", "ecocash_reference"]
        for field in required:
            if field not in model_data:
                model_data[field] = data.get(field) or ""  # fallback

        return cls(**model_data)


@dataclass
class RefundRequest(BaseModel):
    """
    Refund request model.
    
    Attributes:
        original_ecocash_transaction_reference: Original transaction reference
        refund_correlator: Unique refund identifier
        source_mobile_number: Customer's phone number
        amount: Refund amount
        client_name: Client/merchant name
        currency: Refund currency
        reason_for_refund: Reason for the refund
    """
    
    original_ecocash_transaction_reference: str
    refund_correlator: str
    source_mobile_number: str
    amount: Union[float, Decimal]
    client_name: str
    currency: Union[str, Currency]
    reason_for_refund: str
    
    def __post_init__(self):
        """Post-initialization processing."""
        # Convert amount to Decimal
        if not isinstance(self.amount, Decimal):
            self.amount = Decimal(str(self.amount))
        
        # Convert currency to enum if string
        if isinstance(self.currency, str):
            self.currency = Currency(self.currency)
    
    def validate(self) -> None:
        """
        Validate refund request data.
        
        Raises:
            ValidationError: If validation fails
        """
        from .validators import validate_msisdn, validate_amount, validate_uuid
        from .exceptions import ValidationError
        
        # Validate MSISDN
        if not validate_msisdn(self.source_mobile_number):
            raise ValidationError(
                f"Invalid MSISDN format: {self.source_mobile_number}",
                field="source_mobile_number"
            )
        
        # Validate amount
        if not validate_amount(self.amount):
            raise ValidationError(
                f"Invalid refund amount: {self.amount}",
                field="amount"
            )
        
        # Validate original reference (should be UUID format)
        if not validate_uuid(self.original_ecocash_transaction_reference):
            raise ValidationError(
                f"Invalid transaction reference: {self.original_ecocash_transaction_reference}",
                field="original_ecocash_transaction_reference"
            )
        
        # Validate required fields
        if not self.client_name or not self.client_name.strip():
            raise ValidationError("Client name is required", field="client_name")
        
        if not self.reason_for_refund or not self.reason_for_refund.strip():
            raise ValidationError("Refund reason is required", field="reason_for_refund")
    
    def to_api_dict(self) -> Dict[str, Any]:
        """Convert to API request format."""
        return {
            "origionalEcocashTransactionReference": self.original_ecocash_transaction_reference,  # Note: API uses 'origional' spelling
            "refundCorelator": self.refund_correlator,  # Note: API uses 'Corelator' spelling
            "sourceMobileNumber": self.source_mobile_number,
            "amount": float(self.amount),
            "clientName": self.client_name,
            "currency": str(self.currency),
            "reasonForRefund": self.reason_for_refund
        }


@dataclass
class RefundResponse(BaseModel):
    """
    Refund response model.
    """

    source_reference: str
    transaction_status: Union[str, 'TransactionStatus']
    amount: Union[float, Decimal]
    currency: Union[str, 'Currency']
    response_message: str
    ecocash_reference: str

    # Optional fields
    transaction_end_time: Optional[str] = None
    destination_reference_code: Optional[str] = None
    source_mobile_number: Optional[str] = None
    destination_ecocash_reference: Optional[str] = None
    client_merchant_code: Optional[str] = None
    client_merchant_number: Optional[str] = None
    client_transaction_date: Optional[str] = None
    description: Optional[str] = None
    payment_amount: Optional[Union[float, Decimal]] = None
    transaction_start_time: Optional[str] = None
    callback_url: Optional[str] = None

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'RefundResponse':
        """Create RefundResponse from API response data."""
        return cls(
            source_reference=data.get("sourceReference"),
            transaction_status=data.get("transactionStatus"),
            amount=data.get("amount"),
            currency=data.get("currency"),
            response_message=data.get("responseMessage"),
            ecocash_reference=data.get("ecocashReference"),
            transaction_end_time=data.get("transactionEndTime"),
            destination_reference_code=data.get("destinationReferenceCode"),
            source_mobile_number=data.get("sourceMobileNumber"),
            destination_ecocash_reference=data.get("destinationEcocashReference"),
            client_merchant_code=data.get("clientMerchantCode"),
            client_merchant_number=data.get("clientMerchantNumber"),
            client_transaction_date=data.get("clientTransactionDate"),
            description=data.get("description"),
            payment_amount=data.get("paymentAmount"),
            transaction_start_time=data.get("transactionStartTime"),
            callback_url=data.get("callbackUrl"),
        )

    @property
    def is_successful(self) -> bool:
        """Check if refund was successful."""
        if isinstance(self.transaction_status, TransactionStatus):
            return self.transaction_status.is_successful
        return self.transaction_status in ["SUCCESS", "COMPLETED"]


@dataclass
class TransactionLookupRequest(BaseModel):
    """
    Transaction lookup request model.
    
    Attributes:
        source_mobile_number: Customer's phone number
        source_reference: Transaction reference (UUID)
    """
    
    source_mobile_number: str
    source_reference: str
    
    def validate(self) -> None:
        """Validate lookup request data."""
        from .validators import validate_msisdn, validate_uuid
        from .exceptions import ValidationError
        
        if not validate_msisdn(self.source_mobile_number):
            raise ValidationError(
                f"Invalid MSISDN: {self.source_mobile_number}",
                field="source_mobile_number"
            )
        
        if not validate_uuid(self.source_reference):
            raise ValidationError(
                f"Invalid reference: {self.source_reference}",
                field="source_reference"
            )
    
    def to_api_dict(self) -> Dict[str, Any]:
        """Convert to API request format."""
        return {
            "sourceMobileNumber": self.source_mobile_number,
            "sourceReference": self.source_reference
        }


@dataclass
class TransactionLookupResponse(BaseModel):
    """
    Transaction lookup response model.
    
    Attributes:
        amount: Transaction amount with currency
        customer_msisdn: Customer's phone number
        reference: Transaction reference
        ecocash_reference: EcoCash transaction reference
        status: Transaction status
        transaction_date_time: When transaction occurred
    """
    
    customer_msisdn: str
    reference: str
    ecocash_reference: str
    status: Union[str, TransactionStatus]
    transaction_date_time: str
    amount: Dict[str, Any]  # Contains 'amount' and 'currency'
    
    def __post_init__(self):
        """Post-initialization processing."""
        # Convert status to enum if string
        if isinstance(self.status, str):
            try:
                self.status = TransactionStatus(self.status)
            except ValueError:
                pass
    
    @property
    def transaction_amount(self) -> Decimal:
        """Get transaction amount as Decimal."""
        return Decimal(str(self.amount.get('amount', 0)))
    
    @property
    def transaction_currency(self) -> str:
        """Get transaction currency."""
        return self.amount.get('currency', '')
    
    @property
    def is_successful(self) -> bool:
        """Check if transaction was successful."""
        if isinstance(self.status, TransactionStatus):
            return self.status.is_successful
        return self.status in ["SUCCESS", "COMPLETED"]
    
    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'TransactionLookupResponse':
        """Create from API response data."""
        return cls(
            customer_msisdn=data.get('customerMsisdn'),
            reference=data.get('reference'),
            ecocash_reference=data.get('ecocashReference'),
            status=data.get('status'),
            transaction_date_time=data.get('transactionDateTime'),
            amount=data.get('amount', {})
        )