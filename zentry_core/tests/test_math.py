import pandas as pd
import pytest
from zentry_core.math.behavioral import calculate_hhi
from zentry_core.math.performance import calculate_tearsheet_metrics
from zentry_core.models.portfolio import AssetPosition

def test_hhi_extreme_concentration():
    """Test HHI for a portfolio with a single asset. Should be exactly 10,000."""
    positions = {
        "TSLA": AssetPosition(symbol="TSLA", total_quantity=100.0, cost_basis=200.0)
    }
    current_prices = {"TSLA": 250.0}
    
    hhi = calculate_hhi(positions, current_prices)
    assert hhi == 10000.0

def test_hhi_perfect_diversification():
    """Test HHI for a perfectly diversified portfolio (e.g. 4 assets at 25% each). Should be 2500."""
    positions = {
        "A": AssetPosition(symbol="A", total_quantity=10.0, cost_basis=100.0),
        "B": AssetPosition(symbol="B", total_quantity=10.0, cost_basis=100.0),
        "C": AssetPosition(symbol="C", total_quantity=10.0, cost_basis=100.0),
        "D": AssetPosition(symbol="D", total_quantity=10.0, cost_basis=100.0),
    }
    # All priced at 100, so equal weight
    current_prices = {"A": 100.0, "B": 100.0, "C": 100.0, "D": 100.0}
    
    hhi = calculate_hhi(positions, current_prices)
    # (25^2) * 4 = 625 * 4 = 2500
    assert hhi == 2500.0

def test_hhi_empty_portfolio():
    """Test HHI for an empty portfolio gracefully returns 0."""
    assert calculate_hhi({}, {}) == 0.0

def test_hhi_uses_position_symbol_with_account_aware_keys():
    positions = {
        "AAPL_Taxable": AssetPosition(symbol="AAPL", total_quantity=10.0, cost_basis=100.0),
        "MSFT_IRA": AssetPosition(symbol="MSFT", total_quantity=10.0, cost_basis=100.0),
    }
    current_prices = {"AAPL": 100.0, "MSFT": 100.0}

    assert calculate_hhi(positions, current_prices) == 5000.0

def test_calculate_tearsheet_metrics():
    """Test that the QuantStats wrapper computes metrics correctly."""
    # Create a deterministic mock timeseries of returns
    # Day 1: +1%, Day 2: -1%, Day 3: +2%
    dates = pd.date_range("2026-01-01", periods=3)
    returns = pd.Series([0.01, -0.01, 0.02], index=dates)
    
    metrics = calculate_tearsheet_metrics(returns)
    
    # Assert keys exist
    assert "sharpe" in metrics
    assert "max_drawdown" in metrics
    assert "volatility" in metrics
    
    # Drawdown should be at least -1%
    assert metrics["max_drawdown"] <= -0.0099
