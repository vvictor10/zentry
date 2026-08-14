from enum import Enum
from datetime import date
from pydantic import BaseModel, Field

class TransactionAction(str, Enum):
    """Enumeration of all supported transaction actions."""
    BUY = "Buy"
    SELL = "Sell"
    DIVIDEND = "Dividend"
    REINVEST_DIVIDEND = "Reinvest Dividend"
    BUY_TO_OPEN = "Buy to Open"
    BUY_TO_CLOSE = "Buy to Close"
    SELL_TO_OPEN = "Sell to Open"
    SELL_TO_CLOSE = "Sell to Close"
    EXPIRE = "Expire"
    TRANSFER = "Transfer"

class NormalizedTransaction(BaseModel):
    """
    Core Domain DTO representing a single normalized financial transaction.
    All adapters in the ingestion layer MUST map their data to this exact schema.
    """
    transaction_date: date = Field(..., description="The date the transaction was executed")
    action: TransactionAction = Field(..., description="The categorized action of the transaction")
    symbol: str = Field(..., description="The ticker symbol or option contract identifier")
    description: str = Field(..., description="A human-readable description of the transaction")
    quantity: float = Field(..., description="The number of shares or contracts (negative for sells)")
    price: float = Field(..., description="The execution price per unit")
    fees: float = Field(default=0.0, description="Any commissions or fees associated with the trade")
    amount: float = Field(..., description="The total net cash impact of the transaction")

    class Config:
        frozen = True  # Enforces Immutability (Rule #2)
