from abc import ABC, abstractmethod
from dataclasses import dataclass
import pandas as pd
from typing import Any, Dict, List, Optional
import datetime

class MarketDataError(Exception):
    """Custom exception raised when market data retrieval fails."""
    pass

@dataclass(frozen=True)
class InstrumentProfile:
    symbol: str
    name: str = ""
    figi: str = ""
    asset_type: str = "unknown"
    quote_type: str = "unknown"
    category: str = "unknown"
    sector: str = "unknown"
    exchange: str = ""
    currency: str = "USD"
    source: str = "unknown"
    confidence: float = 0.0

@dataclass(frozen=True)
class MacroObservation:
    series_id: str
    date: datetime.date
    value: Optional[float]
    source: str = "unknown"

@dataclass(frozen=True)
class CompanyFacts:
    cik: str
    symbol: str = ""
    entity_name: str = ""
    facts: Optional[Dict[str, Any]] = None
    source: str = "sec"

@dataclass(frozen=True)
class BenchmarkDefinition:
    name: str
    ticker: str
    description: str = ""
    source: str = "local"

@dataclass(frozen=True)
class AccountClassification:
    label: str
    tax_treatment: str = "unknown"
    source: str = "heuristic"
    confidence: float = 0.0

@dataclass(frozen=True)
class PolicyThresholds:
    high_yield_cutoff: float = 0.03
    withdrawal_safe_rate: float = 0.04
    withdrawal_warning_rate: float = 0.045
    withdrawal_high_rate: float = 0.06
    withdrawal_reference_rate: float = 0.039
    source: str = "local"

class MarketDataProvider(ABC):
    """
    Abstract Base Class for all Market Data Adapters.
    Enforces Dependency Inversion (Rule #3).
    """

    @abstractmethod
    def get_historical_prices(
        self, 
        tickers: List[str], 
        start_date: datetime.date, 
        end_date: Optional[datetime.date] = None
    ) -> pd.DataFrame:
        """
        Fetch historical daily closing prices for a list of tickers.
        
        Args:
            tickers: List of stock symbols (e.g. ['AAPL', 'TSLA']).
            start_date: The start date for the historical data.
            end_date: The end date for the historical data (defaults to today).
            
        Returns:
            A Pandas DataFrame where the index is the Date, and the columns are the tickers.
            Values are the Adjusted Close prices.
            
        Raises:
            MarketDataError: If the API call fails or returns empty data for all tickers.
        """
        pass

class ReferenceDataProvider(ABC):
    """Reference-data boundary for facts and policy defaults used by analytics."""

    @abstractmethod
    def get_instrument_profile(self, symbol: str) -> InstrumentProfile:
        pass

    @abstractmethod
    def get_instrument_profiles(self, symbols: List[str]) -> Dict[str, InstrumentProfile]:
        pass

    @abstractmethod
    def get_benchmark_catalog(self) -> Dict[str, BenchmarkDefinition]:
        pass

    @abstractmethod
    def classify_account(self, account_label: str) -> AccountClassification:
        pass

    @abstractmethod
    def get_policy_thresholds(self) -> PolicyThresholds:
        pass
        
    @abstractmethod
    def get_historical_close_prices(
        self, 
        tickers: List[str], 
        start_date: datetime.date, 
        end_date: Optional[datetime.date] = None
    ) -> pd.DataFrame:
        """
        Fetch historical daily raw closing prices (without dividend adjustment) for a list of tickers.
        Useful for calculating price returns vs total returns.
        """
        pass

class MacroDataProvider(ABC):
    """Macro-economic data boundary for rates, inflation, and policy context."""

    @abstractmethod
    def get_observations(
        self,
        series_id: str,
        start_date: Optional[datetime.date] = None,
        end_date: Optional[datetime.date] = None,
    ) -> pd.Series:
        pass

    @abstractmethod
    def get_latest_observation(self, series_id: str) -> Optional[MacroObservation]:
        pass

class FundamentalsProvider(ABC):
    """Fundamentals boundary for filing-derived public-company facts."""

    @abstractmethod
    def get_company_facts(self, cik: str, symbol: str = "") -> CompanyFacts:
        pass
