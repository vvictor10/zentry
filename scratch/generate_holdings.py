import pandas as pd
import os

personas = [
    "mock_persona_1_fire.csv",
    "mock_persona_2_income.csv",
    "mock_persona_3_decumulator.csv",
    "mock_persona_4_alpha.csv"
]

base_dir = "data/mock/"

for p in personas:
    df = pd.read_csv(os.path.join(base_dir, p))
    
    # normalize columns
    df.columns = [str(c).lower().strip() for c in df.columns]
    
    net = {}
    for _, row in df.iterrows():
        sym = str(row['symbol']).strip().upper()
        if pd.isna(sym) or sym == 'NAN' or sym == '': continue
        
        qty = float(str(row['quantity']).replace(',', '').replace('$', '')) if pd.notna(row['quantity']) else 0.0
        action = str(row.get('action', 'buy')).lower()
        
        if 'buy' in action or 'reinvest' in action or 'journal' in action:
            net[sym] = net.get(sym, 0.0) + qty
        elif 'sell' in action or 'short' in action:
            net[sym] = net.get(sym, 0.0) - qty
            
    holdings = []
    for sym, qty in net.items():
        if qty > 0:
            holdings.append({"Symbol": sym, "Quantity": qty})
            
    df_holdings = pd.DataFrame(holdings)
    out_name = p.replace(".csv", "_holdings.csv")
    df_holdings.to_csv(os.path.join(base_dir, out_name), index=False)
    print(f"Created {out_name} with {len(holdings)} holdings.")
