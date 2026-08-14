import pandas as pd
import yfinance as yf
import quantstats as qs

spy = yf.download("SPY", start="2020-01-01", end="2026-08-13")["Close"]
returns = spy.pct_change().dropna()
cagr = qs.stats.cagr(returns)
print("SPY CAGR:", cagr)
