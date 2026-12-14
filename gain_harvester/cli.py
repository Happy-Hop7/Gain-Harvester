#!/usr/bin/env python3
"""
Command-line version.  The web app:  python -m gain_harvester

Analyse ETF/stock positions from a Trade Republic "Transaktionsexport.csv" and
work out how much to sell (oldest shares first, FIFO) to realise a target taxable gain.

    # fetch current prices (Tradegate / Yahoo) into prices.csv and plan for the 1000 EUR allowance
    python -m gain_harvester.cli Transaktionsexport.csv --fetch --allowance 1000

    # realise exactly 500 EUR taxable gain, only from one position, using cached prices.csv
    python -m gain_harvester.cli Transaktionsexport.csv --gain 500 --only IE00B4L5Y983

Rules: FIFO per ISIN, buy fees in cost basis, sell fees reduce proceeds,
30 % Teilfreistellung for ETFs (--tfs / --tfs-for). Vorabpauschale is not deducted.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date

import os

from . import portfolio as pfm
from . import prices as pr
from .i18n import LANGS, fmt_date, kind, set_lang, source_label, t

DEFAULT_PRICES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "userdata", "prices.csv")


def eur(x: float, dec: int = 2) -> str:
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def print_table(headers, rows, aligns):
    widths = [max([len(str(h))] + [len(str(r[i])) for r in rows]) for i, h in enumerate(headers)]
    fmt = "  ".join(("{:<%d}" if a == "l" else "{:>%d}") % w for w, a in zip(widths, aligns))
    print(fmt.format(*headers))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print(fmt.format(*r))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="Trade Republic Transaktionsexport.csv")
    ap.add_argument("--prices", default=DEFAULT_PRICES, help="price cache CSV (isin,price,...); default userdata/prices.csv")
    ap.add_argument("--fetch", action="store_true", help="fetch current prices online and update the price file")
    ap.add_argument("--use-last-trade-price", action="store_true",
                    help="use the last price in the export for positions without a price (rough!)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--gain", type=float, help="taxable gain to realise now (EUR)")
    g.add_argument("--allowance", type=float, help="yearly allowance (e.g. 1000); target = allowance - used")
    g.add_argument("--withdraw", type=float, metavar="EUR",
                   help="net payout wanted after fees and estimated tax (withdrawal phase); sells low-gain lots first")
    ap.add_argument("--church", type=float, default=0, choices=[0, 8, 9],
                    help="church tax in %% (0 = none, 8 = Bayern/Baden-Württemberg, 9 = other states)")
    ap.add_argument("--allowance-total", type=float, default=1000,
                    help="yearly allowance used for the tax estimate with --withdraw (default 1000)")
    ap.add_argument("--used", type=float, help="override the already-used allowance")
    ap.add_argument("--year", type=int, default=date.today().year, help="tax year (default: current)")
    ap.add_argument("--tfs", type=float, default=0.30, help="Teilfreistellung for ETFs (default 0.30)")
    ap.add_argument("--tfs-for", nargs="+", default=[], metavar="ISIN=RATE", help="per-ETF Teilfreistellung")
    ap.add_argument("--sell-fee", type=float, default=1.0, help="fee per sell order (default 1.00)")
    ap.add_argument("--only", nargs="+", metavar="ISIN", help="only sell these positions")
    ap.add_argument("--include-derivatives", action="store_true", help="also include DERIVATIVE positions")
    ap.add_argument("--lang", choices=list(LANGS), default="de", help="output language (default: de)")
    args = ap.parse_args()
    set_lang(args.lang)

    rules = pfm.TaxRules(args.tfs, {k: float(v) for k, v in (i.split("=") for i in args.tfs_for)})
    classes = pfm.ASSET_CLASSES_DEFAULT + (("DERIVATIVE",) if args.include_derivatives else ())
    pf = pfm.load(args.csv, classes)

    quotes = pr.load_cache(args.prices)
    if args.fetch:
        for isin, p in pf.positions.items():
            q, err = pr.fetch(isin)
            print(f"  {p.name[:40]:<40} " + (f"{eur(q.price):>10}  {source_label(q.source)}" if q else t("cli_fetch_failed", err=err)))
            if q:
                quotes[isin] = q
        pr.save_cache(args.prices, quotes, {i: p.name for i, p in pf.positions.items()})
    prices = {i: q.price for i, q in quotes.items()}
    stale = set()
    if args.use_last_trade_price:
        for isin, p in pf.positions.items():
            if isin not in prices:
                prices[isin] = p.last_price
                stale.add(isin)

    print("\n" + t("cli_positions") + "\n")
    rows = []
    tot_cost = tot_val = tot_gain = tot_tax = 0.0
    for p in sorted(pf.positions.values(), key=lambda p: (p.asset_class, -p.cost)):
        price = prices.get(p.isin)
        tot_cost += p.cost
        if price:
            value = p.shares * price
            gain = value - p.cost
            taxable = gain * rules.factor(p.asset_class, p.isin)
            tot_val += value; tot_gain += gain; tot_tax += taxable
            cells = [eur(price) + ("*" if p.isin in stale else ""), eur(p.cost), eur(value), eur(gain),
                     f"{gain / p.cost * 100:+.1f}%".replace(".", ","), eur(taxable)]
        else:
            cells = ["?", eur(p.cost), "?", "?", "", "?"]
        rows.append([kind(p.asset_class), p.name[:34], p.isin, eur(p.shares, 4), eur(p.cost / p.shares)] + cells)
    print_table([t("col_type"), t("col_name"), "ISIN", t("col_shares"), t("col_avg"), t("col_price"),
                 t("lcol_cost").split("/")[0], t("col_value"), t("col_gain"), "%", t("col_taxable")],
                rows, "lllrrrrrrrr")
    print("\n" + t("cli_totals", cost=eur(tot_cost), value=eur(tot_val), gain=eur(tot_gain), taxable=eur(tot_tax)))
    if any(i not in prices for i in pf.positions):
        print("\n" + t("cli_no_price"))

    ys = pfm.year_summary(pf, args.year, rules)
    print("\n" + t("cli_year", year=args.year))
    lines = [("cli_r_stock", ys.realized_stock), ("cli_r_fund", ys.realized_fund)]
    if args.include_derivatives:
        lines.append(("cli_r_deriv", ys.realized_other))
    lines += [("cli_div", ys.dividends), ("cli_interest", ys.interest), ("cli_total", ys.total)]
    for key, val in lines:
        print(f"  {t(key):<26}{eur(val):>10}")

    if args.withdraw is not None:
        used = args.used if args.used is not None else ys.total
        left = max(args.allowance_total - max(used, 0), 0.0)
        print("\n" + t("cli_withdraw_plan", target=eur(args.withdraw), left=eur(left)))
        parts = pfm.tax_parts(args.church / 100)
        sales, short = pfm.plan_withdrawal(pf, prices, args.withdraw, rules, args.sell_fee, left, parts["total"],
                                           set(args.only) if args.only else None)
        rows = []
        for s in sales:
            pos = pf.positions[s.isin]
            last = fmt_date(pos.lots[s.last_lot_index()].date)
            rows.append([s.name[:34], s.isin, eur(s.shares, 4), f"{fmt_date(pos.lots[0].date)} .. {last}",
                         eur(s.proceeds), eur(s.gain), eur(s.taxable)])
        print()
        print_table([t("col_name"), "ISIN", t("col_sell"), t("cli_lots_bought"), t("col_proceeds"), t("col_gain"),
                     t("col_taxable")], rows, "llrlrrr")
        stock = sum(s.taxable for s in sales if pf.positions[s.isin].asset_class == "STOCK")
        other = sum(s.taxable for s in sales if pf.positions[s.isin].asset_class != "STOCK")
        excess = max(pfm.effective_taxable(stock, other) - left, 0.0)
        tax = excess * parts["total"]
        proceeds = sum(s.proceeds for s in sales)
        fees = args.sell_fee * len(sales)
        print("\n" + t("cli_withdraw_summary", proceeds=eur(proceeds), fees=eur(fees), tax=eur(tax),
                        net=eur(proceeds - fees - tax), n=len(sales)))
        if tax > 0.005:
            line = t("cli_tax_parts", kapest=eur(excess * parts["kapest"]), soli=eur(excess * parts["soli"]))
            if args.church:
                line += t("cli_tax_church", church=eur(excess * parts["church"]))
            print(line)
        if short > 0.005:
            print(t("short_warn_withdraw", short=eur(short) + " EUR"))
        print("\n" + t("orders_note"))
    elif args.gain is None and args.allowance is None:
        print("\n" + t("cli_need_target"))
    else:
        used = args.used if args.used is not None else ys.total
        target = args.gain if args.gain is not None else args.allowance - max(used, 0)
        print("\n" + t("cli_plan", target=eur(target)))
        sales, short = pfm.plan(pf, prices, target, rules, args.sell_fee, set(args.only) if args.only else None)
        rows = []
        for s in sorted(sales, key=lambda s: -s.taxable):
            pos = pf.positions[s.isin]
            last = fmt_date(pos.lots[s.last_lot_index()].date)
            rows.append([s.name[:34], s.isin, eur(s.shares, 4), f"{fmt_date(pos.lots[0].date)} .. {last}",
                         eur(s.proceeds), eur(s.gain), eur(s.taxable)])
        print()
        print_table([t("col_name"), "ISIN", t("col_sell"), t("cli_lots_bought"), t("col_proceeds"), t("col_gain"),
                     t("col_taxable")], rows, "llrlrrr")
        print("\n" + t("cli_sell_summary", proceeds=eur(sum(s.proceeds for s in sales)), n=len(sales),
                        taxable=eur(sum(s.taxable for s in sales))))
        if short > 0.005:
            print(t("cli_short", short=eur(short)))
        print("\n" + t("orders_note"))

    for w in pf.warnings:
        print(t("warning") + ":", w, file=sys.stderr)


if __name__ == "__main__":
    main()
