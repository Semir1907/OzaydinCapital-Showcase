# Synthetic data set

Every value in this folder is **fictitious**. It was produced by `demo/ozc_demo/synthetic.py` with a fixed seed: prices
follow a correlated random walk (an equity factor and a rates factor), FX rates and benchmark levels follow their own
random walks, and the ledger is constructed so that cash never goes negative. Instrument and series identifiers start
with `SYN-` and do not refer to real securities, indices or accounts.

| File | Columns | Content |
| --- | --- | --- |
| `instruments.csv` | instrument_id, name, asset_class, currency, region, calendar | 7 instruments; `calendar` is `business` (Mon-Fri, with holidays) or `24x7` |
| `accounts.csv` | account_id, name | 2 accounts |
| `prices.csv` | date, instrument_id, close | Daily closes in the instrument currency for 2025 |
| `fx_rates.csv` | date, base, quote, rate | EUR/USD and USD/TRY business-day fixings; `quote = base × rate`. EUR/TRY is derived by triangulation |
| `benchmark_levels.csv` | date, series_id, level | Synthetic equity and bond index levels |
| `risk_free.csv` | date, annual_rate | Synthetic EUR short-term rate (decimal, e.g. 0.029 = 2.9%) |
| `transactions.csv` | date, account_id, type, instrument_id, quantity, price, currency, amount, fee, counter_currency, counter_amount, counter_account, note | 30 ledger events |

Transaction types: `DEPOSIT`, `WITHDRAWAL` (external flows), `TRANSFER` (between accounts; `counter_account` is the
receiver), `FX` (sell `amount` of `currency`, receive `counter_amount` of `counter_currency`), `BUY`, `SELL`
(`fee` in the trade currency), `DIVIDEND`, `FEE`.
