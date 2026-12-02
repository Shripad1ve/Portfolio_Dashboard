"""Backup dashboard in matplotlib (use if you can't run Power BI, which is Windows-only).
Run after build_db.py:  python static_dashboard.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
daily = pd.read_csv(OUT / "portfolio_daily.csv", parse_dates=["date"]).set_index("date")
pos = pd.read_csv(OUT / "position_daily.csv", parse_dates=["date"])
last = pos[pos.date == pos.date.max()]

fig, ax = plt.subplots(2, 2, figsize=(14, 9))
daily[["portfolio_value", "cumulative_invested"]].plot(ax=ax[0, 0], title="Portfolio value vs money invested")
sector = last.groupby("sector").market_value.sum().sort_values()
sector.plot.barh(ax=ax[0, 1], title="Sector exposure (latest)")
eq = (1 + daily.daily_return.fillna(0)).cumprod()
(eq - 1).plot(ax=ax[1, 0], title="Cumulative return (flow-adjusted)")
(eq / eq.cummax() - 1).plot(ax=ax[1, 1], title="Drawdown", color="firebrick")
plt.tight_layout()
plt.savefig(OUT / "static_dashboard.png", dpi=130)
print("saved", OUT / "static_dashboard.png")
