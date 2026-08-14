import pandas as pd
import quantstats as qs

def calculate_cash_flow_adjusted_returns(value_series: pd.Series, cash_flows: pd.Series) -> pd.Series:
    """
    Calculates daily time-weighted returns from an account value series and external cash flows.

    cash_flows is positive for money entering the portfolio and negative for money leaving.
    """
    if value_series is None or value_series.empty:
        return pd.Series(dtype=float)

    aligned_cash_flows = cash_flows.reindex(value_series.index).fillna(0.0)
    previous_value = value_series.shift(1).fillna(0.0)
    investable_base = previous_value + aligned_cash_flows
    returns = (value_series - investable_base) / investable_base.replace(0.0, float("nan"))
    return returns.fillna(0.0)

def calculate_tearsheet_metrics(portfolio_returns: pd.Series, benchmark_returns: pd.Series = None, periods: int = 252) -> dict:
    """
    Leverages QuantStats to calculate core financial metrics without reinventing the wheel.
    Requires a pandas Series of daily portfolio returns.
    """
    metrics = {
        "cagr": qs.stats.cagr(portfolio_returns, periods=periods),
        "sharpe": qs.stats.sharpe(portfolio_returns, periods=periods),
        "sortino": qs.stats.sortino(portfolio_returns, periods=periods),
        "max_drawdown": qs.stats.max_drawdown(portfolio_returns),
        "volatility": qs.stats.volatility(portfolio_returns, periods=periods)
    }
    
    if benchmark_returns is not None:
        greeks = qs.stats.greeks(portfolio_returns, benchmark_returns, periods=periods)
        metrics["alpha"] = greeks.get('alpha')
        metrics["beta"] = greeks.get('beta')
        metrics["information_ratio"] = qs.stats.information_ratio(portfolio_returns, benchmark_returns)
        
    return metrics
