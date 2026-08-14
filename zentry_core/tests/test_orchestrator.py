import pytest
import pyarrow as pa
import pandas as pd
import datetime
from zentry_core.orchestrator import ZentryOrchestrator
from zentry_market_data.interfaces import MarketDataProvider

class MockMarketAdapter(MarketDataProvider):
    """A fake market adapter for E2E testing without network calls."""
    def get_historical_prices(self, tickers, start_date, end_date=None):
        # Create a fake timeseries of prices
        dates = pd.date_range(start=start_date, end=end_date or datetime.date.today(), freq='B')
        
        data = {}
        for t in tickers:
            if t == "AAPL":
                # Price starts at 100, goes up to 150
                data[t] = [100.0 + (i * 0.5) for i in range(len(dates))]
            elif t == "TSLA":
                # Price starts at 200, goes down to 10
                data[t] = [max(10.0, 200.0 - (i * 1.0)) for i in range(len(dates))]
            else:
                data[t] = [50.0 for _ in range(len(dates))]
                
        return pd.DataFrame(data, index=dates)

    def get_historical_close_prices(self, tickers, start_date, end_date=None):
        return self.get_historical_prices(tickers, start_date, end_date)

def test_orchestrator_e2e_flow():
    """Test the full flow from raw arrow table to final portfolio state."""
    
    # 1. Create a dummy pyarrow table (mocking the Scrubber output)
    data = {
        'date': [
            datetime.date(2023, 1, 1), 
            datetime.date(2023, 1, 5), 
            datetime.date(2023, 1, 10)
        ],
        'symbol': ['AAPL', 'TSLA', 'AAPL'],
        'action': ['buy', 'buy', 'sell'],
        'quantity': [10.0, 5.0, -5.0],
        'price': [100.0, 200.0, 110.0],
        'fees': [0.0, 0.0, 0.0],
        'amount': [-1000.0, -1000.0, 550.0]
    }
    
    table = pa.table(data)
    
    # 2. Initialize orchestrator with the mock network adapter
    adapter = MockMarketAdapter()
    orchestrator = ZentryOrchestrator(market_adapter=adapter)
    
    # 3. Process
    result = orchestrator.process_portfolio(table)
    
    # 4. Assertions on the PortfolioState
    assert result.total_value > 0
    
    # AAPL net shares should be 10 - 5 = 5
    # TSLA net shares should be 5
    aapl_pos = result.positions.get('AAPL_Taxable')
    tsla_pos = result.positions.get('TSLA_Taxable')
    
    assert aapl_pos is not None
    assert tsla_pos is not None
    assert aapl_pos.total_quantity == 5.0
    assert tsla_pos.total_quantity == 5.0
    assert result.benchmark_cagr == pytest.approx(0.0, abs=1e-9)

def test_process_portfolio_data_cleaning():
    """Test that process_portfolio can handle raw string inputs with dirty data."""
    orchestrator = ZentryOrchestrator(market_adapter=MockMarketAdapter())
    
    dirty_data = {
        "date": ["01/01/2023 as of 01/02/2023", "02/01/2023", "INVALID DATE"],
        "symbol": ["AAPL", "AAPL", "AAPL"],
        "action": ["Buy", "Sell", "Buy"],
        "quantity": ["10", "5", "10"],
        "price": ["$100.00", "$150.00", "150"],
        "fees": ["$0.00", "$0.00", "0"],
        "amount": ["-$1,000.00", "$750.00", "-1500"]
    }
    
    table = pa.table(dirty_data)
    
    # The orchestrator should not crash and should clean the data properly
    state = orchestrator.process_portfolio(table, benchmark_ticker="SPY")
    
    assert state is not None
    # We bought 10, sold 5, and the invalid date row was dropped. So net shares = 5.
    assert state.positions["AAPL_Taxable"].total_quantity == 5.0

def test_process_portfolio_tracks_dividend_cash_and_transfers():
    orchestrator = ZentryOrchestrator(market_adapter=MockMarketAdapter())

    table = pa.table({
        "date": [
            datetime.date(2023, 1, 2),
            datetime.date(2023, 1, 3),
            datetime.date(2023, 1, 4),
        ],
        "symbol": ["ABC", "ABC", ""],
        "action": ["Buy", "Dividend", "Transfer"],
        "quantity": [2.0, 0.0, 0.0],
        "price": [50.0, 0.0, 0.0],
        "fees": [0.0, 0.0, 0.0],
        "amount": [-100.0, 10.0, -5.0],
    })

    state = orchestrator.process_portfolio(table, benchmark_ticker="SPY")

    assert state.positions["ABC_Taxable"].market_value == pytest.approx(100.0)
    assert state.cash_balance == pytest.approx(5.0)
    assert state.total_value == pytest.approx(105.0)
    assert state.dividend_income_series.sum() == pytest.approx(10.0)
    assert state.cash_flow_series.sum() == pytest.approx(95.0)

def test_process_portfolio_tracks_option_premium_cash_without_fake_ticker():
    orchestrator = ZentryOrchestrator(market_adapter=MockMarketAdapter())

    table = pa.table({
        "date": [datetime.date(2023, 1, 2)],
        "symbol": ["TSLA 230120C00050000"],
        "action": ["Sell to Open"],
        "quantity": [-1.0],
        "price": [1.0],
        "fees": [0.0],
        "amount": [100.0],
    })

    state = orchestrator.process_portfolio(table, benchmark_ticker="SPY")

    assert state.positions == {}
    assert state.cash_balance == pytest.approx(100.0)
    assert state.total_value == pytest.approx(100.0)
