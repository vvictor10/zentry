import re
path = "zentry_app/src/zentry_app/main.py"
with open(path, "r") as f:
    content = f.read()

new_content = re.sub(
    r'st\.markdown\("\*How to read this chart: (.*?)\*"\)',
    r'st.markdown("<div style=\'color: rgba(49, 51, 63, 0.6); font-size: 0.85rem; height: 85px;\'>How to read this chart: \1</div>", unsafe_allow_html=True)',
    content
)

with open(path, "w") as f:
    f.write(new_content)
