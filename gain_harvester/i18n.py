"""Tiny translation helper. German is the default language.

    from gain_harvester.i18n import t, set_lang
    set_lang("en")
    t("n_lots", n=3) -> "3 lots"

Used by the web app (all strings are sent to the browser) and by the CLI.
"""
from __future__ import annotations

LANGS = {"de": "Deutsch", "en": "English"}
DEFAULT_LANG = "de"
_lang = DEFAULT_LANG

# key: (German, English)
STRINGS: dict[str, tuple[str, str]] = {
    # ---- settings
    "load": ("Laden", "Load"),
    "tax_year": ("Steuerjahr", "Tax year"),
    "etf_exemption": ("Teilfreistellung ETF %", "ETF exemption %"),
    "fee_per_order": ("Gebühr / Order €", "Fee / order €"),
    "reset_manual": ("Manuelle Mengen zurücksetzen", "Reset manual amounts"),
    "used_hint": ("laut Export {year}: {total}  (Gewinne Aktien {stock}, ETFs {fund}, "
                  "Dividenden {div}, Zinsen {int})",
                  "from export {year}: {total}  (gains stocks {stock}, ETFs {fund}, "
                  "dividends {div}, interest {int})"),

    # ---- table columns (CLI) and shared labels
    "col_type": ("Typ", "Type"),
    "col_name": ("Name", "Name"),
    "col_shares": ("Stück", "Shares"),
    "col_avg": ("Ø Einstand", "Avg cost"),
    "col_price": ("Kurs", "Price"),
    "col_value": ("Wert", "Value"),
    "col_gain": ("Gewinn", "Gain"),
    "col_taxable": ("Steuerpfl.", "Taxable"),
    "col_sell": ("VERKAUF Stück", "SELL shares"),
    "col_proceeds": ("Erlös", "Proceeds"),
    "total": ("Summe", "Total"),
    "kind_FUND": ("ETF", "ETF"),
    "kind_STOCK": ("Aktie", "Stock"),
    "kind_DERIVATIVE": ("Derivat", "Derivative"),

    # ---- FIFO bar tooltip
    "n_lots": ("{n} Tranchen", "{n} lots"),
    "tip_lot": ("Tranche #{n}  gekauft {date}", "Lot #{n}  bought {date}"),
    "tip_shares": ("{shares} Stk. @ {cost} €", "{shares} sh @ {cost} €"),
    "tip_gain": ("Gewinn/Stück {gps} €  (Tranche {lot} €)", "gain/share {gps} €  (lot {lot} €)"),
    "tip_sell": ("Verkauf aus dieser Tranche: {sold}", "sell from this lot: {sold}"),

    # ---- position details / lot table
    "no_price": ("Kein Kurs – bitte Kurs manuell eingeben.",
                 "No price – please enter the price manually."),
    "nothing_sold": ("nichts verkauft", "nothing sold"),
    "lcol_n": ("#", "#"),
    "lcol_date": ("Gekauft", "Bought"),
    "lcol_shares": ("Stück", "Shares"),
    "lcol_cost": ("Einstand/Stk.", "Cost/share"),
    "lcol_gps": ("Gewinn/Stk.", "Gain/share"),
    "lcol_lgain": ("Gewinn Tranche", "Lot gain"),
    "lcol_sell": ("Verkauf aus Tranche", "Sell from lot"),
    "lcol_keep": ("Behalten", "Keep"),
    "lcol_cum": ("Kum. steuerpfl.", "Cum. taxable"),

    # ---- status messages
    "prices_updated": ("Kurse aktualisiert {time}", "Prices updated {time}"),
    "no_quote_for": (" – kein Kurs für: {names} (Kurs bitte manuell eingeben)",
                     " – no quote for: {names} (please enter the price manually)"),

    # ---- price sources
    "src_manual": ("manuell", "manual"),
    "src_tradegate_last": ("Tradegate letzter Kurs", "Tradegate last"),
    "src_tradegate_mid": ("Tradegate Geld/Brief", "Tradegate bid/ask"),
    "src_tradegate_bid": ("Tradegate Geld", "Tradegate bid"),
    "src_file": ("Datei", "file"),

    # ---- web app
    "app_subtitle": ("FIFO-Verkaufsplaner", "FIFO sell planner"),
    "refresh_prices": ("Kurse aktualisieren", "Update prices"),
    "refreshing": ("Kurse werden geladen…", "Fetching prices…"),
    "change_file": ("Andere Datei laden", "Load another file"),
    "drop_title": ("Transaktionsexport hierher ziehen", "Drop your transaction export here"),
    "drop_hint": ("…oder klicken, um die Transaktionsexport.csv von Trade Republic auszuwählen",
                  "…or click to choose your Trade Republic Transaktionsexport.csv"),
    "path_placeholder": ("oder Dateipfad einfügen, z. B. C:\\…\\Transaktionsexport.csv",
                         "or paste a file path, e.g. C:\\…\\Transaktionsexport.csv"),
    "privacy_note": ("Alles bleibt auf deinem Rechner. Online abgefragt werden nur Kurse (per ISIN).",
                     "Everything stays on your computer. Only prices are looked up online (by ISIN)."),
    "back": ("← zurück", "← back"),
    "load_error": ("Datei konnte nicht geladen werden", "Could not load file"),
    "theme": ("Hell/Dunkel", "Light/dark"),
    "mode_allowance": ("Freibetrag ausschöpfen", "Fill allowance"),
    "mode_gain": ("Fester Gewinn", "Fixed gain"),
    "mode_withdraw": ("Auszahlung", "Withdrawal"),
    "withdraw_target": ("Gewünschte Auszahlung (netto)", "Payout wanted (net)"),
    "hint_allowance": ("Realisiert so viel Gewinn, wie im Freibetrag noch frei ist – mit möglichst wenig Verkaufsvolumen.",
                       "Realises as much gain as the allowance still covers – selling as little as possible."),
    "hint_gain": ("Realisiert genau den eingegebenen steuerpflichtigen Gewinn.",
                  "Realises exactly the taxable gain you enter."),
    "hint_withdraw": ("Für Entnahmen: verkauft so viel, dass nach Gebühren und geschätzter Steuer der gewünschte Betrag "
                      "übrig bleibt. Zuerst werden Tranchen mit wenig Gewinn verkauft, damit möglichst wenig Steuer anfällt.",
                      "For withdrawals: sells enough that the wanted amount is left after fees and estimated tax. "
                      "Lots with little gain are sold first so that as little tax as possible is due."),
    "meter_withdraw_title": ("Auszahlung nach Gebühren und Steuer", "Payout after fees and tax"),
    "legend_net": ("netto", "net"),
    "legend_costs": ("Gebühren + Steuer", "fees + tax"),
    "calc_net": ("Netto-Auszahlung (Erlös − Gebühren − Steuer)", "Net payout (proceeds − fees − tax)"),
    "calc_stock_loss": ("Aktienverlust, nicht mit ETF-Gewinnen verrechenbar", "Stock loss, cannot offset ETF gains"),
    "short_warn_withdraw": ("Es fehlen {short}: Die ausgewählten Positionen reichen für diese Auszahlung nicht aus.",
                            "{short} short: the included positions are not enough for this payout."),
    "allowance": ("Sparerpauschbetrag", "Tax-free allowance"),
    "already_used": ("Bereits genutzt", "Already used"),
    "use_auto": ("aus Export", "from export"),
    "gain_target": ("Steuerpflichtiger Gewinn", "Taxable gain"),
    "advanced": ("Einstellungen", "Settings"),
    "meter_allowance_title": ("Freibetrag {year}", "Allowance {year}"),
    "meter_gain_title": ("Ziel", "Target"),
    "legend_used": ("bereits genutzt", "already used"),
    "legend_plan": ("dieser Plan", "this plan"),
    "legend_free": ("danach frei", "left afterwards"),
    "legend_target": ("Ziel", "target"),
    "orders_title": ("Deine Verkaufsorders", "Your sell orders"),
    "orders_hint": ("Trade Republic verkauft automatisch die ältesten Anteile zuerst (FIFO).",
                    "Trade Republic always sells the oldest shares first (FIFO)."),
    "orders_empty": ("Nichts zu verkaufen – der Freibetrag ist bereits ausgeschöpft.",
                     "Nothing to sell – the allowance is already used up."),
    "orders_none_possible": ("Keine Order möglich – keine Position mit Gewinn und Kurs ausgewählt.",
                             "No order possible – no included position with a gain and a price."),
    "short_warn": ("Es fehlen {short}: In den ausgewählten Positionen steckt nicht genug Gewinn.",
                   "{short} short: the included positions do not hold enough gain."),
    "order_shares": ("Stück", "shares"),
    "copy": ("kopieren", "copy"),
    "copied": ("Kopiert: {v}", "Copied: {v}"),
    "positions": ("Positionen", "Positions"),
    "legend_sold": ("wird verkauft", "sold"),
    "legend_kept": ("bleibt", "kept"),
    "legend_loss": ("Tranche im Minus", "lot at a loss"),
    "legend_fifo": ("links = älteste Tranche", "left = oldest lot"),
    "disclaimer_title": ("Wichtiger Hinweis – keine Beratung", "Important – no advice"),
    "disclaimer": ("Gain Harvester ist ein privates Rechenwerkzeug. Es stellt keine Steuer-, Rechts-, Anlage- oder "
                   "Finanzberatung dar und gibt keine Empfehlung, Wertpapiere zu kaufen, zu verkaufen oder zu halten. "
                   "Alle Ergebnisse sind Schätzungen ohne Gewähr für Richtigkeit, Vollständigkeit oder Aktualität: "
                   "Kurse können verzögert oder falsch sein, und die Vorabpauschale, Verlusttöpfe, Quellensteuer sowie "
                   "deine persönliche steuerliche Situation werden nicht oder nur vereinfacht berücksichtigt. "
                   "Prüfe jede Zahl selbst, bevor du handelst, und lass dich im Zweifel von einer Steuerberaterin bzw. "
                   "einem Steuerberater beraten. Die Nutzung erfolgt auf eigenes Risiko.",
                   "Gain Harvester is a private calculation tool. It is not tax, legal, investment or financial advice "
                   "and does not recommend buying, selling or holding any security. All results are estimates without "
                   "any guarantee of accuracy, completeness or timeliness: prices may be delayed or wrong, and the "
                   "Vorabpauschale, loss pools, withholding tax and your personal tax situation are not or only roughly "
                   "taken into account. Check every number yourself before you act and consult a tax advisor if in "
                   "doubt. Use at your own risk."),
    "orders_note": ("Keine Anlage- oder Steuerberatung – Zahlen sind Schätzungen, bitte vor dem Handeln selbst prüfen.",
                    "Not investment or tax advice – figures are estimates, please check them yourself before acting."),
    "stat_shares": ("Stück", "Shares"),
    "stat_avg": ("Ø Einstand", "Avg cost"),
    "stat_value": ("Wert", "Value"),
    "stat_gain": ("Gewinn", "Gain"),
    "stat_taxable": ("Steuerpflichtig", "Taxable"),
    "edit_price": ("Kurs manuell eingeben", "Enter price manually"),
    "in_plan": ("im Plan", "in plan"),
    "sell": ("Verkaufen", "Sell"),
    "btn_none": ("Keine", "None"),
    "btn_all": ("Alle", "All"),
    "btn_plan": ("Plan", "Plan"),
    "badge_auto": ("automatisch", "automatic"),
    "badge_manual": ("manuell", "manual"),
    "badge_excluded": ("ausgeschlossen", "excluded"),
    "sum_lots": ("Tranchen 1–{n} (bis {date})", "lots 1–{n} (up to {date})"),
    "show_lots": ("Tranchen anzeigen", "Show lots"),
    "hide_lots": ("Tranchen ausblenden", "Hide lots"),
    "cut_label": ("{shares} Stk. · bis {date}", "{shares} sh · up to {date}"),
    "axis_oldest": ("älteste: {date}", "oldest: {date}"),
    "axis_newest": ("neueste: {date}", "newest: {date}"),
    "no_price_short": ("kein Kurs", "no price"),
    "price_saved": ("Kurs gespeichert", "Price saved"),
    "price_cleared": ("Manueller Kurs entfernt – bitte Kurse aktualisieren", "Manual price removed – update prices"),

    "kpi_gain": ("Realisierter Gewinn", "Realised gain"),
    "kpi_taxable": ("Davon steuerpflichtig", "Of which taxable"),
    "kpi_allowance_used": ("Aus dem Freibetrag", "From the allowance"),
    "kpi_tax": ("Geschätzte Steuer", "Estimated tax"),
    "sub_from_proceeds": ("aus {proceeds} Verkaufserlös · {n} Order(s)", "from {proceeds} proceeds · {n} order(s)"),
    "sub_exempt": ("{exempt} steuerfrei durch Teilfreistellung", "{exempt} tax-free (partial exemption)"),
    "sub_no_exempt": ("keine Teilfreistellung", "no partial exemption"),
    "sub_allow": ("{pct} % des Freibetrags · danach {free} frei", "{pct} % of the allowance · {free} left afterwards"),
    "sub_tax": ("KapESt + Soli (+ KiSt) auf {excess} über dem Freibetrag",
                "capital gains tax + soli (+ church tax) on {excess} above the allowance"),
    "sub_tax_none": ("komplett durch den Freibetrag gedeckt", "fully covered by the allowance"),
    "calc_title": ("Gewinnrechnung", "Profit calculation"),
    "calc_orders": ("{n} Order(s)", "{n} order(s)"),
    "calc_proceeds": ("Verkaufserlös", "Sale proceeds"),
    "calc_cost": ("Einstand der verkauften Anteile (FIFO)", "Cost of the shares sold (FIFO)"),
    "calc_fees": ("Ordergebühren", "Order fees"),
    "calc_gain": ("Realisierter Gewinn", "Realised gain"),
    "calc_exempt": ("steuerfrei (Teilfreistellung ETFs)", "tax-free (ETF partial exemption)"),
    "calc_taxable": ("Steuerpflichtiger Gewinn", "Taxable gain"),
    "calc_allow": ("gedeckt durch Freibetrag (noch frei: {left})", "covered by allowance ({left} left)"),
    "calc_excess": ("zu versteuern", "to be taxed"),
    "calc_kapest": ("Kapitalertragsteuer ({rate})", "Capital gains tax ({rate})"),
    "calc_soli": ("Solidaritätszuschlag (5,5 % der Kapitalertragsteuer)", "Solidarity surcharge (5.5 % of the capital gains tax)"),
    "calc_church": ("Kirchensteuer ({rate} der Kapitalertragsteuer)", "Church tax ({rate} of the capital gains tax)"),
    "calc_tax_total": ("geschätzte Steuer gesamt ({rate})", "estimated tax in total ({rate})"),
    "church_tax": ("Kirchensteuer", "Church tax"),
    "church_none": ("keine", "none"),
    "church_8": ("8 % – Bayern, BaWü", "8 % – Bavaria, BW"),
    "church_9": ("9 % – andere Länder", "9 % – other states"),
    "pie_title": ("Wohin geht das Geld?", "Where does the money go?"),
    "pie_basis_proceeds": ("Erlös", "Proceeds"),
    "pie_basis_gain": ("Gewinn", "Gain"),
    "pie_cost": ("Einstand (eingezahltes Kapital zurück)", "Cost basis (capital back)"),
    "pie_netgain": ("Gewinn nach Steuern", "Gain after tax"),
    "pie_net": ("Netto-Auszahlung", "Net payout"),
    "pie_fees": ("Ordergebühren", "Order fees"),
    "pie_kapest": ("Kapitalertragsteuer", "Capital gains tax"),
    "pie_soli": ("Solidaritätszuschlag", "Solidarity surcharge"),
    "pie_church": ("Kirchensteuer", "Church tax"),
    "pie_total_proceeds": ("Verkaufserlös", "Sale proceeds"),
    "pie_total_gain": ("Gewinn vor Gebühren und Steuern", "Gain before fees and tax"),
    "pie_center_net": ("Netto-Auszahlung", "Net payout"),
    "pie_center_netgain": ("Gewinn nach Steuern", "Gain after tax"),
    "pie_center_of": ("von {total}", "of {total}"),
    "pie_center_pct": ("{pct} %", "{pct} %"),
    "pie_empty": ("Noch keine Verkäufe geplant.", "No sales planned yet."),
    "pie_no_gain": ("Die geplanten Verkäufe realisieren keinen Gewinn.", "The planned sales realise no gain."),
    "pie_hint": ("Mit der Maus über Segmente oder die Legende fahren. Einstand + Gewinn nach Steuern = Netto-Auszahlung.",
                 "Hover over segments or the legend. Cost basis + gain after tax = net payout."),
    "calc_available": ("Maximal realisierbar aus den Positionen im Plan: {v} steuerpflichtig",
                       "Most you can realise from the included positions: {v} taxable"),
    "fig_gain": ("Gewinn", "Gain"),
    "fig_taxable": ("steuerpfl.", "taxable"),
    "fig_allow": ("Freibetrag", "allowance"),
    "cell_proceeds": ("Erlös", "Proceeds"),
    "cell_cost": ("Einstand (FIFO)", "Cost (FIFO)"),
    "cell_fee": ("Gebühr", "Fee"),
    "cell_gain": ("Realisierter Gewinn", "Realised gain"),
    "cell_exempt": ("steuerfrei ({pct} %)", "tax-free ({pct} %)"),
    "cell_taxable": ("Steuerpflichtig", "Taxable"),
    "cell_allow": ("Aus Freibetrag", "From allowance"),
    "cell_allow_pct": ("{pct} % des Freibetrags", "{pct} % of the allowance"),
    "cell_tax": ("Steuer (geschätzt)", "Tax (estimate)"),
    "cell_tax_on": ("auf {excess}", "on {excess}"),
    "meta_avg_cost": ("Ø Einstand der verkauften Anteile {v}", "avg cost of shares sold {v}"),
    # ---- CLI
    "cli_fetch_failed": ("FEHLGESCHLAGEN ({err})", "FAILED ({err})"),
    "cli_positions": ("OFFENE POSITIONEN (FIFO-Einstand inkl. Gebühren)",
                      "OPEN POSITIONS (FIFO cost basis incl. fees)"),
    "cli_totals": ("Einstand gesamt {cost}  Wert {value}  unrealisierter Gewinn {gain}  steuerpflichtig {taxable}",
                   "Total cost {cost}  value {value}  unrealised gain {gain}  taxable {taxable}"),
    "cli_no_price": ("! Mit '?' markierte Positionen haben keinen Kurs. --fetch verwenden oder Kursdatei bearbeiten.",
                     "! Positions marked '?' have no price. Use --fetch or edit the price file."),
    "cli_year": ("BEREITS STEUERPFLICHTIGE ERTRÄGE {year} (Schätzung aus dem Export)",
                 "TAXABLE INCOME ALREADY IN {year} (estimate from the export)"),
    "cli_r_stock": ("realisiert Aktien", "realised stocks"),
    "cli_r_fund": ("realisiert ETFs (stpfl.)", "realised ETFs (taxed)"),
    "cli_r_deriv": ("realisiert Derivate", "realised derivatives"),
    "cli_div": ("Dividenden", "dividends"),
    "cli_interest": ("Zinsen", "interest"),
    "cli_total": ("gesamt", "total"),
    "cli_withdraw_plan": ("AUSZAHLUNG (älteste Anteile zuerst, steuergünstige Tranchen bevorzugt): {target} EUR netto, "
                          "freier Freibetrag {left} EUR",
                          "WITHDRAWAL (oldest shares first, low-gain lots preferred): {target} EUR net, "
                          "allowance left {left} EUR"),
    "cli_withdraw_summary": ("Erlös {proceeds} − Gebühren {fees} − geschätzte Steuer {tax} = netto {net} EUR "
                             "in {n} Order(s).",
                             "Proceeds {proceeds} − fees {fees} − estimated tax {tax} = net {net} EUR in {n} order(s)."),
    "cli_tax_parts": ("  davon Kapitalertragsteuer {kapest}, Solidaritätszuschlag {soli}",
                      "  of which capital gains tax {kapest}, solidarity surcharge {soli}"),
    "cli_tax_church": (", Kirchensteuer {church}", ", church tax {church}"),
    "cli_need_target": ("(--gain, --allowance oder --withdraw angeben, um einen Verkaufsplan zu erhalten.)",
                        "(Pass --gain, --allowance or --withdraw to get a sell plan.)"),
    "cli_plan": ("VERKAUFSPLAN (älteste Anteile zuerst): {target} EUR steuerpflichtigen Gewinn realisieren",
                 "SELL PLAN (oldest shares first): realise {target} EUR taxable gain"),
    "cli_lots_bought": ("Tranchen gekauft", "Lots bought"),
    "cli_sell_summary": ("Verkauf für ca. {proceeds} EUR in {n} Order(s); steuerpflichtiger Gewinn {taxable} "
                         "nach Gebühren.",
                         "Sell for about {proceeds} EUR in {n} order(s); taxable gain {taxable} after fees."),
    "cli_short": ("! Nicht genug unrealisierter Gewinn: {short} EUR fehlen bis zum Ziel.",
                  "! Not enough unrealised gain: {short} EUR short of the target."),
    "warning": ("Warnung", "warning"),
    "warn_oversold": ("{date} {name}: {qty} Stück mehr verkauft als gekauft (Einstand 0 angenommen)",
                      "{date} {name}: sold {qty} more shares than bought (cost basis 0 assumed)"),
}


def set_lang(lang: str):
    global _lang
    _lang = lang if lang in LANGS else DEFAULT_LANG


def get_lang() -> str:
    return _lang


def t(key: str, **kw) -> str:
    pair = STRINGS.get(key)
    if pair is None:
        return key
    s = pair[0] if _lang == "de" else pair[1]
    return s.format(**kw) if kw else s


def kind(asset_class: str) -> str:
    return t(f"kind_{asset_class}") if f"kind_{asset_class}" in STRINGS else asset_class.title()


def fmt_date(iso: str) -> str:
    """2025-02-17 -> 17.02.2025 in German, unchanged in English."""
    if _lang == "de" and len(iso) >= 10 and iso[4] == "-" and iso[7] == "-":
        return f"{iso[8:10]}.{iso[5:7]}.{iso[0:4]}"
    return iso


def source_label(src: str) -> str:
    """Translate the stored price source ('Tradegate last', 'manual', 'Yahoo F50A.DE', ...)."""
    mapping = {"manual": "src_manual", "Tradegate last": "src_tradegate_last",
               "Tradegate bid/ask": "src_tradegate_mid", "Tradegate bid": "src_tradegate_bid", "file": "src_file"}
    return t(mapping[src]) if src in mapping else src
