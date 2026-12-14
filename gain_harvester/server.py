#!/usr/bin/env python3
"""Gain Harvester web app (local only).

    python -m gain_harvester                 -> opens http://127.0.0.1:8765 in your browser
    python -m gain_harvester --no-browser --port 8765 --home <folder>

Only listens on 127.0.0.1. Standard library only, nothing to install.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import threading
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from . import i18n
from . import portfolio as pfm
from . import prices as pr

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "web")
DEFAULT_HOME = os.path.join(os.path.dirname(HERE), "userdata")

# set by set_home(): where settings, price cache and uploaded exports live
DATA = PRICE_FILE = SETTINGS_FILE = UPLOAD_FILE = ""
AUTO_REFRESH_AFTER = timedelta(hours=1)

DEFAULT_SETTINGS = {"lang": "de", "mode": "allowance", "allowance": 1000, "gain": 500, "withdraw": 5000,
                    "tfs": 30, "fee": 1.0, "church": 0,
                    "excluded": [], "csv": ""}


class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.pf: pfm.Portfolio | None = None
        self.source = ""
        self.quotes: dict[str, pr.Quote] = pr.load_cache(PRICE_FILE)
        self.settings = self._load_settings()

    def _load_settings(self) -> dict:
        s = dict(DEFAULT_SETTINGS)
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                s.update({k: v for k, v in json.load(f).items() if k in DEFAULT_SETTINGS})
        except Exception:
            pass
        for k in ("allowance", "gain", "withdraw", "tfs", "fee", "church"):  # old GUI stored German-formatted strings
            if isinstance(s[k], str):
                try:
                    s[k] = float(s[k].replace(".", "").replace(",", ".")) if "," in s[k] else float(s[k])
                except ValueError:
                    s[k] = DEFAULT_SETTINGS[k]
        return s

    def save_settings(self):
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, indent=2, ensure_ascii=False)

    def save_prices(self):
        names = {i: p.name for i, p in self.pf.positions.items()} if self.pf else {}
        pr.save_cache(PRICE_FILE, self.quotes, names)

    def needs_refresh(self, isin: str) -> bool:
        q = self.quotes.get(isin)
        if q is None:
            return True
        if q.source == "manual":
            return False
        try:
            return datetime.now() - datetime.fromisoformat(q.updated) > AUTO_REFRESH_AFTER
        except ValueError:
            return True


STATE: State = None  # created in main() once the data folder is known


def set_home(folder: str):
    """Keep settings, price cache and uploads in another folder (e.g. a demo)."""
    global DATA, PRICE_FILE, SETTINGS_FILE, UPLOAD_FILE
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    DATA = os.path.join(folder, "exports")
    PRICE_FILE = os.path.join(folder, "prices.csv")
    SETTINGS_FILE = os.path.join(folder, "settings.json")
    UPLOAD_FILE = os.path.join(DATA, "last_upload.csv")


# --------------------------------------------------------------------------- API logic

def api_init(_body):
    s = STATE.settings
    if STATE.pf is None and s.get("csv") and os.path.exists(s["csv"]):
        try:
            _load_path(s["csv"])
        except Exception:
            pass
    return {"settings": s, "langs": i18n.LANGS,
            "strings": {code: {k: v[i] for k, v in i18n.STRINGS.items()} for i, code in enumerate(("de", "en"))},
            "loaded": STATE.pf is not None, "source": STATE.source, "year": date.today().year}


def _load_path(path: str):
    with open(path, encoding="utf-8-sig") as f:
        text = f.read()
    pf = pfm.load_text(text)
    STATE.pf, STATE.source = pf, os.path.basename(path)


def api_load(body):
    path = (body.get("path") or "").strip().strip('"')
    if not os.path.exists(path):
        raise ValueError(f"File not found: {path}")
    with STATE.lock:
        _load_path(path)
        STATE.settings["csv"] = path
        STATE.save_settings()
    return {"ok": True, "source": STATE.source, "positions": len(STATE.pf.positions)}


def api_upload(text: str, filename: str):
    pf = pfm.load_text(text)
    os.makedirs(DATA, exist_ok=True)
    with open(UPLOAD_FILE, "w", encoding="utf-8") as f:
        f.write(text)
    with STATE.lock:
        STATE.pf, STATE.source = pf, filename or "upload.csv"
        STATE.settings["csv"] = UPLOAD_FILE
        STATE.save_settings()
    return {"ok": True, "source": STATE.source, "positions": len(pf.positions)}


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def api_plan(body):
    with STATE.lock:
        pf = STATE.pf
        if pf is None:
            return {"loaded": False}
        s = STATE.settings
        for k in ("lang", "mode", "allowance", "gain", "withdraw", "tfs", "fee", "church", "excluded"):
            if k in body:
                s[k] = body[k]
        STATE.save_settings()

        rules = pfm.TaxRules(_num(s["tfs"], 30) / 100)
        parts = pfm.tax_parts(_num(s.get("church"), 0) / 100)
        fee = _num(s["fee"], 1.0)
        year = int(_num(body.get("year"), date.today().year))
        ys = pfm.year_summary(pf, year, rules)
        used = _num(body.get("used"), ys.total) if body.get("used") not in (None, "") else ys.total
        allowance_left = max(_num(s["allowance"], 1000) - max(used, 0), 0.0)
        if s["mode"] == "gain":
            target = _num(s["gain"], 0)
        elif s["mode"] == "withdraw":
            target = _num(s["withdraw"], 0)      # net cash wanted
        else:
            target = _num(s["allowance"], 1000) - max(used, 0)

        prices = {i: q.price for i, q in STATE.quotes.items()}
        excluded = set(s.get("excluded") or [])
        manual = {k: _num(v, 0) for k, v in (body.get("manual") or {}).items() if k in pf.positions}

        sales: dict[str, pfm.Sale] = {}
        for isin, sh in manual.items():
            if isin in prices and sh > 0:
                sales[isin] = pfm.simulate_sale(pf.positions[isin], sh, prices[isin], rules, fee)
        manual_taxable = sum(x.taxable for x in sales.values())
        auto_set = {i for i in pf.positions if i not in excluded and i not in manual}
        if s["mode"] == "withdraw":
            auto, short = pfm.plan_withdrawal(pf, prices, target, rules, fee, allowance_left, parts["total"],
                                              auto_set, fixed=dict(sales))
        else:
            auto, _ = pfm.plan(pf, prices, target - manual_taxable, rules, fee, auto_set)
            short = None
        for x in auto:
            sales[x.isin] = x

        positions = []
        for p in sorted(pf.positions.values(), key=lambda p: (p.asset_class, -p.cost)):
            price = prices.get(p.isin)
            q = STATE.quotes.get(p.isin)
            tf = rules.factor(p.asset_class, p.isin)
            value = p.shares * price if price else None
            gain = value - p.cost if value is not None else None
            sale = sales.get(p.isin)
            positions.append({
                "isin": p.isin, "name": p.name, "assetClass": p.asset_class, "shares": p.shares,
                "cost": p.cost, "avg": p.cost / p.shares, "price": price,
                "quote": {"source": q.source, "updated": q.updated} if q else None,
                "value": value, "gain": gain, "taxable": gain * tf if gain is not None else None, "tf": tf,
                "excluded": p.isin in excluded, "manual": p.isin in manual,
                "lots": [{"date": l.date, "shares": l.shares, "cost": l.cost_per_share} for l in p.lots],
                "sale": None if not sale else {
                    "shares": sale.shares, "proceeds": sale.proceeds, "gain": sale.gain, "taxable": sale.taxable,
                    "fee": fee if sale.shares > 0 else 0.0,
                    "cost": sale.proceeds - sale.gain - (fee if sale.shares > 0 else 0.0),
                    "lastLot": sale.last_lot_index(), "lotSells": sale.lot_sells},
            })
        realised = sum(x.taxable for x in sales.values())
        # most taxable gain reachable from the included positions (FIFO, after fees)
        best, _ = pfm.plan(pf, prices, 1e12, rules, fee, {i for i in pf.positions if i not in excluded})
        available = sum(x.taxable for x in best)
        return {
            "available": available,
            "allowance": _num(s["allowance"], 1000),
            "allowanceLeft": allowance_left,
            "mode": s["mode"],
            "taxRate": parts["total"],
            "taxParts": parts,
            "loaded": True, "source": STATE.source, "year": year, "target": target, "used": used,
            "usedAuto": ys.total, "fee": fee,
            "yearSummary": {"stock": ys.realized_stock, "fund": ys.realized_fund, "other": ys.realized_other,
                            "dividends": ys.dividends, "interest": ys.interest, "total": ys.total},
            "realised": realised, "proceeds": sum(x.proceeds for x in sales.values()),
            "orders": len(sales), "short": short if short is not None else max(target - realised, 0.0),
            "positions": positions, "stale": [i for i in pf.positions if STATE.needs_refresh(i)],
            "warnings": pf.warnings,
        }


def api_refresh(body):
    pf = STATE.pf
    if pf is None:
        return {"quotes": {}, "failed": []}
    isins = body.get("isins") or list(pf.positions)
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda i: (i, *pr.fetch(i)), isins))
    failed = []
    with STATE.lock:
        for isin, q, _err in results:
            if q:
                STATE.quotes[isin] = q
            else:
                failed.append(pf.positions[isin].name if isin in pf.positions else isin)
        STATE.save_prices()
    return {"updated": len(results) - len(failed), "failed": failed}


def api_price(body):
    isin, price = body["isin"], body.get("price")
    with STATE.lock:
        if price in (None, ""):
            STATE.quotes.pop(isin, None)
        else:
            STATE.quotes[isin] = pr.Quote(float(price), "manual", datetime.now().isoformat(timespec="minutes"))
        STATE.save_prices()
    return {"ok": True}


ROUTES = {"/api/init": api_init, "/api/load": api_load, "/api/plan": api_plan,
          "/api/prices/refresh": api_refresh, "/api/price": api_price}


# --------------------------------------------------------------------------- HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "GainHarvester/1.0"

    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _host_ok(self) -> bool:
        # reject requests whose Host is not this machine (protects against DNS rebinding)
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, b"Forbidden", "text/plain")
        path = urlparse(self.path).path
        if path == "/api/init":
            return self._json(200, api_init({}))
        if path in ("/", "/index.html"):
            return self._index()
        full = os.path.normpath(os.path.join(STATIC, path.lstrip("/")))
        if not full.startswith(STATIC) or not os.path.isfile(full):
            return self._send(404, b"Not found", "text/plain")
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        with open(full, "rb") as f:
            self._send(200, f.read(), ctype)

    def _index(self):
        """index.html with the first API answers embedded, so the page renders without extra requests."""
        with open(os.path.join(STATIC, "index.html"), encoding="utf-8") as f:
            html = f.read()
        # URL parameters ?mode=…&withdraw=…&church=… preset the plan (handy for bookmarks and screenshots)
        query = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        body = {"year": date.today().year}
        if query.get("mode") in ("allowance", "gain", "withdraw"):
            body["mode"] = query["mode"]
        for k in ("withdraw", "gain", "church"):
            if k in query:
                body[k] = _num(query[k], 0)
        boot = {"/api/init": api_init({})}
        if STATE.pf is not None:
            boot["/api/plan"] = api_plan(body)
            boot["/api/init"]["settings"] = STATE.settings
        payload = json.dumps(boot, ensure_ascii=False).replace("</", "<\\/")
        html = html.replace('<script src="/app.js"></script>',
                            f'<script>window.__BOOT__ = {payload};</script>\n<script src="/app.js"></script>')
        self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, b"Forbidden", "text/plain")
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            if path == "/api/upload":
                result = api_upload(raw.decode("utf-8-sig"), unquote(self.headers.get("X-Filename", "")))
            elif path in ROUTES:
                result = ROUTES[path](json.loads(raw or b"{}"))
            else:
                return self._send(404, b"Not found", "text/plain")
            self._json(200, result)
        except Exception as e:
            self._json(400, {"error": str(e)})


def main():
    ap = argparse.ArgumentParser(description="Gain Harvester web app")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--home", help="folder for settings.json, prices.csv and uploads (default: userdata/)")
    args = ap.parse_args()
    global STATE
    set_home(args.home or DEFAULT_HOME)
    STATE = State()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Gain Harvester läuft auf {url}  (Strg+C zum Beenden)")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
