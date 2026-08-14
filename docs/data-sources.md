# Zentry Data Sources

This document is the source-of-truth map for external APIs, local reference files, uploaded user data, and generated persona data used by Zentry. The goal is to make every calculation traceable to a deliberately chosen data source.

## Source Selection Policy

Zentry should prefer user-uploaded portfolio data for portfolio-specific facts, use market/reference APIs for observable market facts, and use local configuration only for explicit policy defaults or offline fallback behavior.

Local mock persona data is for demos, QA, and empty-app exploration. It must not be described as real user performance.

## Portfolio Inputs

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| User-uploaded CSVs | User-provided data | Current holdings, transaction history, account labels, quantities, trade dates, fees, cash flow amounts | `zentry_app/src/zentry_app/main.py`, `zentry_core/src/zentry_core/data_cleaning.py` | User uploads are the highest-priority source for user-specific portfolio facts | Once uploaded, this data is used across all personas until cleared from the sidebar or upload page |
| Downloadable upload templates | Local committed templates | User guidance for holdings and transaction CSV shape | `zentry_app/src/zentry_app/assets/templates/*.csv`, `zentry_app/src/zentry_app/main.py` | Gives users a clean reference format without exposing private or broker-specific fields | Templates are sanitized and tested against the current scrubber |
| Persona mock CSVs | Packaged sanitized demo data with local development fallback | Demo transactions and holdings when no upload is active | `zentry_app/src/zentry_app/assets/mock/*.csv`, fallback `data/mock/mock_persona_*.csv`, `scratch/generate_persona_mock_data.py` | Provides realistic app behavior without requiring a user upload in deployed demos | Packaged files must remain sanitized; local `data/` files are ignored by Git |

## Live Prices And Historical Market Data

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| Yahoo Finance via `yfinance` | Unofficial market-data library | Adjusted close prices, raw close prices, current/latest inferred position values | `zentry_market_data/src/zentry_market_data/adapters/yfinance_adapter.py` | Free, broad ticker coverage, fast to integrate for app prototyping | Should be replaceable with a paid/official provider later if production accuracy/licensing matters |
| `MarketDataProvider.get_historical_prices` | Internal interface | Total-return-ish adjusted price series for portfolio and benchmark calculations | `zentry_market_data/src/zentry_market_data/interfaces.py`, `zentry_core/src/zentry_core/orchestrator.py` | Keeps core calculations independent from the concrete provider | Currently implemented by yfinance through `CompositeMarketDataAdapter` |
| `MarketDataProvider.get_historical_close_prices` | Internal interface | Raw close prices for reconstructed holdings value and synthetic starting positions | `zentry_core/src/zentry_core/orchestrator.py`, `zentry_core/src/zentry_core/data_cleaning.py` | Avoids using dividend-adjusted prices for share-count valuation history | Dividends are tracked from transaction rows instead |

## Benchmarks

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| `reference_data.json` benchmark catalog | Local policy/config | Benchmark selector labels and ETF proxy tickers | `zentry_market_data/src/zentry_market_data/reference_data.json`, `LocalReferenceAdapter.get_benchmark_catalog` | Keeps benchmark choice explicit and reviewable instead of hidden in app code | Current benchmarks are investable ETF proxies such as `SPY`, `DIA`, `QQQ`, `IWM` |
| Same-cash-flow benchmark simulation | Derived calculation | Benchmark value path, benchmark CAGR, benchmark-relative outcome gap | `zentry_core/src/zentry_core/orchestrator.py` | Compares the portfolio against investing the same external cash flows into the selected benchmark proxy | Label UI as benchmark proxy, not the literal index |

## Instrument Reference Data

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| OpenFIGI API | Public reference API | FIGI, instrument name, security type, market sector, exchange | `zentry_market_data/src/zentry_market_data/adapters/openfigi_adapter.py` | Legit open reference-data source for mapping ticker identifiers to instrument metadata | Optional `OPENFIGI_API_KEY` increases rate limits |
| Local instrument overrides | Local fallback/config | Bond/cash-equivalent classification for known funds | `zentry_market_data/src/zentry_market_data/reference_data.json`, `LocalReferenceAdapter.get_instrument_profile` | Prevents app logic from hardcoding fixed-income ticker lists | Used when live reference data is unavailable or insufficient |
| `CompositeMarketDataAdapter` | Internal adapter composition | Ordered lookup: live reference first, local fallback second | `zentry_market_data/src/zentry_market_data/adapters/composite_adapter.py` | Makes live-vs-local source priority explicit | Set `ZENTRY_ENABLE_LIVE_REFERENCE=0` to disable live reference lookups |

## Account And Policy Reference Data

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| Local account rules | Local policy/config | Taxable vs tax-advantaged account classification from account labels | `zentry_market_data/src/zentry_market_data/reference_data.json`, `LocalReferenceAdapter.classify_account` | Account tax treatment cannot be reliably inferred from market APIs | User-uploaded account labels remain the input; local rules classify them |
| Local policy thresholds | Local policy/config | High-yield threshold, withdrawal safe/warning/high/reference rates | `zentry_market_data/src/zentry_market_data/reference_data.json`, `LocalReferenceAdapter.get_policy_thresholds` | These are assumptions, not market facts, so they should be explicit and reviewable | UI should label these as rules of thumb or policy assumptions |

## Macro Data

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| FRED API | Official macro API | Rates, inflation, Treasury yields, recession/macro context | `zentry_market_data/src/zentry_market_data/adapters/fred_adapter.py` | Official Federal Reserve Economic Data API with strong macro coverage | Adapter exists, but current persona dashboards do not yet consume macro series |
| `MacroDataProvider` | Internal interface | Macro observations by series ID | `zentry_market_data/src/zentry_market_data/interfaces.py` | Keeps future macro calculations independent from FRED-specific code | Requires `FRED_API_KEY` for live calls |

## Fundamentals And Filings

| Source | Type | Used For | Current Code | Why This Source | Notes |
| --- | --- | --- | --- | --- | --- |
| SEC `data.sec.gov` Company Facts API | Official filings/XBRL API | Public-company fundamentals from SEC filings | `zentry_market_data/src/zentry_market_data/adapters/sec_adapter.py` | Official, keyless SEC JSON API for company facts | Adapter exists, but current persona dashboards do not yet consume company facts |
| `FundamentalsProvider` | Internal interface | Company facts by CIK | `zentry_market_data/src/zentry_market_data/interfaces.py` | Keeps future fundamental analysis independent from SEC-specific code | Set `SEC_USER_AGENT` before live SEC calls |

## Calculations And Their Data Dependencies

| Calculation / Visualization | Inputs | Source(s) | Current Code |
| --- | --- | --- | --- |
| Total Value | Reconstructed current positions, cash balance, latest prices | User/mock transactions and holdings, yfinance prices | `zentry_core/src/zentry_core/orchestrator.py`, `zentry_core/src/zentry_core/math/reconstruction.py` |
| Day Change | Reconstructed history series | User/mock transactions and holdings, yfinance prices | `zentry_app/src/zentry_app/main.py` |
| CAGR / TWR proxy | Cash-flow-adjusted daily return series | User/mock transactions, reconstructed value history, external cash-flow series | `zentry_core/src/zentry_core/math/performance.py`, `zentry_core/src/zentry_core/orchestrator.py` |
| Sharpe Ratio | Daily return series | Derived from reconstructed value/cash-flow-adjusted returns | `zentry_core/src/zentry_core/math/performance.py` |
| Beta | Portfolio returns and benchmark returns | Portfolio series, selected benchmark proxy prices | `zentry_core/src/zentry_core/math/performance.py` |
| Holdings Allocation | Current positions and latest prices | User/mock holdings/transactions, yfinance prices | `zentry_app/src/zentry_app/main.py` |
| Benchmark Outcome Gap | Portfolio history and same-cash-flow benchmark history | User/mock cash flows, selected benchmark proxy prices | `zentry_core/src/zentry_core/orchestrator.py`, `zentry_app/src/zentry_app/main.py` |
| Contributions vs Portfolio Value | External cash-flow series and value series | User/mock transactions | `zentry_app/src/zentry_app/main.py` |
| Income Generation Engine | Dividend transaction rows | User/mock transactions | `zentry_core/src/zentry_core/orchestrator.py`, `zentry_app/src/zentry_app/main.py` |
| DRIP Multiplier | Reconstructed value with and without reinvested dividend shares | User/mock dividend/reinvestment rows, raw close prices | `zentry_core/src/zentry_core/math/reconstruction.py`, `zentry_app/src/zentry_app/main.py` |
| Asset Location Heatmap | Account classification, observed dividend yield, market value | User/mock account labels and dividends, local account rules, local policy thresholds | `zentry_app/src/zentry_app/main.py`, `reference_data.json` |
| Tax Friction Gauge | Taxable account classification, unrealized gains, user-selected tax rate | User/mock positions, local account rules, UI slider | `zentry_app/src/zentry_app/main.py` |
| Bucket Strategy | Cash balance, fixed-income/cash-equivalent classification, market value | User/mock holdings, OpenFIGI/local reference data, yfinance prices | `zentry_app/src/zentry_app/main.py`, `CompositeMarketDataAdapter` |
| Withdrawal Rate Meter | Transfer-out rows and current value | User/mock transactions, local withdrawal thresholds | `zentry_app/src/zentry_app/main.py`, `reference_data.json` |
| Drawdown Waterfall | Trailing value history and cash-flow series | User/mock transactions, reconstructed history | `zentry_app/src/zentry_app/main.py` |
| Active Alpha Matrix | Asset returns and benchmark returns | User/mock active positions, yfinance prices, benchmark proxy prices | `zentry_core/src/zentry_core/orchestrator.py`, `zentry_app/src/zentry_app/main.py` |
| FOMO Index | Buy transactions and trailing portfolio highs | User/mock transactions, reconstructed history | `zentry_app/src/zentry_app/main.py` |

## Environment Variables

| Variable | Used By | Required? | Purpose |
| --- | --- | --- | --- |
| `OPENFIGI_API_KEY` | `OpenFIGIAdapter` | Optional | Higher OpenFIGI API rate limits |
| `ZENTRY_ENABLE_LIVE_REFERENCE` | `CompositeMarketDataAdapter` | Optional | Set to `0`, `false`, or `no` to disable live reference lookup |
| `FRED_API_KEY` | `FREDAdapter` | Required for FRED live calls | Enables macro time-series requests |
| `SEC_USER_AGENT` | `SECCompanyFactsAdapter` | Recommended | Identifies Zentry to SEC EDGAR APIs |

## Not Yet Used In Dashboards

The adapters below are available but not currently feeding persona charts:

- `FREDAdapter`: ready for rate, inflation, and macro-context features.
- `SECCompanyFactsAdapter`: ready for fundamentals/filing-derived company facts.

Do not add dashboard copy claiming macro or fundamental analysis until these adapters are explicitly wired into the calculation path.
