import re

path = "zentry_app/src/zentry_app/main.py"
with open(path, "r") as f:
    content = f.read()

# 1. Update blurbs to be theme-agnostic (remove hardcoded color, use opacity)
content = content.replace(
    "color: rgba(49, 51, 63, 0.6);",
    "opacity: 0.7;"
)

# 2. Update footers to be centered
content = re.sub(
    r'st\.caption\("(.*?)"\)',
    r'st.markdown("<div style=\'text-align: center; opacity: 0.7; font-size: 0.85rem;\'>\1</div>", unsafe_allow_html=True)',
    content
)

with open(path, "w") as f:
    f.write(content)
