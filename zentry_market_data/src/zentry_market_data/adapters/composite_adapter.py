import datetime
import os
from typing import Dict, List, Optional

import pandas as pd

from zentry_market_data.interfaces import (
    AccountClassification,
    BenchmarkDefinition,
    InstrumentProfile,
    MarketDataProvider,
    PolicyThresholds,
    ReferenceDataProvider,
)

from .local_reference_adapter import LocalReferenceAdapter
from .openfigi_adapter import OpenFIGIAdapter
from .yfinance_adapter import YFinanceAdapter


class CompositeMarketDataAdapter(MarketDataProvider, ReferenceDataProvider):
    """Price adapter plus ordered reference-data providers with explicit fallbacks."""

    def __init__(
        self,
        price_provider: Optional[MarketDataProvider] = None,
        local_reference_provider: Optional[LocalReferenceAdapter] = None,
        live_reference_provider: Optional[object] = None,
        enable_live_reference: Optional[bool] = None,
    ):
        self.price_provider = price_provider or YFinanceAdapter(enable_reference_api=False)
        self.local_reference_provider = local_reference_provider or LocalReferenceAdapter()

        if enable_live_reference is None:
            enable_live_reference = os.getenv("ZENTRY_ENABLE_LIVE_REFERENCE", "1").lower() not in {"0", "false", "no"}

        self.live_reference_provider = live_reference_provider
        if self.live_reference_provider is None and enable_live_reference:
            self.live_reference_provider = OpenFIGIAdapter(fallback_provider=self.local_reference_provider)

    def get_historical_prices(
        self,
        tickers: List[str],
        start_date: datetime.date,
        end_date: Optional[datetime.date] = None,
    ) -> pd.DataFrame:
        return self.price_provider.get_historical_prices(tickers, start_date, end_date)

    def get_historical_close_prices(
        self,
        tickers: List[str],
        start_date: datetime.date,
        end_date: Optional[datetime.date] = None,
    ) -> pd.DataFrame:
        return self.price_provider.get_historical_close_prices(tickers, start_date, end_date)

    def get_instrument_profile(self, symbol: str) -> InstrumentProfile:
        symbol = str(symbol or "").strip().upper()
        if self.live_reference_provider is not None:
            profile = self.live_reference_provider.get_instrument_profile(symbol)
            if profile.confidence > 0:
                return profile
        return self.local_reference_provider.get_instrument_profile(symbol)

    def get_instrument_profiles(self, symbols: List[str]) -> Dict[str, InstrumentProfile]:
        clean_symbols = [str(symbol or "").strip().upper() for symbol in symbols if str(symbol or "").strip()]
        if self.live_reference_provider is not None:
            profiles = self.live_reference_provider.get_instrument_profiles(clean_symbols)
        else:
            profiles = {}

        local_profiles = self.local_reference_provider.get_instrument_profiles(clean_symbols)
        for symbol in clean_symbols:
            if profiles.get(symbol, InstrumentProfile(symbol=symbol)).confidence <= 0:
                profiles[symbol] = local_profiles.get(symbol, InstrumentProfile(symbol=symbol))
        return profiles

    def get_benchmark_catalog(self) -> Dict[str, BenchmarkDefinition]:
        return self.local_reference_provider.get_benchmark_catalog()

    def classify_account(self, account_label: str) -> AccountClassification:
        return self.local_reference_provider.classify_account(account_label)

    def get_policy_thresholds(self) -> PolicyThresholds:
        return self.local_reference_provider.get_policy_thresholds()
