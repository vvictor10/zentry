import re

with open('zentry_app/src/zentry_app/main.py', 'r') as f:
    content = f.read()

# Replace pie layout
content = re.sub(
    r'fig_pie\.update_layout\([^)]+margin=dict\(l=0, r=0, t=40, b=0\)[^)]+\)',
    'fig_pie.update_layout(margin=dict(l=0, r=0, t=40, b=0), legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5))',
    content
)

# Remove standard transparent backgrounds and margins from update_layout
standard_layout_pattern = r'\.update_layout\(\s*plot_bgcolor="rgba\(0,0,0,0\)",\s*paper_bgcolor="rgba\(0,0,0,0\)",\s*margin=dict\(l=0, r=0, t=\d+, b=0\)\s*\)'
content = re.sub(standard_layout_pattern, '', content)

# Remove the one with legend_title=""
content = content.replace(
    'fig_dca.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=0, b=0), legend_title="")',
    'fig_dca.update_layout(legend_title="")'
)

# Replace the instruction headers
header_pattern = r'st\.markdown\("<div style=\'opacity: 0\.7; font-size: 0\.85rem; height: 85px;\'>(?:How to read this chart:\s*)(.*?)</div>",\s*unsafe_allow_html=True\)'
content = re.sub(header_pattern, r'st.markdown(get_chart_header_helper("\1"), unsafe_allow_html=True)', content)

# Replace the footers
footer_pattern = r'st\.markdown\("<div style=\'text-align: center; opacity: 0\.7; font-size: 1rem;\'>(.*?)</div>",\s*unsafe_allow_html=True\)'
content = re.sub(footer_pattern, r'st.markdown(get_chart_footer("\1"), unsafe_allow_html=True)', content)

with open('zentry_app/src/zentry_app/main.py', 'w') as f:
    f.write(content)

print("Refactored main.py successfully")
