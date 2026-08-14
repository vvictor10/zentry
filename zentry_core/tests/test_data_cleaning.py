import io
import datetime

import pandas as pd

from zentry_core.data_cleaning import (
    read_broker_csv,
    scrub_holdings,
    scrub_transactions,
    merge_holdings_with_history,
)


class StaticPriceAdapter:
    def get_historical_prices(self, tickers, start_date, end_date=None):
        dates = pd.date_range(start=start_date, end=end_date or datetime.date.today(), freq="B")
        return pd.DataFrame({ticker: [100.0] * len(dates) for ticker in tickers}, index=dates)

    def get_historical_close_prices(self, tickers, start_date, end_date=None):
        return self.get_historical_prices(tickers, start_date, end_date)


def test_read_broker_csv_detects_header_after_preamble():
    csv_data = """Downloaded from Broker Portal
For personal records only
Trade Date,Transaction Type,Ticker Symbol,Qty,Trade Price,Net Amount,Account Number
2024-01-02,Bought,AAPL,10,$100.00,($1,000.00),123456789
"""

    df = read_broker_csv(io.StringIO(csv_data))

    assert list(df.columns) == [
        "Trade Date",
        "Transaction Type",
        "Ticker Symbol",
        "Qty",
        "Trade Price",
        "Net Amount",
        "Account Number",
    ]
    assert len(df) == 1


def test_scrub_transactions_maps_broker_columns_and_drops_pii():
    raw = pd.DataFrame({
        "Trade Date": ["2024-01-02 as of 2024-01-03", "2024-02-05"],
        "Transaction Type": ["Bought", "Qualified Dividend"],
        "Ticker Symbol": [" aapl ", "AAPL"],
        "Qty": ["10", ""],
        "Trade Price": ["$100.00", ""],
        "Fees & Comm": ["$0.65", ""],
        "Net Amount": ["($1,000.65)", "$8.21"],
        "Account Name": ["Victor Roth IRA 1234", "Victor Roth IRA 1234"],
        "Account Number": ["999-888", "999-888"],
        "Order ID": ["ABC123", "XYZ999"],
        "Description": ["Apple Inc", "Dividend Apple Inc"],
    })

    cleaned = scrub_transactions(raw)

    assert list(cleaned.columns) == ["date", "action", "symbol", "quantity", "price", "fees", "amount", "account_type"]
    assert cleaned.loc[0, "date"] == datetime.date(2024, 1, 2)
    assert cleaned.loc[0, "action"] == "Buy"
    assert cleaned.loc[1, "action"] == "Qualified Dividend"
    assert cleaned.loc[0, "symbol"] == "AAPL"
    assert cleaned.loc[0, "amount"] == -1000.65
    assert cleaned.loc[0, "account_type"] == "Roth IRA"
    assert "Account Number" not in cleaned.columns
    assert "Description" not in cleaned.columns
    assert "Order ID" not in cleaned.columns


def test_scrub_holdings_keeps_only_analytics_fields():
    raw = pd.DataFrame({
        "Ticker": ["SCHD", "BND"],
        "Qty (Quantity)": ["1,000.25", "500"],
        "Mkt Val (Market Value)": ["$75,000", "$40,000"],
        "Day Chng $ (Day Change $)": ["$50", "($25)"],
        "Cost Basis": ["$50,000", "$41,000"],
        "Account Name": ["Joint Brokerage 4321", "Traditional IRA 9876"],
        "Ratings": ["A", "B"],
    })

    cleaned = scrub_holdings(raw)

    assert list(cleaned.columns) == ["symbol", "quantity", "account_type"]
    assert cleaned["symbol"].tolist() == ["SCHD", "BND"]
    assert cleaned["quantity"].tolist() == [1000.25, 500.0]
    assert cleaned["account_type"].tolist() == ["Taxable", "Traditional IRA"]


def test_merge_holdings_with_history_reconciles_by_sanitized_account_bucket():
    holdings = pd.DataFrame({
        "Symbol": ["AAPL", "AAPL"],
        "Quantity": [15.0, 20.0],
        "Account Name": ["Roth IRA 1234", "Taxable Brokerage 5678"],
    })
    txns = pd.DataFrame({
        "Date": ["2024-01-02", "2024-01-03"],
        "Action": ["Buy", "Buy"],
        "Symbol": ["AAPL", "AAPL"],
        "Quantity": [5.0, 8.0],
        "Price": [100.0, 100.0],
        "Amount": [-500.0, -800.0],
        "Account Name": ["Roth IRA 1234", "Taxable Brokerage 5678"],
    })

    table = merge_holdings_with_history(holdings, txns, StaticPriceAdapter())
    merged = table.to_pandas()
    synthetic = merged[merged["description"] == "SYNTHETIC STARTING POSITION"]

    assert set(synthetic["account_type"]) == {"Roth IRA", "Taxable"}
    assert synthetic.loc[synthetic["account_type"] == "Roth IRA", "quantity"].iloc[0] == 10.0
    assert synthetic.loc[synthetic["account_type"] == "Taxable", "quantity"].iloc[0] == 12.0
