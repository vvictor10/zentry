# Product Requirements Document (PRD)

**Product Name:** Zentry  
**Document Type:** Current Prototype PRD  
**Phase:** Local Streamlit Portfolio Intelligence Prototype  

---

## 1. Product Overview

Zentry is an interactive portfolio intelligence app for retail investors who want clearer, more useful analysis than a standard brokerage dashboard provides. The app combines uploaded portfolio data, persona-specific reports, explicit data-source choices, and plain-language chart context.

The product is organized around investor personas:

- **The 'FIRE' Accumulator:** long-term compounding, contributions, and benchmark-relative growth.
- **The Yield Architect:** income generation, dividend reinvestment, asset location, and tax friction.
- **The Decumulator:** withdrawal sustainability, drawdowns, bucket positioning, and income durability.
- **The Active Alpha Seeker:** benchmark-relative performance, position return contribution, concentration, and timing behavior.

Zentry should always make clear whether the user is viewing uploaded data or persona mock data.

## 2. Core Assumptions And Constraints

- **Portfolio inputs:** Uploaded user holdings and transactions are the source of truth for user-specific portfolio facts. Persona mock data is only for demo and empty-app exploration.
- **Asset universe:** The app supports public-market tickers and broad instrument reference metadata. It should not assume every holding is a US common stock.
- **Cash and flows:** The engine supports cash-flow-aware reconstruction rather than assuming capital is always fully deployed.
- **Dividends:** Dividend and reinvestment rows are treated from the transaction ledger. Do not assume every dividend is automatically reinvested unless the data says so.
- **Benchmarks:** Benchmark analysis uses explicit investable ETF proxies from the benchmark catalog, not hidden hardcoded index symbols.
- **External providers:** Free/open adapters may be used, but provider choices must be documented and replaceable through internal interfaces.
- **Privacy:** Raw uploaded user data, filenames, account identifiers, and broker-specific descriptions must not be stored beyond what is required for the active local session.

## 3. User Inputs And Configuration

### 3.1. Data Upload

The application accepts two CSV uploads:

- **Current holdings CSV**
- **Transaction history CSV**

The uploader should handle broker CSVs with blank rows, preambles, alternate header names, currency strings, parenthesis negatives, and common transaction action aliases.

### 3.2. Scrubbed Analytics Schema

Transactions should be normalized to this analytics-only schema:

- `date`
- `action`
- `symbol`
- `quantity`
- `price`
- `fees`
- `amount`
- `account_type`

Holdings should be normalized to:

- `symbol`
- `quantity`
- `account_type`

The scrubber should not retain descriptions, memos, account names, account numbers, order IDs, confirmations, CUSIPs, customer names, addresses, emails, phone numbers, SSNs, tax IDs, routing data, or raw broker-specific fields.

Raw account labels may be used only long enough to derive a coarse account bucket such as `Taxable`, `Roth IRA`, `Traditional IRA`, `401k`, `403b`, `457`, or `HSA`.

### 3.3. App Controls

Current controls include:

- Persona selector
- Benchmark selector
- Upload and clear-upload flow
- Persona-specific sliders where relevant, such as tax rate or withdrawal assumptions

Uploaded data should persist across personas until cleared. Major data-source changes should scroll the dashboard to the top. Benchmark-only changes do not need to force a scroll reset.

## 4. Functional Requirements

### 4.1. Shared Dashboard Header

The shared header should show broadly useful metrics across personas:

- Total Value
- Day Change
- CAGR
- Sharpe Ratio
- Beta vs selected benchmark

These metrics should use tooltip copy for non-finance users and should avoid exposing implementation details.

### 4.2. Shared Holdings View

The shared holdings section should show:

- Current allocation by market value
- Current positions table
- Account type when available
- Cost basis and gain/loss where supported by the reconstructed state

This section is a current snapshot, not a timeline.

### 4.3. FIRE Accumulator

The FIRE view should emphasize long-term accumulation:

- Accumulation trajectory
- Contributions vs portfolio value
- Benchmark outcome gap
- Concentration risk

Charts should generally use full available history because long-horizon compounding is the core question.

### 4.4. Yield Architect

The Yield Architect view should emphasize income quality and tax-aware placement:

- Income generation over time
- DRIP/reinvestment contribution where the transaction data supports it
- Asset location heatmap
- Tax friction gauge

Charts should distinguish observed dividend income from projected income. The UI should not imply dividend reliability when it only has historical transaction rows.

### 4.5. Decumulator

The Decumulator view should emphasize sustainability and sequence risk:

- Portfolio longevity and drawdown
- Bucket strategy
- Withdrawal rate meter
- Drawdown/withdrawal context

Recent trailing windows may be more useful here than full history when withdrawals are active.

### 4.6. Active Alpha Seeker

The Active Alpha view should emphasize whether active decisions are adding value:

- Active alpha matrix
- Position-level contribution
- Benchmark-relative performance
- FOMO/high-tide timing indicator where history supports it

Charts should separate position return from benchmark-relative interpretation.

## 5. Data Sources And Source-Of-Truth Policy

Zentry should prefer:

1. Uploaded user data for portfolio-specific facts.
2. Market/reference APIs for observable market or instrument facts.
3. Local reference config for explicit policy defaults, benchmark proxies, and offline fallback rules.
4. Persona mock data only when no upload is active.

The canonical source map is `docs/data-sources.md`.

## 6. Technical Requirements

- **Clean architecture:** Core analytics, ingestion, market/reference adapters, and presentation should remain separated.
- **Adapter boundaries:** The core engine must not import provider-specific libraries such as `yfinance`, `httpx`, or Streamlit.
- **PII scrubbing:** Upload parsing must remove private or broker-specific fields before data is stored in session analytics state.
- **Caching:** Expensive portfolio processing and market data retrieval should be cached appropriately without requiring Pydantic objects to be pickle-serialized through `st.cache_data`.
- **Deterministic tests:** Tests should mock external APIs rather than depending on live network calls.
- **Coverage pragmas:** Use `# pragma: no cover` only for runtime integration surfaces that cannot be meaningfully unit tested, such as Streamlit rendering entrypoints.
- **User-facing errors:** Normal UI should never display raw script names, stack traces, or internal implementation details.

## 7. Design Requirements

Zentry should use token-first presentation styling:

- Plotly chart tokens live in `zentry_app/src/zentry_app/design_tokens.py`.
- App-level CSS belongs in `zentry_app/src/zentry_app/assets/style.css`.
- Reusable chart context and footer copy should remain consistent and plain-language.
- Avoid decorative styling that reduces financial clarity.
- Prefer stable, scan-friendly layouts over marketing-style sections.

The detailed design and development methodology is documented in `docs/design-and-development-methodology.md`.

## 8. Documentation Status

This PRD now reflects the current prototype direction. For implementation details, prefer:

- `docs/architecture.md`
- `docs/data-sources.md`
- `docs/design-and-development-methodology.md`
- Package-level `RULES.md` files
