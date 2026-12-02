-- Practice queries (also great interview talking points)

-- 1. Latest sector exposure
SELECT sector, ROUND(SUM(market_value), 0) AS value,
       ROUND(100.0 * SUM(market_value) / SUM(SUM(market_value)) OVER (), 1) AS pct_of_portfolio
FROM v_position_daily
WHERE date = (SELECT MAX(date) FROM fact_prices)
GROUP BY sector ORDER BY value DESC;

-- 2. Average cost per share and unrealised P&L per stock (simple average-cost method on BUYs)
WITH cost AS (
    SELECT ticker, SUM(quantity * price) * 1.0 / SUM(quantity) AS avg_cost
    FROM fact_transactions WHERE txn_type = 'BUY' GROUP BY ticker
), latest AS (
    SELECT * FROM v_position_daily WHERE date = (SELECT MAX(date) FROM fact_prices)
)
SELECT l.ticker, l.qty, ROUND(c.avg_cost, 2) AS avg_cost, l.close,
       ROUND((l.close - c.avg_cost) * l.qty, 0) AS unrealised_pnl,
       ROUND(100.0 * (l.close / c.avg_cost - 1), 1) AS pnl_pct
FROM latest l JOIN cost c USING (ticker) ORDER BY unrealised_pnl DESC;

-- 3. Monthly portfolio return (compounding daily returns)
SELECT substr(date, 1, 7) AS month,
       ROUND(100 * (EXP(SUM(LN(1 + daily_return))) - 1), 2) AS monthly_return_pct
FROM v_portfolio_daily WHERE daily_return IS NOT NULL
GROUP BY month ORDER BY month;
-- (EXP/LN need SQLite built with math functions; build_db.py registers them if missing.)

-- 4. Running peak and drawdown
SELECT date, portfolio_value,
       MAX(portfolio_value) OVER (ORDER BY date) AS running_peak,
       ROUND(100.0 * (portfolio_value / MAX(portfolio_value) OVER (ORDER BY date) - 1), 2) AS drawdown_pct
FROM v_portfolio_daily;

-- 5. Top 3 holdings by value per sector (window function RANK)
SELECT * FROM (
    SELECT sector, ticker, ROUND(market_value, 0) AS value,
           RANK() OVER (PARTITION BY sector ORDER BY market_value DESC) AS rnk
    FROM v_position_daily WHERE date = (SELECT MAX(date) FROM fact_prices)
) WHERE rnk <= 3;
