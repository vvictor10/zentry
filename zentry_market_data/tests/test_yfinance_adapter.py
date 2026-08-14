import pytest
import pandas as pd
import datetime
from zentry_market_data.adapters import yfinance_adapter
from zentry_market_data.adapters.yfinance_adapter import YFinanceAdapter
from zentry_market_data.interfaces import MarketDataError

def test_yfinance_adapter_success(monkeypatch):
    """Test that the adapter successfully fetches data for multiple tickers concurrently."""
    dates = pd.date_range("2023-01-03", periods=3, freq="B")
    columns = pd.MultiIndex.from_product([["Adj Close"], ["AAPL", "MSFT"]])
    response = pd.DataFrame(
        [[100.0, None], [101.0, 201.0], [102.0, 202.0]],
        index=dates,
        columns=columns,
    )
    calls = []

    def fake_download(tickers, **kwargs):
        calls.append((tickers, kwargs))
        return response

    monkeypatch.setattr(yfinance_adapter.yf, "download", fake_download)
    adapter = YFinanceAdapter()
    
    start_date = datetime.date(2023, 1, 1)
    end_date = datetime.date(2023, 1, 10)
    
    df = adapter.get_historical_prices(["AAPL", "MSFT"], start_date, end_date)
    
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert "AAPL" in df.columns
    assert "MSFT" in df.columns
    assert not df.isna().any().any()
    assert calls[0][0] == ["AAPL", "MSFT"]
    assert calls[0][1]["start"] == "2023-01-01"
    assert calls[0][1]["end"] == "2023-01-10"

def test_yfinance_adapter_invalid_ticker(monkeypatch):
    """Test that the adapter handles completely invalid tickers gracefully by dropping them or raising."""
    monkeypatch.setattr(yfinance_adapter.yf, "download", lambda *args, **kwargs: pd.DataFrame())
    adapter = YFinanceAdapter()
    
    start_date = datetime.date(2023, 1, 1)
    end_date = datetime.date(2023, 1, 5)
    
    with pytest.raises(MarketDataError):
        # This ticker doesn't exist, yfinance returns empty
        adapter.get_historical_prices(["FAKE_TICKER_123456"], start_date, end_date)

def test_yfinance_adapter_empty_list():
    """Test empty list returns empty dataframe immediately."""
    adapter = YFinanceAdapter()
    df = adapter.get_historical_prices([], datetime.date(2023, 1, 1))
    assert df.empty
