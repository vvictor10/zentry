# Zentry: Technical Architecture Document (TAD)

Related docs:

- `docs/data-sources.md`: source-of-truth map for APIs, uploaded data, mock data, and calculations.
- `docs/design-and-development-methodology.md`: design system, product strengths, and development methodology.

## 1. Architectural Philosophy
Zentry follows a Clean Architecture style with strong separation between portfolio facts, financial methodology, external data adapters, and presentation.

The cardinal rule is **Separation of Concerns**. The math engine that calculates portfolio state and performance must have no dependency on Streamlit or UI rendering. The UI is responsible for page composition, chart configuration, labels, formatting, and user interaction, while core financial methodology stays in the analytical engine.

## 2. The Four Layers of Zentry

### Layer 1: Core Domain (The Analytical Engine)
* **What it is:** The heart of Zentry. Portfolio reconstruction, position state, cash-flow-aware performance series, benchmark comparison, and standard risk/performance metrics.
* **Constraints:** Pure Python. No Streamlit code, no UI libraries, and no provider-specific network libraries.
* **Why:** Financial logic can be unit-tested in isolation. If the math is wrong, we test it here without worrying about UI side effects.

### Layer 2: Infrastructure & Adapters (Scrubbing, Reference Data, External APIs)
* **What it is:** Code that interacts with outside data or messy input boundaries. This includes broker CSV reading/scrubbing, market data, instrument reference data, macro data, and fundamentals adapters.
* **Constraints (Dependency Inversion):** The Core Domain must not rely on a specific third-party provider such as `yfinance`, OpenFIGI, FRED, or SEC HTTP clients. Provider-specific calls are encapsulated in adapters that implement internal interfaces.
* **Why:** Zentry can swap or compose providers without changing core portfolio logic.

### Layer 3: Application State (The Store)
* **What it is:** Streamlit session state and cached resources. It holds uploaded-data state, persona/benchmark choices, reset flags, and cached analytical results.
* **Why:** Uploaded data should persist across personas until explicitly cleared, while expensive processing should not rerun unnecessarily during ordinary UI interactions.

### Layer 4: Presentation (The UI)
* **What it is:** The Streamlit visual layer, chart configuration, formatting helpers, persona page composition, and plain-language context copy.
* **Constraints:** The UI must not own core financial methodology or raw data normalization. It may perform lightweight presentation shaping such as formatting, chart window selection, table-row construction, and tooltip/context rendering.

---

## 3. Current Development Strategy
Future work should follow this order:

1. **Define the source of truth.** Decide whether a value comes from uploaded data, persona mock data, local reference policy, or an external adapter.
2. **Normalize and scrub first.** Broker CSVs must be transformed into analytics-only schemas before core processing.
3. **Implement financial methodology in core.** Add tests with hand-checkable input/output before wiring charts.
4. **Adapt external providers at the boundary.** Keep APIs behind `zentry_market_data` interfaces and mock them in tests.
5. **Render with context.** Add chart titles, context copy, footers, and tooltips that explain the method and time window to non-finance users.
6. **Use coverage pragmas deliberately.** Exclude Streamlit render/runtime entrypoints only when unit testing would not provide meaningful signal.
