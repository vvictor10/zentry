import pytest
import pyarrow as pa
import io
from zentry_ingestion.parsers.scrubber import UniversalScrubber, MalformedCSVError

def test_heuristic_mapping_and_cleaning():
    """Test that a messy CSV is correctly mapped and data types are cleaned."""
    csv_data = """
    Trade Date, Type, Ticker, Memo, Qty, Execution Price, Fees & Comm, Net Amount, Account Number
    2026-01-01, Buy, TSLA, Bought Tesla, 10, $250.50, $1.00, -2506.00, 123-456-789
    01/02/2026, Sell, AAPL, Sold Apple, -5, $150.00, 0, 750.00, 123-456-789
    """
    
    scrubber = UniversalScrubber()
    arrow_table = scrubber.scrub_and_convert(io.StringIO(csv_data))
    
    # Check it returned PyArrow
    assert isinstance(arrow_table, pa.Table)
    
    # Convert back to dict for easy assertion
    result = arrow_table.to_pandas().to_dict(orient="records")
    
    # Check mapping
    assert "date" in result[0]
    assert "symbol" in result[0]
    assert "price" in result[0]
    assert "account_type" in result[0]
    
    # Check PII stripping
    assert "account number" not in result[0]
    assert "account" not in result[0]
    assert "description" not in result[0]
    assert "memo" not in result[0]
    
    # Check data cleaning (string to float)
    assert result[0]["price"] == 250.50
    assert result[0]["fees"] == 1.00
    assert result[1]["price"] == 150.00
    assert result[0]["action"] == "Buy"
    assert result[1]["action"] == "Sell"
    assert result[0]["account_type"] == "Taxable"

def test_missing_required_columns():
    """Test that missing required columns raise a MalformedCSVError."""
    # Missing Date and Price
    csv_data = """
    Type, Ticker, Memo, Qty, Net Amount
    Buy, TSLA, Bought Tesla, 10, -2506.00
    """
    
    scrubber = UniversalScrubber()
    with pytest.raises(MalformedCSVError):
        scrubber.scrub_and_convert(io.StringIO(csv_data))
