import json
import os
from functools import lru_cache
from typing import Dict, List, Optional

from zentry_market_data.interfaces import (
    AccountClassification,
    BenchmarkDefinition,
    InstrumentProfile,
    PolicyThresholds,
    ReferenceDataProvider,
)


class LocalReferenceAdapter(ReferenceDataProvider):
    """Explicit local fallback for policy defaults and curated overrides."""

    def __init__(self, reference_data_path: Optional[str] = None):
        if reference_data_path is None:
            reference_data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reference_data.json")
        self.reference_data_path = reference_data_path

    @lru_cache(maxsize=1)
    def _reference_data(self) -> dict:
        with open(self.reference_data_path, "r") as f:
            return json.load(f)

    @lru_cache(maxsize=512)
    def get_instrument_profile(self, symbol: str) -> InstrumentProfile:
        symbol = str(symbol or "").strip().upper()
        if not symbol:
            return InstrumentProfile(symbol=symbol, source="empty", confidence=0.0)

        override = self._reference_data().get("instrument_overrides", {}).get(symbol, {})
        if not override:
            return InstrumentProfile(symbol=symbol, source="local_reference", confidence=0.0)

        return InstrumentProfile(
            symbol=symbol,
            asset_type=override.get("asset_type", "unknown"),
            category=override.get("category", "unknown"),
            source=override.get("source", "local_override"),
            confidence=float(override.get("confidence", 0.9)),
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

    def get_historical_close_prices(self, tickers, start_date, end_date=None):
        raise NotImplementedError("LocalReferenceAdapter does not provide market prices.")
