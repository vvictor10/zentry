import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

# Set seed for reproducibility
np.random.seed(42)
random.seed(42)

START_DATE = datetime(2016, 1, 1)
END_DATE = datetime(2026, 1, 1)

def random_date(start, end):
    """Generate a random datetime between `start` and `end`"""
    return start + timedelta(
        seconds=random.randint(0, int((end - start).total_seconds())),
    )

def generate_fire_persona(num_rows=2000):
    """FIRE: DCA into broad ETFs. No options."""
    data = []
    current_date = START_DATE
    tickers = ["SPY", "VTI", "QQQ", "VXUS"]
    
    # 2000 rows roughly equals bi-weekly deposits over 10 years across a few ETFs + dividends
    while len(data) < num_rows and current_date < END_DATE:
        ticker = random.choice(tickers)
        price = round(random.uniform(100, 400), 2)
        qty = round(random.uniform(1, 10), 4)
        
        # Monthly Buy
        data.append({
            "Date": current_date.strftime("%Y-%m-%d"),
            "Action": "Buy",
            "Symbol": ticker,
            "Description": f"Bought {ticker}",
            "Quantity": qty,
            "Price": price,
            "Fees": 0.0,
            "Amount": round(-(qty * price), 2)
        })
        
        # Occasional Dividend
        if random.random() < 0.1:
            div_amount = round(random.uniform(5, 50), 2)
            div_date = current_date + timedelta(days=random.randint(1, 5))
            if div_date < END_DATE:
                data.append({
                    "Date": div_date.strftime("%Y-%m-%d"),
                    "Action": "Dividend",
                    "Symbol": ticker,
                    "Description": f"Ordinary Dividend {ticker}",
                    "Quantity": 0,
                    "Price": 0,
                    "Fees": 0.0,
                    "Amount": div_amount
                })
                # Reinvest
                data.append({
                    "Date": div_date.strftime("%Y-%m-%d"),
                    "Action": "Reinvest Dividend",
                    "Symbol": ticker,
                    "Description": f"Reinvested Dividend {ticker}",
                    "Quantity": round(div_amount / price, 4),
                    "Price": price,
                    "Fees": 0.0,
                    "Amount": -div_amount
                })
                
        current_date += timedelta(days=random.randint(3, 10))
        
    df = pd.DataFrame(data).head(num_rows)
    return df.sort_values(by="Date").reset_index(drop=True)

def generate_income_persona(num_rows=3000):
    """INCOME: Heavy dividends, REITs, Bonds. No options."""
    data = []
    current_date = START_DATE
    tickers = ["JNJ", "PG", "KO", "O", "SCHD", "BND"]
    
    while len(data) < num_rows and current_date < END_DATE:
        ticker = random.choice(tickers)
        price = round(random.uniform(40, 150), 2)
        
        if random.random() < 0.2:
            # Buy
            qty = round(random.uniform(10, 50), 2)
            data.append({
                "Date": current_date.strftime("%Y-%m-%d"),
                "Action": "Buy",
                "Symbol": ticker,
                "Description": f"Bought {ticker}",
                "Quantity": qty,
                "Price": price,
                "Fees": 0.0,
                "Amount": round(-(qty * price), 2)
            })
        else:
            # Heavy Dividends (Not always reinvested, kept as cash)
            div_amount = round(random.uniform(20, 200), 2)
            data.append({
                "Date": current_date.strftime("%Y-%m-%d"),
                "Action": "Dividend",
                "Symbol": ticker,
                "Description": f"Qualified Dividend {ticker}",
                "Quantity": 0,
                "Price": 0,
                "Fees": 0.0,
                "Amount": div_amount
            })
                
        current_date += timedelta(days=random.randint(1, 5))
        
    df = pd.DataFrame(data).head(num_rows)
    return df.sort_values(by="Date").reset_index(drop=True)

def generate_decumulator_persona(num_rows=1500):
    """DECUMULATOR: Selling off assets to fund retirement."""
    data = []
    current_date = START_DATE
    tickers = ["BND", "AGG", "SPY", "VCSH"]
    
    while len(data) < num_rows and current_date < END_DATE:
        ticker = random.choice(tickers)
        price = round(random.uniform(50, 300), 2)
        
        # Monthly Sell-off
        qty = round(random.uniform(5, 20), 4)
        data.append({
            "Date": current_date.strftime("%Y-%m-%d"),
            "Action": "Sell",
            "Symbol": ticker,
            "Description": f"Sold {ticker} for income",
            "Quantity": -qty,
            "Price": price,
            "Fees": 0.05,
            "Amount": round((qty * price) - 0.05, 2)
        })
        
        # Withdrawal
        data.append({
            "Date": (current_date + timedelta(days=1)).strftime("%Y-%m-%d"),
            "Action": "Transfer",
            "Symbol": "",
            "Description": "ACH Transfer out to Checking",
            "Quantity": 0,
            "Price": 0,
            "Fees": 0.0,
            "Amount": -round((qty * price) - 0.05, 2)
        })
                
        current_date += timedelta(days=random.randint(10, 20))
        
    df = pd.DataFrame(data).head(num_rows)
    return df.sort_values(by="Date").reset_index(drop=True)

def generate_alpha_persona(num_rows=5000):
    """ALPHA SEEKER: Active trading, options, margin."""
    data = []
    current_date = START_DATE
    tickers = ["TSLA", "NVDA", "COIN", "PLTR", "AMD"]
    
    while len(data) < num_rows and current_date < END_DATE:
        ticker = random.choice(tickers)
        price = round(random.uniform(20, 500), 2)
        
        trade_type = random.choice(["Equity", "Equity", "Option"])
        
        if trade_type == "Equity":
            # Buy and short-term sell
            qty = round(random.uniform(50, 500), 0)
            data.append({
                "Date": current_date.strftime("%Y-%m-%d"),
                "Action": "Buy",
                "Symbol": ticker,
                "Description": f"Bought {ticker}",
                "Quantity": qty,
                "Price": price,
                "Fees": 0.0,
                "Amount": round(-(qty * price), 2)
            })
            sell_date = current_date + timedelta(days=random.randint(2, 30))
            sell_price = price * random.uniform(0.8, 1.3)
            if sell_date < END_DATE:
                data.append({
                    "Date": sell_date.strftime("%Y-%m-%d"),
                    "Action": "Sell",
                    "Symbol": ticker,
                    "Description": f"Sold {ticker}",
                    "Quantity": -qty,
                    "Price": round(sell_price, 2),
                    "Fees": 0.0,
                    "Amount": round((qty * sell_price), 2)
                })
        else:
            # Options (Covered Calls, Puts)
            opt_type = random.choice(["C", "P"])
            strike = int(price * random.uniform(0.9, 1.2))
            exp_date = current_date + timedelta(days=random.choice([7, 14, 30, 45]))
            opt_symbol = f"{ticker} {exp_date.strftime('%y%m%d')}{opt_type}{strike:08d}"
            
            premium = round(random.uniform(1.0, 15.0), 2)
            contracts = random.randint(1, 10)
            multiplier = 100
            
            # Sell to Open (Collect Premium)
            data.append({
                "Date": current_date.strftime("%Y-%m-%d"),
                "Action": "Sell to Open",
                "Symbol": opt_symbol,
                "Description": f"Sold {contracts} {opt_symbol}",
                "Quantity": -contracts,
                "Price": premium,
                "Fees": round(contracts * 0.65, 2),
                "Amount": round((contracts * premium * multiplier) - (contracts * 0.65), 2)
            })
            
            # Close position or Expire
            close_date = current_date + timedelta(days=random.randint(1, (exp_date - current_date).days))
            if random.random() < 0.7:
                # Buy to Close
                close_premium = premium * random.uniform(0.1, 2.0)
                if close_date < END_DATE:
                    data.append({
                        "Date": close_date.strftime("%Y-%m-%d"),
                        "Action": "Buy to Close",
                        "Symbol": opt_symbol,
                        "Description": f"Closed {contracts} {opt_symbol}",
                        "Quantity": contracts,
                        "Price": close_premium,
                        "Fees": round(contracts * 0.65, 2),
                        "Amount": round(-(contracts * close_premium * multiplier) - (contracts * 0.65), 2)
                    })
            else:
                # Expire Worthless
                if exp_date < END_DATE:
                    data.append({
                        "Date": exp_date.strftime("%Y-%m-%d"),
                        "Action": "Expire",
                        "Symbol": opt_symbol,
                        "Description": f"Expired {opt_symbol}",
                        "Quantity": contracts,
                        "Price": 0.0,
                        "Fees": 0.0,
                        "Amount": 0.0
                    })

        current_date += timedelta(days=random.randint(1, 3))
        
    df = pd.DataFrame(data).head(num_rows)
    return df.sort_values(by="Date").reset_index(drop=True)

if __name__ == "__main__":
    script_dir = os.path.dirname(__file__)
    workspace_root = os.path.abspath(os.path.join(script_dir, "../../"))
    out_dir = os.path.join(workspace_root, "data")
    os.makedirs(out_dir, exist_ok=True)
    
    print("Generating FIRE Persona (2000 rows)...")
    fire_df = generate_fire_persona(2000)
    fire_df.to_csv(f"{out_dir}/mock_persona_1_fire_heavy.csv", index=False)
    
    print("Generating Income Persona (3000 rows)...")
    income_df = generate_income_persona(3000)
    income_df.to_csv(f"{out_dir}/mock_persona_2_income_heavy.csv", index=False)
    
    print("Generating Decumulator Persona (1500 rows)...")
    decum_df = generate_decumulator_persona(1500)
    decum_df.to_csv(f"{out_dir}/mock_persona_3_decumulator_heavy.csv", index=False)
    
    print("Generating Alpha Persona (5000 rows)...")
    alpha_df = generate_alpha_persona(5000)
    alpha_df.to_csv(f"{out_dir}/mock_persona_4_alpha_heavy.csv", index=False)
    
    print("Successfully generated massive mock datasets in /data!")
