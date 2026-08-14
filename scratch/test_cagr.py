import pandas as pd
import pyarrow as pa
from zentry_core.orchestrator import ZentryOrchestrator
from zentry_market_data.interfaces import MarketDataProvider

# Just import the orchestrator and run it on mock_persona_1_fire.csv
orchestrator = ZentryOrchestrator()
csv_path = "/Users/vvictor/Personal/Projects/AI Projects/zentry/data/mock/mock_persona_1_fire.csv"
import pyarrow.csv as pv
table = pv.read_csv(csv_path)

state = orchestrator.process_portfolio(table, benchmark_ticker="SPY")
print("CAGR:", getattr(state, "cagr", 0))
print("MWR:", getattr(state, "mwr", 0))

