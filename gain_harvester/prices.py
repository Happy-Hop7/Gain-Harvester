"""Free, no-API-key price lookups by ISIN, returned in EUR.

1. Tradegate (German exchange, quotes in EUR): last trade, else bid/ask midpoint.
2. Yahoo Finance (search ISIN -> ticker, prefer EUR listings; other currencies converted via FX).

Prices are cached in prices.csv (isin,name,price,source,updated) so manual edits survive.
"""
from __future__ import annotations

import csv
import json
import os
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
TIMEOUT = 10


@dataclass
class Quote:
    price: float
    source: str
    updated: str  # ISO timestamp (local time)


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read().decode("utf-8", "replace")


def _de_num(s: str) -> float | None:
    s = s.replace("&nbsp;", "").replace("\xa0", "").strip()
    if not re.fullmatch(r"[\d.]+(,\d+)?", s):
        return None
    v = float(s.replace(".", "").replace(",", "."))
    return v if v > 0 else None


def tradegate(isin: str) -> Quote | None:
    html = _get(f"https://www.tradegate.de/orderbuch.php?isin={urllib.parse.quote(isin)}")
    vals = dict(re.findall(r'id="(last|bid|ask)"[^>]*>([^<]*)<', html))
    last, bid, ask = (_de_num(vals.get(k, "")) for k in ("last", "bid", "ask"))
    now = datetime.now().isoformat(timespec="minutes")
    if bid and ask:
        mid = (bid + ask) / 2
        # a stale "last" far outside the current spread is less useful than the midpoint
        if last and bid * 0.98 <= last <= ask * 1.02:
            return Quote(last, "Tradegate last", now)
        return Quote(mid, "Tradegate bid/ask", now)
    if last:
        return Quote(last, "Tradegate last", now)
    if bid:
        return Quote(bid, "Tradegate bid", now)
    return None


_fx_cache: dict[str, float] = {}


def _yahoo_meta(symbol: str) -> dict:
    j = json.loads(_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
                        "?range=5d&interval=1d"))
    return j["chart"]["result"][0]["meta"]


def _to_eur(value: float, currency: str) -> float:
    if currency == "EUR":
        return value
    if currency in ("GBp", "GBX"):  # London quotes in pence
        value, currency = value / 100, "GBP"
    if currency not in _fx_cache:
        _fx_cache[currency] = _yahoo_meta(f"EUR{currency}=X")["regularMarketPrice"]  # 1 EUR = x CCY
    return value / _fx_cache[currency]


EUR_EXCHANGES = ("GER", "FRA", "STU", "MUN", "BER", "DUS", "HAM", "PAR", "AMS", "MIL", "EBS")


def yahoo(isin: str) -> Quote | None:
    j = json.loads(_get("https://query2.finance.yahoo.com/v1/finance/search?"
                        + urllib.parse.urlencode({"q": isin, "quotesCount": 10, "newsCount": 0})))
    symbols = [(q["symbol"], q.get("exchange", "")) for q in j.get("quotes", []) if q.get("symbol")]
    symbols.sort(key=lambda s: (s[1] not in EUR_EXCHANGES, EUR_EXCHANGES.index(s[1]) if s[1] in EUR_EXCHANGES else 0))
    for sym, _ in symbols:
        try:
            m = _yahoo_meta(sym)
            p = m.get("regularMarketPrice")
            if p:
                ts = datetime.fromtimestamp(m.get("regularMarketTime", 0)).isoformat(timespec="minutes")
                cur = m.get("currency", "EUR")
                return Quote(_to_eur(p, cur), f"Yahoo {sym}" + ("" if cur == "EUR" else f" ({cur}->EUR)"), ts)
        except Exception:
            continue
    return None


def fetch(isin: str) -> tuple[Quote | None, str]:
    """Return (quote, error message)."""
    errors = []
    for fn in (tradegate, yahoo):
        try:
            q = fn(isin)
            if q:
                return q, ""
            errors.append(f"{fn.__name__}: no quote")
        except Exception as e:  # network, parsing...
            errors.append(f"{fn.__name__}: {e}")
    return None, "; ".join(errors)


# --------------------------------------------------------------------------- cache file

def load_cache(path: str) -> dict[str, Quote]:
    out: dict[str, Quote] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        for r in csv.DictReader(f, dialect=dialect):
            p = (r.get("price") or "").strip().replace(",", ".")
            if r.get("isin") and p:
                out[r["isin"].strip()] = Quote(float(p), r.get("source") or "file",
                                               r.get("updated") or r.get("last_trade_date") or "")
    return out


def save_cache(path: str, quotes: dict[str, Quote], names: dict[str, str]):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["isin", "name", "price", "source", "updated"])
        for isin, q in sorted(quotes.items(), key=lambda kv: names.get(kv[0], kv[0])):
            w.writerow([isin, names.get(isin, ""), f"{q.price:.4f}", q.source, q.updated])


if __name__ == "__main__":
    import sys
    for isin in sys.argv[1:]:
        print(isin, *fetch(isin))
