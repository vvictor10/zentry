# Zentry App (Presentation) Agent Rules
**CRITICAL:** AI Agents modifying this directory must strictly follow these rules.

1. **Presentation Boundary:** The UI layer must not own core financial methodology. Portfolio reconstruction, performance math, and data normalization belong in `zentry_core`; the app may perform lightweight presentation shaping such as table rows, labels, chart windows, and formatting.
2. **Token-First Styling:** Shared chart colors, typography, margins, and layout defaults must come from `zentry_app/src/zentry_app/design_tokens.py` or shared CSS/helpers. One-off inline styles are allowed only for small Streamlit/HTML integration gaps and should not create a second visual system.
3. **Useful Chart Context:** Every report visualization should include short, plain-language context and footer copy that explains the time window, method, or limitation for non-finance users.
4. **Caching Discipline:** Heavy portfolio processing and market/API work must be cached through the appropriate Streamlit cache primitive. Do not use `st.cache_data` for non-pickle-safe objects; use `st.cache_resource` where needed.
5. **State Management:** Uploaded data, selected persona, benchmark, and reset/scroll flags must be routed through `st.session_state` intentionally.
6. **Privacy In UI State:** Do not persist raw uploaded filenames, account identifiers, or broker-specific private details in display/session labels.
