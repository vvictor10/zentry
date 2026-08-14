# Zentry Design And Development Methodology

This document captures the product strengths, design principles, and engineering methodology that should guide future Zentry development. It is intentionally focused on how the project is built, not only what features it has.

## Product Strengths

Zentry's strongest idea is that portfolio analysis should adapt to the investor's objective and decision context. The app is not a generic brokerage dashboard; it uses persona-driven reporting to make each chart answer a specific user question.

Core strengths:

- **Persona-aware analysis:** FIRE accumulation, yield architecture, retirement decumulation, and active alpha seeking each receive a tailored analytical lens.
- **User-data-first behavior:** Uploaded holdings and transactions are the primary source for portfolio facts and persist across personas until explicitly cleared.
- **Privacy-conscious ingestion:** Broker CSVs are scrubbed locally, with raw account names, account numbers, order IDs, descriptions, and other PII removed before analytics state is stored.
- **Traceable data sourcing:** External and local sources are documented in `docs/data-sources.md`, with adapters used to keep provider choices explicit and swappable.
- **Clean analytical separation:** Financial calculations live in `zentry_core`; market/reference APIs live in `zentry_market_data`; presentation logic lives in `zentry_app`.
- **Offline-friendly demos:** Persona mock data provides credible empty-app behavior without pretending to be real user performance.
- **Testable architecture:** Core math, ingestion, adapter behavior, and testable presentation helpers have unit coverage.

## Design System Principles

The presentation layer should use centralized visual decisions instead of scattered one-off styling. Zentry currently uses token-based Plotly presentation styling through `zentry_app/src/zentry_app/design_tokens.py`.

Design principles:

- **Token-first styling:** Shared colors, typography, chart backgrounds, grid behavior, and layout defaults should come from design tokens or shared helpers.
- **Chart consistency:** Plotly charts should share background, grid, typography, margin, and legend treatment unless a visualization has a specific reason to differ.
- **Financial clarity over decoration:** Visualizations should prioritize legibility, scanability, and user comprehension. Avoid decorative chart complexity that does not improve decision-making.
- **Plain-language chart copy:** Titles, subtitles, footers, and tooltips should help non-finance users understand what a chart answers and what it does not prove.
- **Stable controls and layout:** Recalculations, persona changes, and upload resets should avoid disorienting the user. Major dashboard data resets should scroll to the top; benchmark-only changes do not need to.
- **No raw implementation details in UI:** Internal script names, file paths, stack traces, or provider internals should not appear in normal user-facing copy.

## Recommended Token Ownership

Current ownership:

| Area | Current Home | Notes |
| --- | --- | --- |
| Plotly colors and typography | `zentry_app/src/zentry_app/design_tokens.py` | Good central source for chart presentation |
| CSS app styling | `zentry_app/src/zentry_app/assets/style.css` | Should remain the home for app-level visual rules |
| Chart context/footer HTML | `zentry_app/src/zentry_app/main.py` | Useful helper pattern, but could move into a presentation utility module later |
| Streamlit theme config | `.streamlit/config.toml` if added later | Recommended for native Streamlit component theming |

Future improvement: move reusable UI helpers such as chart context, chart footers, metric formatting, and scroll behavior into a small `zentry_app/presentation.py` or `zentry_app/ui_helpers.py` module. That would keep `main.py` focused on page composition.

## Development Methodology

Zentry should continue to follow a source-of-truth-first methodology:

1. **Define the fact source.** Decide whether a value comes from uploaded user data, mock persona data, local reference policy, an official API, or a market-data adapter.
2. **Normalize before calculating.** CSVs should be mapped and scrubbed into a small analytics schema before portfolio logic touches them.
3. **Calculate in core.** Financial methodology belongs in `zentry_core` unless it is purely presentation formatting.
4. **Adapt at the boundary.** APIs and third-party libraries belong behind adapters in `zentry_market_data`.
5. **Render with context.** Every chart should explain its time window, method limits, and user takeaway in short, plain language.
6. **Test behavior, not vendors.** Unit tests should mock live APIs and verify adapter behavior without depending on network access.
7. **Use coverage pragmas sparingly.** Exclude Streamlit render/session entrypoints that require runtime integration, but test pure helpers and calculations normally.

## Data And Privacy Methodology

Uploaded user data should be treated as sensitive even when it looks harmless.

Rules:

- Do not persist raw uploaded filenames if they may contain names, account IDs, or brokerage details.
- Do not store account numbers, account names, customer names, addresses, emails, phone numbers, SSNs, tax IDs, routing data, confirmations, order IDs, descriptions, memos, or CUSIPs in analytics state.
- Preserve only fields needed for calculations: dates, actions, symbols, quantities, prices, fees, amounts, and coarse account type.
- Reduce raw account labels to account buckets such as `Taxable`, `Roth IRA`, `Traditional IRA`, `401k`, `403b`, `457`, or `HSA`.
- Keep mock data clearly separated from uploaded data and never describe mock performance as real user performance.

## Calculation Methodology

Calculations and visualizations should be useful before they are impressive.

Guidelines:

- Prefer established libraries for standard metrics when available, especially performance/risk metrics.
- Label benchmark analysis as benchmark-proxy analysis when using investable ETFs such as `SPY`, `QQQ`, `DIA`, or `IWM`.
- Be explicit about whether a visualization is a current snapshot, a trailing-window analysis, or full-history analysis.
- Do not infer asset type from hardcoded ticker lists in presentation code. Use reference adapters and documented fallback policy.
- Avoid hidden assumptions. If a value depends on a rule of thumb, local threshold, or proxy method, document that dependency.

## Testing And Quality Bar

Current testing strengths:

- Core calculations and models are unit tested.
- Broker ingestion and PII scrubbing behavior are tested.
- Market-data adapters are tested with mocked API responses rather than live network calls.
- Presentation helper logic is tested; Streamlit runtime rendering paths are excluded with explicit coverage pragmas.

Quality expectations:

- New calculation behavior should include a test with a hand-checkable input and expected result.
- New adapters should test success, empty/no-match, fallback, and error paths.
- New UI helpers should be tested outside Streamlit runtime where possible.
- Live API tests should not be required for normal CI or local development.

## Documentation Map

Use the existing docs this way:

- `docs/architecture.md`: high-level layering and separation-of-concerns philosophy.
- `docs/data-sources.md`: source-of-truth map for uploaded data, mock data, APIs, local policy, and calculations.
- `docs/initial-prd.md`: current prototype product requirements and user-facing behavior.
- `docs/design-and-development-methodology.md`: design system, product strengths, and ongoing development methodology.

## Documentation Maintenance

Keep public documentation aligned with the current implementation:

- Do not describe local mock data as real performance.
- Do not document raw descriptions, account names, or account numbers as retained analytics fields.
- Keep the PRD, data-source map, README, and package rules in sync when upload behavior or chart methodology changes.
- Keep private planning material out of public-facing docs.

If a document becomes historical, mark it that way clearly instead of allowing stale requirements to look current.
