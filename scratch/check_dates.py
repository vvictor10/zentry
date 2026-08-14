import pandas as pd
try:
    df = pd.read_csv('zentry_app/src/zentry_app/data/sample/fomo_chaser_transactions.csv')
    print("FOMO Chaser start:", df['Date'].min())
    print("FOMO Chaser end:", df['Date'].max())
except Exception as e:
    print("FOMO Chaser not found", e)

try:
    df2 = pd.read_csv('zentry_app/src/zentry_app/data/sample/yield_architect_transactions.csv')
    print("Yield Architect start:", df2['Date'].min())
    print("Yield Architect end:", df2['Date'].max())
except Exception as e:
    print("Yield Architect not found", e)
