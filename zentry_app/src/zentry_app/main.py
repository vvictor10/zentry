import streamlit as st
import sys
import os
import hashlib
import io
import json
import html
import streamlit.components.v1 as components

# Dynamically add the sibling modules to the Python path
app_dir = os.path.dirname(__file__)
project_root = os.path.abspath(os.path.join(app_dir, "../../../"))
sys.path[:0] = [
    os.path.join(project_root, "zentry_core", "src"),
    os.path.join(project_root, "zentry_market_data", "src"),
    os.path.join(project_root, "zentry_ingestion", "src"),
]

import pandas as pd
import pyarrow as pa
import pyarrow.csv as pv
import plotly.express as px
import plotly.graph_objects as go
from zentry_market_data.adapters import CompositeMarketDataAdapter, FREDAdapter, SECCompanyFactsAdapter
from zentry_core.orchestrator import ZentryOrchestrator
from design_tokens import (
    apply_theme,
    get_app_layout_css,
    get_app_motion_css,
    get_color_css,
    get_disclosure_callout_css,
    get_sidebar_typography_css,
    get_uploaded_data_badge_css,
    get_uploaded_data_badge_label,
)

# Apply our design tokens (Plotly global theme)
apply_theme()

# Set page layout to wide to avoid components being cut off
st.set_page_config(
    page_title="Zentry | Portfolio Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

def load_css():  # pragma: no cover
    """Injects custom CSS to modernize the UI aesthetics."""
    css_path = os.path.join(os.path.dirname(__file__), "assets", "style.css")
    try:
        with open(css_path, "r") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        pass
    st.markdown(f"<style>{get_color_css()}</style>", unsafe_allow_html=True)
    st.markdown(f"<style>{get_app_layout_css()}</style>", unsafe_allow_html=True)
    st.markdown(f"<style>{get_app_motion_css()}</style>", unsafe_allow_html=True)
    st.markdown(f"<style>{get_sidebar_typography_css()}</style>", unsafe_allow_html=True)
    st.markdown(f"<style>{get_disclosure_callout_css()}</style>", unsafe_allow_html=True)

DISCLOSURE_POINTS = [
    "Zentry is a prototype for education and portfolio analysis. It is not financial, tax, or investment advice.",
    "Free market-data APIs can have availability, rate-limit, licensing, timing, and accuracy constraints.",
    "Broker CSV formats vary widely. The uploader removes unnecessary private fields, but unusual formats should be reviewed and added as tests when discovered.",
    "Demo data is synthetic and should not be read as real user performance.",
    "Tax, retirement, and scenario charts use simplifying assumptions and should be read as estimates or rules of thumb.",
]

DASHBOARD_PAGE_PATH = "dashboard"
UPLOAD_PAGE_PATH = "upload"
ASSUMPTIONS_PAGE_PATH = "data-and-assumptions"
SETTINGS_PAGE_PATH = "settings"

def get_app_version(version_path=None):
    version_path = version_path or os.path.join(os.path.dirname(__file__), "VERSION")
    try:
        with open(version_path, "r") as f:
            version = f.read().strip()
    except FileNotFoundError:
        return "v0.0.0"
    return version or "v0.0.0"

def is_dashboard_page(page):
    return getattr(page, "url_path", None) == DASHBOARD_PAGE_PATH

@st.cache_resource(show_spinner="Starting analytics engine...")
def get_orchestrator():  # pragma: no cover
    """Instantiates the core math engine and market adapter once."""
    adapter = CompositeMarketDataAdapter()
    return ZentryOrchestrator(market_adapter=adapter)

@st.cache_resource(show_spinner="Preparing market context...")
def get_macro_adapter():  # pragma: no cover
    return FREDAdapter()

@st.cache_resource(show_spinner="Preparing company data...")
def get_fundamentals_adapter():  # pragma: no cover
    return SECCompanyFactsAdapter()

@st.cache_data(show_spinner="Loading benchmark options...")
def get_benchmark_options(_reference_provider):  # pragma: no cover
    return list(_reference_provider.get_benchmark_catalog().keys())

@st.cache_resource(show_spinner="Preparing portfolio analytics...")
def get_cached_portfolio_state(_orchestrator, _raw_table, table_id, benchmark_ticker):  # pragma: no cover
    """Caches portfolio processing without pickling the Pydantic state object."""
    return _orchestrator.process_portfolio(_raw_table, benchmark_ticker=benchmark_ticker)

@st.cache_resource(show_spinner=False)
def get_cached_persona_table(_orchestrator, persona_name: str):  # pragma: no cover
    """Caches prepared persona mock data so page navigation does not rebuild it."""
    raw_table = load_persona_data(_orchestrator, persona_name)
    return raw_table, get_table_content_id(raw_table)

@st.cache_data(show_spinner=False)
def get_cached_normalized_transactions(_raw_table, table_id):  # pragma: no cover
    """Caches scrubbed transaction rows by stable table id."""
    return normalize_transactions(_raw_table)

@st.cache_resource(show_spinner=False)
def get_cached_instrument_profiles(_reference_provider, symbols_key):  # pragma: no cover
    """Caches reference profiles for the current holdings symbol set."""
    return _reference_provider.get_instrument_profiles(list(symbols_key))

def load_persona_data(_orchestrator, persona_name: str) -> pa.Table:  # pragma: no cover
    """Loads the mock transaction and holdings CSVs based on the selected persona."""
    mapping = {
        "The 'FIRE' Accumulator": "mock_persona_1_fire",
        "The Yield Architect": "mock_persona_2_income",
        "The Decumulator": "mock_persona_3_decumulator",
        "The Active Alpha Seeker": "mock_persona_4_alpha"
    }
    
    base_name = mapping.get(persona_name, "mock_persona_1_fire")
    
    # Prefer packaged demo data for Streamlit deployments; fall back to local ignored data for development.
    app_dir = os.path.dirname(__file__)
    workspace_root = os.path.abspath(os.path.join(app_dir, "../../../"))
    packaged_mock_dir = os.path.join(app_dir, "assets", "mock")
    local_mock_dir = os.path.join(workspace_root, "data", "mock")
    txns_path = os.path.join(packaged_mock_dir, f"{base_name}.csv")
    holdings_path = os.path.join(packaged_mock_dir, f"{base_name}_holdings.csv")
    if not os.path.exists(txns_path) or not os.path.exists(holdings_path):
        txns_path = os.path.join(local_mock_dir, f"{base_name}.csv")
        holdings_path = os.path.join(local_mock_dir, f"{base_name}_holdings.csv")
    
    if os.path.exists(txns_path) and os.path.exists(holdings_path):
        from zentry_core.data_cleaning import merge_holdings_with_history
        df_txns = pd.read_csv(txns_path)
        df_holdings = pd.read_csv(holdings_path)
        
        unified_table = merge_holdings_with_history(
            df_holdings, 
            df_txns, 
            _orchestrator.market_adapter
        )
        return unified_table
    else:
        # Fallback to an empty table with required columns if file doesn't exist
        schema = pa.schema([
            ('date', pa.string()),
            ('symbol', pa.string()),
            ('action', pa.string()),
            ('quantity', pa.float64()),
            ('price', pa.float64())
        ])
        return pa.Table.from_arrays([[]]*5, schema=schema)

def render_sidebar(selected_page):  # pragma: no cover
    """Renders the left navigation and persona picker."""
    with st.sidebar:
        dashboard_controls_enabled = is_dashboard_page(selected_page)

        if dashboard_controls_enabled and st.query_params.get("clear_uploaded") == "1":
            clear_uploaded_data()
            st.query_params.clear()
            st.rerun()

        reference_provider = get_orchestrator().market_adapter
        st.markdown("<div class='zentry-sidebar-section-title'>Investor Persona</div>", unsafe_allow_html=True)
        
        # Display Uploaded Data Badge
        if "uploaded_data" in st.session_state and st.session_state["uploaded_data"] is not None:
            upload_name = html.escape(st.session_state.get("uploaded_data_name", "Uploaded data"))
            st.markdown(
                f"<style>{get_uploaded_data_badge_css()}</style>",
                unsafe_allow_html=True,
            )
            badge_help = upload_name if dashboard_controls_enabled else "Open Dashboard to clear uploaded data."
            if st.button(
                get_uploaded_data_badge_label(),
                key="clear_uploaded_data_badge",
                help=badge_help,
                disabled=not dashboard_controls_enabled,
            ):
                clear_uploaded_data()
                st.rerun()
        
        persona = st.radio(
            "Investor Persona",
            [
                "The 'FIRE' Accumulator", 
                "The Yield Architect", 
                "The Decumulator", 
                "The Active Alpha Seeker"
            ],
            captions=[
                "Aggressively building wealth for the future.", 
                "Maximizing passive income and dividend yield.", 
                "Safely spending wealth without running out.",
                "Actively trading to beat the market."
            ],
            help=(
                "Your persona dictates the specific analytics and behavioral metrics shown on the dashboard."
                if dashboard_controls_enabled
                else "Open Dashboard to change investor persona."
            ),
            label_visibility="collapsed",
            disabled=not dashboard_controls_enabled,
        )
                
        st.write("") # Tiny spacer
        
        benchmark_options = get_benchmark_options(reference_provider)
        st.markdown("<div class='zentry-sidebar-section-title'>Baseline Benchmark</div>", unsafe_allow_html=True)
        benchmark = st.radio(
            "Baseline Benchmark", 
            benchmark_options,
            label_visibility="collapsed"
        )

        st.write("")
        st.caption(f"Zentry {get_app_version()}")
        st.caption("Prototype. Educational use only. Not financial advice.")
        with st.expander("Data & assumptions"):
            st.markdown("\n".join(f"- {point}" for point in DISCLOSURE_POINTS))
            
        return persona, benchmark

def clear_uploaded_data():
    for key in ["uploaded_data", "uploaded_data_id", "uploaded_data_name"]:
        st.session_state.pop(key, None)
    st.session_state["force_dashboard_scroll_top"] = True

def get_table_content_id(raw_table):
    sink = pa.BufferOutputStream()
    with pa.ipc.new_stream(sink, raw_table.schema) as writer:
        writer.write_table(raw_table)
    return hashlib.sha256(sink.getvalue().to_pybytes()).hexdigest()

def format_currency(val):
    if val is None or pd.isna(val):
        return "$0.00"
    return f"${val:,.2f}"

def format_compact_currency(val):
    if val is None or pd.isna(val):
        return "$0"
    sign = "-" if val < 0 else ""
    abs_val = abs(float(val))
    if abs_val >= 1_000_000_000:
        return f"{sign}${abs_val / 1_000_000_000:.1f}B"
    if abs_val >= 1_000_000:
        return f"{sign}${abs_val / 1_000_000:.1f}M"
    if abs_val >= 1_000:
        return f"{sign}${abs_val / 1_000:.1f}K"
    return f"{sign}${abs_val:,.0f}"

def format_percent(val):
    if val is None or pd.isna(val):
        return "0.00%"
    return f"{val * 100:.2f}%"

def get_position_account_type(pos_key, pos):
    """Return account type for current and older cached AssetPosition objects."""
    account_type = getattr(pos, "account_type", None)
    if account_type:
        return str(account_type)

    symbol = str(getattr(pos, "symbol", ""))
    prefix = f"{symbol}_"
    if symbol and str(pos_key).startswith(prefix):
        return str(pos_key)[len(prefix):]

    return "Taxable"

def get_position_market_value(pos):
    market_value = getattr(pos, "market_value", None)
    if market_value is not None:
        return market_value

    return getattr(pos, "total_quantity", 0.0) * getattr(pos, "current_price", 0.0)

def normalize_transactions(raw_table):  # pragma: no cover
    from zentry_core.data_cleaning import scrub_transactions
    return scrub_transactions(raw_table.to_pandas())

def get_position_rows(state):
    rows = []
    total_value = sum(get_position_market_value(pos) for pos in state.positions.values())
    for pos_key, pos in state.positions.items():
        market_value = get_position_market_value(pos)
        gl_pct = ((market_value - pos.cost_basis) / pos.cost_basis * 100) if pos.cost_basis > 0 else 0.0
        rows.append({
            "Symbol": pos.symbol,
            "Account Type": get_position_account_type(pos_key, pos),
            "Quantity": pos.total_quantity,
            "Price": pos.current_price,
            "Market Value": market_value,
            "Cost Basis": pos.cost_basis,
            "Gain/Loss %": gl_pct,
            "% of Account": (market_value / total_value * 100) if total_value > 0 else 0.0
        })
    return rows

def get_symbol_dividend_yields(state, df_txns):
    yields = {}
    dividend_rows = df_txns[df_txns["action"].astype(str).str.lower().str.contains("dividend", na=False)]
    dividend_rows = dividend_rows[~dividend_rows["action"].astype(str).str.lower().str.contains("reinvest|drip", na=False)]
    if dividend_rows.empty:
        return yields
    dividends_by_symbol = dividend_rows.groupby("symbol")["amount"].sum().to_dict()
    for pos in state.positions.values():
        market_value = get_position_market_value(pos)
        yields[pos.symbol] = dividends_by_symbol.get(pos.symbol, 0.0) / market_value if market_value else 0.0
    return yields

def get_transfer_flows(df_txns):
    transfers = df_txns[df_txns["action"].astype(str).str.lower() == "transfer"].copy()
    if transfers.empty:
        return pd.Series(dtype=float)
    series = transfers.groupby("date")["amount"].sum()
    series.index = pd.to_datetime(series.index)
    return series

def is_tax_advantaged_account(reference_provider, account_label):
    classification = reference_provider.classify_account(account_label)
    return classification.tax_treatment in {"tax_deferred", "tax_free", "tax_advantaged"}

def is_fixed_income_profile(profile):
    return profile.asset_type in {"fixed_income", "cash_equivalent"} or "bond" in profile.category.lower() or "treasury" in profile.category.lower()

def chart_context(text):
    return (
        "<div style='opacity: 0.74; font-size: 0.84rem; min-height: 58px; "
        "line-height: 1.35; margin-bottom: 0.35rem;'>"
        f"{html.escape(text)}</div>"
    )

def chart_footer(text):
    return (
        "<div style='text-align: center; opacity: 0.7; font-size: 0.9rem; "
        "line-height: 1.35; margin-top: 0.2rem;'>"
        f"{html.escape(text)}</div>"
    )

def disclosure_callout(title, body, muted=False):
    modifier = " is-muted" if muted else ""
    return (
        f"<div class='zentry-disclosure-callout{modifier}'>"
        f"<div class='zentry-disclosure-title'>{html.escape(title)}</div>"
        f"<div class='zentry-disclosure-body'>{html.escape(body)}</div>"
        "</div>"
    )

def get_position_symbols(state):
    return tuple(sorted({str(pos.symbol).strip().upper() for pos in state.positions.values() if str(pos.symbol).strip()}))

def series_window(series, years=None):
    if series is None or series.empty or years is None:
        return series
    end_date = series.index.max()
    start_date = end_date - pd.DateOffset(years=years)
    filtered = series[series.index >= start_date]
    return filtered if not filtered.empty else series

def window_label(series_or_df, date_column=None):
    if series_or_df is None or len(series_or_df) == 0:
        return "No timeline available"
    if isinstance(series_or_df, pd.DataFrame):
        dates = pd.to_datetime(series_or_df[date_column])
    else:
        dates = pd.to_datetime(series_or_df.index)
    return f"{dates.min().date()} to {dates.max().date()}"

def scroll_main_content_to_top(trigger_key):  # pragma: no cover
    components.html(
        f"""
        <script>
            const scrollTrigger = {json.dumps(str(trigger_key))};
            function zentryScrollToTop() {{
                const doc = window.parent.document;
                const candidates = [
                    window.parent,
                    doc.scrollingElement,
                    doc.documentElement,
                    doc.body,
                    doc.querySelector('.stApp'),
                    doc.querySelector('[data-testid="stAppViewContainer"]'),
                    doc.querySelector('[data-testid="stMain"]'),
                    doc.querySelector('[data-testid="stMainBlockContainer"]'),
                    doc.querySelector('section.main'),
                    doc.querySelector('main')
                ];
                candidates.forEach(function(el) {{
                    if (!el) return;
                    if (typeof el.scrollTo === 'function') {{
                        el.scrollTo({{ top: 0, left: 0, behavior: 'auto' }});
                    }}
                    if ('scrollTop' in el) {{
                        el.scrollTop = 0;
                    }}
                }});
            }}
            [0, 50, 150, 300, 600].forEach(function(delay) {{
                window.setTimeout(zentryScrollToTop, delay);
            }});
            window.requestAnimationFrame(zentryScrollToTop);
        </script>
        """,
        height=0,
    )

def render_dashboard(persona, benchmark):  # pragma: no cover
    """Renders the main dashboard using dynamic data."""
    st.title("Portfolio Analytics")
    
    orchestrator = get_orchestrator()
    reference_provider = orchestrator.market_adapter
    has_uploaded_data = "uploaded_data" in st.session_state and st.session_state["uploaded_data"] is not None
    
    try:
        if has_uploaded_data:
            raw_table = st.session_state["uploaded_data"]
            table_id = st.session_state.get("uploaded_data_id", f"UPLOAD_{id(raw_table)}")
        else:
            raw_table, persona_table_hash = get_cached_persona_table(orchestrator, persona)
            table_id = f"PERSONA_{persona}_{persona_table_hash}"

        dashboard_source_key = f"{persona}|{table_id}"
        should_scroll_top = (
            st.session_state.pop("force_dashboard_scroll_top", False)
            or st.session_state.get("last_dashboard_source_key") != dashboard_source_key
        )
        if should_scroll_top:
            scroll_main_content_to_top(dashboard_source_key)
            st.session_state["last_dashboard_source_key"] = dashboard_source_key
            
        if raw_table.num_rows == 0:
            st.error("Transaction table is empty or mock file not found.")
            return
            
        # Streamlit hot-reload safe: normalize columns to lowercase here
        normalized_names = [str(name).lower() for name in raw_table.column_names]
        raw_table = raw_table.rename_columns(normalized_names)
        
        benchmark_catalog = reference_provider.get_benchmark_catalog()
        benchmark_ticker = benchmark_catalog[benchmark].ticker if benchmark in benchmark_catalog else next(iter(benchmark_catalog.values())).ticker
        
        state = get_cached_portfolio_state(orchestrator, raw_table, table_id, benchmark_ticker)
        df_txns = get_cached_normalized_transactions(raw_table, table_id)
        instrument_profiles = get_cached_instrument_profiles(reference_provider, get_position_symbols(state))
        policy_thresholds = reference_provider.get_policy_thresholds()
    except Exception as e:
        st.error(f"Error processing portfolio: {str(e)}")
        return

    # Top KPI Header
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric(
            label="Total Value",
            value=format_compact_currency(state.total_value),
            help=f"Exact portfolio value: {format_currency(state.total_value)}"
        )
    with col2:
        # Calculate day change from history series if available
        day_change = "$0"
        day_change_exact = "$0.00"
        delta = "0.00%"
        if state.history_series is not None and len(state.history_series) >= 2:
            last_val = state.history_series.iloc[-1]
            prev_val = state.history_series.iloc[-2]
            change = last_val - prev_val
            pct = (change / prev_val) if prev_val != 0 else 0
            day_change = f"+{format_compact_currency(change)}" if change >= 0 else f"{format_compact_currency(change)}"
            day_change_exact = f"+{format_currency(change)}" if change >= 0 else f"{format_currency(change)}"
            delta = f"{pct * 100:.2f}%"
        st.metric(
            label="Day Change",
            value=day_change,
            delta=delta,
            help=f"Exact day change: {day_change_exact}"
        )
    with col3:
        bench_cagr = getattr(state, 'benchmark_cagr', 0.0) or 0.0
        cagr_val = state.cagr or 0.0
        delta_val = cagr_val - bench_cagr
        delta_str = f"{delta_val * 100:+.2f}% vs {benchmark}" if state.benchmark_cagr is not None else None
        
        st.metric(
            label="CAGR", 
            value=format_percent(state.cagr),
            delta=delta_str,
            help=f"Compound Annual Growth Rate.\n\nBenchmark CAGR ({benchmark}): {format_percent(bench_cagr)}\n\nGood ranges: >8-10% (Strong for equities), >5% (Good for balanced portfolios)."
        )
    with col4:
        sr = state.sharpe_ratio
        st.metric(
            label="Sharpe Ratio", 
            value=f"{sr:.2f}" if sr is not None else "0.00",
            help="Measures risk-adjusted return (Return per unit of volatility). \n\nRanges: <1.0 (Sub-optimal), 1.0-1.99 (Good), 2.0-2.99 (Very Good), >3.0 (Excellent)."
        )
    with col5:
        b = state.beta
        st.metric(
            label=f"Beta (vs {benchmark})", 
            value=f"{b:.2f}" if b is not None else "1.00", 
            help="Measures market sensitivity. \n\nRanges: 1.0 (Moves with market), <1.0 (Less volatile), >1.0 (More volatile)."
        )

    st.write("---")
    st.header("Asset Allocation & Holdings")
    
    if state.positions:
        df_assets = pd.DataFrame(get_position_rows(state))
        df_assets_chart = df_assets.copy()
        df_assets_chart["Slice Label"] = df_assets_chart["% of Account"].apply(lambda pct: f"{pct:.1f}%" if pct >= 3 else "")
        
        fig_pie = px.pie(
            df_assets_chart, 
            values="Market Value", 
            names="Symbol", 
            hole=0.5,
            title="Holdings Distribution by Market Value"
        )
        fig_pie.update_traces(
            text=df_assets_chart["Slice Label"],
            textinfo="text",
            textposition="inside",
            insidetextorientation="auto",
            hovertemplate="%{label}<br>Market value: $%{value:,.0f}<br>Weight: %{percent}<extra></extra>"
        )
        fig_pie.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", 
            paper_bgcolor="rgba(0,0,0,0)", 
            margin=dict(l=0, r=0, t=40, b=72),
            uniformtext=dict(mode="hide", minsize=11),
            legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_pie, use_container_width=True, config={'displayModeBar': False})
        st.markdown(chart_footer("Current market-value allocation across active holdings."), unsafe_allow_html=True)
        
        st.write("### Current Positions")
        st.dataframe(
            df_assets, 
            use_container_width=True, 
            hide_index=True,
            column_config={
                "Price": st.column_config.NumberColumn(format="$%.2f"),
                "Market Value": st.column_config.NumberColumn(format="$%.2f"),
                "Cost Basis": st.column_config.NumberColumn(format="$%.2f"),
                "Gain/Loss %": st.column_config.NumberColumn(format="%+.2f %%"),
                "% of Account": st.column_config.NumberColumn(format="%.1f %%")
            }
        )
    else:
        st.info("No active positions.")
        
    st.write("---")
    
    # Persona-Specific Conditional Rendering
    if persona == "The 'FIRE' Accumulator":
        st.markdown("<h2 style='color: #0080FE;'>The Ultimate FIRE Accumulator</h2>", unsafe_allow_html=True)
        st.markdown("You are aggressively building wealth for financial independence and early retirement. These visualizations map long-term growth, contribution behavior, and benchmark-relative outcomes.")
        st.write("")
        
        col1, col2 = st.columns(2)
        with col1:
            st.header("Accumulation Trajectory")
            st.markdown(chart_context("Full history is best here because long-term wealth building is about the whole journey. The shaded line shows account value; the dashed line is the same cash invested into the selected benchmark."), unsafe_allow_html=True)
            if state.history_series is not None:
                df_chart = state.history_series.reset_index()
                df_chart.columns = ["Date", "Value"]
                fig = px.area(df_chart, x="Date", y="Value", title="", custom_data=["Value"])
                
                fig.update_traces(
                    name="Portfolio",
                    showlegend=True,
                    line_color="#0080FE",
                    fillcolor="rgba(0,128,254,0.1)",
                    hovertemplate="Date: %{x|%b %d, %Y}<br>Portfolio value: $%{y:,.0f}<extra></extra>",
                )
                
                # Add benchmark trajectory if available
                if getattr(state, 'benchmark_history_series', None) is not None:
                    bench_df = state.benchmark_history_series.reset_index()
                    bench_df.columns = ["Date", "Benchmark"]
                    fig.add_trace(go.Scatter(
                        x=bench_df["Date"],
                        y=bench_df["Benchmark"],
                        mode='lines',
                        name=f"Benchmark ({benchmark})",
                        line=dict(color="rgba(128,128,128,0.8)", width=2, dash="dash"),
                        hovertemplate="Date: %{x|%b %d, %Y}<br>Benchmark value: $%{y:,.0f}<extra></extra>",
                    ))
                
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)", 
                    paper_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(showgrid=False, title_font=dict(size=16)),
                    yaxis=dict(showgrid=True, gridcolor="#eaeaea", title_font=dict(size=16)),
                    margin=dict(l=0, r=0, t=30, b=0),
                    font=dict(size=14),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=14))
                )
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Showing full available history: {window_label(df_chart, 'Date')}."), unsafe_allow_html=True)
                
        with col2:
            st.header("Contributions vs Portfolio Value")
            st.markdown(chart_context("Full history helps separate money you added from growth created by the portfolio. If value rises faster than contributions, investments are doing more of the work."), unsafe_allow_html=True)
            if state.history_series is not None:
                cash_flows = getattr(state, "cash_flow_series", None)
                cumulative_contrib = cash_flows.cumsum() if cash_flows is not None else pd.Series(0.0, index=state.history_series.index)
                df_dca = pd.DataFrame({
                    "Date": state.history_series.index,
                    "Portfolio Value": state.history_series.values,
                    "Cumulative Net Contributions": cumulative_contrib.reindex(state.history_series.index).ffill().fillna(0.0).values
                })
                
                fig_dca = px.line(df_dca, x="Date", y=["Portfolio Value", "Cumulative Net Contributions"])
                fig_dca.update_traces(
                    hovertemplate="Date: %{x|%b %d, %Y}<br>%{fullData.name}: $%{y:,.0f}<extra></extra>"
                )
                fig_dca.update_layout(legend_title="")
                st.plotly_chart(fig_dca, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Showing full available history: {window_label(df_dca, 'Date')}."), unsafe_allow_html=True)
                
        st.write("---")
        col3, col4 = st.columns(2)
        with col3:
            st.header("Benchmark Outcome Gap")
            st.markdown(chart_context("This answers one simple question: after the same deposits and withdrawals, did this portfolio end ahead of the benchmark alternative?"), unsafe_allow_html=True)
            if state.history_series is not None and getattr(state, 'benchmark_history_series', None) is not None:
                final_val = state.history_series.iloc[-1]
                benchmark_val = state.benchmark_history_series.reindex(state.history_series.index).ffill().iloc[-1]
                outcome_gap = final_val - benchmark_val
                
                fig_waterfall = go.Figure(go.Waterfall(
                    name="20", orientation="v",
                    measure=["absolute", "relative", "total"],
                    x=[f"{benchmark} Same-Cash-Flow Value", "Portfolio Gap", "Actual Portfolio Value"],
                    textposition="outside",
                    text=[f"${benchmark_val:,.0f}", f"${outcome_gap:,.0f}", f"${final_val:,.0f}"],
                    y=[benchmark_val, outcome_gap, final_val],
                    connector={"line":{"color":"rgb(63, 63, 63)"}},
                    decreasing={"marker":{"color":"#e74c3c"}},
                    increasing={"marker":{"color":"#27ae60"}},
                    totals={"marker":{"color":"#0080FE"}}
                ))

                st.plotly_chart(fig_waterfall, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer("Point-in-time comparison using ending values from the full timeline."), unsafe_allow_html=True)
                
        with col4:
            st.header("Cost of Missing Out")
            st.markdown(chart_context("This turns the classic 'best days' idea into a personal behavior check. Each dot is a strong return day; color shows whether you were adding, withdrawing, or mostly idle in the 30 days before it."), unsafe_allow_html=True)
            if state.history_series is not None and len(state.history_series) > 10:
                returns = getattr(state, "benchmark_returns_series", None)
                return_source = f"{benchmark} proxy"
                if returns is None or returns.dropna().empty:
                    returns = getattr(state, "returns_series", None)
                    return_source = "portfolio"
                returns = returns.dropna() if returns is not None else state.history_series.pct_change().dropna()
                top_10 = returns.nlargest(10)

                cash_flows = getattr(state, "cash_flow_series", None)
                if cash_flows is None:
                    cash_flows = pd.Series(0.0, index=state.history_series.index)
                cash_flows = cash_flows.reindex(state.history_series.index).fillna(0.0)
                cash_balance = getattr(state, "cash_balance_series", None)
                if cash_balance is not None:
                    cash_balance = cash_balance.reindex(state.history_series.index).ffill().fillna(0.0)

                dot_rows = []
                for date, daily_return in top_10.items():
                    day = pd.Timestamp(date)
                    prior_start = day - pd.Timedelta(days=30)
                    prior_flows = cash_flows[(cash_flows.index > prior_start) & (cash_flows.index <= day)].sum()
                    if prior_flows > 100:
                        behavior = "Added before rally"
                    elif prior_flows < -100:
                        behavior = "Withdrew before rally"
                    else:
                        behavior = "Little recent flow"
                    cash_level = 0.0
                    if cash_balance is not None:
                        eligible_cash_dates = cash_balance.index[cash_balance.index <= day]
                        if len(eligible_cash_dates) > 0:
                            cash_level = float(cash_balance.loc[eligible_cash_dates[-1]])
                    dot_rows.append({
                        "Date": day,
                        "Daily Return %": daily_return * 100,
                        "Behavior": behavior,
                        "Prior 30D Flow": prior_flows,
                        "Cash Balance": cash_level,
                        "Marker Size": max(abs(prior_flows), 1.0),
                    })

                df_dot = pd.DataFrame(dot_rows)
                fig_dot = px.scatter(
                    df_dot,
                    x="Date",
                    y="Daily Return %",
                    color="Behavior",
                    size="Marker Size",
                    size_max=24,
                    color_discrete_map={
                        "Added before rally": "#27ae60",
                        "Withdrew before rally": "#e74c3c",
                        "Little recent flow": "#95a5a6",
                    },
                    custom_data=["Prior 30D Flow", "Cash Balance", "Behavior"],
                )
                fig_dot.update_traces(
                    marker=dict(symbol="circle-open", line=dict(width=2)),
                    hovertemplate=(
                        "Date: %{x|%b %d, %Y}<br>"
                        "Daily return: %{y:.2f}%<br>"
                        "Prior 30-day flow: $%{customdata[0]:,.0f}<br>"
                        "Cash balance then: $%{customdata[1]:,.0f}<br>"
                        "%{customdata[2]}<extra></extra>"
                    ),
                )
                fig_dot.update_layout(
                    legend_title="Prior 30 days",
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=0, r=0, t=30, b=0),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )

                st.plotly_chart(fig_dot, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Top 10 {return_source} return days from full available history: {window_label(returns)}. Green dots mean capital was being added before the rally; red dots flag money leaving before the rally."), unsafe_allow_html=True)
            
    elif persona == "The Yield Architect":
        st.markdown("<h2 style='color: #0080FE;'>The Yield Architect</h2>", unsafe_allow_html=True)
        st.markdown("You are focused on maximizing passive income and dividend yield. These metrics help you monitor the compounding snowball effect of dividend reinvestment and measure the efficiency of your income-generating assets.")
        st.write("")
        
        col1, col2 = st.columns(2)
        with col1:
            st.header("Income Generation Engine")
            st.markdown(chart_context("Full history is useful for income portfolios because dividend cash builds slowly. This shows recorded cash distributions, not a forecast."), unsafe_allow_html=True)
            if getattr(state, "dividend_income_series", None) is not None:
                div_series = state.dividend_income_series.cumsum()
                df_chart = div_series.reset_index()
                df_chart.columns = ["Date", "Cumulative Dividends"]
                fig = px.line(df_chart, x="Date", y="Cumulative Dividends")
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)", 
                    paper_bgcolor="rgba(0,0,0,0)", 
                    margin=dict(l=0, r=0, t=0, b=0),
                    xaxis=dict(title_font=dict(size=16)),
                    yaxis=dict(title_font=dict(size=16)),
                    font=dict(size=14),
                    legend=dict(font=dict(size=14))
                )
                fig.update_traces(
                    line_color="#27ae60",
                    line_width=2,
                    hovertemplate="Date: %{x|%b %d, %Y}<br>Total dividends: $%{y:,.0f}<extra></extra>",
                )
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Showing full recorded income history: {window_label(df_chart, 'Date')}."), unsafe_allow_html=True)
                
        with col2:
            st.header("DRIP Multiplier")
            st.markdown(chart_context("Full history is best for reinvestment effects because compounding needs time. The gap shows the modeled value difference from reinvesting dividends."), unsafe_allow_html=True)
            if state.history_series is not None and getattr(state, 'history_series_no_drip', None) is not None:
                no_drip = state.history_series_no_drip
                
                df_drip = pd.DataFrame({
                    "Date": state.history_series.index,
                    "With DRIP": state.history_series.values,
                    "Dividends Held as Cash": no_drip.values
                })
                fig_drip = px.line(df_drip, x="Date", y=["With DRIP", "Dividends Held as Cash"])
                fig_drip.update_traces(
                    hovertemplate="Date: %{x|%b %d, %Y}<br>%{fullData.name}: $%{y:,.0f}<extra></extra>"
                )
                fig_drip.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)", 
                    paper_bgcolor="rgba(0,0,0,0)", 
                    margin=dict(l=0, r=0, t=30, b=0),
                    legend=dict(title="", orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                fig_drip.update_traces(line_width=2)
                st.plotly_chart(fig_drip, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Showing full available history: {window_label(df_drip, 'Date')}."), unsafe_allow_html=True)
                
        st.write("---")
        col3, col4 = st.columns(2)
        with col3:
            st.header("Asset Location Heatmap")
            st.markdown(chart_context("This is a current-position review. Large taxable balances in higher-yield holdings may create more taxable income."), unsafe_allow_html=True)
            if state.positions:
                # Buckets: [High Yield (Low Beta), Low Yield (High Beta)]
                # Columns: [Taxable, Tax-Advantaged]
                matrix = [[0.0, 0.0], [0.0, 0.0]]
                symbol_yields = get_symbol_dividend_yields(state, df_txns)
                
                for pos_key, pos in state.positions.items():
                    # Classify Account Type
                    acct = get_position_account_type(pos_key, pos).lower()
                    if is_tax_advantaged_account(reference_provider, acct):
                        col_idx = 1 # Tax-Advantaged
                    else:
                        col_idx = 0 # Taxable
                        
                    observed_yield = symbol_yields.get(pos.symbol, 0.0)
                    if observed_yield >= policy_thresholds.high_yield_cutoff:
                        row_idx = 0 # Higher Yield
                    else:
                        row_idx = 1 # Lower/No Observed Yield
                        
                    matrix[row_idx][col_idx] += get_position_market_value(pos)
                
                fig_heat = px.imshow(matrix,
                                     labels=dict(x="Account Type", y="Asset Class", color="Market Value ($)"),
                                     x=["Taxable", "Tax-Advantaged"],
                                     y=[f"Observed Yield >= {policy_thresholds.high_yield_cutoff:.0%}", f"Observed Yield < {policy_thresholds.high_yield_cutoff:.0%}"],
                                     color_continuous_scale="Reds",
                                     text_auto=".2s")

                st.plotly_chart(fig_heat, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer("Current holdings grouped by account label and observed dividend yield."), unsafe_allow_html=True)
                
        with col4:
            st.header("Tax Friction Gauge")
            st.markdown(chart_context("This is a rough current estimate. It applies your selected rate to taxable unrealized gains and ignores tax lots, state taxes, and holding-period rules."), unsafe_allow_html=True)
            if state.history_series is not None:
                tax_bracket = st.slider("Select your Long-Term Capital Gains Tax Rate:", min_value=0, max_value=37, value=st.session_state.get('tax_bracket', 20), step=1, format="%d%%")
                st.session_state['tax_bracket'] = tax_bracket
                
                tax_rate = tax_bracket / 100.0
                taxable_gain = 0.0
                for pos_key, pos in state.positions.items():
                    acct = get_position_account_type(pos_key, pos).lower()
                    if not is_tax_advantaged_account(reference_provider, acct):
                        taxable_gain += max(0.0, get_position_market_value(pos) - pos.cost_basis)
                tax_drag = taxable_gain * tax_rate
                total_val = max(float(getattr(state, 'total_value', 0.0) or 0.0), 1.0)
                
                fig_gauge = go.Figure(go.Indicator(
                    mode = "number+gauge+delta", value = tax_drag,
                    delta = {'reference': total_val * 0.05, 'position': "top"},
                    domain = {'x': [0.1, 1], 'y': [0.2, 0.9]},
                    title = {'text' :"Capital Gains Hit ($)", 'font': {'size': 14}},
                    gauge = {
                        'shape': "bullet",
                        'axis': {'range': [None, total_val * 0.2]},
                        'threshold': {
                            'line': {'color': "red", 'width': 2},
                            'thickness': 0.75,
                            'value': total_val * 0.15},
                        'bar': {'color': "#e74c3c"}
                    }
                ))

                st.plotly_chart(fig_gauge, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer("Estimate only: uses current taxable gains and the selected rate; ignores tax lots, state taxes, wash sales, and holding-period detail."), unsafe_allow_html=True)

    elif persona == "The Decumulator":
        st.markdown("<h2 style='color: #0080FE;'>The Decumulator</h2>", unsafe_allow_html=True)
        st.markdown("You are focused on turning portfolio value into durable cash flow. These charts track withdrawal sustainability, sequence-of-returns risk, and liquidity positioning.")
        st.write("")
        
        col1, col2 = st.columns(2)
        with col1:
            st.header("Portfolio Longevity & Drawdown")
            st.markdown(chart_context("For drawdown-focused portfolios, recent years matter most because withdrawals during weak markets can do lasting damage. This view focuses on the latest 5 years when available."), unsafe_allow_html=True)
            if state.history_series is not None:
                drawdown_history = series_window(state.history_series, years=5)
                df_chart = drawdown_history.reset_index()
                df_chart.columns = ["Date", "Value"]
                fig = px.line(df_chart, x="Date", y="Value")
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)", 
                    paper_bgcolor="rgba(0,0,0,0)", 
                    margin=dict(l=0, r=0, t=0, b=0),
                    xaxis=dict(title_font=dict(size=16)),
                    yaxis=dict(title_font=dict(size=16)),
                    font=dict(size=14),
                    legend=dict(font=dict(size=14))
                )
                fig.update_traces(
                    line_color="#e74c3c",
                    line_width=2,
                    hovertemplate="Date: %{x|%b %d, %Y}<br>Portfolio value: $%{y:,.0f}<extra></extra>",
                )
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Showing recent drawdown window: {window_label(df_chart, 'Date')}."), unsafe_allow_html=True)
                
        with col2:
            st.header("Bucket Strategy")
            st.markdown(chart_context("This is a current snapshot. It shows how much is in cash-like assets, bond-like assets, and longer-term growth assets."), unsafe_allow_html=True)
            if state.history_series is not None:
                cash_val = max(float(getattr(state, "cash_balance", 0.0) or 0.0), 0.0)
                bond_val = 0.0
                equity_val = 0.0
                for pos in state.positions.values():
                    val = get_position_market_value(pos)
                    profile = instrument_profiles.get(pos.symbol)
                    if profile is not None and is_fixed_income_profile(profile):
                        bond_val += val
                    else:
                        equity_val += val
                df_bucket = pd.DataFrame({
                    "Bucket": ["Cash (1-3 yrs)", "Bonds (3-7 yrs)", "Equities (7+ yrs)"],
                    "Value": [cash_val, bond_val, equity_val]
                })
                fig_bucket = px.treemap(df_bucket, path=["Bucket"], values="Value",
                                        color="Bucket", color_discrete_map={
                                            "Cash (1-3 yrs)": "#2ecc71",
                                            "Bonds (3-7 yrs)": "#f1c40f",
                                            "Equities (7+ yrs)": "#e74c3c"
                                        })
                fig_bucket.update_layout(margin=dict(l=0, r=0, t=30, b=0))
                fig_bucket.update_traces(
                    hovertemplate="%{label}<br>Value: $%{value:,.0f}<extra></extra>"
                )
                st.plotly_chart(fig_bucket, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer("Current holdings grouped by liquidity role."), unsafe_allow_html=True)

        st.write("---")
        col3, col4 = st.columns(2)
        with col3:
            st.header("License to Spend Meter")
            st.markdown(chart_context("This uses the last 12 months because spending safety is a current habit check. Lower is generally easier for the portfolio to sustain."), unsafe_allow_html=True)
            if state.history_series is not None:
                transfers = get_transfer_flows(df_txns)
                end_date = state.history_series.index[-1]
                trailing_start = end_date - pd.Timedelta(days=365)
                trailing_withdrawals = -transfers[(transfers.index > trailing_start) & (transfers.index <= end_date) & (transfers < 0)].sum()
                withdrawal_rate = (trailing_withdrawals / state.history_series.iloc[-1] * 100) if state.history_series.iloc[-1] else 0.0
                status_color = "#27ae60" if withdrawal_rate < policy_thresholds.withdrawal_warning_rate * 100 else "#e74c3c"
                
                fig_meter = go.Figure(go.Indicator(
                    mode = "gauge+number",
                    value = withdrawal_rate,
                    title = {'text': "Current Withdrawal Rate (%)", 'font': {'size': 14}},
                    gauge = {
                        'axis': {'range': [0, 10]},
                        'bar': {'color': status_color},
                        'steps': [
                            {'range': [0, policy_thresholds.withdrawal_safe_rate * 100], 'color': "rgba(39, 174, 96, 0.2)"},
                            {'range': [policy_thresholds.withdrawal_safe_rate * 100, policy_thresholds.withdrawal_high_rate * 100], 'color': "rgba(241, 196, 15, 0.2)"},
                            {'range': [policy_thresholds.withdrawal_high_rate * 100, 10], 'color': "rgba(231, 76, 60, 0.2)"}],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': policy_thresholds.withdrawal_reference_rate * 100}
                    }))

                st.plotly_chart(fig_meter, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer("Rule-of-thumb view: trailing 12-month withdrawals divided by current portfolio value. It is not a retirement plan or withdrawal recommendation."), unsafe_allow_html=True)
                
        with col4:
            st.header("Drawdown Waterfall")
            st.markdown(chart_context("A one-year bridge is easier to understand than a long history. It shows whether markets, deposits, or withdrawals explain the latest change in value."), unsafe_allow_html=True)
            if state.history_series is not None:
                end_date = state.history_series.index[-1]
                start_date = end_date - pd.Timedelta(days=365)
                trailing_history = state.history_series[state.history_series.index >= start_date]
                start_yr = trailing_history.iloc[0]
                end_yr = trailing_history.iloc[-1]
                flows = getattr(state, "cash_flow_series", pd.Series(dtype=float))
                trailing_flows = flows[(flows.index >= trailing_history.index[0]) & (flows.index <= end_date)] if flows is not None else pd.Series(dtype=float)
                net_withdrawals = trailing_flows[trailing_flows < 0].sum()
                net_contributions = trailing_flows[trailing_flows > 0].sum()
                investment_change = end_yr - start_yr - net_contributions - net_withdrawals
                
                fig_drawdown = go.Figure(go.Waterfall(
                    name = "20", orientation = "v",
                    measure = ["absolute", "relative", "relative", "relative", "total"],
                    x = ["Start Value", "Contributions", "Withdrawals", "Investment Change", "End Value"],
                    textposition = "outside",
                    text = [f"${start_yr:,.0f}", f"${net_contributions:,.0f}", f"${net_withdrawals:,.0f}", f"${investment_change:,.0f}", f"${end_yr:,.0f}"],
                    y = [start_yr, net_contributions, net_withdrawals, investment_change, end_yr],
                    connector = {"line":{"color":"rgb(63, 63, 63)"}},
                    decreasing = {"marker":{"color":"#e74c3c"}},
                    increasing = {"marker":{"color":"#27ae60"}},
                    totals = {"marker":{"color":"#0080FE"}}
                ))

                st.plotly_chart(fig_drawdown, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Trailing-year bridge: {trailing_history.index[0].date()} to {end_date.date()}."), unsafe_allow_html=True)

    elif persona == "The Active Alpha Seeker":
        st.markdown("<h2 style='color: #0080FE;'>The Active Alpha Seeker</h2>", unsafe_allow_html=True)
        st.markdown("You actively trade and allocate capital with the goal of beating the market. These visualizations drill into risk-adjusted performance, exposing whether your active decisions are actually generating true alpha or just taking on uncompensated risk.")
        st.write("")
        
        col1, col2 = st.columns(2)
        with col1:
            st.header("Portfolio vs Benchmark")
            st.markdown(chart_context("Active portfolios change quickly, so this focuses on the latest 3 years when available. It compares your value with the same cash invested in the benchmark."), unsafe_allow_html=True)
            if state.history_series is not None:
                active_history = series_window(state.history_series, years=3)
                df_chart = active_history.reset_index()
                df_chart.columns = ["Date", "Portfolio Value"]
                fig = px.line(df_chart, x="Date", y="Portfolio Value")
                if getattr(state, "benchmark_history_series", None) is not None:
                    benchmark_window = series_window(state.benchmark_history_series.reindex(active_history.index).ffill(), years=3)
                    bench_df = benchmark_window.reset_index()
                    bench_df.columns = ["Date", "Benchmark Value"]
                    fig.add_trace(go.Scatter(
                        x=bench_df["Date"],
                        y=bench_df["Benchmark Value"],
                        mode="lines",
                        name=f"{benchmark} Same-Cash-Flow",
                        line=dict(color="rgba(128,128,128,0.8)", width=2, dash="dash")
                    ))
                fig.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)", 
                    paper_bgcolor="rgba(0,0,0,0)", 
                    margin=dict(l=0, r=0, t=0, b=0),
                    xaxis=dict(title_font=dict(size=16)),
                    yaxis=dict(title_font=dict(size=16)),
                    font=dict(size=14),
                    legend=dict(font=dict(size=14))
                )
                if fig.data:
                    fig.data[0].update(
                        line=dict(color="#8e44ad", width=2),
                        hovertemplate="Date: %{x|%b %d, %Y}<br>Portfolio value: $%{y:,.0f}<extra></extra>",
                    )
                st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer(f"Showing recent active window: {window_label(df_chart, 'Date')}."), unsafe_allow_html=True)
                
        with col2:
            st.header("Investor Archetype Matrix")
            st.markdown(chart_context("Each dot is a current holding. Higher means better benchmark-adjusted return; farther right means it moved more than the benchmark."), unsafe_allow_html=True)
            if state.positions and hasattr(state, 'asset_metrics') and state.asset_metrics:
                rows = []
                for pos in state.positions.values():
                    metrics = state.asset_metrics.get(pos.symbol, {})
                    rows.append({
                        "Symbol": pos.symbol,
                        "Beta (Risk)": metrics.get("beta", 1.0),
                        "Return (Alpha)": metrics.get("alpha", 0.0)
                    })
                df_arch = pd.DataFrame(rows)
                
                fig_arch = px.scatter(df_arch, x="Beta (Risk)", y="Return (Alpha)", text="Symbol", size_max=60)
                fig_arch.update_traces(
                    textposition='top center',
                    marker=dict(size=12, color="#8e44ad", opacity=0.7),
                    hovertemplate="%{text}<br>Beta: %{x:.2f}<br>Alpha: %{y:.2f}%<extra></extra>",
                )
                
                fig_arch.add_vline(x=1.0, line_width=1, line_dash="dash", line_color="gray")
                fig_arch.add_hline(y=5.0, line_width=1, line_dash="dash", line_color="gray")
                
                fig_arch.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", 
                    margin=dict(l=0, r=0, t=30, b=0),
                    xaxis=dict(showgrid=False, title="Beta (Market Risk)"),
                    yaxis=dict(showgrid=False, title="Expected Alpha (%)")
                )
                st.plotly_chart(fig_arch, use_container_width=True, config={'displayModeBar': False})
                st.markdown(chart_footer("Current holdings mapped by risk and benchmark-adjusted return."), unsafe_allow_html=True)
                
        st.write("---")
        st.header("FOMO Index (High-Tide Detector)")
        st.markdown(chart_context("This 12-month timing view overlays buys and sells on portfolio value. Red callouts flag buys made near a trailing high; green and orange markers show the full recent trade rhythm."), unsafe_allow_html=True)
        if state.history_series is not None:
            fomo_history = series_window(state.history_series, years=1)
            df_fomo = fomo_history.reset_index()
            df_fomo.columns = ["Date", "Value"]
            fig_fomo = px.line(df_fomo, x="Date", y="Value")
            fig_fomo.update_traces(
                line_color="#bdc3c7",
                line_width=2,
                hovertemplate="Date: %{x|%b %d, %Y}<br>Portfolio value: $%{y:,.0f}<extra></extra>",
            )
            
            history = fomo_history
            trailing_high = history.rolling(window=252, min_periods=20).max()
            fomo_start = pd.Timestamp(history.index.min())
            fomo_end = pd.Timestamp(history.index.max())
            buys = df_txns[
                df_txns["action"].astype(str).str.lower().isin(["buy", "buy to open"])
                & df_txns["symbol"].astype(str).ne("")
            ].copy()
            sells = df_txns[
                df_txns["action"].astype(str).str.lower().isin(["sell", "sell to close"])
                & df_txns["symbol"].astype(str).ne("")
            ].copy()
            buys["date"] = pd.to_datetime(buys["date"])
            sells["date"] = pd.to_datetime(sells["date"])
            buys = buys[(buys["date"] >= fomo_start) & (buys["date"] <= fomo_end)]
            sells = sells[(sells["date"] >= fomo_start) & (sells["date"] <= fomo_end)]

            def trade_points(trades):
                points = []
                for _, trade in trades.iterrows():
                    trade_date = pd.Timestamp(trade["date"])
                    if trade_date not in history.index:
                        eligible = history.index[history.index >= trade_date]
                        if len(eligible) == 0:
                            continue
                        trade_date = eligible[0]
                    points.append({
                        "Date": trade_date,
                        "Value": history.loc[trade_date],
                        "Symbol": trade["symbol"],
                        "Quantity": trade.get("quantity", 0.0),
                        "Amount": trade.get("amount", 0.0),
                    })
                return pd.DataFrame(points)

            buy_marker_points = trade_points(buys)
            sell_marker_points = trade_points(sells)
            if not buy_marker_points.empty:
                fig_fomo.add_trace(go.Scatter(
                    x=buy_marker_points["Date"],
                    y=buy_marker_points["Value"],
                    mode="markers",
                    marker=dict(color="#2ecc71", size=9, symbol="triangle-up"),
                    name="Buys",
                    customdata=buy_marker_points[["Symbol", "Quantity", "Amount"]],
                    hovertemplate=(
                        "Date: %{x|%b %d, %Y}<br>"
                        "Buy: %{customdata[0]}<br>"
                        "Quantity: %{customdata[1]:,.2f}<br>"
                        "Amount: $%{customdata[2]:,.0f}<extra></extra>"
                    ),
                ))
            if not sell_marker_points.empty:
                fig_fomo.add_trace(go.Scatter(
                    x=sell_marker_points["Date"],
                    y=sell_marker_points["Value"],
                    mode="markers",
                    marker=dict(color="#f39c12", size=9, symbol="triangle-down"),
                    name="Sells",
                    customdata=sell_marker_points[["Symbol", "Quantity", "Amount"]],
                    hovertemplate=(
                        "Date: %{x|%b %d, %Y}<br>"
                        "Sell: %{customdata[0]}<br>"
                        "Quantity: %{customdata[1]:,.2f}<br>"
                        "Amount: $%{customdata[2]:,.0f}<extra></extra>"
                    ),
                ))
            buy_points = []
            for _, buy in buys.iterrows():
                buy_date = pd.Timestamp(buy["date"])
                if buy_date not in history.index:
                    eligible = history.index[history.index >= buy_date]
                    if len(eligible) == 0:
                        continue
                    buy_date = eligible[0]
                value = history.loc[buy_date]
                high = trailing_high.loc[buy_date] if buy_date in trailing_high.index else None
                if pd.notna(high) and high > 0 and value >= high * 0.95:
                    buy_points.append({"Date": buy_date, "Value": value, "Symbol": buy["symbol"]})
            if buy_points:
                peaks = pd.DataFrame(buy_points).head(10)
                fig_fomo.add_trace(go.Scatter(
                    x=peaks["Date"], y=peaks["Value"],
                    mode='markers+text',
                    text=peaks["Symbol"],
                    textposition="top center",
                    marker=dict(color='red', size=12, symbol='circle'),
                    name="Buys Near Trailing High",
                    hovertemplate="Date: %{x|%b %d, %Y}<br>Buy near high: %{text}<extra></extra>",
                ))
            fig_fomo.update_layout(
                plot_bgcolor="rgba(0,0,0,0)", 
                paper_bgcolor="rgba(0,0,0,0)", 
                margin=dict(l=0, r=0, t=30, b=0), 
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_fomo, use_container_width=True, config={'displayModeBar': False})
            st.markdown(chart_footer(f"Showing the last 12 months when available: {window_label(df_fomo, 'Date')}. Buys near highs are not automatically bad, but they are worth reviewing against later sells and position outcomes."), unsafe_allow_html=True)
    


def render_upload():  # pragma: no cover
    st.title("Upload Portfolio Data")
    st.markdown(
        "Upload your broker CSV exports to replace the demo data with your own portfolio. "
        "Once prepared, the same uploaded data is used across every persona until you clear it."
    )
    st.markdown(
        disclosure_callout(
            "Before upload",
            "Broker exports are not standardized. Zentry will scrub unnecessary private fields and match flexible column names, but you should confirm positions, cash flows, and totals after import.",
        ),
        unsafe_allow_html=True,
    )
    
    # Render Download Buttons for Templates
    app_dir = os.path.dirname(__file__)
    template_dir = os.path.join(app_dir, "assets", "templates")
    sample_txns_path = os.path.join(template_dir, "template_transaction_history.csv")
    sample_holdings_path = os.path.join(template_dir, "template_current_holdings.csv")
    
    col1, col2 = st.columns(2)
    with col1:
        holdings_file = st.file_uploader(
            "1. Current Holdings CSV",
            type=["csv"],
            help="A current positions export from your broker. This anchors the analysis to what you own today."
        )
    with col2:
        txns_file = st.file_uploader(
            "2. Transaction History CSV",
            type=["csv"],
            help="A transaction/activity export from your broker. This explains buys, sells, dividends, fees, transfers, and timing."
        )
        
    if st.button("Analyze Portfolio"):
        if txns_file is None or holdings_file is None:
            st.warning(
                "Please upload both files before analyzing. "
                "Holdings anchor the portfolio to today; transactions build the timeline behind the reports."
            )
        else:
            with st.spinner("Scrubbing private fields, matching holdings to transactions, and rebuilding the portfolio timeline..."):
                try:
                    txns_bytes = txns_file.getvalue()
                    holdings_bytes = holdings_file.getvalue()
                    from zentry_core.data_cleaning import merge_holdings_with_history, read_broker_csv
                    df_txns = read_broker_csv(io.BytesIO(txns_bytes))
                    df_holdings = read_broker_csv(io.BytesIO(holdings_bytes))
                    orchestrator = get_orchestrator()
                    
                    unified_table = merge_holdings_with_history(
                        df_holdings, 
                        df_txns, 
                        orchestrator.market_adapter
                    )
                    
                    st.session_state["uploaded_data"] = unified_table
                    st.session_state["uploaded_data_id"] = hashlib.sha256(holdings_bytes + txns_bytes).hexdigest()
                    st.session_state["uploaded_data_name"] = "Uploaded data"
                    st.success("Portfolio data prepared. Opening your dashboard...")
                    st.switch_page(st.Page(render_dashboard, title="Dashboard", icon="📊"))
                except Exception as e:
                    st.error(
                        "We could not prepare those files. Please confirm both uploads are CSV exports with recognizable holdings and transaction columns. "
                        f"Details: {e}"
                    )

    st.write("---")
    st.subheader("Need a reference format?")
    st.markdown(
        "Use these templates when you want to test the uploader or reshape an export that your broker labels differently."
    )

    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        if os.path.exists(sample_holdings_path):
            with open(sample_holdings_path, "r") as f:
                st.download_button("📥 Download Current Holdings Template", f, file_name="template_current_holdings.csv", mime="text/csv")
    with col_dl2:
        if os.path.exists(sample_txns_path):
            with open(sample_txns_path, "r") as f:
                st.download_button("📥 Download Transaction History Template", f, file_name="template_transaction_history.csv", mime="text/csv")

    with st.expander("Why Zentry asks for both files"):
        st.markdown(
            "Current holdings show what you own today. Transaction history explains how you got there: buys, sells, dividends, fees, transfers, and timing.\n\n"
            "Using only one file leaves gaps. Holdings alone cannot explain performance over time, and transactions alone may not reconcile to what you currently own if your broker export starts midstream.\n\n"
            "Zentry combines both files to reconstruct a cleaner portfolio timeline, estimate starting positions when history is incomplete, and keep the persona reports consistent across the app."
        )
            
    if "uploaded_data" in st.session_state and st.session_state["uploaded_data"] is not None:
        st.write("---")
        st.info("Your dashboard is currently using uploaded portfolio data across all personas. Clear it to return to persona mock data.")
        if st.button("Clear Uploaded Data"):
            clear_uploaded_data()
            st.rerun()

def render_data_assumptions():  # pragma: no cover
    st.title("Data & Assumptions")
    st.markdown(
        disclosure_callout(
            "Use Zentry as an analysis aid",
            "The app is designed to make portfolio behavior easier to understand. It is not a substitute for professional financial, tax, legal, or investment advice.",
        ),
        unsafe_allow_html=True,
    )

    st.header("Data Sources")
    st.markdown(
        "- Uploaded CSVs are treated as the active source of truth across personas until cleared.\n"
        "- Persona data is synthetic demo data used to show how reports behave.\n"
        "- Free market-data sources can have rate limits, outages, delayed values, licensing limits, and symbol coverage gaps."
    )

    st.header("Uploads & Privacy")
    st.markdown(
        "The uploader keeps fields needed for analytics and removes unnecessary broker-specific details such as account numbers, account names, order IDs, descriptions, and similar private fields. "
        "Broker formats vary, so new edge cases should be turned into importer tests when found."
    )

    st.header("Calculations")
    st.markdown(
        "- Performance, benchmark, and risk analytics depend on available prices, transaction quality, and timeline coverage.\n"
        "- Tax charts are estimates and do not model every tax lot, jurisdiction, wash-sale rule, or holding-period detail.\n"
        "- Retirement and scenario visuals are rules of thumb, not personalized planning recommendations."
    )

def render_settings():  # pragma: no cover
    st.title("System Settings")
    st.info("Settings are getting their own control room soon. For now, Zentry is using sensible defaults for data sources, calculations, and display behavior.")

def main():  # pragma: no cover
    load_css()
    
    logo_path = os.path.join(os.path.dirname(__file__), "assets", "logo.jpg")
    if os.path.exists(logo_path):
        st.logo(logo_path, size="large")
    
    # Lambda wrapper to pass arguments to the dashboard page
    dashboard_page = st.Page(
        lambda: render_dashboard(persona, benchmark),
        title="Dashboard",
        icon="📊",
        url_path=DASHBOARD_PAGE_PATH,
        default=True,
    )
    upload_page = st.Page(render_upload, title="Upload", icon="☁️", url_path=UPLOAD_PAGE_PATH)
    assumptions_page = st.Page(
        render_data_assumptions,
        title="Data & Assumptions",
        icon="ℹ️",
        url_path=ASSUMPTIONS_PAGE_PATH,
    )
    settings_page = st.Page(render_settings, title="Settings", icon="⚙️", url_path=SETTINGS_PAGE_PATH)
    
    pg = st.navigation([dashboard_page, upload_page, assumptions_page, settings_page])
    persona, benchmark = render_sidebar(pg)
    pg.run()

if __name__ == "__main__":  # pragma: no cover
    main()
