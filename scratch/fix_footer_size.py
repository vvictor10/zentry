import re

path = "zentry_app/src/zentry_app/main.py"
with open(path, "r") as f:
    content = f.read()

# Increase footer font size
content = content.replace(
    "text-align: center; opacity: 0.7; font-size: 0.85rem;",
    "text-align: center; opacity: 0.7; font-size: 1rem;"
)

with open(path, "w") as f:
    f.write(content)
