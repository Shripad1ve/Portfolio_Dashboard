# Building the Power BI Dashboard (about 90 minutes)

## 0. Tools
* **Power BI Desktop**: free, **Windows only** (Microsoft Store or microsoft.com/power-bi). No Windows? Use **Looker Studio** (browser, free) or **Metabase / Apache Superset** (free, open source), or keep the Python `static_dashboard.py` image. The SQL and the metric logic are the real content.
* Publishing to the Power BI cloud service needs a work/school account, so keep the `.pbix` file and screenshots for the interview rather than relying on a live link.

## 1. Generate the data
```
cd project2_portfolio_dashboard
python generate_data.py      # creates data/*.csv
python build_db.py           # creates portfolio.db, outputs/*.csv, prints metric check
```

## 2. Load
Home -> Get data -> Text/CSV. Load: `outputs/portfolio_daily.csv`, `outputs/position_daily.csv`, `data/dim_stock.csv`.
In Power Query check that `date` is type **Date** and money/return columns are **Decimal**.

## 3. Model
Model view -> `position_daily[ticker]` to `dim_stock[ticker]` (many-to-one). Optionally add a Date table
(`Date = CALENDAR ( MIN ( portfolio_daily[date] ), MAX ( portfolio_daily[date] ) )`) and relate it to both fact tables.

## 4. Measures
Copy everything from `dax_measures.md` (right-click the table -> New measure).

## 5. Pages and visuals
| Page | Visuals |
|---|---|
| Overview | 4 KPI cards (Portfolio Value, Total P&L, Cumulative Return, Sharpe); line chart `portfolio_value` and `cumulative_invested` by date |
| Allocation | Donut or bar of `Sector Weight %` by sector; table of ticker, qty, market value |
| Risk | Line chart `Drawdown` by date; cards for Annualised Volatility and Max Drawdown |
| Slicers | Date range, sector |

## 6. Validate (do not skip)
Compare card values with `outputs/metrics_check.csv`. Take screenshots into `outputs/` for your GitHub README.

## 7. Automation bullet (be truthful)
The "automated reporting workflow" is: `generate_data.py -> build_db.py -> refresh Power BI`. In Power BI, point the data source at the CSV folder and press **Refresh**. You can wrap the two Python commands in a `refresh.bat` file to make it one click.
