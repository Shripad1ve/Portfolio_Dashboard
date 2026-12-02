"""Load CSVs into SQLite, create views, export tidy CSVs for Power BI, and
compute Sharpe / volatility / cumulative return in pandas as an independent check on the DAX.
Run:  python generate_data.py  then  python build_db.py
"""
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE / "outputs"
OUT.mkdir(exist_ok=True)
DB = HERE / "portfolio.db"
RISK_FREE = 0.065      # assumption: ~India 10Y G-sec yield. Update to the current figure.

if DB.exists():
    DB.unlink()
con = sqlite3.connect(DB)
con.create_function("LN", 1, lambda x: math.log(x) if x and x > 0 else None)   # in case the build lacks math fns
con.create_function("EXP", 1, lambda x: math.exp(x) if x is not None else None)

con.executescript((HERE / "sql" / "schema.sql").read_text())
pd.read_csv(DATA / "dim_stock.csv").to_sql("dim_stock", con, if_exists="append", index=False)
pd.read_csv(DATA / "fact_prices.csv").to_sql("fact_prices", con, if_exists="append", index=False)
pd.read_csv(DATA / "fact_transactions.csv").to_sql("fact_transactions", con, if_exists="append", index=False)

# ---- export for Power BI ----
daily = pd.read_sql("SELECT * FROM v_portfolio_daily", con, parse_dates=["date"])
pos = pd.read_sql("SELECT * FROM v_position_daily", con, parse_dates=["date"])
daily.to_csv(OUT / "portfolio_daily.csv", index=False)
pos.to_csv(OUT / "position_daily.csv", index=False)

# ---- independent pandas check of the metrics ----
r = daily["daily_return"].dropna()
vol = r.std() * np.sqrt(252)
sharpe = (r.mean() - RISK_FREE / 252) / r.std() * np.sqrt(252)
cum = (1 + r).prod() - 1
equity = (1 + r).cumprod()
mdd = (equity / equity.cummax() - 1).min()
summary = pd.Series(
    {"Cumulative return": cum, "Annualised volatility": vol, "Sharpe ratio": sharpe, "Max drawdown": mdd,
     "Final value": daily.portfolio_value.iloc[-1], "Total invested": daily.cumulative_invested.iloc[-1]}
)
print(summary.round(4).to_string())
summary.to_csv(OUT / "metrics_check.csv", header=["value"])

# ---- run the practice queries to prove they work ----
for i, q in enumerate((HERE / "sql" / "queries.sql").read_text().split(";\n"), 1):
    q = "\n".join(l for l in q.splitlines() if not l.strip().startswith("--")).strip()
    if q:
        n = len(pd.read_sql(q, con))
        print(f"query {i}: {n} rows OK")
con.close()
print("Built", DB)
