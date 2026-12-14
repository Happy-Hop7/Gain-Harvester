#!/usr/bin/env python3
"""Create made-up demo data in the Trade Republic export format.

    python demo/make_demo.py

Writes demo/Transaktionsexport_demo.csv, demo/prices.csv and demo/settings.json.
All transactions are invented; prices follow a fixed curve so the output is reproducible.
"""
from __future__ import annotations

import csv
import json
import math
import os
import random
import uuid
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
COLUMNS = ["datetime", "date", "account_type", "category", "type", "asset_class", "name", "symbol", "shares",
           "price", "amount", "fee", "tax", "currency", "original_amount", "original_currency", "fx_rate",
           "description", "transaction_id", "counterparty_name", "counterparty_iban", "payment_reference", "mcc_code"]

# ISIN, name, asset class, price at start, price today, wiggle
ASSETS = {
    "IE00B4L5Y983": ("MSCI World USD (Acc)", "FUND", 82.0, 109.4, 0.05),
    "IE00BK5BQT80": ("FTSE All-World USD (Acc)", "FUND", 108.0, 136.2, 0.05),
    "US0378331005": ("Apple", "STOCK", 168.0, 214.5, 0.09),
    "DE0007664039": ("Volkswagen (Vz.)", "STOCK", 118.0, 96.3, 0.07),
}
START, TODAY = date(2024, 1, 2), date(2026, 12, 14)


def price(isin: str, d: date) -> float:
    _, _, p0, p1, wiggle = ASSETS[isin]
    x = (d - START).days / (TODAY - START).days
    base = p0 * (p1 / p0) ** x
    return round(base * (1 + wiggle * math.sin(x * 9 + len(isin)) * (1 - x * 0.6)), 3)


rows = []


def add(d: date, category: str, typ: str, isin: str = "", shares: float = 0, px: float = 0, amount: float = 0,
        fee: float = 0, tax: float = 0, desc: str = "", hour: int = 10):
    name, ac = (ASSETS[isin][0], ASSETS[isin][1]) if isin else ("", "")
    rows.append({
        "datetime": datetime(d.year, d.month, d.day, hour, 0, 0).isoformat() + ".000Z",
        "date": d.isoformat(), "account_type": "DEFAULT", "category": category, "type": typ,
        "asset_class": ac, "name": name, "symbol": isin,
        "shares": f"{shares:.10f}" if shares else "", "price": f"{px:.6f}" if px else "",
        "amount": f"{amount:.2f}" if amount else "", "fee": f"{fee:.2f}" if fee else "",
        "tax": f"{tax:.2f}" if tax else "", "currency": "EUR", "original_amount": "", "original_currency": "",
        "fx_rate": "", "description": desc, "transaction_id": str(uuid.UUID(int=random.getrandbits(128))),
        "counterparty_name": "", "counterparty_iban": "", "payment_reference": "", "mcc_code": "",
    })


def buy(d: date, isin: str, eur: float, fee: float = 0.0, plan: bool = True):
    px = price(isin, d)
    sh = round(eur / px, 6)
    kind = "Savings plan execution" if plan else "Buy trade"
    add(d, "TRADING", "BUY", isin, sh, px, -round(sh * px, 2), -fee if fee else 0,
        desc=f"{kind} {isin} {ASSETS[isin][0]}, quantity: {sh}")


def sell(d: date, isin: str, shares: float, fee: float = 1.0):
    px = price(isin, d)
    add(d, "TRADING", "SELL", isin, -shares, px, round(shares * px, 2), -fee,
        desc=f"Sell trade {isin} {ASSETS[isin][0]}, quantity: {shares}")


def main():
    random.seed(42)
    d = START
    month = 0
    while d < TODAY:
        add(d, "CASH", "TRANSFER_INBOUND", amount=400, desc="Incoming transfer", hour=8)
        buy(d + timedelta(days=0), "IE00B4L5Y983", 150)
        buy(d + timedelta(days=0), "IE00BK5BQT80", 100)
        if month % 3 == 1:
            add(d + timedelta(days=12), "CASH", "DIVIDEND", "US0378331005", amount=0.9 + month * 0.05,
                tax=-0.14, desc="Cash Dividend for ISIN US0378331005")
        add(d, "CASH", "INTEREST_PAYMENT", amount=round(2.0 + month * 0.12, 2), desc="Interest payment", hour=7)
        month += 1
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 2)

    buy(date(2024, 3, 11), "US0378331005", 600, fee=1, plan=False)
    buy(date(2024, 10, 7), "US0378331005", 400, fee=1, plan=False)
    buy(date(2025, 6, 16), "US0378331005", 300, fee=1, plan=False)
    buy(date(2024, 5, 21), "DE0007664039", 700, fee=1, plan=False)
    sell(date(2026, 3, 18), "IE00B4L5Y983", 8.0)          # already realised gain this year
    rows.sort(key=lambda r: r["datetime"])

    csv_path = os.path.join(HERE, "Transaktionsexport_demo.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)

    stamp = datetime.now().isoformat(timespec="minutes")
    with open(os.path.join(HERE, "prices.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["isin", "name", "price", "source", "updated"])
        for isin, (name, *_r) in ASSETS.items():
            w.writerow([isin, name, f"{price(isin, TODAY):.4f}", "manual", stamp])

    with open(os.path.join(HERE, "settings.json"), "w", encoding="utf-8") as f:
        json.dump({"lang": "de", "mode": "allowance", "allowance": 1000, "gain": 500, "tfs": 30, "fee": 1.0,
                   "excluded": [], "csv": "demo/Transaktionsexport_demo.csv"}, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(rows)} demo transactions to {csv_path}")


if __name__ == "__main__":
    main()
