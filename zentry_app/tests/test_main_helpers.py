import datetime
import os
from types import SimpleNamespace

import pandas as pd
import pyarrow as pa

import zentry_app.design_tokens as design_tokens
import zentry_app.main as main
from zentry_core.data_cleaning import read_broker_csv, scrub_holdings, scrub_transactions


def test_format_helpers_handle_missing_and_values():
    assert main.format_currency(None) == "$0.00"
    assert main.format_currency(float("nan")) == "$0.00"
    assert main.format_currency(1234.5) == "$1,234.50"
    assert main.format_compact_currency(None) == "$0"
    assert main.format_compact_currency(999.4) == "$999"
    assert main.format_compact_currency(123_456) == "$123.5K"
    assert main.format_compact_currency(-1_250_000) == "-$1.2M"
    assert main.format_compact_currency(2_500_000_000) == "$2.5B"
    assert main.format_percent(None) == "0.00%"
    assert main.format_percent(0.1234) == "12.34%"


def test_get_app_version_reads_static_file_and_falls_back(tmp_path):
    version_file = tmp_path / "VERSION"
    version_file.write_text("v1.2.3\n")

    assert main.get_app_version(version_file) == "v1.2.3"
    assert main.get_app_version(tmp_path / "MISSING") == "v0.0.0"

    version_file.write_text("\n")
    assert main.get_app_version(version_file) == "v0.0.0"


def test_is_dashboard_page_url_handles_navigation_paths():
    assert main.is_dashboard_page_url("")
    assert main.is_dashboard_page_url("https://zentry.streamlit.app/")
    assert main.is_dashboard_page_url("https://zentry.streamlit.app/dashboard")
    assert main.is_dashboard_page_url("https://zentry.streamlit.app/Dashboard")
    assert not main.is_dashboard_page_url("https://zentry.streamlit.app/upload")
    assert not main.is_dashboard_page_url("https://zentry.streamlit.app/data-and-assumptions")
    assert not main.is_dashboard_page_url("https://zentry.streamlit.app/settings")


def test_downloadable_templates_match_current_scrubber_schema():
    template_dir = os.path.join(os.path.dirname(main.__file__), "assets", "templates")
    holdings = read_broker_csv(os.path.join(template_dir, "template_current_holdings.csv"))
    txns = read_broker_csv(os.path.join(template_dir, "template_transaction_history.csv"))

    clean_holdings = scrub_holdings(holdings)
    clean_txns = scrub_transactions(txns)

    assert list(clean_holdings.columns) == ["symbol", "quantity", "account_type"]
    assert list(clean_txns.columns) == ["date", "action", "symbol", "quantity", "price", "fees", "amount", "account_type"]
    assert clean_holdings["symbol"].tolist() == ["AAPL", "SCHD", "BND", "MSFT"]
    assert {"Buy", "Sell", "Transfer", "Qualified Dividend", "Reinvest Shares"}.issubset(set(clean_txns["action"]))


def test_table_content_id_is_stable_and_content_sensitive():
    table = pa.Table.from_pydict({"symbol": ["AAPL"], "quantity": [2.0]})
    same_table = pa.Table.from_pydict({"symbol": ["AAPL"], "quantity": [2.0]})
    changed_table = pa.Table.from_pydict({"symbol": ["AAPL"], "quantity": [3.0]})

    assert main.get_table_content_id(table) == main.get_table_content_id(same_table)
    assert main.get_table_content_id(table) != main.get_table_content_id(changed_table)


def test_clear_uploaded_data_removes_upload_state(monkeypatch):
    session_state = {
        "uploaded_data": object(),
        "uploaded_data_id": "abc",
        "uploaded_data_name": "private-file-name.csv",
    }
    monkeypatch.setattr(main.st, "session_state", session_state, raising=False)

    main.clear_uploaded_data()

    assert "uploaded_data" not in session_state
    assert "uploaded_data_id" not in session_state
    assert "uploaded_data_name" not in session_state
    assert session_state["force_dashboard_scroll_top"] is True


def test_position_helpers_support_current_and_legacy_shapes():
    current = SimpleNamespace(symbol="AAPL", account_type="Roth IRA", market_value=2500.0)
    legacy = SimpleNamespace(symbol="MSFT", total_quantity=3.0, current_price=100.0)

    assert main.get_position_account_type("ignored", current) == "Roth IRA"
    assert main.get_position_account_type("MSFT_Taxable", legacy) == "Taxable"
    assert main.get_position_account_type("OTHER", legacy) == "Taxable"
    assert main.get_position_market_value(current) == 2500.0
    assert main.get_position_market_value(legacy) == 300.0


def test_get_position_rows_calculates_weights_and_gain_loss():
    state = SimpleNamespace(
        positions={
            "AAPL_Roth IRA": SimpleNamespace(
                symbol="AAPL",
                account_type="Roth IRA",
                total_quantity=10.0,
                current_price=150.0,
                market_value=1500.0,
                cost_basis=1000.0,
            ),
            "BND_Taxable": SimpleNamespace(
                symbol="BND",
                account_type="Taxable",
                total_quantity=20.0,
                current_price=50.0,
                market_value=1000.0,
                cost_basis=1000.0,
            ),
        }
    )

    rows = main.get_position_rows(state)

    assert rows[0]["Symbol"] == "AAPL"
    assert rows[0]["Gain/Loss %"] == 50.0
    assert rows[0]["% of Account"] == 60.0
    assert rows[1]["% of Account"] == 40.0


def test_get_position_symbols_is_stable_and_clean():
    state = SimpleNamespace(
        positions={
            "a": SimpleNamespace(symbol=" msft "),
            "b": SimpleNamespace(symbol="AAPL"),
            "c": SimpleNamespace(symbol="aapl"),
            "d": SimpleNamespace(symbol=""),
        }
    )

    assert main.get_position_symbols(state) == ("AAPL", "MSFT")


def test_dividend_yields_exclude_reinvestment_actions():
    state = SimpleNamespace(
        positions={
            "SCHD_Taxable": SimpleNamespace(symbol="SCHD", market_value=10_000.0),
            "BND_Taxable": SimpleNamespace(symbol="BND", market_value=5_000.0),
        }
    )
    txns = pd.DataFrame(
        {
            "symbol": ["SCHD", "SCHD", "BND"],
            "action": ["Dividend", "Reinvest Shares", "Qualified Dividend"],
            "amount": [250.0, 100.0, 125.0],
        }
    )

    yields = main.get_symbol_dividend_yields(state, txns)

    assert yields == {"SCHD": 0.025, "BND": 0.025}


def test_dividend_yields_return_empty_without_cash_dividends():
    state = SimpleNamespace(positions={})
    txns = pd.DataFrame({"symbol": ["SCHD"], "action": ["Buy"], "amount": [-1000.0]})

    assert main.get_symbol_dividend_yields(state, txns) == {}


def test_transfer_flows_group_by_date():
    txns = pd.DataFrame(
        {
            "date": [datetime.date(2024, 1, 1), datetime.date(2024, 1, 1), datetime.date(2024, 1, 2)],
            "action": ["Transfer", "Buy", "Transfer"],
            "amount": [1000.0, -500.0, -250.0],
        }
    )

    flows = main.get_transfer_flows(txns)

    assert flows.loc[pd.Timestamp("2024-01-01")] == 1000.0
    assert flows.loc[pd.Timestamp("2024-01-02")] == -250.0


def test_transfer_flows_return_empty_series_without_transfers():
    txns = pd.DataFrame({"date": [datetime.date(2024, 1, 1)], "action": ["Buy"], "amount": [-500.0]})

    assert main.get_transfer_flows(txns).empty


def test_account_and_profile_classification_helpers():
    provider = SimpleNamespace(
        classify_account=lambda label: SimpleNamespace(
            tax_treatment="tax_free" if "roth" in label.lower() else "taxable"
        )
    )

    assert main.is_tax_advantaged_account(provider, "Roth IRA")
    assert not main.is_tax_advantaged_account(provider, "Taxable Brokerage")
    assert main.is_fixed_income_profile(SimpleNamespace(asset_type="equity", category="Treasury Bond"))
    assert main.is_fixed_income_profile(SimpleNamespace(asset_type="cash_equivalent", category="Money Market"))
    assert not main.is_fixed_income_profile(SimpleNamespace(asset_type="equity", category="Technology"))


def test_chart_text_helpers_escape_html_and_window_labels():
    assert "&lt;b&gt;" in main.chart_context("<b>unsafe</b>")
    assert "&lt;b&gt;" in main.chart_footer("<b>unsafe</b>")

    series = pd.Series([1, 2, 3], index=pd.to_datetime(["2020-01-01", "2022-01-01", "2024-01-01"]))
    filtered = main.series_window(series, years=1)

    assert filtered.index.min() == pd.Timestamp("2024-01-01")
    assert main.series_window(series, years=None).equals(series)
    assert main.window_label(series) == "2020-01-01 to 2024-01-01"
    assert main.window_label(pd.DataFrame({"Date": pd.to_datetime(["2021-01-01", "2021-02-01"])}), "Date") == "2021-01-01 to 2021-02-01"
    assert main.window_label(pd.DataFrame(), "Date") == "No timeline available"


def test_design_tokens_build_and_apply_plotly_theme():
    template = design_tokens.get_plotly_template()

    assert template.layout.plot_bgcolor == design_tokens.COLORS["background_transparent"]
    assert template.layout.yaxis.gridcolor == design_tokens.COLORS["grid"]
    assert "How to read this chart" in design_tokens.get_chart_header_helper("Read me")
    assert "Caption" in design_tokens.get_chart_footer("Caption")
    assert design_tokens.COLORS["primary"] in design_tokens.get_color_css()
    assert "--zentry-color-primary" in design_tokens.get_color_css()
    assert design_tokens.get_uploaded_data_badge_label() == "Uploaded Data"

    badge_css = design_tokens.get_uploaded_data_badge_css()
    assert design_tokens.UPLOADED_DATA_BADGE["background_dark"] in badge_css
    assert design_tokens.UPLOADED_DATA_BADGE["data_x_gap"] in badge_css
    assert design_tokens.UPLOADED_DATA_BADGE["margin_bottom"] in badge_css
    assert design_tokens.UPLOADED_DATA_BADGE["close_background"] in badge_css
    assert design_tokens.UPLOADED_DATA_BADGE["close_glyph_offset_y"] in badge_css
    assert 'content: "X"' in badge_css
    assert "white-space: pre" in badge_css

    disclosure_css = design_tokens.get_disclosure_callout_css()
    assert "zentry-disclosure-callout" in disclosure_css
    assert design_tokens.DISCLOSURE_CALLOUT["radius"] in disclosure_css

    motion_css = design_tokens.get_app_motion_css()
    assert design_tokens.APP_MOTION["page_enter_duration"] in motion_css
    assert "--zentry-page-enter-offset-y" in motion_css

    layout_css = design_tokens.get_app_layout_css()
    assert design_tokens.APP_LAYOUT["main_padding_top"] in layout_css
    assert "--zentry-main-padding-top" in layout_css

    sidebar_css = design_tokens.get_sidebar_typography_css()
    assert design_tokens.SIDEBAR_TYPOGRAPHY["nav_size"] in sidebar_css
    assert "--zentry-sidebar-radio-title-size" in sidebar_css
    assert "--zentry-sidebar-radio-item-margin-bottom" in sidebar_css

    design_tokens.apply_theme()

    assert design_tokens.pio.templates.default == "zentry"


def test_disclosure_copy_helpers_escape_and_select_source():
    assert "not financial" in main.DISCLOSURE_POINTS[0]

    callout = main.disclosure_callout("<unsafe>", "Body & details", muted=True)

    assert "&lt;unsafe&gt;" in callout
    assert "Body &amp; details" in callout
    assert "is-muted" in callout
