import pandas as pd
from zentry_core.data_cleaning import scrub_transactions

df = pd.read_csv('data/sample/sample_transaction_history.csv')
print("Original txns columns:", df.columns.tolist())
try:
    df = scrub_transactions(df)
    print("Scrubbed txns columns:", df.columns.tolist())
except Exception as e:
    print("Error:", e)
