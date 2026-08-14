from datetime import date
import pytest
from pydantic import ValidationError
from zentry_core.models.transaction import NormalizedTransaction, TransactionAction
from zentry_core.models.portfolio import AssetPosition, PortfolioState

def test_normalized_transaction_valid():
    """Test successful creation of a NormalizedTransaction with valid data."""
    tx = NormalizedTransaction(
        transaction_date=date(2026, 1, 1),
        action=TransactionAction.BUY,
        symbol="AAPL",
        description="Bought Apple",
        quantity=10.0,
        price=150.0,
        fees=1.0,
        amount=-1501.0
    )
    assert tx.symbol == "AAPL"
    assert tx.action == TransactionAction.BUY

def test_normalized_transaction_immutability():
    """Test that Rule #2 (Immutability) is strictly enforced via frozen=True."""
    tx = NormalizedTransaction(
        transaction_date=date(2026, 1, 1),
        action=TransactionAction.BUY,
        symbol="AAPL",
        description="Bought Apple",
        quantity=10.0,
        price=150.0,
        fees=1.0,
        amount=-1501.0
    )
    with pytest.raises(ValidationError):
        # Attempting to mutate a frozen pydantic model should raise a validation error
        tx.symbol = "MSFT"

def test_invalid_transaction_action():
    """Test that invalid actions are rejected by the Enum validation."""
    with pytest.raises(ValidationError):
        NormalizedTransaction(
            transaction_date=date(2026, 1, 1),
            action="InvalidAction", # Should fail
            symbol="AAPL",
            description="Bought Apple",
            quantity=10.0,
            price=150.0,
            fees=1.0,
            amount=-1501.0
        )

def test_portfolio_state_initialization():
    """Test the creation of the PortfolioState and AssetPositions."""
    pos1 = AssetPosition(symbol="AAPL", total_quantity=50.0, cost_basis=120.0)
    pos2 = AssetPosition(symbol="MSFT", total_quantity=20.0, cost_basis=300.0)
    
    state = PortfolioState(
        positions={"AAPL": pos1, "MSFT": pos2},
        cash_balance=1000.0
    )
    
    assert state.cash_balance == 1000.0
    assert "AAPL" in state.positions
    assert state.positions["MSFT"].total_quantity == 20.0
