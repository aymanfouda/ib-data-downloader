# IB Historical Data Downloader

Free tool by [Ayman Fouda](https://aymanfouda.com) — a simple desktop app that
downloads historical OHLCV price data from your **Interactive Brokers** account
into clean CSV files, ready for backtesting, Excel, or any analysis tool.

**[⬇ Download the latest release (ZIP)](https://github.com/aymanfouda/ib-data-downloader/releases/latest/download/ib-data-downloader.zip)**

| | |
|---|---|
| Instruments | US & international **stocks**, **forex** pairs, **indices** (SPX, NDX, DJI, DAX…) |
| Bar sizes | 1 min · 5 mins · 15 mins · 30 mins · 1 hour · 4 hours · 1 day |
| Data types | TRADES, MIDPOINT, BID, ASK |
| Sessions | Regular Trading Hours or extended hours |
| Output | CSV: `Date, Open, High, Low, Close, Volume` |

The tool chunks long downloads automatically (IB limits intraday requests),
retries failed chunks, paces requests to respect IB's rate limits, and
deduplicates/sorts the final CSV.

> **Safety:** this tool only *reads* market data. It never places, modifies or
> cancels orders. You can — and should — run it with IB's **Read-Only API**
> setting enabled (see below).

## Requirements

- An Interactive Brokers account (a free **paper trading** account is enough)
- [TWS](https://www.interactivebrokers.com/en/trading/tws.php) or IB Gateway
  installed and running on the same computer
- Python 3.10 or newer with two packages (keep the version number,
  version 3 of `ib_async` works differently):

```bash
pip install ib_async==1.0.3 pandas
```

## ⚙️ One-time TWS / IB Gateway configuration (required)

The IB API is **disabled by default** — the tool cannot connect until you do
this once:

1. Start **TWS** (or IB Gateway) and log in.
   *Tip: use your **paper trading** login while trying the tool out.*
2. In TWS go to **File → Global Configuration… → API → Settings**
   (in IB Gateway: **Configure → Settings → API → Settings**).
3. Check ✅ **Enable ActiveX and Socket Clients**.
4. Check ✅ **Read-Only API** — strongly recommended. The tool never trades,
   and this setting makes it *impossible* for any API app to place orders.
5. Note the **Socket port** — it must match the port you pick in the tool:
   | Application | Mode | Port |
   |---|---|---|
   | TWS | Paper trading | **7497** |
   | TWS | Live | 7496 |
   | IB Gateway | Paper trading | **4002** |
   | IB Gateway | Live | 4001 |
6. Leave ✅ **Allow connections from localhost only** checked (the tool runs
   on the same machine — no reason to expose the API to your network).
7. *Optional:* add `127.0.0.1` to **Trusted IPs** so TWS stops asking
   "Accept incoming connection?" every time.
8. Click **OK**. If TWS still shows a popup on first connect, click **Accept**.

### Precautions & good-to-knows

- **Prefer the paper account + port 7497** until you're comfortable — same
  data, zero risk.
- **Market data subscriptions:** forex and many indices work without paid
  subscriptions, but some instruments (and real-time US stock data) require a
  data subscription on your IB account. If you get "no data returned",
  that's the usual cause.
- **One login at a time:** logging into TWS logs you out of the mobile app /
  other TWS sessions using the same username.
- **Pacing limits:** IB throttles heavy historical requests. The tool already
  paces itself (small chunks, 1 s between requests, automatic retries) — just
  let it run.
- **Client ID** must be unique per connected API app. The tool picks a random
  one (600–900); only change it if it collides with another running app.

## Using the tool

```bash
python ib_data_downloader.py
```

1. Pick the **port** matching your TWS/Gateway setup (see table above).
2. Choose instrument **Type** — Stock, Forex, or Index. The exchange,
   currency and data type auto-fill with sensible defaults:
   - **Stock** — `SMART` exchange works for most US stocks (AAPL, TSLA, MSFT…)
   - **Forex** — enter the pair as one word: `EURUSD`, `GBPJPY`…
     (forex has no TRADES data — the tool defaults to MIDPOINT)
   - **Index** — exchange matters: SPX/VIX → `CBOE`, NDX → `NASDAQ`,
     DJI → `CME`, DAX → `EUREX` (currency `EUR`)
3. Pick bar size, trading hours, how many **days** of history, and an
   optional end date (empty = up to now).
4. **Download Data** — the CSV lands in the save folder as
   `SYMBOL_barsize_RTH.csv`.

## Looking for data *without* an IB account?

Try my free **[Dukascopy Data Downloader](https://github.com/aymanfouda/dukascopy-data-downloader)** —
no account or API keys needed.

## Need a custom trading bot, indicator, or backtest?

- 🌐 [aymanfouda.com](https://aymanfouda.com)
- 💼 [fiverr.com/ayman_fouda](https://fiverr.com/ayman_fouda) — ★4.9, 120+ reviews
- ✉️ contact@aymanfouda.com
