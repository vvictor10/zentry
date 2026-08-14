import pandas as pd
import pyarrow as pa
import io
from zentry_market_data.interfaces import MarketDataProvider

TRANSACTION_COLUMNS = ['date', 'action', 'symbol', 'quantity', 'price', 'fees', 'amount', 'account_type']
HOLDINGS_COLUMNS = ['symbol', 'quantity', 'account_type']

PII_COLUMN_TOKENS = [
    'account number',
    'acct number',
    'account #',
    'acct #',
    'account id',
    'customer',
    'client',
    'name',
    'address',
    'email',
    'phone',
    'ssn',
    'tax id',
    'routing',
    'order id',
    'order number',
    'confirmation',
    'cusip',
]

COLUMN_ALIASES = {
    'date': [
        'date', 'trade date', 'transaction date', 'activity date', 'process date',
        'settlement date', 'settle date', 'run date', 'as of date',
    ],
    'action': [
        'action', 'type', 'transaction type', 'activity', 'activity type',
        'operation', 'event type',
    ],
    'symbol': [
        'symbol', 'ticker', 'ticker symbol', 'security symbol', 'instrument',
        'security id',
    ],
    'quantity': [
        'quantity', 'qty', 'qty (quantity)', 'shares', 'units', 'share quantity',
    ],
    'price': [
        'price', 'execution price', 'trade price', 'share price', 'price ($)',
        'unit price', 'average price', 'avg price',
    ],
    'fees': [
        'fees', 'fee', 'commission', 'commissions', 'fees & comm',
        'fees and commissions', 'brokerage fees',
    ],
    'amount': [
        'amount', 'net amount', 'net amt', 'net value', 'net val', 'total',
        'total amount', 'value', 'cash amount', 'principal amount', 'proceeds',
    ],
    'account_type': [
        'account type', 'account category', 'registration type', 'tax status',
        'account', 'account name',
    ],
}

ACTION_ALIASES = [
    ('Reinvest Shares', ['reinvest', 'drip']),
    ('Buy to Open', ['buy to open']),
    ('Sell to Close', ['sell to close']),
    ('Sell to Open', ['sell to open']),
    ('Buy to Close', ['buy to close']),
    ('Qualified Dividend', ['qualified dividend']),
    ('Dividend', ['dividend', 'income dividend', 'cash dividend']),
    ('Transfer', ['deposit', 'withdrawal', 'transfer', 'ach', 'journal', 'contribution', 'distribution']),
    ('Sell', ['sell', 'sold', 'redemption']),
    ('Buy', ['buy', 'bought', 'purchase', 'purchased']),
    ('Expire', ['expire', 'expired', 'expiration']),
]

def read_broker_csv(file_path_or_buffer) -> pd.DataFrame:
    """Read broker CSVs that may include blank lines or preamble rows before headers."""
    if hasattr(file_path_or_buffer, 'getvalue'):
        raw = file_path_or_buffer.getvalue()
    elif hasattr(file_path_or_buffer, 'read'):
        raw = file_path_or_buffer.read()
    else:
        with open(file_path_or_buffer, 'rb') as f:
            raw = f.read()

    if isinstance(raw, str):
        text = raw
    else:
        text = raw.decode('utf-8-sig', errors='replace')

    lines = text.splitlines()
    header_row = _detect_header_row(lines)
    return pd.read_csv(io.StringIO(text), header=header_row, skip_blank_lines=False, skipinitialspace=True)

def _detect_header_row(lines):
    best_idx = 0
    best_score = -1
    for idx, line in enumerate(lines[:50]):
        normalized = _normalize_column_name(line)
        if not normalized or normalized.count(',') < 1:
            continue
        score = 0
        for aliases in COLUMN_ALIASES.values():
            if any(alias in normalized for alias in aliases):
                score += 1
        if score > best_score:
            best_score = score
            best_idx = idx
    return best_idx

def rename_broker_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalizes messy broker CSV columns into standard names using fuzzy substring matching."""
    df = df.copy()
    df.columns = [_normalize_column_name(c) for c in df.columns]

    rename_dict = {}
    for target, aliases in COLUMN_ALIASES.items():
        match = _best_column_match(df.columns, aliases, target)
        if match is not None and target not in rename_dict.values():
            rename_dict[match] = target

    return df.rename(columns=rename_dict)

def scrub_broker_dataframe(df: pd.DataFrame, required_columns) -> pd.DataFrame:
    """Normalize headers, remove empty/preamble rows, and strip unneeded columns."""
    df = _drop_empty_columns_and_rows(df)
    df = rename_broker_columns(df)
    df = _drop_pii_columns(df)
    for col in required_columns:
        if col not in df.columns:
            if col == 'fees':
                df[col] = 0.0
            elif col == 'account_type':
                df[col] = 'Taxable'
            else:
                raise ValueError(f"Missing required column: {col}")
    return df

def _normalize_column_name(col) -> str:
    return (
        str(col or '')
        .strip()
        .lower()
        .replace('\ufeff', '')
        .replace('\n', ' ')
        .replace('\r', ' ')
    )

def _best_column_match(columns, aliases, target):
    for alias in aliases:
        for col in columns:
            if _is_ignored_column(col, target):
                continue
            if col == alias or alias in col:
                return col
    return None

def _is_ignored_column(col, target):
    ignored = ['change', 'chng', 'day chng', '% of acct', '% of account', 'market value', 'mkt val', 'gain', 'rating', 'reinvest?']
    if target in {'price', 'amount'} and any(token in col for token in ignored):
        return True
    if target == 'symbol' and 'cusip' in col:
        return True
    return False

def _drop_empty_columns_and_rows(df):
    df = df.copy()
    df = df.dropna(axis=0, how='all').dropna(axis=1, how='all')
    unnamed_cols = [col for col in df.columns if str(col).lower().startswith('unnamed')]
    return df.drop(columns=unnamed_cols, errors='ignore')

def _drop_pii_columns(df):
    pii_cols = [
        col
        for col in df.columns
        if col != 'account_type' and any(token in str(col).lower() for token in PII_COLUMN_TOKENS)
    ]
    return df.drop(columns=pii_cols, errors='ignore')

def clean_numeric(series):
    cleaned = (
        series.fillna('')
        .astype(str)
        .str.strip()
        .str.replace(r'^\((.*)\)$', r'-\1', regex=True)
        .str.replace(r'[\$, ]', '', regex=True)
        .str.replace('%', '', regex=False)
    )
    return pd.to_numeric(cleaned, errors='coerce').fillna(0.0)

def clean_symbol(series):
    return (
        series.fillna('')
        .astype(str)
        .str.strip()
        .replace({'nan': '', 'None': '', 'NONE': '', '--': '', 'N/A': '', 'n/a': ''})
        .str.upper()
    )

def normalize_action(action):
    raw = str(action or '').strip()
    normalized = raw.lower()
    for canonical, tokens in ACTION_ALIASES:
        if any(token in normalized for token in tokens):
            return canonical
    return raw.title() if raw else 'Unknown'

def sanitize_account_type(value):
    raw = str(value or '').strip().lower()
    if not raw or raw in {'nan', 'none', 'n/a', '--'}:
        return 'Taxable'
    if 'roth' in raw:
        return 'Roth IRA'
    if '401' in raw:
        return '401k'
    if '403' in raw:
        return '403b'
    if '457' in raw:
        return '457'
    if 'hsa' in raw:
        return 'HSA'
    if 'ira' in raw or 'traditional' in raw or 'rollover' in raw or 'sep' in raw or 'simple' in raw:
        return 'Traditional IRA'
    if 'taxable' in raw or 'brokerage' in raw or 'individual' in raw or 'joint' in raw or 'margin' in raw:
        return 'Taxable'
    return 'Taxable'

def scrub_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Cleans raw transaction CSV from multiple brokers into a normalized format."""
    df = scrub_broker_dataframe(df, ['date', 'action', 'symbol', 'quantity', 'price', 'amount'])
            
    # Clean ' as of XXXX' from dates (e.g. from Schwab CSVs)
    df['date'] = df['date'].astype(str).str.replace(r' as of .*', '', regex=True)
    df['date'] = pd.to_datetime(df['date'], format='mixed', errors='coerce').dt.date
    df = df.dropna(subset=['date'])
    
    # Clean numeric columns
    for col in ['quantity', 'price', 'fees', 'amount']:
        if col in df.columns:
            df[col] = clean_numeric(df[col])
        else:
            df[col] = 0.0

    df['symbol'] = clean_symbol(df['symbol'])
    df['action'] = df['action'].apply(normalize_action)
    df['account_type'] = df['account_type'].apply(sanitize_account_type) if 'account_type' in df.columns else 'Taxable'

    return df[TRANSACTION_COLUMNS].reset_index(drop=True)

def scrub_holdings(df: pd.DataFrame) -> pd.DataFrame:
    """Cleans raw current holdings CSV from multiple brokers into a normalized format."""
    df = scrub_broker_dataframe(df, ['symbol', 'quantity'])
    
    if 'symbol' not in df.columns or 'quantity' not in df.columns:
        raise ValueError("Missing required columns in current holdings (Need 'Symbol' and 'Quantity')")
	        
    df['symbol'] = clean_symbol(df['symbol'])
    df['quantity'] = clean_numeric(df['quantity'])
    df['account_type'] = df['account_type'].apply(sanitize_account_type) if 'account_type' in df.columns else 'Taxable'

    return df[HOLDINGS_COLUMNS].reset_index(drop=True)

def merge_holdings_with_history(
    current_holdings: pd.DataFrame, 
    transaction_history: pd.DataFrame, 
    market_adapter: MarketDataProvider
) -> pa.Table:
    """
    Reverse-engineers the synthetic starting portfolio using current holdings.
    """
    txns = scrub_transactions(transaction_history)
    holdings = scrub_holdings(current_holdings)
    
    if txns.empty:
        raise ValueError("Transaction history is empty after scrubbing.")
        
    start_date = txns['date'].min()
    
    # Calculate net change for each symbol/account over the transaction period
    net_changes = {}
    for _, row in txns.iterrows():
        sym = row['symbol']
        account_type = row.get('account_type', 'Taxable')
        action = str(row['action']).lower()
        qty = row['quantity']
        key = (sym, account_type)
	        
        buy_actions = ['buy', 'reinvest shares', 'journaled shares', 'reinvestment']
        sell_actions = ['sell', 'sell to cover', 'short']
	        
        if any(b in action for b in buy_actions):
            net_changes[key] = net_changes.get(key, 0.0) + abs(qty)
        elif any(s in action for s in sell_actions):
            net_changes[key] = net_changes.get(key, 0.0) - abs(qty)
            
    # Calculate starting quantity
    # Q_start = Q_current - net_change
    synthetic_buys = []
    
    # Group current holdings by symbol and sanitized account bucket.
    current_holdings_dict = holdings.groupby(['symbol', 'account_type'])['quantity'].sum().to_dict()
    
    # Merge symbols from both
    all_positions = set(current_holdings_dict.keys()) | set(net_changes.keys())

    starting_quantities = {
        key: current_holdings_dict.get(key, 0.0) - net_changes.get(key, 0.0)
        for key in all_positions
    }

    # We only need historical prices for symbols that require a synthetic starting position.
    tickers_to_fetch = sorted({sym for (sym, _account_type), qty in starting_quantities.items() if sym != '' and qty > 0.001})
    try:
        # Fetching historical prices for exactly start_date to start_date+1
        # to ensure we capture the close price
        if tickers_to_fetch:
            end_fetch = start_date + pd.Timedelta(days=5) # fetch a few days to ensure we get a trading day
            prices_df = market_adapter.get_historical_close_prices(tickers_to_fetch, start_date, end_fetch)
        else:
            prices_df = pd.DataFrame()
    except Exception as e:
        print(f"Failed to fetch market prices for synthetic buys: {e}")
        prices_df = pd.DataFrame()
        
    for (sym, account_type) in all_positions:
        q_start = starting_quantities.get((sym, account_type), 0.0)
        
        # Due to float precision, check > 0.001
        if q_start > 0.001 and sym != '':
            # Get start price
            start_price = 0.0
            if sym in prices_df.columns and not prices_df.empty:
                # Get the first available price
                valid_prices = prices_df[sym].dropna()
                if not valid_prices.empty:
                    start_price = valid_prices.iloc[0]
            
            amount = -(q_start * start_price)
            synthetic_buys.append({
                'date': start_date,
                'action': 'Buy',
                'symbol': sym,
                'quantity': q_start,
                'price': start_price,
                'fees': 0.0,
                'amount': amount,
                'description': 'SYNTHETIC STARTING POSITION',
                'account_type': account_type,
            })
            
    if synthetic_buys:
        synthetic_df = pd.DataFrame(synthetic_buys)
        txns = pd.concat([synthetic_df, txns], ignore_index=True)
        txns = txns.sort_values(by='date')
        
    return pa.Table.from_pandas(txns)
