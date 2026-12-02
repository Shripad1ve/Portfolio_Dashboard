-- SQLite schema + analytic views.  Works unchanged in MySQL 8 apart from date types.
DROP VIEW  IF EXISTS v_portfolio_daily;
DROP VIEW  IF EXISTS v_position_daily;
DROP VIEW  IF EXISTS v_signed_txn;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_prices;
DROP TABLE IF EXISTS dim_stock;

CREATE TABLE dim_stock (
    ticker  TEXT PRIMARY KEY,
    company TEXT NOT NULL,
    sector  TEXT NOT NULL
);

CREATE TABLE fact_prices (
    date   TEXT NOT NULL,
    ticker TEXT NOT NULL REFERENCES dim_stock(ticker),
    close  REAL NOT NULL,
    PRIMARY KEY (date, ticker)
);

CREATE TABLE fact_transactions (
    txn_id   INTEGER PRIMARY KEY,
    date     TEXT NOT NULL,
    ticker   TEXT NOT NULL REFERENCES dim_stock(ticker),
    txn_type TEXT NOT NULL CHECK (txn_type IN ('BUY','SELL')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    price    REAL NOT NULL
);

CREATE INDEX idx_txn_ticker_date ON fact_transactions(ticker, date);

-- BUY = +qty / cash out ; SELL = -qty / cash in
CREATE VIEW v_signed_txn AS
SELECT date, ticker,
       CASE txn_type WHEN 'BUY' THEN quantity ELSE -quantity END          AS signed_qty,
       CASE txn_type WHEN 'BUY' THEN quantity * price ELSE -quantity * price END AS net_cash_invested
FROM fact_transactions;

-- Shares held and market value of every stock on every trading day
CREATE VIEW v_position_daily AS
SELECT p.date, p.ticker, s.sector, p.close,
       COALESCE((SELECT SUM(t.signed_qty) FROM v_signed_txn t
                 WHERE t.ticker = p.ticker AND t.date <= p.date), 0)              AS qty,
       COALESCE((SELECT SUM(t.signed_qty) FROM v_signed_txn t
                 WHERE t.ticker = p.ticker AND t.date <= p.date), 0) * p.close    AS market_value
FROM fact_prices p JOIN dim_stock s USING (ticker);

-- Whole-portfolio value, money put in, and flow-adjusted daily return
CREATE VIEW v_portfolio_daily AS
WITH daily AS (
    SELECT d.date,
           SUM(d.market_value) AS portfolio_value,
           COALESCE((SELECT SUM(net_cash_invested) FROM v_signed_txn t WHERE t.date = d.date), 0) AS flow_today,
           COALESCE((SELECT SUM(net_cash_invested) FROM v_signed_txn t WHERE t.date <= d.date), 0) AS cumulative_invested
    FROM v_position_daily d
    GROUP BY d.date
)
SELECT date, portfolio_value, flow_today, cumulative_invested,
       -- return excluding the effect of fresh money going in that day
       (portfolio_value - flow_today) * 1.0 / LAG(portfolio_value) OVER (ORDER BY date) - 1 AS daily_return
FROM daily;
