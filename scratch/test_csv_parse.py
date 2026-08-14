import pandas as pd
from zentry_core.data_cleaning import scrub_holdings, scrub_transactions

df = pd.read_csv('data/sample/sample_current_holdings.csv')
print("Original holdings:", df.columns.tolist())
try:
    df_h = scrub_holdings(df)
    print("Scrubbed holdings:", df_h.columns.tolist())
except Exception as e:
    print("Holdings error:", e)
    
df2 = pd.read_csv('data/sample/sample_transaction_history.csv')
print("Original txns:", df2.columns.tolist())
try:
    df_t = scrub_transactions(df2)
    print("Scrubbed txns:", df_t.columns.tolist())
except Exception as e:
    print("Txns error:", e)
