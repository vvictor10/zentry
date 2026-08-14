import pandas as pd
import pyarrow as pa

def is_buy_action(action: str) -> bool:
    action = action.lower()
    return action == "buy" or action == "buy to open"

def is_sell_action(action: str) -> bool:
    action = action.lower()
    return action == "sell" or action == "sell to close"

def is_reinvest_action(action: str) -> bool:
    action = action.lower()
    return "reinvest" in action or "drip" in action

def is_dividend_action(action: str) -> bool:
    action = action.lower()
    return "dividend" in action and not is_reinvest_action(action)

def is_transfer_action(action: str) -> bool:
    return action.lower() == "transfer"

def is_option_cash_action(action: str) -> bool:
    action = action.lower()
    return action in {"sell to open", "buy to close", "expire"}

def is_market_symbol(symbol: str) -> bool:
    symbol = str(symbol or "").strip()
    return bool(symbol) and " " not in symbol

def reconstruct_portfolio_history(
    transactions: pa.Table, 
    historical_prices: pd.DataFrame,
    include_drip: bool = True
) -> pd.Series:
    """
    Reconstructs the daily dollar value of a portfolio from inception to today.
    
    Args:
        transactions: PyArrow Table of scrubbed transactions.
        historical_prices: Pandas DataFrame containing daily closing prices.
        include_drip: If True, dividend reinvestment transactions are added to share counts.
        
    Returns:
        pd.Series where index is Date and values are the total portfolio dollar value on that day.
    """
    if transactions.num_rows == 0:
        return pd.Series(dtype=float)
        
    # Convert pyarrow to pandas for iterative processing
    df = transactions.to_pandas()
    
    # Sort chronologically
    df = df.sort_values(by='date')
    
    # Pre-align dates by expanding historical prices to all calendar days to catch weekend transactions
    start_date = df['date'].min()
    end_date = historical_prices.index.max() if not historical_prices.empty else pd.Timestamp('today')
    if not historical_prices.empty:
        all_days = pd.date_range(start=start_date, end=end_date, freq='D')
        historical_prices = historical_prices.reindex(all_days).ffill().bfill()
    
    # Initialize state
    portfolio_value = pd.Series(index=historical_prices.index, dtype=float).fillna(0.0)
    current_shares = {}
    cash_balance = 0.0
    
    # Pre-align dates
    start_date = df['date'].min()
    
    # Iterate day by day through the historical price index
    for current_date in historical_prices.index:
        current_date_obj = current_date.date()
        
        # Process any transactions for this day
        day_txns = df[df['date'] == current_date_obj]
        for _, txn in day_txns.iterrows():
            sym = txn['symbol']
            action = txn['action'].lower()
            qty = txn['quantity']
            amount = float(txn.get('amount', 0.0))
            
            if is_buy_action(action) and is_market_symbol(sym):
                current_shares[sym] = current_shares.get(sym, 0.0) + abs(qty)
            elif is_reinvest_action(action) and is_market_symbol(sym):
                if include_drip:
                    current_shares[sym] = current_shares.get(sym, 0.0) + abs(qty)
                    cash_balance += amount
            elif is_sell_action(action) and is_market_symbol(sym):
                # qty is often positive in CSV for sells, so always subtract abs
                current_shares[sym] = current_shares.get(sym, 0.0) - abs(qty)
                cash_balance += amount
            elif is_dividend_action(action):
                cash_balance += amount
            elif is_transfer_action(action):
                cash_balance += amount
            elif is_option_cash_action(action):
                cash_balance += amount
                
        # Calculate EOD value
        daily_val = 0.0
        for sym, shares in current_shares.items():
            if sym in historical_prices.columns:
                price = historical_prices.at[current_date, sym]
                if pd.notna(price):
                    daily_val += shares * price
        
        portfolio_value[current_date] = daily_val + cash_balance
        
    # Drop rows before the first transaction
    portfolio_value = portfolio_value[portfolio_value.index.date >= start_date]
    
    return portfolio_value

def reconstruct_cash_balance_history(transactions: pa.Table, historical_prices: pd.DataFrame) -> pd.Series:
    if transactions.num_rows == 0:
        return pd.Series(dtype=float)

    df = transactions.to_pandas().sort_values(by='date')
    start_date = df['date'].min()
    end_date = historical_prices.index.max() if not historical_prices.empty else pd.Timestamp('today')
    all_days = pd.date_range(start=start_date, end=end_date, freq='D')
    cash_balance = 0.0
    cash_series = pd.Series(index=all_days, dtype=float).fillna(0.0)

    for current_date in all_days:
        current_date_obj = current_date.date()
        day_txns = df[df['date'] == current_date_obj]
        for _, txn in day_txns.iterrows():
            action = str(txn['action']).lower()
            amount = float(txn.get('amount', 0.0))
            if is_reinvest_action(action) or is_sell_action(action) or is_dividend_action(action) or is_transfer_action(action) or is_option_cash_action(action):
                cash_balance += amount
        cash_series[current_date] = cash_balance

    return cash_series[cash_series.index.date >= start_date]
