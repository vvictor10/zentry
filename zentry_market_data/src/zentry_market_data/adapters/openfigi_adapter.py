import os
from functools import lru_cache
from typing import Dict, List, Optional

from zentry_market_data.interfaces import InstrumentProfile, ReferenceDataProvider


class OpenFIGIAdapter:
    """Instrument identity adapter backed by OpenFIGI's public mapping API."""

    BASE_URL = "https://api.openfigi.com/v3/mapping"

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout: float = 8.0,
        fallback_provider: Optional[ReferenceDataProvider] = None,
    ):
        self.api_key = api_key if api_key is not None else os.getenv("OPENFIGI_API_KEY")
        self.timeout = timeout
        self.fallback_provider = fallback_provider

    @lru_cache(maxsize=512)
    def get_instrument_profile(self, symbol: str) -> InstrumentProfile:
        symbol = str(symbol or "").strip().upper()
        if not symbol:
            return InstrumentProfile(symbol=symbol, source="empty", confidence=0.0)

        try:
            response = self._post_mapping([{"idType": "TICKER", "idValue": symbol, "exchCode": "US"}])
            profile = self._profile_from_mapping(symbol, response[0] if response else {})
        except Exception:
            profile = InstrumentProfile(symbol=symbol, source="openfigi_unavailable", confidence=0.0)

        if profile.confidence > 0:
            return self._merge_with_fallback(profile)

        if self.fallback_provider is not None:
            return self.fallback_provider.get_instrument_profile(symbol)
        return profile

    def get_instrument_profiles(self, symbols: List[str]) -> Dict[str, InstrumentProfile]:
        clean_symbols = [str(symbol or "").strip().upper() for symbol in symbols if str(symbol or "").strip()]
        profiles = {}
        if not clean_symbols:
            return profiles

        try:
            jobs = [{"idType": "TICKER", "idValue": symbol, "exchCode": "US"} for symbol in clean_symbols]
            for batch_start in range(0, len(jobs), self._batch_size()):
                batch_jobs = jobs[batch_start:batch_start + self._batch_size()]
                response = self._post_mapping(batch_jobs)
                for symbol, result in zip(clean_symbols[batch_start:batch_start + len(batch_jobs)], response):
                    profile = self._profile_from_mapping(symbol, result)
                    profiles[symbol] = self._merge_with_fallback(profile) if profile.confidence > 0 else profile
        except Exception:
            profiles = {}

        if self.fallback_provider is not None:
            fallback_profiles = self.fallback_provider.get_instrument_profiles(clean_symbols)
            for symbol in clean_symbols:
                if profiles.get(symbol, InstrumentProfile(symbol=symbol)).confidence <= 0:
                    profiles[symbol] = fallback_profiles.get(symbol, InstrumentProfile(symbol=symbol))

        return profiles

    def _post_mapping(self, jobs: List[dict]) -> list:
        import httpx

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-OPENFIGI-APIKEY"] = self.api_key

        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(self.BASE_URL, json=jobs, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, list) else []

    def _batch_size(self) -> int:
        return 100 if self.api_key else 5

    def _profile_from_mapping(self, symbol: str, result: dict) -> InstrumentProfile:
        if not isinstance(result, dict) or result.get("warning") or result.get("error"):
            return InstrumentProfile(symbol=symbol, source="openfigi_no_match", confidence=0.0)

        rows = result.get("data") or []
        if not rows:
            return InstrumentProfile(symbol=symbol, source="openfigi_no_match", confidence=0.0)

        row = rows[0]
        market_sector = str(row.get("marketSector") or "")
        security_type = str(row.get("securityType2") or row.get("securityType") or "")
        return InstrumentProfile(
            symbol=str(row.get("ticker") or symbol).upper(),
            name=str(row.get("name") or row.get("securityDescription") or ""),
            figi=str(row.get("figi") or ""),
            asset_type=self._asset_type_from_openfigi(market_sector, security_type),
            quote_type=security_type.lower() or "unknown",
            category=market_sector.lower() or "unknown",
            exchange=str(row.get("exchCode") or ""),
            source="openfigi",
            confidence=0.85,
        )

    def _merge_with_fallback(self, profile: InstrumentProfile) -> InstrumentProfile:
        if self.fallback_provider is None:
            return profile

        fallback = self.fallback_provider.get_instrument_profile(profile.symbol)
        asset_type = fallback.asset_type if fallback.confidence > profile.confidence and fallback.asset_type != "unknown" else profile.asset_type
        category = fallback.category if fallback.confidence > profile.confidence and fallback.category != "unknown" else profile.category
        source = f"{profile.source}+{fallback.source}" if fallback.confidence > 0 else profile.source
        confidence = max(profile.confidence, fallback.confidence)
        return InstrumentProfile(
            symbol=profile.symbol,
            name=profile.name or fallback.name,
            figi=profile.figi or fallback.figi,
            asset_type=asset_type,
            quote_type=profile.quote_type,
            category=category,
            sector=profile.sector or fallback.sector,
            exchange=profile.exchange or fallback.exchange,
            currency=profile.currency or fallback.currency,
            source=source,
            confidence=confidence,
        )

    def _asset_type_from_openfigi(self, market_sector: str, security_type: str) -> str:
        joined = f"{market_sector} {security_type}".lower()
        if "option" in joined or "future" in joined:
            return "derivative"
        if "equity" in joined or "common stock" in joined or "adr" in joined:
            return "equity"
        if "corp" in joined or "govt" in joined or "muni" in joined or "mortgage" in joined:
            return "fixed_income"
        if "fund" in joined or "etf" in joined:
            return "fund"
        if "currency" in joined or "cash" in joined:
            return "cash_equivalent"
        return "unknown"
