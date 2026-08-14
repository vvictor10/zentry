from zentry_market_data.adapters.yfinance_adapter import YFinanceAdapter
from zentry_market_data.adapters import CompositeMarketDataAdapter, FREDAdapter, LocalReferenceAdapter, OpenFIGIAdapter
from zentry_market_data.adapters.sec_adapter import SECCompanyFactsAdapter
from zentry_market_data.interfaces import InstrumentProfile
import datetime
import pandas as pd
import pytest


def test_reference_data_benchmark_catalog_comes_from_config():
    adapter = YFinanceAdapter(enable_reference_api=False)

    catalog = adapter.get_benchmark_catalog()

    assert catalog["S&P 500"].ticker == "SPY"
    assert catalog["S&P 500"].source == "local_policy"


def test_reference_data_local_instrument_override_without_network_truth():
    adapter = YFinanceAdapter(enable_reference_api=False)

    profile = adapter.get_instrument_profile("BND")

    assert profile.asset_type == "fixed_income"
    assert profile.confidence >= 0.9


def test_reference_data_classifies_accounts_from_config_rules():
    adapter = YFinanceAdapter(enable_reference_api=False)

    assert adapter.classify_account("Roth IRA").tax_treatment == "tax_free"
    assert adapter.classify_account("Traditional 401k").tax_treatment == "tax_deferred"
    assert adapter.classify_account("Joint Taxable Brokerage").tax_treatment == "taxable"
    assert adapter.classify_account("Mystery Account").tax_treatment == "unknown"


def test_reference_data_policy_thresholds_come_from_config():
    adapter = YFinanceAdapter(enable_reference_api=False)

    thresholds = adapter.get_policy_thresholds()

    assert thresholds.high_yield_cutoff == 0.03
    assert thresholds.withdrawal_reference_rate == 0.039
    assert thresholds.source == "local_policy"


def test_openfigi_maps_ticker_identity_without_local_symbol_hardcoding():
    adapter = OpenFIGIAdapter(fallback_provider=LocalReferenceAdapter())
    adapter._post_mapping = lambda jobs: [{
        "data": [{
            "figi": "BBG000B9XRY4",
            "securityType": "Common Stock",
            "marketSector": "Equity",
            "ticker": "AAPL",
            "name": "APPLE INC",
            "exchCode": "US",
        }]
    }]

    profile = adapter.get_instrument_profile("AAPL")

    assert profile.figi == "BBG000B9XRY4"
    assert profile.asset_type == "equity"
    assert profile.source == "openfigi"


def test_composite_reference_falls_back_to_local_overrides():
    class NoMatchReference:
        def get_instrument_profile(self, symbol):
            return InstrumentProfile(symbol=symbol, source="no_match", confidence=0.0)

        def get_instrument_profiles(self, symbols):
            return {symbol: self.get_instrument_profile(symbol) for symbol in symbols}

    adapter = CompositeMarketDataAdapter(
        price_provider=YFinanceAdapter(enable_reference_api=False),
        live_reference_provider=NoMatchReference(),
    )

    profile = adapter.get_instrument_profile("BND")

    assert profile.asset_type == "fixed_income"
    assert profile.source == "local_override"


def test_fred_without_api_key_returns_empty_series():
    adapter = FREDAdapter(api_key="")

    series = adapter.get_observations("DGS10")

    assert series.empty


def test_composite_delegates_price_methods_and_bulk_reference_fallbacks():
    class PriceProvider:
        def get_historical_prices(self, tickers, start_date, end_date=None):
            return pd.DataFrame({"AAPL": [100.0]})

        def get_historical_close_prices(self, tickers, start_date, end_date=None):
            return pd.DataFrame({"AAPL": [99.0]})

    class LiveReference:
        def get_instrument_profile(self, symbol):
            return InstrumentProfile(symbol=symbol, asset_type="equity", source="live", confidence=0.8)

        def get_instrument_profiles(self, symbols):
            return {
                symbol: InstrumentProfile(symbol=symbol, asset_type="equity", source="live", confidence=0.8)
                for symbol in symbols
                if symbol == "AAPL"
            }

    adapter = CompositeMarketDataAdapter(
        price_provider=PriceProvider(),
        live_reference_provider=LiveReference(),
        enable_live_reference=False,
    )

    assert adapter.get_historical_prices(["AAPL"], datetime.date(2024, 1, 1))["AAPL"].iloc[0] == 100.0
    assert adapter.get_historical_close_prices(["AAPL"], datetime.date(2024, 1, 1))["AAPL"].iloc[0] == 99.0
    assert adapter.get_instrument_profile(" aapl ").source == "live"

    profiles = adapter.get_instrument_profiles([" aapl ", "bnd", ""])

    assert profiles["AAPL"].source == "live"
    assert profiles["BND"].asset_type == "fixed_income"
    assert " " not in profiles


def test_local_reference_empty_unknown_and_price_error_paths():
    adapter = LocalReferenceAdapter()

    assert adapter.get_instrument_profile("").source == "empty"
    assert adapter.get_instrument_profile("NOT_A_REAL_SYMBOL").confidence == 0.0
    assert adapter.get_instrument_profiles(["bnd"])["BND"].asset_type == "fixed_income"
    with pytest.raises(NotImplementedError):
        adapter.get_historical_close_prices(["AAPL"], datetime.date(2024, 1, 1))


def test_openfigi_bulk_fallback_and_asset_type_classification():
    adapter = OpenFIGIAdapter(fallback_provider=LocalReferenceAdapter(), api_key="")
    responses = [
        {"data": [{"ticker": "AAPL", "name": "Apple Inc", "securityType": "Common Stock", "marketSector": "Equity"}]},
        {"warning": "No identifier found."},
        {"data": [{"ticker": "OPT", "securityType": "Option", "marketSector": "Equity"}]},
    ]
    adapter._post_mapping = lambda jobs: responses[:len(jobs)]

    profiles = adapter.get_instrument_profiles(["AAPL", "BND", "OPT"])

    assert adapter._batch_size() == 5
    assert profiles["AAPL"].asset_type == "equity"
    assert profiles["BND"].asset_type == "fixed_income"
    assert profiles["OPT"].asset_type == "derivative"
    assert OpenFIGIAdapter(api_key="secret")._batch_size() == 100
    assert adapter.get_instrument_profiles([]) == {}


def test_openfigi_empty_no_match_and_fallback_merge():
    adapter = OpenFIGIAdapter(fallback_provider=LocalReferenceAdapter())

    assert adapter.get_instrument_profile("").source == "empty"
    assert adapter._profile_from_mapping("AAPL", {"error": "nope"}).source == "openfigi_no_match"
    assert adapter._asset_type_from_openfigi("Govt", "Treasury") == "fixed_income"
    assert adapter._asset_type_from_openfigi("Currency", "Cash") == "cash_equivalent"
    assert adapter._asset_type_from_openfigi("", "") == "unknown"

    profile = InstrumentProfile(symbol="BND", asset_type="unknown", source="openfigi", confidence=0.85)
    merged = adapter._merge_with_fallback(profile)

    assert merged.asset_type == "fixed_income"
    assert merged.confidence >= 0.9


def test_fred_http_response_parses_and_latest_observation(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "observations": [
                    {"date": "2024-01-01", "value": "."},
                    {"date": "2024-01-02", "value": "4.25"},
                ]
            }

    class Client:
        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url, params):
            self.url = url
            self.params = params
            return Response()

    import httpx

    monkeypatch.setattr(httpx, "Client", Client)
    adapter = FREDAdapter(api_key="key")

    series = adapter.get_observations("dgs10", datetime.date(2024, 1, 1), datetime.date(2024, 1, 3))
    latest = adapter.get_latest_observation("dgs10")

    assert series.name == "DGS10"
    assert series.iloc[0] == 4.25
    assert latest.series_id == "DGS10"
    assert latest.value == 4.25


def test_fred_latest_returns_none_without_data():
    assert FREDAdapter(api_key="").get_latest_observation("DGS10") is None


def test_sec_company_facts_validates_cik_and_parses_response(monkeypatch):
    with pytest.raises(ValueError):
        SECCompanyFactsAdapter().get_company_facts("abc")

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"entityName": "Apple Inc.", "facts": {"us-gaap": {}}}

    class Client:
        def __init__(self, *args, **kwargs):
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def get(self, url):
            self.url = url
            return Response()

    import httpx

    monkeypatch.setattr(httpx, "Client", Client)
    facts = SECCompanyFactsAdapter(user_agent="test-agent").get_company_facts("320193", symbol="aapl")

    assert facts.cik == "0000320193"
    assert facts.symbol == "AAPL"
    assert facts.entity_name == "Apple Inc."
    assert facts.source == "sec_companyfacts"
