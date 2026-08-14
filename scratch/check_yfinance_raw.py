import yfinance as yf

data = yf.download(["SPY"], start="2020-01-01", group_by="column", auto_adjust=False, threads=False, progress=False)
adj = data["Adj Close"]
close = data["Close"]

print(adj.equals(close))
print(adj.head())
print(close.head())
