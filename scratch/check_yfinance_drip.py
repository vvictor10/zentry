import datetime
from zentry_market_data.adapters.yfinance_adapter import YFinanceAdapter

adapter = YFinanceAdapter()
start = datetime.date(2020, 1, 1)

# Using SPY which definitely pays dividends
adj_close = adapter.get_historical_prices(["SPY"], start)
close = adapter.get_historical_close_prices(["SPY"], start)

are_equal = (adj_close["SPY"] == close["SPY"]).all()
print("Are SPY Adj Close and Close equal?", are_equal)
print("Latest Adj Close:", adj_close["SPY"].iloc[-1])
print("Latest Close:", close["SPY"].iloc[-1])
print("Oldest Adj Close:", adj_close["SPY"].iloc[0])
print("Oldest Close:", close["SPY"].iloc[0])
