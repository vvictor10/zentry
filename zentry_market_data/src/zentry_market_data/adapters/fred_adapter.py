import datetime
import os
from functools import lru_cache
from typing import Optional

import pandas as pd

from zentry_market_data.interfaces import MacroDataProvider, MacroObservation


class FREDAdapter(MacroDataProvider):
    """Macro data adapter for Federal Reserve Economic Data observations."""

    BASE_URL = "https://api.stlouisfed.org/fred/series/observations"

    def __init__(self, api_key: Optional[str] = None, timeout: float = 8.0):
        self.api_key = api_key if api_key is not None else os.getenv("FRED_API_KEY")
        self.timeout = timeout

    def get_observations(
        self,
        series_id: str,
        start_date: Optional[datetime.date] = None,
        end_date: Optional[datetime.date] = None,
    ) -> pd.Series:
        if not self.api_key:
            return pd.Series(dtype="float64", name=str(series_id).upper())

        params = {
            "api_key": self.api_key,
            "file_type": "json",
            "series_id": str(series_id).upper(),
        }
        if start_date is not None:
            params["observation_start"] = start_date.strftime("%Y-%m-%d")
        if end_date is not None:
            params["observation_end"] = end_date.strftime("%Y-%m-%d")

        import httpx

        with httpx.Client(timeout=self.timeout) as client:
            response = client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            observations = response.json().get("observations", [])

        rows = []
        for obs in observations:
            value = obs.get("value")
            rows.append((pd.Timestamp(obs.get("date")), None if value == "." else float(value)))

        if not rows:
            return pd.Series(dtype="float64", name=str(series_id).upper())

        index, values = zip(*rows)
        return pd.Series(values, index=pd.DatetimeIndex(index), name=str(series_id).upper(), dtype="float64").dropna()

    @lru_cache(maxsize=128)
    def get_latest_observation(self, series_id: str) -> Optional[MacroObservation]:
        series = self.get_observations(str(series_id).upper())
        if series.empty:
            return None

        latest_date = series.index[-1].date()
        return MacroObservation(
            series_id=str(series_id).upper(),
            date=latest_date,
            value=float(series.iloc[-1]),
            source="fred",
        )
