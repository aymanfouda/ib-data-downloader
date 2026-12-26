=====================================================================
 IB HISTORICAL DATA DOWNLOADER
 Free tool by Ayman Fouda - aymanfouda.com
=====================================================================

A simple desktop app that downloads historical OHLCV price data from
your Interactive Brokers account into clean CSV files, ready for
backtesting, Excel, or any analysis tool.

  - Instruments : stocks, forex pairs, indices (SPX, NDX, DJI, DAX...)
  - Bar sizes   : 1 min, 5 mins, 15 mins, 30 mins, 1 hour, 4 hours, 1 day
  - Data types  : TRADES, MIDPOINT, BID, ASK
  - Sessions    : Regular Trading Hours or extended hours
  - Output CSV  : Date, Open, High, Low, Close, Volume

SAFETY: this tool only READS market data. It never places, modifies
or cancels orders. Run it with IB's "Read-Only API" setting enabled
(step 4 below) and it is impossible for it to touch your account.


---------------------------------------------------------------------
 1. REQUIREMENTS
---------------------------------------------------------------------

  - An Interactive Brokers account (a free PAPER account is enough)
  - TWS or IB Gateway installed and running on this computer
  - Python 3.10 or newer, then install two packages (keep the version
    number, version 3 of ib_async works differently):

        pip install ib_async==1.0.3 pandas


---------------------------------------------------------------------
 2. ONE-TIME TWS / IB GATEWAY CONFIGURATION  (REQUIRED)
---------------------------------------------------------------------

The IB API is DISABLED by default - the tool cannot connect until
you do this once:

  1. Start TWS (or IB Gateway) and log in.
     TIP: use your PAPER TRADING login while trying the tool out.

  2. In TWS:        File -> Global Configuration... -> API -> Settings
     In IB Gateway: Configure -> Settings -> API -> Settings

  3. CHECK "Enable ActiveX and Socket Clients"

  4. CHECK "Read-Only API"  (strongly recommended - the tool never
     trades, and this makes it impossible for ANY api app to place
     orders)

  5. Note the "Socket port" - it must match the port in the tool:

        TWS        paper trading .... 7497   <- default in the tool
        TWS        live ............. 7496
        IB Gateway paper trading .... 4002
        IB Gateway live ............. 4001

  6. LEAVE CHECKED "Allow connections from localhost only"
     (the tool runs on the same machine - no reason to expose the
     API to your network)

  7. OPTIONAL: add 127.0.0.1 to "Trusted IPs" so TWS stops asking
     "Accept incoming connection?" every time.

  8. Click OK. If TWS shows a popup on the first connection attempt,
     click "Accept".

PRECAUTIONS AND GOOD-TO-KNOWS

  - Prefer the paper account + port 7497 until you are comfortable.
    Same data, zero risk.
  - Market data subscriptions: forex and many indices work without
    paid subscriptions, but some instruments (and real-time US stock
    data) require a data subscription on your IB account. If you get
    "no data returned", that is the usual cause.
  - One login at a time: logging into TWS logs you out of the mobile
    app / other sessions using the same username.
  - Pacing limits: IB throttles heavy historical requests. The tool
    already paces itself (small chunks, 1 second between requests,
    automatic retries) - just let it run.
  - Client ID must be unique per connected API app. The tool picks a
    random one (600-900); only change it if it collides with another
    running app.


---------------------------------------------------------------------
 3. USING THE TOOL
---------------------------------------------------------------------

        python ib_data_downloader.py

  1. Pick the PORT matching your TWS/Gateway setup (table above).
  2. Choose instrument TYPE - Stock, Forex or Index. Exchange,
     currency and data type auto-fill with sensible defaults:
       Stock : SMART exchange works for most US stocks (AAPL, TSLA..)
       Forex : enter the pair as one word: EURUSD, GBPJPY...
               (forex has no TRADES data - defaults to MIDPOINT)
       Index : exchange matters - SPX/VIX: CBOE, NDX: NASDAQ,
               DJI: CME, DAX: EUREX (currency EUR)
  3. Pick bar size, trading hours, how many DAYS of history, and an
     optional end date (empty = up to now).
  4. Click "Download Data" - the CSV lands in the save folder as
     SYMBOL_barsize_RTH.csv


---------------------------------------------------------------------
 4. NO IB ACCOUNT?
---------------------------------------------------------------------

Try my free Dukascopy Data Downloader - no account or API keys
needed:

    https://github.com/aymanfouda/dukascopy-data-downloader


---------------------------------------------------------------------
 NEED A CUSTOM TRADING BOT, INDICATOR, OR BACKTEST?
---------------------------------------------------------------------

    Website : https://aymanfouda.com
    Fiverr  : https://fiverr.com/ayman_fouda   (4.9 stars, 120+ reviews)
    Email   : contact@aymanfouda.com

This tool is free to use and share for personal and commercial
purposes. Provided "as is", without warranty of any kind.
=====================================================================
