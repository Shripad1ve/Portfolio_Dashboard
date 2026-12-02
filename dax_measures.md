# DAX Measures for the Power BI Dashboard

Import `outputs/portfolio_daily.csv`, `outputs/position_daily.csv`, `data/dim_stock.csv`.
Table names below assume you keep the file names (`portfolio_daily`, `position_daily`).

> I could not run Power BI in my environment, so these DAX formulas are untested there.
> Check them against `outputs/metrics_check.csv` (computed in pandas). If a number differs, the DAX is wrong, not the file.

## Helper
```DAX
Risk Free Rate = 0.065   -- annual, assumption: roughly the India 10Y G-sec yield; update it
Trading Days = 252
```

## Headline cards
```DAX
Portfolio Value =
CALCULATE (
    SUM ( portfolio_daily[portfolio_value] ),
    FILTER ( ALL ( portfolio_daily[date] ), portfolio_daily[date] = MAX ( portfolio_daily[date] ) )
)

Total Invested =
CALCULATE (
    SUM ( portfolio_daily[cumulative_invested] ),
    FILTER ( ALL ( portfolio_daily[date] ), portfolio_daily[date] = MAX ( portfolio_daily[date] ) )
)

Total P&L = [Portfolio Value] - [Total Invested]

P&L % = DIVIDE ( [Total P&L], [Total Invested] )
```

## Return and risk (the "Sharpe, volatility, cumulative returns" bullet)
```DAX
Cumulative Return =                       -- time-weighted: chains daily returns, ignores deposit timing
EXP ( SUMX ( portfolio_daily, LN ( 1 + portfolio_daily[daily_return] ) ) ) - 1

Daily Volatility = STDEV.S ( portfolio_daily[daily_return] )

Annualised Volatility = [Daily Volatility] * SQRT ( [Trading Days] )

Sharpe Ratio =
DIVIDE (
    AVERAGE ( portfolio_daily[daily_return] ) - [Risk Free Rate] / [Trading Days],
    [Daily Volatility]
) * SQRT ( [Trading Days] )
```
(The first row has a blank return; `1 + BLANK()` evaluates to 1 and `LN(1)=0`, so it is safely ignored.)

## Drawdown
```DAX
Equity Index =
EXP (
    SUMX (
        FILTER ( ALL ( portfolio_daily ), portfolio_daily[date] <= MAX ( portfolio_daily[date] ) ),
        LN ( 1 + portfolio_daily[daily_return] )
    )
)

Running Peak =
MAXX (
    FILTER ( ALL ( portfolio_daily[date] ), portfolio_daily[date] <= MAX ( portfolio_daily[date] ) ),
    [Equity Index]
)

Drawdown = DIVIDE ( [Equity Index], [Running Peak] ) - 1

Max Drawdown = MINX ( VALUES ( portfolio_daily[date] ), [Drawdown] )
```

## Sector exposure
```DAX
Latest Market Value =
CALCULATE (
    SUM ( position_daily[market_value] ),
    FILTER ( ALL ( position_daily[date] ), position_daily[date] = MAX ( position_daily[date] ) )
)

Sector Weight % =
DIVIDE ( [Latest Market Value], CALCULATE ( [Latest Market Value], ALL ( position_daily[sector] ) ) )
```

## Concepts to explain out loud
* **Measure vs calculated column:** measures are computed at query time and react to slicers; columns are stored per row.
* **Filter context / `CALCULATE` / `ALL`:** `ALL` removes filters, so `MAX(date)` can mean "latest date in the whole table", not "the date in this chart row".
* **Why the SQL view subtracts `flow_today`:** if you buy shares today, portfolio value jumps, but that is not performance. We remove new money before computing the return.
