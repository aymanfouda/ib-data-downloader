"""
IB Historical Data Downloader — free tool by Ayman Fouda (aymanfouda.com)

Download historical OHLCV bars from Interactive Brokers into clean CSV
files through a simple desktop window. Works with stocks, forex pairs and
indices, from 1-minute up to daily bars.

Requirements:
    - An Interactive Brokers account (paper account is enough)
    - TWS or IB Gateway running on this computer with API access enabled
      (see README for the exact configuration steps)
    - pip install ib_async==1.0.3 pandas

This tool only READS market data. It never places, modifies or cancels
orders — you can (and should) run it with TWS "Read-Only API" enabled.

Free to use and share for personal and commercial purposes.
Need a custom trading bot, indicator or backtest?
    Website : https://aymanfouda.com
    Fiverr  : https://fiverr.com/ayman_fouda
"""

import asyncio
import os
import random
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import pandas as pd

# One asyncio loop for the whole app (ib_async is async under the hood).
# It is created before ib_async is imported, because ib_async 1.0.3 cannot
# be imported without a loop on Python 3.14 and newer.
_loop = asyncio.new_event_loop()
asyncio.set_event_loop(_loop)

from ib_async import IB, Stock, Forex, Index, util

# ib_async 3 returns another kind of table, so the download would fail.
if hasattr(util, "pandasDf"):
    raise SystemExit("This tool needs ib_async 1.0.3. Install it with:\n"
                     "    pip install ib_async==1.0.3 pandas")

TOOL_NAME = "IB Historical Data Downloader"
BRAND = "Free tool by Ayman Fouda — aymanfouda.com"

# Intraday requests must stay small to avoid IB timeouts and pacing
# violations (~5 days of 1-min bars per request). Daily bars can be
# pulled in one big request.
INTRADAY_MAX_DAYS_PER_REQUEST = 5
DAILY_MAX_DAYS_PER_REQUEST = 3650
CHUNK_MAX_RETRIES = 3
CHUNK_RETRY_DELAY = 5          # seconds between retries
PACING_DELAY = 1               # seconds between chunk requests

BAR_SIZES = ["1 min", "5 mins", "15 mins", "30 mins",
             "1 hour", "4 hours", "1 day"]

PORT_PRESETS = [
    "7497  (TWS — paper trading)",
    "7496  (TWS — live)",
    "4002  (IB Gateway — paper trading)",
    "4001  (IB Gateway — live)",
]

# Sensible defaults per security type: (exchange, currency, data type)
TYPE_DEFAULTS = {
    "Stock": ("SMART", "USD", "TRADES"),
    "Forex": ("IDEALPRO", "—", "MIDPOINT"),
    "Index": ("CBOE", "USD", "TRADES"),
}


def ib_duration(days):
    """IB durationStr: up to 365 days as 'N D', longer must be 'N Y'."""
    days = int(days)
    if days <= 365:
        return "%d D" % max(days, 1)
    years = (days + 364) // 365
    return "%d Y" % years


def is_intraday(bar_size):
    return any(u in bar_size for u in ("sec", "min", "hour"))


class IBDataDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(TOOL_NAME)
        self.root.resizable(False, False)
        self.ib = None
        self.downloading = False

        # --- state -------------------------------------------------------
        self.port_var = tk.StringVar(value=PORT_PRESETS[0])
        self.client_id_var = tk.StringVar(value=str(random.randint(600, 900)))
        self.sec_type_var = tk.StringVar(value="Stock")
        self.symbol_var = tk.StringVar(value="AAPL")
        self.exchange_var = tk.StringVar(value="SMART")
        self.currency_var = tk.StringVar(value="USD")
        self.bar_size_var = tk.StringVar(value="1 hour")
        self.what_to_show_var = tk.StringVar(value="TRADES")
        self.rth_var = tk.StringVar(value="Regular Trading Hours Only")
        self.days_var = tk.StringVar(value="30")
        self.end_date_var = tk.StringVar(value="")
        self.save_dir = tk.StringVar(
            value=os.path.join(os.path.expanduser("~"), "Historical Data"))
        self.status_var = tk.StringVar(value="Ready")

        self._build_widgets()
        self._apply_type_defaults()

    # --- layout ----------------------------------------------------------
    def _build_widgets(self):
        pad = {"padx": 6, "pady": 3}
        main = ttk.Frame(self.root, padding="14")
        main.grid(row=0, column=0, sticky="nsew")

        conn = ttk.LabelFrame(main, text=" Connection (TWS / IB Gateway) ",
                              padding="8")
        conn.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(conn, text="Port:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Combobox(conn, textvariable=self.port_var, values=PORT_PRESETS,
                     width=30).grid(row=0, column=1, sticky="ew", **pad)
        ttk.Label(conn, text="Client ID:").grid(row=0, column=2, sticky="w", **pad)
        ttk.Entry(conn, textvariable=self.client_id_var,
                  width=6).grid(row=0, column=3, sticky="w", **pad)

        contract = ttk.LabelFrame(main, text=" Instrument ", padding="8")
        contract.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(contract, text="Type:").grid(row=0, column=0, sticky="w", **pad)
        type_box = ttk.Combobox(contract, textvariable=self.sec_type_var,
                                values=list(TYPE_DEFAULTS), state="readonly",
                                width=12)
        type_box.grid(row=0, column=1, sticky="w", **pad)
        type_box.bind("<<ComboboxSelected>>",
                      lambda e: self._apply_type_defaults())
        ttk.Label(contract, text="Symbol:").grid(row=0, column=2, sticky="w", **pad)
        ttk.Entry(contract, textvariable=self.symbol_var,
                  width=12).grid(row=0, column=3, sticky="w", **pad)
        ttk.Label(contract, text="Exchange:").grid(row=1, column=0, sticky="w", **pad)
        self.exchange_entry = ttk.Entry(contract, textvariable=self.exchange_var,
                                        width=12)
        self.exchange_entry.grid(row=1, column=1, sticky="w", **pad)
        ttk.Label(contract, text="Currency:").grid(row=1, column=2, sticky="w", **pad)
        self.currency_entry = ttk.Entry(contract, textvariable=self.currency_var,
                                        width=12)
        self.currency_entry.grid(row=1, column=3, sticky="w", **pad)
        self.hint_var = tk.StringVar()
        ttk.Label(contract, textvariable=self.hint_var,
                  foreground="#555555").grid(row=2, column=0, columnspan=4,
                                             sticky="w", **pad)

        data = ttk.LabelFrame(main, text=" Data ", padding="8")
        data.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(data, text="Bar size:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Combobox(data, textvariable=self.bar_size_var, values=BAR_SIZES,
                     state="readonly", width=12).grid(row=0, column=1,
                                                      sticky="w", **pad)
        ttk.Label(data, text="Data type:").grid(row=0, column=2, sticky="w", **pad)
        ttk.Combobox(data, textvariable=self.what_to_show_var,
                     values=["TRADES", "MIDPOINT", "BID", "ASK"],
                     state="readonly", width=12).grid(row=0, column=3,
                                                      sticky="w", **pad)
        ttk.Label(data, text="Trading hours:").grid(row=1, column=0, sticky="w", **pad)
        ttk.Combobox(data, textvariable=self.rth_var,
                     values=["Regular Trading Hours Only",
                             "Include Extended Trading Hours"],
                     state="readonly", width=28).grid(row=1, column=1,
                                                      columnspan=2,
                                                      sticky="w", **pad)
        ttk.Label(data, text="History (days):").grid(row=2, column=0,
                                                     sticky="w", **pad)
        ttk.Entry(data, textvariable=self.days_var,
                  width=8).grid(row=2, column=1, sticky="w", **pad)
        ttk.Label(data, text="End date:").grid(row=2, column=2, sticky="w", **pad)
        end_entry = ttk.Entry(data, textvariable=self.end_date_var, width=12)
        end_entry.grid(row=2, column=3, sticky="w", **pad)
        ttk.Label(data, text="(YYYY-MM-DD, empty = now)",
                  foreground="#555555").grid(row=3, column=2, columnspan=2,
                                             sticky="w", **pad)

        out = ttk.Frame(main)
        out.grid(row=3, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(out, text="Save to:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(out, textvariable=self.save_dir,
                  width=44).grid(row=0, column=1, sticky="ew", **pad)
        ttk.Button(out, text="Browse…",
                   command=self._select_directory).grid(row=0, column=2, **pad)

        self.download_btn = ttk.Button(main, text="Download Data",
                                       command=self.start_download)
        self.download_btn.grid(row=4, column=0, pady=(4, 2))
        ttk.Label(main, textvariable=self.status_var).grid(row=5, column=0,
                                                           pady=2)

        logf = ttk.Frame(main)
        logf.grid(row=6, column=0, sticky="nsew")
        self.output_text = tk.Text(logf, height=12, width=64,
                                   font=("Consolas", 9))
        self.output_text.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(logf, orient="vertical",
                               command=self.output_text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.output_text.configure(yscrollcommand=scroll.set)

        ttk.Label(main, text=BRAND, foreground="#888888").grid(
            row=7, column=0, pady=(6, 0))

    def _apply_type_defaults(self):
        sec_type = self.sec_type_var.get()
        exchange, currency, what = TYPE_DEFAULTS[sec_type]
        self.exchange_var.set(exchange)
        self.currency_var.set(currency)
        self.what_to_show_var.set(what)
        if sec_type == "Forex":
            self.symbol_var.set("EURUSD")
            self.exchange_entry.configure(state="disabled")
            self.currency_entry.configure(state="disabled")
            self.hint_var.set("Forex: enter the pair as one word, e.g. "
                              "EURUSD, GBPJPY. Data type TRADES is not "
                              "available for forex.")
        else:
            self.exchange_entry.configure(state="normal")
            self.currency_entry.configure(state="normal")
            if sec_type == "Stock":
                self.symbol_var.set("AAPL")
                self.hint_var.set("Stock: SMART exchange works for most US "
                                  "stocks (AAPL, TSLA, MSFT…).")
            else:
                self.symbol_var.set("SPX")
                self.hint_var.set("Index: exchange matters — SPX/VIX: "
                                  "CBOE, NDX: NASDAQ, DJI: CME, DAX: EUREX "
                                  "(currency EUR).")

    def _select_directory(self):
        directory = filedialog.askdirectory(initialdir=self.save_dir.get(),
                                            title="Select save directory")
        if directory:
            self.save_dir.set(directory)

    def log(self, message):
        self.output_text.insert(tk.END, "%s\n" % message)
        self.output_text.see(tk.END)
        self.root.update()

    # --- download --------------------------------------------------------
    def _build_contract(self):
        sec_type = self.sec_type_var.get()
        symbol = self.symbol_var.get().strip().upper()
        exchange = self.exchange_var.get().strip().upper()
        currency = self.currency_var.get().strip().upper()
        if sec_type == "Forex":
            return Forex(symbol)
        if sec_type == "Index":
            return Index(symbol, exchange, currency)
        return Stock(symbol, exchange, currency)

    def _validate_inputs(self):
        if not self.symbol_var.get().strip():
            raise ValueError("Please enter a symbol.")
        try:
            days = int(self.days_var.get())
            if days < 1:
                raise ValueError
        except ValueError:
            raise ValueError("History (days) must be a positive whole number.")
        end_date = self.end_date_var.get().strip()
        if end_date:
            try:
                datetime.strptime(end_date, "%Y-%m-%d")
            except ValueError:
                raise ValueError("End date must look like 2025-12-31 "
                                 "(or be left empty).")
        try:
            port = int(self.port_var.get().split()[0])
        except (ValueError, IndexError):
            raise ValueError("Port must be a number (7497, 7496, 4002 or "
                             "4001).")
        try:
            client_id = int(self.client_id_var.get())
        except ValueError:
            raise ValueError("Client ID must be a number.")
        if (self.sec_type_var.get() == "Forex"
                and self.what_to_show_var.get() == "TRADES"):
            raise ValueError("Forex has no TRADES data on IB — pick "
                             "MIDPOINT, BID or ASK.")
        return days, end_date, port, client_id

    async def _download(self, days, end_date, port, client_id):
        self.ib = IB()
        try:
            await self.ib.connectAsync("127.0.0.1", port, clientId=client_id,
                                       timeout=10)
        except Exception:
            raise ConnectionError(
                "Could not connect to TWS / IB Gateway on port %d.\n\n"
                "Checklist:\n"
                "  1. Is TWS or IB Gateway running and logged in?\n"
                "  2. Is the API enabled? (File > Global Configuration > "
                "API > Settings > 'Enable ActiveX and Socket Clients')\n"
                "  3. Does the socket port there match %d?\n\n"
                "See the README for step-by-step setup." % (port, port))
        self.log("Connected to Interactive Brokers (port %d)" % port)

        contract = self._build_contract()
        qualified = await self.ib.qualifyContractsAsync(contract)
        if not qualified:
            raise ValueError(
                "IB could not find contract '%s' (%s on %s). Check the "
                "symbol and exchange." % (self.symbol_var.get(),
                                          self.sec_type_var.get(),
                                          self.exchange_var.get()))
        contract = qualified[0]
        name = getattr(contract, "longName", "") or contract.symbol
        self.log("Contract: %s  (%s, %s, %s)" % (name, contract.secType,
                                                 contract.exchange,
                                                 contract.currency))

        bar_size = self.bar_size_var.get()
        what = self.what_to_show_var.get()
        use_rth = self.rth_var.get() == "Regular Trading Hours Only"
        max_days = (INTRADAY_MAX_DAYS_PER_REQUEST if is_intraday(bar_size)
                    else DAILY_MAX_DAYS_PER_REQUEST)

        # IB needs a time zone with every end time. Without one TWS uses the
        # time zone of its login window, and bars get lost between two chunks.
        if end_date:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            details = await self.ib.reqContractDetailsAsync(contract)
            zone = details[0].timeZoneId if details else ""
            end_str = ("%s 23:59:59 %s"
                       % (end_dt.strftime("%Y%m%d"), zone)).strip()
        else:
            end_dt = datetime.now()
            end_str = ""            # empty = up to now

        self.log("Downloading %d day(s) of %s bars (%s, %s)…"
                 % (days, bar_size, what, "RTH" if use_rth else "ETH"))

        all_dfs = []
        remaining = days
        chunk_num = 1
        total_chunks = (days + max_days - 1) // max_days
        while remaining > 0:
            chunk_days = min(remaining, max_days)
            if total_chunks > 1:
                self.log("  Chunk %d/%d: %d day(s) ending %s"
                         % (chunk_num, total_chunks, chunk_days,
                            end_dt.strftime("%Y-%m-%d")))
            bars = None
            for attempt in range(CHUNK_MAX_RETRIES):
                try:
                    bars = await self.ib.reqHistoricalDataAsync(
                        contract,
                        endDateTime=end_str,
                        durationStr=ib_duration(chunk_days),
                        barSizeSetting=bar_size,
                        whatToShow=what,
                        useRTH=use_rth,
                        formatDate=1)
                    if bars:
                        break
                    if attempt < CHUNK_MAX_RETRIES - 1:
                        self.log("    No data (attempt %d/%d), retrying in "
                                 "%ds…" % (attempt + 1,
                                                CHUNK_MAX_RETRIES,
                                                CHUNK_RETRY_DELAY))
                        await asyncio.sleep(CHUNK_RETRY_DELAY)
                except Exception as exc:
                    if attempt < CHUNK_MAX_RETRIES - 1:
                        self.log("    Error: %s — retrying in %ds…"
                                 % (exc, CHUNK_RETRY_DELAY))
                        await asyncio.sleep(CHUNK_RETRY_DELAY)
                    else:
                        raise
            if not bars:
                if all_dfs:
                    self.log("  No more data before %s — reached the "
                             "start of available history."
                             % end_dt.strftime("%Y-%m-%d"))
                    break
                raise ValueError(
                    "No data returned. The symbol may need a market data "
                    "subscription, or there is no data for this "
                    "period/data-type.")
            chunk_df = util.df(bars)
            all_dfs.append(chunk_df)
            self.log("    Got %d bars" % len(chunk_df))
            # The next chunk ends where this one starts, sent in UTC. A forex day
            # starts in the evening, so going back to midnight would leave out
            # bars.
            end_dt = pd.to_datetime(chunk_df["date"].min())
            utc = end_dt.tz_convert("UTC") if end_dt.tzinfo else end_dt
            end_str = utc.strftime("%Y%m%d-%H:%M:%S")
            remaining -= chunk_days
            chunk_num += 1
            if remaining > 0:
                await asyncio.sleep(PACING_DELAY)

        df = pd.concat(all_dfs, ignore_index=True)
        df["date"] = pd.to_datetime(df["date"])
        try:
            df["date"] = df["date"].dt.tz_localize(None)
        except TypeError:
            pass
        df = (df.drop_duplicates(subset=["date"], keep="first")
                .sort_values("date").reset_index(drop=True)
                .drop(["average", "barCount"], axis=1, errors="ignore"))
        df.columns = df.columns.str.capitalize()

        out_dir = self.save_dir.get()
        os.makedirs(out_dir, exist_ok=True)
        # The IB symbol of a forex pair is only its first currency, so USDJPY and
        # USDCAD would overwrite each other.
        symbol = contract.symbol
        if contract.secType == "CASH":
            symbol += contract.currency
        fname = "%s_%s_%s.csv" % (symbol,
                                  bar_size.replace(" ", ""),
                                  "RTH" if use_rth else "ETH")
        path = os.path.join(out_dir, fname)
        df.to_csv(path, index=False)
        self.log("Saved %d bars (%s to %s)"
                 % (len(df), df["Date"].iloc[0], df["Date"].iloc[-1]))
        self.log("File: %s" % path)
        return path

    def start_download(self):
        if self.downloading:
            return
        try:
            days, end_date, port, client_id = self._validate_inputs()
        except ValueError as exc:
            messagebox.showerror("Check your inputs", str(exc))
            return
        self.downloading = True
        self.download_btn.configure(state="disabled")
        self.status_var.set("Downloading…")
        self.output_text.delete(1.0, tk.END)
        try:
            path = _loop.run_until_complete(
                self._download(days, end_date, port, client_id))
            self.status_var.set("Done!")
            messagebox.showinfo("Success",
                                "Data downloaded successfully!\n\n%s" % path)
        except Exception as exc:
            self.status_var.set("Error — see log")
            self.log("ERROR: %s" % exc)
            messagebox.showerror("Download failed", str(exc))
        finally:
            if self.ib and self.ib.isConnected():
                self.ib.disconnect()
                self.log("Disconnected from Interactive Brokers")
            self.downloading = False
            self.download_btn.configure(state="normal")


def main():
    root = tk.Tk()
    IBDataDownloaderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
