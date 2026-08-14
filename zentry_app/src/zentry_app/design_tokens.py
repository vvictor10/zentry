import plotly.graph_objects as go
import plotly.io as pio

# --- Colors ---
COLORS = {
    "primary": "#0080FE",
    "primary_light": "rgba(0,128,254,0.1)",
    "benchmark": "rgba(128,128,128,0.8)",
    "grid": "#eaeaea",
    "background_transparent": "rgba(0,0,0,0)",
    "danger": "#e74c3c",
    "success": "#27ae60",
}

# --- Typography (Fonts) ---
FONTS = {
    "family": "sans-serif",
    "size_axis_title": 16,
    "size_axis_tick": 14,
    "size_legend": 14,
    "size_title": 20,
    "size_annotation": 14,
}

SIDEBAR_TYPOGRAPHY = {
    "nav_size": "1.05rem",
    "nav_weight": "600",
    "section_label_size": "1.14rem",
    "section_label_weight": "800",
    "section_label_tracking": "0.04em",
    "radio_title_size": "1.05rem",
    "radio_title_weight": "600",
    "radio_caption_size": "0.82rem",
    "radio_caption_weight": "500",
    "radio_caption_opacity": "0.64",
    "radio_option_gap": "0.36rem",
    "nav_item_padding_y": "0.34rem",
    "nav_item_margin_y": "0.12rem",
    "section_margin_top": "1.15rem",
    "section_margin_bottom": "0.52rem",
    "radio_item_margin_bottom": "0.78rem",
    "radio_caption_margin_top": "0.16rem",
}

UPLOADED_DATA_BADGE = {
    "background_dark": "linear-gradient(135deg, rgba(34, 197, 94, 0.28), rgba(16, 185, 129, 0.14))",
    "background_dark_hover": "linear-gradient(135deg, rgba(34, 197, 94, 0.36), rgba(16, 185, 129, 0.20))",
    "background_light": "linear-gradient(135deg, rgba(22, 163, 74, 0.18), rgba(16, 185, 129, 0.10))",
    "background_light_hover": "linear-gradient(135deg, rgba(22, 163, 74, 0.24), rgba(16, 185, 129, 0.15))",
    "border": "rgba(74, 222, 128, 0.68)",
    "border_light": "rgba(22, 163, 74, 0.52)",
    "border_hover": "rgba(74, 222, 128, 0.90)",
    "shadow": "0 0 0 1px rgba(34, 197, 94, 0.16), 0 8px 20px rgba(34, 197, 94, 0.14)",
    "dot_shadow": "0 0 0 4px rgba(39, 174, 96, 0.18)",
    "font_size": "15.75px",
    "font_weight": "650",
    "padding_y": "0.41rem",
    "padding_x": "0.94rem",
    "dot_size": "1.02rem",
    "dot_text_gap": "0.32rem",
    "data_x_gap": "0.78rem",
    "margin_bottom": "0.72rem",
    "close_size": "1.02rem",
    "close_background": "#e74c3c",
    "close_color": "#ffffff",
    "close_font_size": "0.72rem",
    "close_font_weight": "800",
    "close_line_height": "1",
    "close_glyph_offset_y": "-0.02em",
    "close_shadow": "0 0 0 3px rgba(231, 76, 60, 0.16)",
}

DISCLOSURE_CALLOUT = {
    "background": "color-mix(in srgb, var(--secondary-background-color) 88%, var(--primary-color) 12%)",
    "border": "color-mix(in srgb, var(--primary-color) 45%, transparent)",
    "muted_border": "rgba(128, 128, 128, 0.24)",
    "shadow": "0 8px 24px rgba(0, 0, 0, 0.05)",
    "radius": "8px",
    "padding": "0.82rem 0.95rem",
    "title_size": "0.78rem",
    "body_size": "0.88rem",
}

APP_MOTION = {
    "page_enter_duration": "180ms",
    "page_enter_easing": "ease-out",
    "page_enter_offset_y": "6px",
}

APP_LAYOUT = {
    "main_padding_top": "1.4rem",
}


def get_uploaded_data_badge_label() -> str:
    """Returns the sidebar badge label; CSS renders the close affordance."""
    return "Uploaded Data"


def get_color_css() -> str:
    """Returns CSS custom properties for Zentry color tokens."""
    return f"""
    :root {{
        --zentry-color-primary: {COLORS["primary"]};
        --zentry-color-primary-light: {COLORS["primary_light"]};
        --zentry-color-danger: {COLORS["danger"]};
        --zentry-color-success: {COLORS["success"]};
    }}
    """


def get_uploaded_data_badge_css() -> str:
    """Returns token-driven CSS for the uploaded-data sidebar badge."""
    badge = UPLOADED_DATA_BADGE
    return f"""
    section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) {{
        width: fit-content;
        margin-bottom: {badge["margin_bottom"]};
    }}
    section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button {{
        --zentry-uploaded-badge-data-x-gap: {badge["data_x_gap"]};
        display: inline-flex;
        align-items: center;
        gap: {badge["dot_text_gap"]};
        width: fit-content;
        min-height: auto;
        padding: {badge["padding_y"]} {badge["padding_x"]};
        border: 1px solid {badge["border"]};
        border-radius: 999px;
        background: {badge["background_dark"]};
        box-shadow: {badge["shadow"]};
        color: var(--text-color);
        font-size: {badge["font_size"]};
        line-height: 1;
        font-weight: {badge["font_weight"]};
        white-space: pre;
    }}
    section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button:hover {{
        border-color: {badge["border_hover"]};
        background: {badge["background_dark_hover"]};
        color: var(--text-color);
    }}
    section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button p {{
        margin: 0;
        margin-right: {badge["data_x_gap"]};
        white-space: pre;
    }}
    section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button::before {{
        content: "";
        width: {badge["dot_size"]};
        height: {badge["dot_size"]};
        border-radius: 50%;
        background: {COLORS["success"]};
        box-shadow: {badge["dot_shadow"]};
        flex: 0 0 auto;
    }}
    section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button::after {{
        content: "X";
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: {badge["close_size"]};
        height: {badge["close_size"]};
        border-radius: 50%;
        background: {badge["close_background"]};
        color: {badge["close_color"]};
        box-shadow: {badge["close_shadow"]};
        flex: 0 0 auto;
        font-size: {badge["close_font_size"]};
        font-weight: {badge["close_font_weight"]};
        line-height: {badge["close_line_height"]};
        padding-bottom: {badge["close_glyph_offset_y"]};
    }}
    @media (prefers-color-scheme: light) {{
        section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button {{
            border-color: {badge["border_light"]};
            background: {badge["background_light"]};
        }}
        section[data-testid="stSidebar"] div.stButton:has(button[kind="secondary"]) button:hover {{
            background: {badge["background_light_hover"]};
        }}
    }}
    """


def get_disclosure_callout_css() -> str:
    """Returns token-driven CSS for compact disclosure callouts."""
    callout = DISCLOSURE_CALLOUT
    return f"""
    .zentry-disclosure-callout {{
        background: {callout["background"]};
        border: 1px solid {callout["border"]};
        border-radius: {callout["radius"]};
        box-shadow: {callout["shadow"]};
        padding: {callout["padding"]};
        margin: 0.35rem 0 1.1rem 0;
    }}
    .zentry-disclosure-callout.is-muted {{
        border-color: {callout["muted_border"]};
        box-shadow: none;
    }}
    .zentry-disclosure-title {{
        color: var(--text-color);
        font-size: {callout["title_size"]};
        font-weight: 700;
        line-height: 1.2;
        margin-bottom: 0.22rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        opacity: 0.82;
    }}
    .zentry-disclosure-body {{
        color: var(--text-color);
        font-size: {callout["body_size"]};
        line-height: 1.38;
        opacity: 0.78;
    }}
    """


def get_app_motion_css() -> str:
    """Returns CSS custom properties for app-level motion tokens."""
    motion = APP_MOTION
    return f"""
    :root {{
        --zentry-page-enter-duration: {motion["page_enter_duration"]};
        --zentry-page-enter-easing: {motion["page_enter_easing"]};
        --zentry-page-enter-offset-y: {motion["page_enter_offset_y"]};
    }}
    """


def get_app_layout_css() -> str:
    """Returns CSS custom properties for app-level layout tokens."""
    layout = APP_LAYOUT
    return f"""
    :root {{
        --zentry-main-padding-top: {layout["main_padding_top"]};
    }}
    """


def get_sidebar_typography_css() -> str:
    """Returns CSS custom properties for sidebar hierarchy tokens."""
    sidebar = SIDEBAR_TYPOGRAPHY
    return f"""
    :root {{
        --zentry-sidebar-nav-size: {sidebar["nav_size"]};
        --zentry-sidebar-nav-weight: {sidebar["nav_weight"]};
        --zentry-sidebar-section-label-size: {sidebar["section_label_size"]};
        --zentry-sidebar-section-label-weight: {sidebar["section_label_weight"]};
        --zentry-sidebar-section-label-tracking: {sidebar["section_label_tracking"]};
        --zentry-sidebar-radio-title-size: {sidebar["radio_title_size"]};
        --zentry-sidebar-radio-title-weight: {sidebar["radio_title_weight"]};
        --zentry-sidebar-radio-caption-size: {sidebar["radio_caption_size"]};
        --zentry-sidebar-radio-caption-weight: {sidebar["radio_caption_weight"]};
        --zentry-sidebar-radio-caption-opacity: {sidebar["radio_caption_opacity"]};
        --zentry-sidebar-radio-option-gap: {sidebar["radio_option_gap"]};
        --zentry-sidebar-nav-item-padding-y: {sidebar["nav_item_padding_y"]};
        --zentry-sidebar-nav-item-margin-y: {sidebar["nav_item_margin_y"]};
        --zentry-sidebar-section-margin-top: {sidebar["section_margin_top"]};
        --zentry-sidebar-section-margin-bottom: {sidebar["section_margin_bottom"]};
        --zentry-sidebar-radio-item-margin-bottom: {sidebar["radio_item_margin_bottom"]};
        --zentry-sidebar-radio-caption-margin-top: {sidebar["radio_caption_margin_top"]};
    }}
    """

# --- Plotly Template ---
def get_plotly_template() -> go.layout.Template:
    """
    Returns a unified, centralized Plotly layout template that enforces 
    brand colors, consistent typography sizes, and transparent backgrounds.
    """
    template = go.layout.Template()
    template.layout = go.Layout(
        plot_bgcolor=COLORS["background_transparent"],
        paper_bgcolor=COLORS["background_transparent"],
        font=dict(family=FONTS["family"], size=FONTS["size_axis_tick"]),
        xaxis=dict(
            showgrid=False,
            title_font=dict(size=FONTS["size_axis_title"]),
            tickfont=dict(size=FONTS["size_axis_tick"])
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=COLORS["grid"],
            title_font=dict(size=FONTS["size_axis_title"]),
            tickfont=dict(size=FONTS["size_axis_tick"])
        ),
        legend=dict(
            font=dict(size=FONTS["size_legend"]),
        ),
        margin=dict(l=0, r=0, t=30, b=0)
    )
    return template

def apply_theme():
    """Applies the Zentry Plotly theme globally."""
    pio.templates["zentry"] = get_plotly_template()
    pio.templates.default = "zentry"

# --- HTML/Markdown UI Helpers ---
def get_chart_footer(text: str) -> str:
    """Returns standard styled HTML for chart caption footers."""
    return f"<div style='text-align: center; opacity: 0.7; font-size: 1rem;'>{text}</div>"

def get_chart_header_helper(text: str) -> str:
    """Returns standard styled HTML for chart instructional headers."""
    return f"<div style='opacity: 0.7; font-size: 0.85rem; height: 85px;'>How to read this chart: {text}</div>"
