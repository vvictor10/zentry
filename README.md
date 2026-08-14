# Zentry

**Portfolio intelligence for the investor behind the numbers.**

Zentry is a Streamlit portfolio analytics app that turns messy brokerage exports into objective-driven portfolio insight. Instead of acting like a generic tracker, Zentry aligns analysis to the investor's current goal: accumulating toward FIRE, building income, retiring safely, or testing active trading skill.

The app is built as a local-first prototype with a privacy-aware upload flow, clean analytical boundaries, and documented data-source choices.

## Why It Matters

Most portfolio dashboards show what happened. Zentry tries to explain whether the investor's behavior helped or hurt.

It combines:

- Current holdings
- Transaction history
- Benchmark proxy data
- Cash-flow-aware reconstruction
- Persona-specific visualizations
- Local PII scrubbing

That means the app can answer more useful questions:

- Did my portfolio beat the same cash invested in the benchmark?
- Was I adding money before the strongest rebound days?
- Are my income assets sitting in tax-efficient accounts?
- Is my withdrawal pace sustainable?
- Is active trading creating alpha, or just taking more risk?

## Live Demo

If this project is deployed on Streamlit Community Cloud, add the public URL here:

```text
https://your-streamlit-app-url.streamlit.app
```

The app works with built-in persona mock data when demo files are present, and it also supports user-uploaded CSVs.

## Core Features

- **Persona-driven dashboards:** FIRE Accumulator, Yield Architect, Decumulator, and Active Alpha Seeker.
- **Broker CSV uploader:** accepts current holdings and transaction history CSVs.
- **Local data scrubber:** removes private or broker-specific fields that are not needed for analytics.
- **Portfolio reconstruction:** combines current holdings with transaction history to build a usable timeline.
- **Benchmark comparison:** compares the portfolio against explicit benchmark ETF proxies.
- **Behavioral finance views:** cost of missing out, FOMO/high-tide timing, concentration, drawdown, withdrawal, and asset-location checks.
- **Adapter-based market data:** market/reference providers are isolated behind interfaces so providers can be swapped without rewriting core analytics.
- **Token-first presentation layer:** chart styling is centralized through reusable design tokens and helpers.

## How To Use The App

1. Open the app.
2. Pick an investor persona in the sidebar.
3. Choose a baseline benchmark.
4. Review the mock persona dashboard, or upload your own data from the Upload page.
5. If uploading data, provide both:
   - **Current Holdings CSV:** what you own today.
   - **Transaction History CSV:** how you got there.

Both files matter. Holdings alone cannot explain performance over time. Transactions alone may not reconcile to today's portfolio if the broker export starts midstream. Zentry combines both to reconstruct a cleaner timeline.

Uploaded data stays active across personas until you clear it from the sidebar badge or Upload page.

## Privacy Model

Zentry is designed around a local-first privacy posture.

- Raw uploaded CSVs are processed in the active app session.
- Analytics state keeps only calculation fields such as dates, actions, symbols, quantities, prices, fees, amounts, and coarse account type.
- Account numbers, account names, order IDs, confirmations, descriptions, memos, CUSIPs, customer names, contact details, tax IDs, and routing fields are removed during scrubbing.
- Uploaded filenames are not persisted in app state.
- `data/`, `*.csv`, and `.env` are ignored by Git.

Do not commit real brokerage exports.

## Project Structure

```text
zentry/
├── zentry_core/          # Portfolio reconstruction, math, models, orchestration
├── zentry_ingestion/     # CSV scrubber facade and ingestion exceptions
├── zentry_market_data/   # Market, reference, macro, and fundamentals adapters
├── zentry_app/           # Streamlit presentation layer
├── docs/                 # Architecture, data sources, PRD, methodology
├── scratch/              # Local generation scripts and development utilities
├── data/                 # Local/private CSVs, intentionally ignored by Git
├── zentry_app/src/zentry_app/assets/mock/ # Sanitized deployed persona demo CSVs
├── zentry_app/src/zentry_app/assets/templates/ # Downloadable upload templates
├── requirements.txt      # Streamlit/deployment-friendly dependency list
└── runtime.txt           # Python runtime for Streamlit Community Cloud
```

## Prerequisites

- Python 3.10+
- `uv` recommended, or standard `pip`
- Internet access for live market/reference data
- Optional API keys for higher-quality external context:
  - `OPENFIGI_API_KEY`
  - `FRED_API_KEY`
  - `SEC_USER_AGENT`

The app can run without those optional keys, but some external reference or macro features may be limited.

## Run Locally With `uv`

From the repo root:

```bash
uv venv
uv pip install -r requirements.txt
uv run streamlit run zentry_app/src/zentry_app/main.py
```

Then open the local Streamlit URL shown in the terminal.

## Run Locally With `pip`

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run zentry_app/src/zentry_app/main.py
```

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run zentry_app/src/zentry_app/main.py
```

## Demo Data And Templates

The app's downloadable upload templates are packaged under:

```text
zentry_app/src/zentry_app/assets/templates/
```

Those templates are intentionally sanitized and committed so Streamlit deployments can offer them to users.

Deploy-safe persona mock/demo CSVs are packaged under:

```text
zentry_app/src/zentry_app/assets/mock/
```

These files are sanitized and committed so the deployed app can show persona dashboards without requiring user uploads.

Local scratch or regenerated mock data can still live under:

```text
data/mock/
```

The `data/` directory is ignored to prevent private portfolio data from being pushed to GitHub.

Current local mock data can be regenerated with:

```bash
python scratch/generate_persona_mock_data.py
```

Before deploying a public demo, confirm only sanitized CSVs are committed under `zentry_app/src/zentry_app/assets/mock/` and `zentry_app/src/zentry_app/assets/templates/`.

## Deploy To Streamlit Community Cloud

1. Push the repo to GitHub.
2. Confirm `requirements.txt` exists at the repo root.
3. In Streamlit Community Cloud advanced settings, choose Python 3.11. `runtime.txt` is included for local/tooling clarity, but Streamlit Cloud currently expects the Python version to be selected in the app settings.
4. In Streamlit Community Cloud, create a new app from the repo.
5. Set the main file path:

```text
zentry_app/src/zentry_app/main.py
```

6. Add optional secrets/environment values if desired:

```toml
OPENFIGI_API_KEY = "..."
FRED_API_KEY = "..."
SEC_USER_AGENT = "Your Name your-email@example.com"
```

7. Confirm the deployed app shows the packaged persona demo data before sharing the URL.

## Run Tests

The repo includes a test runner that executes each package from its own root and prints module-level coverage reports to the terminal.

```bash
./scripts/testing/test_all.sh
```

The package-by-package execution avoids Python import collisions between identically named `tests` packages.

Current coverage is strongest in the app, ingestion, and core packages. Market-data adapter tests mock live APIs so normal test runs do not depend on vendor uptime.

## Product And Engineering Strengths

Zentry is designed to stand apart from a single-file demo app.

- **Original idea:** The persona mirror turns portfolio analytics into goal-specific behavioral feedback.
- **Technical depth:** The app reconstructs portfolio timelines from holdings plus transactions instead of simply charting uploaded balances.
- **Privacy posture:** The scrubber removes PII before analytics state is stored.
- **Clean architecture:** Core analytics, ingestion, data providers, and UI are separated.
- **Data-source discipline:** Sources, assumptions, adapters, and fallback rules are documented.
- **User storytelling:** Charts include plain-language context so non-finance users understand what they are seeing.
- **Test quality:** Core math, ingestion, market adapters, and presentation helpers are covered with deterministic tests.

## Suggested Demo Flow

1. **Hook:** Brokerage dashboards show account value, but they rarely show whether investor behavior helped or hurt.
2. **Upload story:** Show why Zentry needs both holdings and transaction history. Highlight local PII scrubbing.
3. **Persona switch:** Show how the same data tells a different story for FIRE, income, retiree, and active trading personas.
4. **Signature charts:** Demo Benchmark Outcome Gap, Cost of Missing Out, Asset Location Heatmap, Withdrawal Rate Meter, and FOMO Index.
5. **Engineering close:** Show the clean package structure, data-source documentation, and test coverage.

## Documentation

- [Architecture](docs/architecture.md)
- [Data Sources](docs/data-sources.md)
- [Design And Development Methodology](docs/design-and-development-methodology.md)
- [Current PRD](docs/initial-prd.md)
- [Core Rules](zentry_core/RULES.md)
- [Ingestion Rules](zentry_ingestion/RULES.md)
- [Market Data Rules](zentry_market_data/RULES.md)
- [App Rules](zentry_app/RULES.md)

## Version

The app version is read from:

```text
zentry_app/src/zentry_app/VERSION
```

Current version: `v0.0.1`

## Known Limitations

- This is a prototype and not financial advice.
- Free market-data APIs can have availability, rate-limit, licensing, and accuracy constraints.
- Broker CSV formats vary widely; the scrubber is designed to be flexible, but edge cases should be added as tests when discovered.
- Mock data is for demonstration only and should never be represented as real user performance.
- Tax and retirement charts use simplifying assumptions and should be labeled as estimates or rules of thumb.

## License

No license has been selected yet. Add one before accepting external contributions or distributing beyond a private demo context.
