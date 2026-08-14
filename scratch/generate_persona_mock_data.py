import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "mock"
START = date(2016, 1, 4)
END = date(2026, 7, 1)


def month_starts(start, end):
    current = date(start.year, start.month, 1)
    while current <= end:
        yield current
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)


def add_days(d, days):
    return d + timedelta(days=days)


def price(symbol, d):
    years = (d - START).days / 365.25
    paths = {
        "VTI": (92, 0.105, 0.06),
        "VOO": (185, 0.108, 0.05),
        "SPY": (200, 0.104, 0.05),
        "VXUS": (43, 0.045, 0.06),
        "QQQ": (103, 0.145, 0.10),
        "VGT": (105, 0.175, 0.12),
        "SCHG": (34, 0.135, 0.08),
        "AVUV": (43, 0.08, 0.10),
        "BND": (78, 0.012, 0.015),
        "AGG": (101, 0.01, 0.015),
        "VCSH": (75, 0.008, 0.01),
        "BIL": (91, 0.006, 0.004),
        "SHY": (82, 0.007, 0.006),
        "SCHD": (38, 0.085, 0.04),
        "VYM": (62, 0.075, 0.035),
        "VIG": (76, 0.083, 0.04),
        "DGRO": (28, 0.082, 0.04),
        "JEPI": (50, 0.025, 0.025),
        "O": (48, 0.035, 0.09),
        "VNQ": (76, 0.036, 0.07),
        "JNJ": (102, 0.045, 0.035),
        "PG": (79, 0.06, 0.03),
        "KO": (42, 0.055, 0.03),
        "PEP": (100, 0.06, 0.035),
        "VZ": (45, -0.005, 0.03),
        "AAPL": (24, 0.28, 0.16),
        "MSFT": (51, 0.25, 0.12),
        "AMZN": (33, 0.22, 0.17),
        "GOOGL": (38, 0.19, 0.14),
        "META": (105, 0.12, 0.22),
        "NVDA": (8, 0.43, 0.28),
        "AMD": (3, 0.39, 0.30),
        "TSLA": (15, 0.31, 0.36),
        "PLTR": (9, 0.22, 0.38),
        "COIN": (55, 0.18, 0.42),
        "MSTR": (14, 0.34, 0.45),
        "CRM": (70, 0.12, 0.16),
        "INTC": (31, -0.02, 0.16),
    }
    base, growth, wave = paths[symbol]
    cycle = 1 + wave * (((d.month * 7 + d.year) % 17) - 8) / 24
    shock = 1.0
    if date(2020, 3, 1) <= d <= date(2020, 5, 31):
        shock *= 0.78 if symbol not in {"BND", "AGG", "VCSH", "BIL", "SHY"} else 1.03
    if date(2022, 1, 1) <= d <= date(2022, 10, 31):
        shock *= 0.72 if symbol in {"QQQ", "VGT", "SCHG", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "AMD", "TSLA", "PLTR", "COIN", "MSTR"} else 0.94
    value = base * ((1 + growth) ** years) * cycle * shock
    return round(max(value, 1.0), 2)


def write_pair(base_name, rows, holdings_symbols=None):
    rows = sorted(rows, key=lambda row: (row["Date"], row["Symbol"], row["Action"]))
    tx_path = OUT / f"{base_name}.csv"
    hold_path = OUT / f"{base_name}_holdings.csv"
    fieldnames = ["Date", "Action", "Symbol", "Description", "Quantity", "Price", "Fees", "Amount", "Account Type"]
    with tx_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    quantities = defaultdict(float)
    for row in rows:
        symbol = row["Symbol"]
        action = row["Action"].lower()
        qty = float(row["Quantity"])
        if not symbol or " " in symbol:
            continue
        if action in {"buy", "buy to open"} or "reinvest" in action or "drip" in action:
            quantities[symbol] += abs(qty)
        elif action in {"sell", "sell to close"}:
            quantities[symbol] -= abs(qty)

    selected = holdings_symbols or sorted(symbol for symbol, qty in quantities.items() if qty > 0.001)
    with hold_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["Symbol", "Quantity"])
        writer.writeheader()
        for symbol in selected:
            qty = round(quantities[symbol], 4)
            if qty > 0.001:
                writer.writerow({"Symbol": symbol, "Quantity": qty})


def row(d, action, symbol, qty, px, account, description, fees=0.0, amount=None):
    if amount is None:
        sign = -1 if action.lower() in {"buy", "buy to open", "buy to close"} or "reinvest" in action.lower() else 1
        amount = sign * abs(qty) * px - fees if sign > 0 else sign * abs(qty) * px - fees
    return {
        "Date": d.isoformat(),
        "Action": action,
        "Symbol": symbol,
        "Description": description,
        "Quantity": round(qty, 4),
        "Price": round(px, 2),
        "Fees": round(fees, 2),
        "Amount": round(amount, 2),
        "Account Type": account,
    }


def dividend(rows, d, symbol, annual_yield, shares, account, reinvest=True):
    if shares <= 0:
        return
    px = price(symbol, d)
    amount = round(shares * px * annual_yield / 4, 2)
    rows.append(row(d, "Qualified Dividend", symbol, 0, 0, account, f"{symbol} quarterly dividend", amount=amount))
    if reinvest and amount > 5:
        rows.append(row(d, "Reinvest Shares", symbol, round(amount / px, 4), px, account, f"Dividend reinvestment {symbol}", amount=-amount))


def generate_fire():
    rows = []
    shares = defaultdict(float)
    plan = [
        ("VTI", 900, "Roth IRA"),
        ("QQQ", 450, "Roth IRA"),
        ("VXUS", 250, "Taxable Brokerage"),
        ("VGT", 300, "Taxable Brokerage"),
        ("SCHG", 250, "Roth IRA"),
        ("AVUV", 150, "Taxable Brokerage"),
        ("BND", 100, "Traditional 401k"),
    ]
    for i, d in enumerate(month_starts(START, END)):
        if d > END:
            break
        for offset, (symbol, dollars, account) in enumerate(plan):
            if (i + offset) % 2 == 0 or symbol in {"VTI", "QQQ"}:
                trade_date = add_days(d, 2 + offset)
                if trade_date > END:
                    continue
                px = price(symbol, trade_date)
                qty = round((dollars * (1 + min(i, 96) / 240)) / px, 4)
                shares[symbol] += qty
                rows.append(row(trade_date, "Buy", symbol, qty, px, account, f"Recurring FIRE contribution to {symbol}"))
        if i in {27, 28, 29}:
            for symbol in ["VTI", "QQQ"]:
                trade_date = add_days(d, 18)
                px = price(symbol, trade_date)
                qty = round(800 / px, 4)
                shares[symbol] += qty
                rows.append(row(trade_date, "Buy", symbol, qty, px, "Roth IRA", f"Volatility buy during 2018 drawdown {symbol}"))
        if d.month in {3, 6, 9, 12}:
            for symbol, annual_yield in {"VTI": 0.017, "QQQ": 0.006, "VXUS": 0.029, "VGT": 0.007, "SCHG": 0.005, "AVUV": 0.012, "BND": 0.032}.items():
                dividend(rows, add_days(d, 24), symbol, annual_yield, shares[symbol], "Roth IRA" if symbol in {"VTI", "QQQ", "SCHG", "BND"} else "Taxable Brokerage")
    write_pair("mock_persona_1_fire", rows, ["VTI", "QQQ", "VXUS", "VGT", "SCHG", "AVUV", "BND"])


def generate_income():
    rows = []
    shares = defaultdict(float)
    plan = [
        ("SCHD", 1100, "Taxable Brokerage", 0.036, True),
        ("VYM", 650, "Taxable Brokerage", 0.032, True),
        ("VIG", 500, "Roth IRA", 0.019, True),
        ("DGRO", 500, "Roth IRA", 0.023, True),
        ("JEPI", 450, "Taxable Brokerage", 0.075, False),
        ("O", 350, "Traditional IRA", 0.052, True),
        ("VNQ", 300, "Traditional IRA", 0.038, True),
        ("JNJ", 300, "Taxable Brokerage", 0.029, True),
        ("PG", 275, "Taxable Brokerage", 0.025, True),
        ("KO", 250, "Taxable Brokerage", 0.031, True),
        ("PEP", 225, "Taxable Brokerage", 0.028, True),
        ("BND", 500, "Traditional IRA", 0.034, False),
    ]
    for i, d in enumerate(month_starts(START, END)):
        for offset, (symbol, dollars, account, _yield, _reinvest) in enumerate(plan):
            if symbol in {"SCHD", "VYM", "JEPI", "BND"} or (i + offset) % 3 == 0:
                trade_date = add_days(d, 3 + offset)
                if trade_date > END:
                    continue
                px = price(symbol, trade_date)
                qty = round(dollars / px, 4)
                shares[symbol] += qty
                rows.append(row(trade_date, "Buy", symbol, qty, px, account, f"Income portfolio allocation to {symbol}"))
        if d.month in {3, 6, 9, 12}:
            for symbol, _dollars, account, annual_yield, reinvest in plan:
                dividend(rows, add_days(d, 25), symbol, annual_yield, shares[symbol], account, reinvest=reinvest)
    write_pair("mock_persona_2_income", rows, [symbol for symbol, *_ in plan])


def generate_decumulator():
    rows = []
    shares = defaultdict(float)
    starting = [
        ("BND", 3300, "Traditional IRA"),
        ("AGG", 2100, "Traditional IRA"),
        ("VCSH", 1650, "Traditional IRA"),
        ("BIL", 1200, "Traditional IRA"),
        ("SHY", 900, "Taxable Brokerage"),
        ("SCHD", 800, "Taxable Brokerage"),
        ("VIG", 500, "Taxable Brokerage"),
        ("VTI", 350, "Taxable Brokerage"),
    ]
    for symbol, qty, account in starting:
        px = price(symbol, START)
        shares[symbol] += qty
        rows.append(row(START, "Buy", symbol, qty, px, account, f"Opening retirement allocation {symbol}"))
    sell_order = ["BIL", "VCSH", "BND", "AGG", "SHY", "SCHD", "VIG", "VTI"]
    yields = {"BND": 0.033, "AGG": 0.032, "VCSH": 0.031, "BIL": 0.045, "SHY": 0.028, "SCHD": 0.036, "VIG": 0.019, "VTI": 0.017}
    for i, d in enumerate(month_starts(date(2017, 1, 1), END)):
        if d.month in {3, 6, 9, 12}:
            for symbol, annual_yield in yields.items():
                account = "Traditional IRA" if symbol in {"BND", "AGG", "VCSH", "BIL"} else "Taxable Brokerage"
                dividend(rows, add_days(d, 18), symbol, annual_yield, shares[symbol], account, reinvest=False)
        withdrawal_need = 4200 + (i // 12) * 180
        remaining = withdrawal_need
        for symbol in sell_order:
            if remaining <= 100:
                break
            if shares[symbol] <= 2:
                continue
            trade_date = add_days(d, 21)
            px = price(symbol, trade_date)
            qty = min(shares[symbol] * 0.018, remaining / px)
            qty = round(max(qty, 0), 4)
            if qty <= 0 or qty * px < 100:
                continue
            shares[symbol] -= qty
            proceeds = round(qty * px - 0.05, 2)
            account = "Traditional IRA" if symbol in {"BND", "AGG", "VCSH", "BIL"} else "Taxable Brokerage"
            rows.append(row(trade_date, "Sell", symbol, qty, px, account, f"Planned retirement spending sale {symbol}", fees=0.05, amount=proceeds))
            remaining -= proceeds
        rows.append(row(add_days(d, 23), "Transfer", "", 0, 0, "Checking", "Monthly retirement withdrawal to checking", amount=-withdrawal_need))
    write_pair("mock_persona_3_decumulator", rows, [symbol for symbol, *_ in starting])


def generate_alpha():
    rows = []
    shares = defaultdict(float)
    core = [("AAPL", 450), ("MSFT", 420), ("NVDA", 300), ("AMZN", 240), ("GOOGL", 260)]
    for symbol, dollars in core:
        trade_date = START
        px = price(symbol, trade_date)
        qty = round(dollars / px, 4)
        shares[symbol] += qty
        rows.append(row(trade_date, "Buy", symbol, qty, px, "Taxable Brokerage", f"Initial active core position {symbol}"))
    trade_plan = [
        ("TSLA", 2500, 5, "momentum entry"),
        ("AMD", 2200, 4, "semiconductor rotation"),
        ("NVDA", 2600, 7, "AI infrastructure add"),
        ("META", 1800, 6, "ad-tech recovery trade"),
        ("CRM", 1600, 3, "software margin expansion trade"),
        ("PLTR", 1200, 2, "tactical data-platform trade"),
        ("COIN", 1300, 1, "crypto beta trade"),
        ("MSTR", 1500, 1, "bitcoin treasury proxy"),
        ("INTC", 900, 1, "turnaround trade"),
    ]
    months = list(month_starts(date(2016, 2, 1), END))
    for i, d in enumerate(months):
        symbol, dollars, hold_months, note = trade_plan[i % len(trade_plan)]
        trade_date = add_days(d, 4 + (i % 8))
        if trade_date > END:
            continue
        px = price(symbol, trade_date)
        qty = round(dollars * (1 + (i % 5) * 0.18) / px, 4)
        shares[symbol] += qty
        rows.append(row(trade_date, "Buy", symbol, qty, px, "Taxable Brokerage", f"{note}: buy {symbol}"))
        exit_index = i + hold_months
        if exit_index < len(months) and (i % 4 != 0):
            sell_date = add_days(months[exit_index], 16 + (i % 5))
            sell_qty = round(qty * (0.55 if i % 3 == 0 else 1.0), 4)
            sell_qty = min(sell_qty, shares[symbol])
            if sell_qty > 0:
                sell_px = price(symbol, sell_date)
                shares[symbol] -= sell_qty
                rows.append(row(sell_date, "Sell", symbol, sell_qty, sell_px, "Taxable Brokerage", f"{note}: sell discipline {symbol}", fees=0.05, amount=sell_qty * sell_px - 0.05))
        if i % 5 == 0:
            opt_symbol = f"{symbol} {trade_date.strftime('%y%m%d')}C{int(px * 1.12):08d}"
            premium = round(max(px * 0.025, 0.4), 2)
            contracts = 1 + (i % 3)
            rows.append(row(add_days(trade_date, 2), "Sell to Open", opt_symbol, -contracts, premium, "Taxable Brokerage", f"Covered call premium on {symbol}", fees=contracts * 0.65, amount=contracts * premium * 100 - contracts * 0.65))
            close_date = add_days(trade_date, 24)
            if i % 10 == 0:
                rows.append(row(close_date, "Buy to Close", opt_symbol, contracts, round(premium * 0.35, 2), "Taxable Brokerage", f"Close covered call on {symbol}", fees=contracts * 0.65, amount=-(contracts * premium * 35) - contracts * 0.65))
            else:
                rows.append(row(close_date, "Expire", opt_symbol, contracts, 0, "Taxable Brokerage", f"Covered call expired on {symbol}", amount=0.0))
    write_pair("mock_persona_4_alpha", rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    generate_fire()
    generate_income()
    generate_decumulator()
    generate_alpha()
