"""Core logic: parse a Trade Republic Transaktionsexport.csv, build FIFO lots,
and plan sales that realise a target taxable gain (oldest shares are always sold first)."""
from __future__ import annotations

import csv
from dataclasses import dataclass, field

ASSET_CLASSES_DEFAULT = ("STOCK", "FUND")
EPS = 1e-9


def num(s: str) -> float:
    s = (s or "").strip()
    return float(s) if s else 0.0


@dataclass
class Lot:
    date: str
    shares: float
    cost_per_share: float  # incl. buy fee


@dataclass
class Position:
    isin: str
    name: str
    asset_class: str
    lots: list[Lot] = field(default_factory=list)
    last_price: float = 0.0
    last_price_date: str = ""

    @property
    def shares(self) -> float:
        return sum(l.shares for l in self.lots)

    @property
    def cost(self) -> float:
        return sum(l.shares * l.cost_per_share for l in self.lots)

    @property
    def kind(self) -> str:
        return "ETF" if self.asset_class == "FUND" else self.asset_class.title()


@dataclass
class RealizedGain:
    date: str
    isin: str
    name: str
    asset_class: str
    gain: float


@dataclass
class Income:
    date: str
    kind: str  # DIVIDEND / INTEREST
    isin: str
    asset_class: str
    gross: float


@dataclass
class Portfolio:
    positions: dict[str, Position]
    realized: list[RealizedGain]
    income: list[Income]
    warnings: list[str]


class TaxRules:
    """Teilfreistellung: share of a FUND gain that is tax free (0.30 for equity ETFs)."""

    def __init__(self, tfs: float = 0.30, overrides: dict[str, float] | None = None):
        self.tfs = tfs
        self.overrides = dict(overrides or {})

    def factor(self, asset_class: str, isin: str | None = None) -> float:
        if isin in self.overrides:
            return 1.0 - self.overrides[isin]
        return 1.0 - self.tfs if asset_class == "FUND" else 1.0


# --------------------------------------------------------------------------- parsing

def load(path: str, asset_classes: tuple[str, ...] = ASSET_CLASSES_DEFAULT) -> Portfolio:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return load_text(f.read(), asset_classes)


def load_text(text: str, asset_classes: tuple[str, ...] = ASSET_CLASSES_DEFAULT) -> Portfolio:
    import io

    positions: dict[str, Position] = {}
    realized: list[RealizedGain] = []
    income: list[Income] = []
    warnings: list[str] = []

    rows = list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline="")))
    if not rows or "datetime" not in rows[0]:
        raise ValueError("This does not look like a Trade Republic Transaktionsexport.csv")
    rows.sort(key=lambda r: r["datetime"])

    for r in rows:
        typ, ac, isin = r["type"], r["asset_class"], r["symbol"]

        if typ == "DIVIDEND" and r["category"] == "CASH":
            income.append(Income(r["date"], "DIVIDEND", isin, ac, num(r["amount"]) - num(r["tax"])))
            continue
        if typ == "INTEREST_PAYMENT":
            income.append(Income(r["date"], "INTEREST", "", "", num(r["amount"]) - num(r["tax"])))
            continue
        if r["category"] != "TRADING" or ac not in asset_classes:
            continue

        shares, price = num(r["shares"]), num(r["price"])
        fee, amount = abs(num(r["fee"])), num(r["amount"])
        pos = positions.setdefault(isin, Position(isin, r["name"], ac))
        pos.name = r["name"] or pos.name
        if price:
            pos.last_price, pos.last_price_date = price, r["date"]

        if typ == "BUY":
            gross = abs(amount) if amount else shares * price  # IPO allocations carry no amount
            pos.lots.append(Lot(r["date"], shares, (gross + fee) / shares))
        elif typ == "SELL":
            qty = abs(shares)
            proceeds = (amount if amount else qty * price) - fee
            cost = _consume_fifo(pos, qty, warnings, r["date"])
            realized.append(RealizedGain(r["date"], isin, pos.name, ac, proceeds - cost))

    positions = {k: p for k, p in positions.items() if p.shares > 1e-6}
    return Portfolio(positions, realized, income, warnings)


def _consume_fifo(pos: Position, qty: float, warnings: list[str], when: str) -> float:
    cost = 0.0
    while qty > EPS and pos.lots:
        lot = pos.lots[0]
        take = min(qty, lot.shares)
        cost += take * lot.cost_per_share
        lot.shares -= take
        qty -= take
        if lot.shares <= 1e-7:
            pos.lots.pop(0)
    if qty > 1e-6:
        from .i18n import t
        warnings.append(t("warn_oversold", date=when, name=pos.name, qty=f"{qty:.6f}"))
    return cost


# --------------------------------------------------------------------------- year summary

@dataclass
class YearSummary:
    realized_stock: float
    realized_fund: float      # taxable part
    realized_other: float
    dividends: float          # taxable part
    interest: float

    @property
    def total(self) -> float:
        return self.realized_stock + self.realized_fund + self.realized_other + self.dividends + self.interest


def year_summary(pf: Portfolio, year: int, rules: TaxRules) -> YearSummary:
    yr = str(year)
    rs = [r for r in pf.realized if r.date.startswith(yr)]
    inc = [i for i in pf.income if i.date.startswith(yr)]
    return YearSummary(
        realized_stock=sum(r.gain for r in rs if r.asset_class == "STOCK"),
        realized_fund=sum(r.gain * rules.factor("FUND", r.isin) for r in rs if r.asset_class == "FUND"),
        realized_other=sum(r.gain for r in rs if r.asset_class not in ("STOCK", "FUND")),
        dividends=sum(i.gross * rules.factor(i.asset_class, i.isin) for i in inc if i.kind == "DIVIDEND"),
        interest=sum(i.gross for i in inc if i.kind == "INTEREST"),
    )


# --------------------------------------------------------------------------- selling (FIFO)

@dataclass
class Sale:
    isin: str
    name: str
    lot_sells: list[float]    # shares taken from each lot, aligned with Position.lots (oldest first)
    shares: float = 0.0
    proceeds: float = 0.0
    gain: float = 0.0         # after sell fee
    taxable: float = 0.0      # after sell fee

    def last_lot_index(self) -> int:
        idx = [i for i, s in enumerate(self.lot_sells) if s > EPS]
        return idx[-1] if idx else -1


def simulate_sale(pos: Position, shares: float, price: float, rules: TaxRules, sell_fee: float = 0.0) -> Sale:
    """Sell `shares` of a position FIFO (oldest lots first) at `price`."""
    tf = rules.factor(pos.asset_class, pos.isin)
    sale = Sale(pos.isin, pos.name, [0.0] * len(pos.lots))
    left = min(shares, pos.shares)
    for i, lot in enumerate(pos.lots):
        if left <= EPS:
            break
        take = min(left, lot.shares)
        sale.lot_sells[i] = take
        sale.shares += take
        sale.proceeds += take * price
        sale.gain += take * (price - lot.cost_per_share)
        left -= take
    if sale.shares > EPS and sell_fee:
        sale.gain -= sell_fee
    sale.taxable = sale.gain * tf
    return sale


def shares_for_taxable(pos: Position, price: float, target: float, rules: TaxRules,
                       sell_fee: float = 0.0) -> float | None:
    """Fewest FIFO shares of one position whose sale realises `target` taxable gain (after fee).
    Returns None if the whole position cannot reach it."""
    tf = rules.factor(pos.asset_class, pos.isin)
    cum = -sell_fee * tf
    sold = 0.0
    for lot in pos.lots:
        per = (price - lot.cost_per_share) * tf
        lot_t = per * lot.shares
        if per > 0 and cum + lot_t >= target:
            return sold + (target - cum) / per
        cum += lot_t
        sold += lot.shares
    return None


def _best_chunk(pos: Position, start: int, price: float, tf: float):
    """From lot `start`, the FIFO prefix with the best taxable-gain-per-EUR-sold ratio.
    Lets the plan sell through a small losing lot if newer lots behind it carry gains."""
    g = p = 0.0
    best = None
    for j in range(start, len(pos.lots)):
        lot = pos.lots[j]
        g += (price - lot.cost_per_share) * tf * lot.shares
        p += price * lot.shares
        if g > 0 and (best is None or g / p > best[0] + 1e-12):
            best = (g / p, j)
    return best


def _cover(pos: Position, start: int, end: int, price: float, tf: float, need: float):
    """Walk lots start..end FIFO until `need` taxable gain is reached.
    Returns (shares per lot index, proceeds) or None if the chunk cannot reach it."""
    cum, out, proc = 0.0, {}, 0.0
    for k in range(start, end + 1):
        lot = pos.lots[k]
        per = (price - lot.cost_per_share) * tf
        if per > 0 and cum + per * lot.shares >= need:
            take = (need - cum) / per
            out[k] = take
            return out, proc + take * price
        out[k] = lot.shares
        proc += lot.shares * price
        cum += per * lot.shares
    return None


def plan(pf: Portfolio, prices: dict[str, float], target: float, rules: TaxRules,
         sell_fee: float = 1.0, only: set[str] | None = None) -> tuple[list[Sale], float]:
    """Plan sales realising `target` taxable gain (after fees) while selling as few EUR as possible.

    Each position is sold strictly oldest-lot-first. In each step the planner compares
    "sell the next FIFO chunk of position X" across positions by taxable gain per EUR sold;
    opening a new position costs one order fee, so tiny extra orders are avoided.
    Returns (sales, shortfall)."""
    if target <= 0.005:
        return [], 0.0
    cands = [i for i in pf.positions if (only is None or i in only) and prices.get(i)]
    next_idx = {i: 0 for i in cands}
    taken: dict[str, list[float]] = {}
    remaining = target
    while remaining > 0.005:
        best = None
        for isin in cands:
            pos, price = pf.positions[isin], prices[isin]
            tf = rules.factor(pos.asset_class, isin)
            start = next_idx[isin]
            bc = _best_chunk(pos, start, price, tf)
            if not bc:
                continue
            end = bc[1]
            g = sum((price - pos.lots[k].cost_per_share) * tf * pos.lots[k].shares for k in range(start, end + 1))
            p = sum(price * pos.lots[k].shares for k in range(start, end + 1))
            fee_t = 0.0 if isin in taken else sell_fee * tf
            if g - fee_t >= remaining:  # this chunk finishes the job
                cov = _cover(pos, start, end, price, tf, remaining + fee_t)
                if not cov:
                    continue
                step = (remaining, cov[1], cov[0], True)
            else:
                step = (g - fee_t, p, {k: pos.lots[k].shares for k in range(start, end + 1)}, False)
            if step[0] <= 0:
                continue
            score = step[0] / step[1]
            if best is None or score > best[0]:
                best = (score, isin, end, step)
        if best is None:
            break
        _, isin, end, (gain_t, _, lot_takes, finished) = best
        sells = taken.setdefault(isin, [0.0] * len(pf.positions[isin].lots))
        for k, v in lot_takes.items():
            sells[k] = v
        next_idx[isin] = end + 1
        remaining -= gain_t
        if finished:
            break

    sales = [simulate_sale(pf.positions[i], sum(s), prices[i], rules, sell_fee) for i, s in taken.items()]
    return sales, max(target - sum(s.taxable for s in sales), 0.0)


def effective_taxable(stock: float, other: float) -> float:
    """Net taxable amount: a net loss from single stocks is not offset against other income."""
    return other + max(stock, 0.0)


def taxable_after_fee(pos: Position, price: float, lot: Lot, shares: float, tf: float) -> float:
    return (price - lot.cost_per_share) * tf * shares


def plan_withdrawal(pf: Portfolio, prices: dict[str, float], target_net: float, rules: TaxRules,
                    sell_fee: float, allowance_left: float, tax_rate: float,
                    only: set[str] | None = None, fixed: dict[str, Sale] | None = None) -> tuple[list[Sale], float]:
    """Plan sales so that proceeds - fees - estimated tax = `target_net`, paying as little tax as possible.

    Each position is sold strictly oldest-lot-first. Across positions the planner takes, step by step,
    the next FIFO lot with the lowest taxable gain per EUR (lots at a loss first); opening another
    position costs one order fee, which is weighed in. `fixed` are sales the user set by hand.
    Tax = max(taxable - allowance_left, 0) * tax_rate, where losses from single stocks only offset
    gains from single stocks (Aktienverlusttopf); everything else is netted.
    Returns (new sales, shortfall in net EUR)."""
    fixed = fixed or {}
    if target_net <= 0.005:
        return [], 0.0
    cands = [i for i in pf.positions if (only is None or i in only) and prices.get(i) and i not in fixed]

    # order in which lots are sold (respects FIFO inside every position)
    nxt = {i: 0 for i in cands}
    opened: set[str] = set()
    seq: list[tuple[str, int]] = []
    while True:
        best = None
        for i in cands:
            pos, k, price = pf.positions[i], nxt[i], prices[i]
            if k >= len(pos.lots):
                continue
            lot = pos.lots[k]
            tf = rules.factor(pos.asset_class, i)
            score = (price - lot.cost_per_share) * tf / price
            if pos.asset_class == "STOCK":
                score = max(score, 0.0)  # a stock loss cannot reduce tax on other gains
            if i not in opened:
                score += sell_fee / max(price * lot.shares, 1e-9)
            if best is None or score < best[0]:
                best = (score, i, k)
        if best is None:
            break
        _, i, k = best
        opened.add(i)
        nxt[i] = k + 1
        seq.append((i, k))

    f_proceeds = sum(x.proceeds for x in fixed.values())
    f_tax = {"stock": 0.0, "other": 0.0}
    for i, x in fixed.items():
        f_tax["stock" if pf.positions[i].asset_class == "STOCK" else "other"] += x.taxable

    def evaluate(gross: float):
        left, shares = gross, {}
        tx = dict(f_tax)
        for i, k in seq:
            if left <= 1e-9:
                break
            pos, price = pf.positions[i], prices[i]
            lot = pos.lots[k]
            tf = rules.factor(pos.asset_class, i)
            pot = "stock" if pos.asset_class == "STOCK" else "other"
            take = min(lot.shares, left / price)
            if i not in shares:
                tx[pot] -= sell_fee * tf
            shares[i] = shares.get(i, 0.0) + take
            tx[pot] += taxable_after_fee(pos, price, lot, take, tf)
            left -= take * price
        fees = sell_fee * (len(fixed) + len(shares))
        tax = max(effective_taxable(tx["stock"], tx["other"]) - allowance_left, 0.0) * tax_rate
        net = f_proceeds + (gross - left) - fees - tax
        return net, shares

    total = sum(prices[i] * pf.positions[i].lots[k].shares for i, k in seq)
    net_max, _ = evaluate(total)
    need = target_net
    if net_max < need:
        gross = total
    else:
        lo, hi = 0.0, total
        for _ in range(60):
            mid = (lo + hi) / 2
            if evaluate(mid)[0] >= need:
                hi = mid
            else:
                lo = mid
        gross = hi
    net, shares = evaluate(gross)
    sales = [simulate_sale(pf.positions[i], sh, prices[i], rules, sell_fee) for i, sh in shares.items() if sh > 1e-9]
    return sales, max(target_net - net, 0.0)


SOLI_RATE = 0.055


def tax_parts(church_rate: float = 0.0) -> dict[str, float]:
    """Tax per 1 EUR of taxable capital income, split into its parts.

    Kapitalertragsteuer is 25 %; with church tax it is reduced to 1 / (4 + k) because the church tax is
    deductible (§ 32d Abs. 1 EStG). Solidaritätszuschlag = 5.5 % and Kirchensteuer = k of the KapESt.
    church_rate: 0, 0.08 (Bayern, Baden-Württemberg) or 0.09 (other states)."""
    k = church_rate
    kapest = 1.0 / (4.0 + k)
    return {"kapest": kapest, "soli": kapest * SOLI_RATE, "church": kapest * k,
            "total": kapest * (1.0 + SOLI_RATE + k), "churchRate": k}

