import re
with open('zentry_app/src/zentry_app/main.py', 'r') as f:
    content = f.read()

# Remove naked `fig_...` lines that have nothing else on them
# Match lines that only contain whitespace followed by `fig` or `fig_something` followed by a newline
pattern = r'^\s*fig(?:_[a-zA-Z0-9_]+)?\s*$'
content = re.sub(pattern, '', content, flags=re.MULTILINE)

with open('zentry_app/src/zentry_app/main.py', 'w') as f:
    f.write(content)
print("Removed duplicate naked fig lines")
