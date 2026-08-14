from pydantic import BaseModel, Field
from typing import Dict, Optional, Any
from zentry_core.models.transaction import NormalizedTransaction

class AssetPosition(BaseModel):
    """
    Represents the current holding state of a specific asset at a point in time.
    """
    symbol: str = Field(..., description="The ticker symbol")
    account_type: str = Field(default="Taxable", description="The account type where this asset is held (e.g. Taxable, IRA)")
    total_quantity: float = Field(..., description="Total accumulated quantity held")
    cost_basis: float = Field(..., description="The calculated cost basis for the position")
    current_price: float = Field(default=0.0, description="The latest price of the asset")
    market_value: float = Field(default=0.0, description="The current market value of the position")
    
    class Config:
        frozen = True

class PortfolioState(BaseModel):
    """
    Represents the aggregate state of the entire portfolio at a specific point in time.
    """
    positions: Dict[str, AssetPosition] = Field(
        default_factory=dict, 
        description="Map of symbols to their current positions"
    )
    asset_metrics: Dict[str, Dict[str, float]] = Field(
        default_factory=dict,
        description="Map of symbols to their individual metrics (e.g. alpha, beta)"
    )
    cash_balance: float = Field(default=0.0, description="The current cash balance of the portfolio")
    total_value: float = Field(default=0.0, description="Total dollar value of the portfolio")
    history_series: Optional[Any] = Field(default=None, description="The Pandas Series/DataFrame representing the historical value over time")
    history_series_no_drip: Optional[Any] = Field(default=None, description="Historical value over time, without dividend reinvestment")
    returns_series: Optional[Any] = Field(default=None, description="Cash-flow-adjusted portfolio returns")
    benchmark_returns_series: Optional[Any] = Field(default=None, description="Cash-flow-adjusted benchmark returns")
    cash_flow_series: Optional[Any] = Field(default=None, description="External cash flows into or out of the portfolio")
    dividend_income_series: Optional[Any] = Field(default=None, description="Dividend income received over time")
    cash_balance_series: Optional[Any] = Field(default=None, description="Internal portfolio cash balance over time")
    hhi: Optional[float] = Field(default=None, description="Herfindahl-Hirschman concentration score")
    beta: Optional[float] = Field(default=None, description="Beta (Market Sensitivity)")
    cagr: Optional[float] = Field(default=None, description="Compound Annual Growth Rate")
    mwr: Optional[float] = Field(default=None, description="Money-Weighted Return (IRR)")
    twr: Optional[float] = Field(default=None, description="Time-Weighted Return")
    total_unrealized_gain: float = Field(default=0.0, description="Total unrealized capital gains in the portfolio")
    sharpe_ratio: Optional[float] = Field(default=None, description="Sharpe Ratio")
    max_drawdown: Optional[float] = Field(default=None, description="Maximum Drawdown")
    benchmark_cagr: Optional[float] = Field(default=None, description="Compound Annual Growth Rate of Benchmark")
    benchmark_history_series: Optional[Any] = Field(default=None, description="The Pandas Series/DataFrame representing the benchmark value over time")
    
    class Config:
        frozen = True
