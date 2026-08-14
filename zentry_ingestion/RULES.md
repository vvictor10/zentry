# Zentry Ingestion Agent Rules
**CRITICAL:** AI Agents modifying this directory must strictly follow these rules.

1. **Strict PII Scrubbing:** All CSV parsing pipelines MUST strip names, account numbers, and routing numbers before attempting to parse financial data.
2. **Pandas Standardization:** Must utilize `pandas` for all heavy CSV manipulation and chunking.
3. **Custom Exceptions:** Must raise explicit domain exceptions (e.g., `MalformedCSVError`) rather than generic Pandas tracebacks, so the UI can catch them gracefully.
4. **Isolation:** Absolutely no network API calls allowed in this module. Strictly local file processing.
