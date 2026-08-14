import pandas as pd
import yfinance as yf
import json
import os
from functools import lru_cache
from typing import Dict, List, Optional
import datetime
from zentry_market_data.interfaces import (
    AccountClassification,
    BenchmarkDefinition,
    InstrumentProfile,
    MarketDataProvider,
    MarketDataError,
    PolicyThresholds,
    ReferenceDataProvider,
)

class YFinanceAdapter(MarketDataProvider, ReferenceDataProvider):
    """
    Implementation of the MarketDataProvider using yfinance.
    Utilizes yfinance's native multithreading for concurrent I/O-bound fetching.
    """

    def __init__(self, reference_data_path: Optional[str] = None, enable_reference_api: bool = True):
        if reference_data_path is None:
            reference_data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reference_data.json")
        self.reference_data_path = reference_data_path
        self.enable_reference_api = enable_reference_api

    def get_historical_prices(
        self, 
        tickers: List[str], 
        start_date: datetime.date, 
        end_date: Optional[datetime.date] = None
    ) -> pd.DataFrame:
        
        if not tickers:
            return pd.DataFrame()
            
        if end_date is None:
            end_date = datetime.date.today()
            
        # yfinance native download uses threads by default for multiple tickers
        # This satisfies Rule #10 for I/O Bound concurrency without reinventing the wheel
        try:
            # We fetch Adj Close because it accounts for dividends and splits.
            # group_by="ticker" makes parsing easier if we need more than just Adj Close,
            # but for our simple case, we just grab Adj Close directly.
            
            # yfinance expects strings for dates
            start_str = start_date.strftime("%Y-%m-%d")
            end_str = end_date.strftime("%Y-%m-%d")
            
            # Fetch data concurrently
            data = yf.download(
                tickers, 
                start=start_str, 
                end=end_str, 
                group_by='column', 
                auto_adjust=False, 
                threads=True,
                progress=False
            )
            
            if data.empty:
                raise MarketDataError(f"No data returned for tickers: {tickers}")
                
            # If multiple tickers are passed, yfinance returns a MultiIndex column DataFrame.
            # We want just the "Adj Close" layer.
            if isinstance(data.columns, pd.MultiIndex):
                if 'Adj Close' in data.columns.levels[0]:
                    prices = data['Adj Close']
                else:
                    raise MarketDataError("Adj Close not found in yfinance response.")
            else:
                # If only one ticker is passed, there is no MultiIndex
                prices = data[['Adj Close']]
                # Rename the single column to the ticker name for consistency
                prices.columns = [tickers[0]]
                
            # Drop any tickers that failed to download entirely (all NaNs)
            prices = prices.dropna(axis=1, how='all')
            
            # Forward fill missing data (e.g., market holidays) and then backward fill
            prices = prices.ffill().bfill()
            
            return prices
            
        except Exception as e:
            if isinstance(e, MarketDataError):
                raise e
            raise MarketDataError(f"Failed to fetch market data from yfinance: {str(e)}")

    @lru_cache(maxsize=1)
    def _reference_data(self) -> dict:
        with open(self.reference_data_path, "r") as f:
            return json.load(f)

    @lru_cache(maxsize=512)
    def get_instrument_profile(self, symbol: str) -> InstrumentProfile:
        symbol = str(symbol or "").strip().upper()
        if not symbol:
            return InstrumentProfile(symbol=symbol, source="empty", confidence=0.0)

        overrides = self._reference_data().get("instrument_overrides", {})
        local_override = overrides.get(symbol, {})

        profile_data = {}
        if self.enable_reference_api:
            try:
                ticker = yf.Ticker(symbol)
                # get_info can be unavailable, slow, or partial. Treat it as data, not truth.
                profile_data = ticker.get_info() or {}
            except Exception:
                profile_data = {}

        quote_type = str(profile_data.get("quoteType") or profile_data.get("typeDisp") or "").lower()
        category = (
            profile_data.get("category")
            or profile_data.get("fundFamily")
            or profile_data.get("industry")
            or ""
        )
        asset_type = self._asset_type_from_profile(quote_type, category)
        source = "yfinance"
        confidence = 0.65 if profile_data else 0.0

        if local_override:
            asset_type = local_override.get("asset_type", asset_type)
            category = local_override.get("category", category)
            source = f"{source}+{local_override.get('source', 'local_override')}" if profile_data else local_override.get("source", "local_override")
            confidence = max(confidence, 0.9)

        return InstrumentProfile(
            symbol=symbol,
            name=profile_data.get("longName") or profile_data.get("shortName") or "",
            asset_type=asset_type,
            quote_type=quote_type or "unknown",
            category=str(category or "unknown"),
            sector=str(profile_data.get("sector") or "unknown"),
            currency=str(profile_data.get("currency") or "USD"),
            source=source,
            confidence=confidence,
        )

    def get_instrument_profiles(self, symbols: List[str]) -> Dict[str, InstrumentProfile]:
        return {str(symbol).upper(): self.get_instrument_profile(str(symbol)) for symbol in symbols}

    def get_benchmark_catalog(self) -> Dict[str, BenchmarkDefinition]:
        catalog = {}
        for name, data in self._reference_data().get("benchmarks", {}).items():
            catalog[name] = BenchmarkDefinition(
                name=name,
                ticker=data["ticker"],
                description=data.get("description", ""),
                source=data.get("source", "local_policy"),
            )
        return catalog

    def classify_account(self, account_label: str) -> AccountClassification:
        label = str(account_label or "").strip()
        normalized = label.lower()
        for rule in self._reference_data().get("account_rules", []):
            if any(token in normalized for token in rule.get("contains", [])):
                return AccountClassification(
                    label=label,
                    tax_treatment=rule.get("tax_treatment", "unknown"),
                    source="local_account_rules",
                    confidence=float(rule.get("confidence", 0.0)),
                )
        return AccountClassification(label=label, tax_treatment="unknown", source="local_account_rules", confidence=0.0)

    def get_policy_thresholds(self) -> PolicyThresholds:
        data = self._reference_data().get("policy_thresholds", {})
        return PolicyThresholds(
            high_yield_cutoff=float(data.get("high_yield_cutoff", 0.03)),
            withdrawal_safe_rate=float(data.get("withdrawal_safe_rate", 0.04)),
            withdrawal_warning_rate=float(data.get("withdrawal_warning_rate", 0.045)),
            withdrawal_high_rate=float(data.get("withdrawal_high_rate", 0.06)),
            withdrawal_reference_rate=float(data.get("withdrawal_reference_rate", 0.039)),
            source=data.get("source", "local_policy"),
        )

    def _asset_type_from_profile(self, quote_type: str, category: str) -> str:
        joined = f"{quote_type} {category}".lower()
        if "bond" in joined or "fixed income" in joined or "treasury" in joined:
            return "fixed_income"
        if "etf" in joined or "mutualfund" in joined or "fund" in joined:
            return "fund"
        if "equity" in joined or "stock" in joined:
            return "equity"
        if "crypto" in joined:
            return "crypto"
        if "cash" in joined or "money market" in joined:
            return "cash_equivalent"
        return "unknown"

    def get_historical_close_prices(
        self, 
        tickers: List[str], 
        start_date: datetime.date, 
        end_date: Optional[datetime.date] = None
    ) -> pd.DataFrame:
        if not tickers:
            return pd.DataFrame()
        if end_date is None:
            end_date = datetime.date.today()
        try:
            start_str = start_date.strftime("%Y-%m-%d")
            end_str = end_date.strftime("%Y-%m-%d")
            data = yf.download(
                tickers, 
                start=start_str, 
                end=end_str, 
                group_by='column', 
                auto_adjust=False, 
                threads=True,
                progress=False
            )
            if data.empty:
                raise MarketDataError(f"No data returned for tickers: {tickers}")
            if isinstance(data.columns, pd.MultiIndex):
                if 'Close' in data.columns.levels[0]:
                    prices = data['Close']
                else:
                    raise MarketDataError("Close not found in yfinance response.")
            else:
                prices = data[['Close']]
                prices.columns = [tickers[0]]
            prices = prices.dropna(axis=1, how='all')
            prices = prices.ffill().bfill()
            return prices
        except Exception as e:
            if isinstance(e, MarketDataError):
                raise e
            raise MarketDataError(f"Failed to fetch market data from yfinance: {str(e)}")
