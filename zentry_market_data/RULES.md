# Zentry Market Data Agent Rules
**CRITICAL:** AI Agents modifying this directory must strictly follow these rules.

1. **Dependency Inversion:** MUST use the adapter interfaces in `zentry_market_data.interfaces`. The core engine must never directly import provider libraries such as `yfinance` or HTTP clients such as `httpx`.
2. **No Hardcoded Keys:** API keys must come from environment variables or deployment secrets. Do not hardcode credentials in source, tests, docs, or fixtures.
3. **Provider Discipline:** Market prices, reference data, macro data, and fundamentals must stay behind explicit adapters. Document new providers in `docs/data-sources.md`.
4. **Graceful Fallback:** Use `CompositeMarketDataAdapter` and local reference data for explicit fallback behavior. Missing or unavailable live reference APIs should degrade to local policy/config where possible.
5. **Deterministic Tests:** Unit tests must mock live providers and should not depend on external API uptime, DNS, or rate limits.
