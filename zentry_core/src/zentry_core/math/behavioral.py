from typing import Dict
from zentry_core.models.portfolio import AssetPosition

def calculate_hhi(positions: Dict[str, AssetPosition], current_prices: Dict[str, float]) -> float:
    """
    Calculates the Herfindahl-Hirschman Index (HHI) for portfolio concentration.
    A score approaching 10,000 indicates extreme concentration (single asset).
    A score approaching 0 indicates extreme diversification.
    """
    total_value = sum(pos.total_quantity * current_prices.get(pos.symbol, 0.0) for pos in positions.values())
    
    if total_value == 0:
        return 0.0
        
    hhi = 0.0
    for pos in positions.values():
        position_value = pos.total_quantity * current_prices.get(pos.symbol, 0.0)
        market_share = (position_value / total_value) * 100
        hhi += (market_share ** 2)
        
    return hhi
