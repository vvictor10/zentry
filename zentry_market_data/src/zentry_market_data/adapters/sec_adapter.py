import os
from functools import lru_cache
from typing import Optional

from zentry_market_data.interfaces import CompanyFacts, FundamentalsProvider


class SECCompanyFactsAdapter(FundamentalsProvider):
    """SEC EDGAR company facts adapter using data.sec.gov JSON APIs."""

    BASE_URL = "https://data.sec.gov/api/xbrl/companyfacts"

    def __init__(self, user_agent: Optional[str] = None, timeout: float = 8.0):
        self.user_agent = user_agent or os.getenv("SEC_USER_AGENT") or "Zentry/0.1 local-development"
        self.timeout = timeout

    @lru_cache(maxsize=256)
    def get_company_facts(self, cik: str, symbol: str = "") -> CompanyFacts:
        normalized_cik = str(cik or "").strip().lstrip("0")
        if not normalized_cik.isdigit():
            raise ValueError("CIK must contain digits.")

        padded_cik = normalized_cik.zfill(10)
        url = f"{self.BASE_URL}/CIK{padded_cik}.json"
        headers = {
            "Accept": "application/json",
            "User-Agent": self.user_agent,
        }

        import httpx

        with httpx.Client(timeout=self.timeout, headers=headers) as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()

        return CompanyFacts(
            cik=padded_cik,
            symbol=str(symbol or "").upper(),
            entity_name=str(payload.get("entityName") or ""),
            facts=payload.get("facts") or {},
            source="sec_companyfacts",
        )
