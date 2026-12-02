"""Create dummy-but-realistic portfolio data: stocks, daily prices, buy/sell transactions.
Run:  python generate_data.py
If you prefer real prices, replace the price block with yfinance downloads (see README).
"""
import numpy as np
import pandas as pd
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
DATA.mkdir(exist_ok=True)
rng = np.random.default_rng(7)

stocks = pd.DataFrame(
    [
        ("RELIANCE", "Reliance Industries", "Energy"),
        ("TCS", "Tata Consultancy Services", "IT"),
        ("INFY", "Infosys", "IT"),
        ("HDFCBANK", "HDFC Bank", "Financials"),
        ("ICICIBANK", "ICICI Bank", "Financials"),
        ("ITC", "ITC Ltd", "FMCG"),
        ("HINDUNILVR", "Hindustan Unilever", "FMCG"),
        ("SUNPHARMA", "Sun Pharma", "Healthcare"),
        ("MARUTI", "Maruti Suzuki", "Auto"),
        ("LT", "Larsen & Toubro", "Industrials"),
    ],
    columns=["ticker", "company", "sector"],
)

dates = pd.bdate_range("2023-01-02", "2024-12-31")
start_px = dict(zip(stocks.ticker, [2400, 3300, 1450, 1600, 900, 380, 2500, 1000, 8500, 2300]))

# correlated returns: one market factor + stock-specific noise
market = rng.normal(0.0004, 0.008, len(dates))
rows = []
for t in stocks.ticker:
    beta = rng.uniform(0.7, 1.3)
    r = beta * market + rng.normal(0.0002, 0.011, len(dates))
    px = start_px[t] * np.exp(np.cumsum(r))
    rows.append(pd.DataFrame({"date": dates, "ticker": t, "close": px.round(2)}))
prices = pd.concat(rows, ignore_index=True)

# transactions: initial buys, then monthly SIP-style buys and a few sells
txn = []
tid = 1
price_lookup = prices.set_index(["date", "ticker"])["close"]
month_starts = pd.Series(dates).groupby(pd.Series(dates).dt.to_period("M")).first().tolist()
for i, d in enumerate(month_starts):
    for t in stocks.ticker:
        if i == 0 or rng.random() < 0.35:                       # initial buy, then occasional buys
            qty = int(rng.integers(5, 40) if i == 0 else rng.integers(2, 15))
            txn.append((tid, d, t, "BUY", qty, price_lookup[(d, t)])); tid += 1
        elif i > 6 and rng.random() < 0.05:                      # rare partial sell
            qty = int(rng.integers(1, 5))
            txn.append((tid, d, t, "SELL", qty, price_lookup[(d, t)])); tid += 1
transactions = pd.DataFrame(txn, columns=["txn_id", "date", "ticker", "txn_type", "quantity", "price"])

stocks.to_csv(DATA / "dim_stock.csv", index=False)
prices.to_csv(DATA / "fact_prices.csv", index=False)
transactions.to_csv(DATA / "fact_transactions.csv", index=False)
print(f"stocks={len(stocks)}  price rows={len(prices)}  transactions={len(transactions)}")
