# Zentry Core Agent Rules
**CRITICAL:** AI Agents modifying this directory must strictly follow these rules.

1. **Do Not Reinvent the Wheel:** MUST use `QuantStats` for all standard performance metrics (Sharpe, Beta, Alpha, Max Drawdown, Volatility). Do not write manual math for these.
2. **Pydantic Strictness:** All incoming data MUST be validated via Pydantic models before processing.
3. **Immutability:** Functions must be pure. They cannot mutate the original transaction data; they must return new instances.
4. **Isolation:** Absolutely no network I/O (`requests`) or UI imports (`streamlit`) allowed in this module.
