import pyarrow as pa
from typing import Dict, Any, Optional
import pandas as pd
from datetime import date
from .math.reconstruction import (
    is_buy_action,
    is_dividend_action,
    is_market_symbol,
    is_reinvest_action,
    is_sell_action,
    is_transfer_action,
    reconstruct_cash_balance_history,
    reconstruct_portfolio_history,
)
from .math.performance import calculate_cash_flow_adjusted_returns, calculate_tearsheet_metrics
from .math.behavioral import calculate_hhi
from zentry_market_data.interfaces import MarketDataProvider
from .models.portfolio import PortfolioState, AssetPosition

class ZentryOrchestrator:
    """
    The central traffic controller.
    This class orchestrates the flow from raw data to a final PortfolioState.
    It strictly uses dependency injection (MarketDataProvider) to remain decoupled from external APIs.
    """
    def __init__(self, market_adapter: MarketDataProvider):
        self.market_adapter = market_adapter
        
    def process_portfolio(self, scrubbed_transactions: pa.Table, benchmark_ticker: str = "SPY") -> PortfolioState:
        """
        Main pipeline: Takes normalized transactions -> fetches market data -> generates state.
        """
        if scrubbed_transactions.num_rows == 0:
            raise ValueError("Transaction table is empty.")
            
        from .data_cleaning import scrub_transactions
        df_txns = scrub_transactions(scrubbed_transactions.to_pandas())
        
        # 1. Discover unique tickers and start date
        raw_tickers = df_txns['symbol'].unique().tolist()
        tickers = [str(t).strip() for t in raw_tickers if pd.notna(t) and is_market_symbol(t)]
        start_date = df_txns['date'].min()
        
        tickers_to_fetch = list(set(tickers + [benchmark_ticker]))
        
        # 2. Fetch Market Data (concurrently via adapter)
        historical_prices = self.market_adapter.get_historical_prices(
            tickers=tickers_to_fetch,
            start_date=start_date,
            end_date=date.today()
        )
        
        try:
            historical_close_prices = self.market_adapter.get_historical_close_prices(
                tickers=tickers_to_fetch,
                start_date=start_date,
                end_date=date.today()
            )
        except AttributeError:
            # Fallback if market adapter doesn't support it yet
            historical_close_prices = historical_prices
        
        # 3. Chronological Reconstruction
        clean_transactions = pa.Table.from_pandas(df_txns)
        # Use historical_close_prices (raw closing price) for both, since Adj Close creates fake portfolio values in the past
        portfolio_series = reconstruct_portfolio_history(clean_transactions, historical_close_prices, include_drip=True)
        portfolio_series_no_drip = reconstruct_portfolio_history(clean_transactions, historical_close_prices, include_drip=False)
        cash_balance_series = reconstruct_cash_balance_history(clean_transactions, historical_close_prices)

        external_flows = []
        dividends = []
        for _, txn in df_txns.iterrows():
            action = str(txn['action']).lower()
            amount = float(txn.get('amount', 0.0))
            flow = 0.0
            dividend = 0.0
            if is_buy_action(action) and is_market_symbol(txn['symbol']):
                flow = abs(amount)
            elif is_transfer_action(action):
                flow = amount
            elif is_dividend_action(action):
                dividend = amount

            external_flows.append((txn['date'], flow))
            dividends.append((txn['date'], dividend))

        cash_flow_series = pd.Series(0.0, index=portfolio_series.index)
        dividend_income_series = pd.Series(0.0, index=portfolio_series.index)
        for txn_date, flow in external_flows:
            txn_ts = pd.Timestamp(txn_date)
            if txn_ts in cash_flow_series.index:
                cash_flow_series.loc[txn_ts] += flow
        for txn_date, dividend in dividends:
            txn_ts = pd.Timestamp(txn_date)
            if txn_ts in dividend_income_series.index:
                dividend_income_series.loc[txn_ts] += dividend

        portfolio_inflow = cash_flow_series
        
        returns_series = calculate_cash_flow_adjusted_returns(portfolio_series, portfolio_inflow)
        
        benchmark_series = None
        benchmark_history = None
        benchmark_cagr = None
        
        if benchmark_ticker in historical_prices.columns:
            raw_benchmark_series = historical_prices[benchmark_ticker].pct_change().dropna()

            # Calculate theoretical benchmark portfolio trajectory using the same external cash flows.
            bench_prices = historical_prices[benchmark_ticker].reindex(portfolio_series.index).ffill().bfill()
            bench_shares_bought = portfolio_inflow / bench_prices
            bench_shares_owned = bench_shares_bought.cumsum()
            benchmark_history = bench_shares_owned * bench_prices

            benchmark_series = calculate_cash_flow_adjusted_returns(benchmark_history, portfolio_inflow)

            # ALIGN PORTFOLIO RETURNS TO BENCHMARK CALENDAR (Trading Days)
            # This drops weekends (which have 0% return) so quantstats correctly annualizes using 252 trading days.
            returns_series = returns_series.reindex(raw_benchmark_series.index).fillna(0.0)
            benchmark_series = benchmark_series.reindex(raw_benchmark_series.index).fillna(0.0)

            import quantstats as qs
            benchmark_cagr = qs.stats.cagr(benchmark_series)
        
        # 4. Analytics
        # MWR, CAGR, Sharpe, etc.
        metrics = calculate_tearsheet_metrics(returns_series, benchmark_series)
        
        # HHI (Behavioral Risk) & Cost Basis tracking
        final_positions = {}
        total_costs = {}
        for _, txn in df_txns.iterrows():
            sym = txn['symbol']
            account_type = txn.get('account_type', 'Taxable')
            key = (sym, account_type)
            action = str(txn['action']).lower()
            qty = txn['quantity']
            amount = txn.get('amount', 0.0)
            
            if (is_buy_action(action) or is_reinvest_action(action)) and is_market_symbol(sym):
                final_positions[key] = final_positions.get(key, 0.0) + abs(qty)
                total_costs[key] = total_costs.get(key, 0.0) + abs(amount)
            elif is_sell_action(action) and is_market_symbol(sym):
                current_qty = final_positions.get(key, 0.0)
                if current_qty > 0:
                    avg_cost_per_share = total_costs.get(key, 0.0) / current_qty
                    total_costs[key] = total_costs.get(key, 0.0) - (abs(qty) * avg_cost_per_share)
                final_positions[key] = final_positions.get(key, 0.0) - abs(qty)
        
        # Build final positions dictionary for HHI and State
        positions = {}
        for (sym, account_type), qty in final_positions.items():
            if qty > 0 and sym in historical_prices.columns:
                latest_price = float(historical_prices[sym].iloc[-1]) if pd.notna(historical_prices[sym].iloc[-1]) else 0.0
                # Use a string key like "AAPL_Taxable" for the positions dictionary
                pos_key = f"{sym}_{account_type}"
                positions[pos_key] = AssetPosition(
                    symbol=sym, 
                    account_type=account_type,
                    total_quantity=qty, 
                    cost_basis=total_costs.get((sym, account_type), 0.0),
                    current_price=latest_price,
                    market_value=qty * latest_price
                )
        current_prices = {
            sym: float(historical_prices[sym].iloc[-1])
            for sym in historical_prices.columns
            if pd.notna(historical_prices[sym].iloc[-1])
        }
        hhi = calculate_hhi(positions, current_prices)

        # Calculate total unrealized gains across all positions
        total_unrealized_gain = sum(
            max(0.0, pos.market_value - pos.cost_basis)
            for pos in positions.values()
        )
        
        # Calculate Asset-Level Metrics (Alpha, Beta)
        asset_metrics = {}
        if benchmark_series is not None:
            import quantstats as qs
            active_symbols = {
                sym
                for (sym, _account_type), qty in final_positions.items()
                if qty > 0
            }
            for sym in active_symbols:
                if sym in historical_prices.columns and sym != benchmark_ticker:
                    asset_rets = historical_prices[sym].pct_change().dropna()
                    # Align indices to avoid length mismatches
                    aligned_asset, aligned_bench = asset_rets.align(benchmark_series, join='inner')
                    if len(aligned_asset) > 10:
                        greeks = qs.stats.greeks(aligned_asset, aligned_bench)
                        asset_metrics[sym] = {
                            "alpha": float(greeks.get("alpha", 0.0) * 100) if greeks.get("alpha") is not None else 0.0,
                            "beta": float(greeks.get("beta", 1.0)) if greeks.get("beta") is not None else 1.0
                        }

        # Calculate MWR via IRR
        mwr = 0.0
        try:
            import scipy.optimize as optimize
            # Get cash flows from transactions. 'amount' is negative for buys (outflow), positive for sells (inflow).
            # We want IRR: sum( CF_t / (1+r)^(t/365) ) = 0
            # Final portfolio value is a positive inflow at the end.
            cf_data = []
            start_date_obj = start_date
            for idx, row in df_txns.iterrows():
                t_days = (row['date'] - start_date_obj).days
                action = str(row['action']).lower()
                amount = 0.0
                if is_buy_action(action) and is_market_symbol(row['symbol']):
                    amount = -abs(float(row['amount']))
                elif is_transfer_action(action):
                    amount = float(row['amount'])
                if amount != 0.0:
                    cf_data.append((t_days, amount))
                
            # Add final value as an inflow on the last day
            if not portfolio_series.empty:
                end_date_obj = portfolio_series.index[-1].date()
                end_t_days = (end_date_obj - start_date_obj).days
                cf_data.append((end_t_days, float(portfolio_series.iloc[-1])))
                
            def xnpv(rate, cashflows):
                return sum([cf / (1 + rate)**(t/365.0) for t, cf in cashflows])
                
            mwr = optimize.newton(lambda r: xnpv(r, cf_data), 0.0)
        except Exception as e:
            print(f"Error calculating MWR: {e}")
            mwr = metrics.get('cagr', 0.0)

        return PortfolioState(
            positions=positions,
            asset_metrics=asset_metrics,
            total_value=portfolio_series.iloc[-1] if not portfolio_series.empty else 0.0,
            history_series=portfolio_series,
            history_series_no_drip=portfolio_series_no_drip,
            returns_series=returns_series,
            benchmark_returns_series=benchmark_series,
            cash_flow_series=cash_flow_series,
            dividend_income_series=dividend_income_series,
            cash_balance_series=cash_balance_series,
            cash_balance=float(cash_balance_series.iloc[-1]) if cash_balance_series is not None and not cash_balance_series.empty else 0.0,
            hhi=hhi,
            beta=metrics.get('beta'),
            cagr=metrics.get('cagr'),
            mwr=mwr,
            twr=metrics.get('cagr'),
            total_unrealized_gain=total_unrealized_gain,
            sharpe_ratio=metrics.get('sharpe'),
            max_drawdown=metrics.get('max_drawdown'),
            benchmark_cagr=benchmark_cagr,
            benchmark_history_series=benchmark_history
        )
