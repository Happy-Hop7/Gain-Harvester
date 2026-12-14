# Gain Harvester

**FIFO-Verkaufsplaner für Trade-Republic-Depots.**

Gain Harvester liest den Transaktionsexport von Trade Republic, berechnet für jede ETF- und Aktienposition den Einstand nach dem FIFO-Prinzip und zeigt dir, **wie viele Anteile du verkaufen musst** – und was dabei an Gewinn, Steuer und Freibetrag anfällt. Typische Anwendungen:

- **Freibetrag ausschöpfen:** Kursgewinne bis zur Höhe des noch freien Sparerpauschbetrags (1.000 € bzw. 2.000 € bei Zusammenveranlagung) realisieren.
- **Auszahlung / Entnahmephase:** Einen gewünschten Betrag netto aufs Konto bekommen – nach Gebühren und geschätzter Steuer, mit möglichst wenig Steuerlast.

Die App läuft komplett lokal im Browser. Deine Daten verlassen den Rechner nicht; online abgefragt werden nur aktuelle Kurse (per ISIN).

> [!WARNING]
> **Keine Steuer-, Rechts-, Anlage- oder Finanzberatung.** Gain Harvester ist ein privates Rechenwerkzeug und gibt keine Empfehlung, Wertpapiere zu kaufen, zu verkaufen oder zu halten. Alle Ergebnisse sind Schätzungen ohne Gewähr. Prüfe jede Zahl selbst, bevor du handelst, und frag im Zweifel eine Steuerberaterin bzw. einen Steuerberater. Nutzung auf eigenes Risiko – Details unter [Haftungsausschluss](#haftungsausschluss).

![Übersicht](docs/screenshots/01_uebersicht.png)

> [!NOTE]
> **KI-generiert.** Dieses Projekt – Programmcode, Oberfläche, Texte, diese Anleitung und die Screenshots – wurde mit **Claude Opus 5.5** (Anthropic) in Claude Code erstellt, nach meinen Vorgaben. Ich habe den Code und die Ergebnisse geprüft. Trotzdem kann es zu Fehlern kommen – auch bei Berechnungen.

---

## Inhalt

- [Warum?](#warum)
- [Funktionen](#funktionen)
- [Installation & Start](#installation--start)
- [So benutzt du die App](#so-benutzt-du-die-app)
- [Wie rechnet die App?](#wie-rechnet-die-app)
- [Kursdaten](#kursdaten)
- [Kommandozeile](#kommandozeile)
- [Dateien & Datenschutz](#dateien--datenschutz)
- [Grenzen](#grenzen)
- [Haftungsausschluss](#haftungsausschluss)

---

## Warum?

**Freibetrag.** Der Sparerpauschbetrag gilt pro Kalenderjahr und verfällt, wenn er nicht genutzt wird. Wer Kursgewinne bis zur Höhe des noch freien Betrags realisiert, nutzt ihn aus – diese Gewinne bleiben steuerfrei.

**Entnahmephase.** Wer von seinem Depot lebt oder einmalig Geld braucht, will wissen: Wie viel muss ich verkaufen, damit nach Gebühren und Steuer z. B. 2.000 € übrig bleiben – und aus welchen Positionen ist das steuerlich am günstigsten?

In beiden Fällen gilt: Man kann beim Verkauf nicht wählen, **welche** Anteile verkauft werden. Es werden immer die **ältesten zuerst** verkauft (FIFO). Bei Sparplänen mit vielen Tranchen und unterschiedlichen Kaufkursen ist deshalb kaum per Hand auszurechnen, wie viel Gewinn ein Verkauf von z. B. 20 Stück tatsächlich realisiert – erst recht nicht mit der 30 % Teilfreistellung für Aktien-ETFs.

Gain Harvester rechnet das für dich aus.

## Funktionen

- **Import** des Trade-Republic-`Transaktionsexport.csv` per Drag & Drop (Käufe, Sparpläne, Saveback, Verkäufe, Dividenden, Zinsen).
- **FIFO-Einstand** pro Tranche inkl. Kaufgebühren.
- **Aktuelle Kurse** automatisch von Tradegate bzw. Yahoo Finance – oder manuell eingeben.
- **Drei Modi**: Freibetrag ausschöpfen, fester steuerpflichtiger Gewinn oder **Auszahlung** (gewünschter Netto-Betrag nach Gebühren und Steuer).
- **Automatischer Verkaufsplan**: erreicht dein Ziel mit möglichst wenig Verkaufsvolumen bzw. – bei Auszahlungen – mit möglichst wenig Steuer, und vermeidet Mini-Orders, bei denen die Ordergebühr den Gewinn auffrisst.
- **Visuelle FIFO-Balken**: Du siehst je Position genau, welche Tranchen verkauft werden.
- **Manuelle Mengen** per Schieberegler – der Plan füllt den Rest mit den anderen Positionen auf.
- **Vollständige Gewinnrechnung**: Erlös − Einstand − Gebühren = Gewinn → steuerfrei (Teilfreistellung) → steuerpflichtig → aus dem Freibetrag → Kapitalertragsteuer, Solidaritätszuschlag und Kirchensteuer einzeln → Netto-Auszahlung.
- **Kirchensteuer wählbar**: keine, 8 % (Bayern, Baden-Württemberg) oder 9 % (übrige Bundesländer) – inklusive der dadurch leicht sinkenden Kapitalertragsteuer.
- **Interaktives Kreisdiagramm** „Wohin geht das Geld?“: Einstand, Gewinn nach Steuern, Gebühren, Kapitalertragsteuer, Soli und Kirchensteuer – bezogen auf den Verkaufserlös oder auf den Gewinn.
- **Bereits genutzter Freibetrag** wird aus dem Export geschätzt (realisierte Gewinne, Dividenden, Zinsen des Jahres).
- Deutsch / Englisch, Hell- / Dunkelmodus.

## Installation & Start

**Voraussetzung:** [Python 3.10 oder neuer](https://www.python.org/downloads/). Es werden **keine zusätzlichen Pakete** benötigt – nur die Python-Standardbibliothek.

1. Ordner herunterladen bzw. kopieren.
2. Starten:
   - **Windows:** Doppelklick auf `start.bat`
   - **Alle Systeme** (im Projektordner):
     ```bash
     python -m gain_harvester
     ```
3. Der Browser öffnet sich automatisch unter <http://127.0.0.1:8765>.

Zum Beenden das (minimierte) Konsolenfenster „Gain Harvester“ schließen bzw. `Strg+C` drücken.

### Erst mal ausprobieren: Demo

Ohne eigene Daten kannst du die App mit einem erfundenen Beispieldepot testen:

- **Windows:** Doppelklick auf `start_demo.bat`
- **Alle Systeme:**
  ```bash
  python demo/make_demo.py
  python -m gain_harvester --port 8766 --home demo
  ```

Die Demo nutzt eigene Einstellungen im Ordner `demo/` und berührt deine echten Daten nicht. Alle Screenshots in dieser Anleitung stammen aus der Demo.

## So benutzt du die App

### 1. Transaktionsexport laden

Lade in Trade Republic (App oder Web, im Profil-Bereich) den **Transaktionsexport als CSV** herunter. Ziehe die Datei in das Fenster oder füge den Dateipfad ein. Beim nächsten Start wird die zuletzt genutzte Datei automatisch wieder geladen.

![Startbildschirm](docs/screenshots/00_start.png)

Danach werden die Kurse automatisch geladen (älter als eine Stunde → neu abfragen). Über **Kurse aktualisieren** kannst du sie jederzeit neu laden.

### 2. Ziel festlegen

Oben links wählst du, was du erreichen willst:

| Modus | Bedeutung |
|---|---|
| **Freibetrag ausschöpfen** | Ziel = Sparerpauschbetrag − bereits genutzt. „Bereits genutzt“ wird aus dem Export geschätzt (realisierte Gewinne, Dividenden und Zinsen des Steuerjahres). Hast du einen genaueren Wert (z. B. aus der Steuerübersicht von Trade Republic), trag ihn einfach ein. |
| **Fester Gewinn** | Du gibst direkt vor, wie viel **steuerpflichtigen** Gewinn du realisieren möchtest. |
| **Auszahlung** | Für die Entnahmephase: Du gibst ein, wie viel **netto** auf dem Konto ankommen soll. Die App verkauft so viel, dass nach Ordergebühren und geschätzter Steuer genau dieser Betrag übrig bleibt, und wählt dafür zuerst die Tranchen mit dem geringsten Gewinnanteil. Der noch freie Freibetrag wird dabei automatisch berücksichtigt. |

Außerdem wählst du die **Kirchensteuer** (keine / 8 % / 9 %). Unter **Einstellungen** findest du Steuerjahr, Teilfreistellung (Standard 30 % für Aktien-ETFs) und Ordergebühr (Standard 1 €).

> **Tipp:** Hast du den Freibetrag auf mehrere Banken verteilt, trage als Sparerpauschbetrag nur den Anteil ein, der bei Trade Republic per Freistellungsauftrag hinterlegt ist.

Rechts siehst du sofort, wie sich der Freibetrag füllt (bzw. bei Auszahlungen, wie viel netto ankommt), und die komplette Gewinnrechnung des Plans.

Darunter zeigt das Kreisdiagramm **„Wohin geht das Geld?“**, wie sich der Verkaufserlös (bzw. mit dem Umschalter „Gewinn“: der realisierte Gewinn) aufteilt. Fahr mit der Maus über ein Segment oder einen Legendeneintrag, um Betrag und Anteil zu sehen. Auf Basis des Erlöses sind die Steuern meist nur ein schmales Segment, weil der größte Teil des Erlöses dein eingezahltes Kapital ist – auf Basis des Gewinns werden die Abgaben deutlicher.

Beispiel Auszahlung: 11.000 € netto mit 9 % Kirchensteuer. Der freie Freibetrag deckt 818,75 € des steuerpflichtigen Gewinns; auf die restlichen 101,86 € fallen 24,90 € Kapitalertragsteuer, 1,37 € Soli und 2,24 € Kirchensteuer an:

![Auszahlung](docs/screenshots/07_auszahlung.png)

### 3. Verkaufsorders ablesen

Die Liste **Deine Verkaufsorders** ist das Ergebnis: Welche Position, wie viele Stück, ungefährer Erlös, realisierter Gewinn, steuerpflichtiger Anteil und wie viel davon der Freibetrag abdeckt. Stückzahl und ISIN lassen sich per Klick kopieren.

![Verkaufsorders](docs/screenshots/02_verkaufsorders.png)

### 4. Positionen im Detail

![Bedienung: über Tranchen fahren und Verkaufsmenge mit dem Schieberegler ändern](docs/demo.gif)

*Über die Tranchen fahren zeigt Kaufdatum, Einstand und Gewinn jeder Tranche. Mit dem Schieberegler legst du eine eigene Verkaufsmenge fest – Balken und Rechnung aktualisieren sich sofort; „Plan“ setzt zurück auf automatisch.*

Jede Position hat eine eigene Karte:

- **FIFO-Balken:** jede Tranche ein Segment, links die älteste. Kräftig = wird verkauft, blass = bleibt, rot = Tranche liegt im Minus. Die Markierung zeigt, bis zu welchem Kaufdatum verkauft wird. Fahr mit der Maus über ein Segment für Details.
- **Schieberegler / Eingabefeld:** eigene Stückzahl festlegen (*manuell*). Der Plan verteilt den Rest des Ziels auf die übrigen Positionen. *Plan* setzt zurück auf automatisch.
- **„im Plan“-Schalter:** Position komplett aus dem automatischen Plan herausnehmen.
- **Rechenkette:** Erlös − Einstand (FIFO) − Gebühr = realisierter Gewinn − steuerfrei = steuerpflichtig → aus dem Freibetrag.
- **✎ am Kurs:** Kurs manuell eingeben, falls keine Quelle einen liefert (leer lassen = zurück auf automatisch).

![Positionskarte](docs/screenshots/03_position.png)

Mit **Tranchen anzeigen** siehst du alle Käufe einzeln – inklusive wie viel aus jeder Tranche verkauft wird und wie sich der steuerpflichtige Gewinn aufsummiert:

![Tranchen](docs/screenshots/04_tranchen.png)

Positionen im Minus werden vom Plan nicht angetastet:

![Position im Verlust](docs/screenshots/05_position_verlust.png)

### 5. Orders aufgeben

Gain Harvester führt keine Transaktionen aus und hat keinen Zugriff auf dein Depot. Ob und was du verkaufst, entscheidest allein du – die Orders gibst du selbst in Trade Republic auf. Der tatsächliche Ausführungskurs weicht vom angezeigten Kurs ab; plane einen kleinen Puffer ein und prüfe nach dem Verkauf in der Steuerübersicht von Trade Republic, wie viel Freibetrag tatsächlich verbraucht wurde.

Hell / Englisch – umschaltbar oben rechts:

![Hell und Englisch](docs/screenshots/06_light_english.png)

## Wie rechnet die App?

**FIFO (First In, First Out).** Steuerlich gelten bei Girosammelverwahrung immer die zuerst gekauften Anteile als zuerst verkauft (§ 20 Abs. 4 Satz 7 EStG). Die App baut aus allen Käufen Tranchen auf und zieht frühere Verkäufe in dieser Reihenfolge ab.

**Einstand.** Kaufbetrag + Kaufgebühr je Tranche. Verkaufsgebühren mindern den Erlös.

**Teilfreistellung.** Bei Aktien-ETFs (mind. 51 % Aktien) sind 30 % des Gewinns steuerfrei. Ein ETF-Gewinn von 100 € ist also nur mit 70 € steuerpflichtig – und verbraucht auch nur 70 € des Freibetrags. Einzelaktien: 0 % Teilfreistellung.

```
Erlös − Einstand (FIFO) − Gebühr      = realisierter Gewinn
realisierter Gewinn × (1 − Teilfreistellung) = steuerpflichtiger Gewinn
steuerpflichtiger Gewinn − Freibetrag  = zu versteuern
```

**Steuern auf den zu versteuernden Betrag.** Kapitalerträge werden pauschal mit der **Abgeltungsteuer** besteuert. Die Bank behält sie als **Kapitalertragsteuer** ein, dazu kommen Solidaritätszuschlag und ggf. Kirchensteuer:

| | ohne Kirchensteuer | 8 % Kirchensteuer | 9 % Kirchensteuer |
|---|---|---|---|
| Kapitalertragsteuer | 25,00 % | 24,51 % | 24,45 % |
| Solidaritätszuschlag (5,5 % der KapESt) | 1,375 % | 1,348 % | 1,345 % |
| Kirchensteuer (8 % / 9 % der KapESt) | – | 1,961 % | 2,200 % |
| **Gesamt** | **26,375 %** | **27,819 %** | **27,995 %** |

Mit Kirchensteuer sinkt die Kapitalertragsteuer leicht, weil die Kirchensteuer als Sonderausgabe abziehbar ist: Kapitalertragsteuer = zu versteuernder Betrag ÷ (4 + Kirchensteuersatz) (§ 32d Abs. 1 EStG). Der Solidaritätszuschlag fällt auf Kapitalerträge auch nach 2021 weiter an – die Freigrenze für den Soli gilt hier nicht, solange keine Günstigerprüfung in der Steuererklärung erfolgt.

**Der Planer – Freibetrag / fester Gewinn.** Gesucht ist die Kombination von Verkäufen, die den steuerpflichtigen Zielgewinn **nach Gebühren** erreicht und dabei möglichst wenig verkauft. Dazu vergleicht die App Schritt für Schritt, welche Position den meisten steuerpflichtigen Gewinn **pro verkauftem Euro** bringt – immer unter Einhaltung der FIFO-Reihenfolge innerhalb jeder Position. Eine zusätzliche Order lohnt nur, wenn sie trotz der Gebühr besser ist, als bei einer bereits geplanten Position etwas mehr zu verkaufen.

**Der Planer – Auszahlung.** Hier ist es umgekehrt: Die App nimmt Tranche für Tranche immer die mit dem **geringsten** steuerpflichtigen Gewinn pro Euro (Tranchen im Minus zuerst), wieder unter Einhaltung von FIFO. Dann sucht sie den Verkaufsbetrag, bei dem gilt:

```
Erlös − Ordergebühren − geschätzte Steuer = gewünschte Auszahlung
```

**Verlustverrechnung.** In der Steuerschätzung werden Verluste aus Einzelaktien nur mit Gewinnen aus Einzelaktien verrechnet (Aktienverlusttopf); ein verbleibender Aktienverlust mindert die Steuer auf ETF-Gewinne nicht.

**Bereits genutzter Freibetrag** (Schätzung): realisierte Gewinne des Jahres (ETFs mit Teilfreistellung) + Dividenden (vor Quellensteuer) + Zinsen.

## Kursdaten

| Quelle | Wie |
|---|---|
| **Tradegate** | Börse in Berlin, Kurse in EUR. Letzter Kurs; wenn der weit außerhalb der aktuellen Spanne liegt, die Mitte aus Geld/Brief. |
| **Yahoo Finance** | Fallback. Sucht die ISIN, bevorzugt EUR-Börsen, rechnet andere Währungen per Wechselkurs in EUR um. |
| **Manuell** | Über ✎ an der Position. Bleibt erhalten, bis du „Kurse aktualisieren“ klickst. |

Die Kurse sind nicht minutengenau, für die Planung aber ausreichend. Der tatsächliche Verkaufskurs weicht etwas ab – rechne mit einem kleinen Puffer.

## Kommandozeile

Für Skripte oder ohne Browser gibt es eine Kommandozeilen-Version:

```bash
# Kurse holen und Plan für den Freibetrag
python -m gain_harvester.cli Transaktionsexport.csv --fetch --allowance 1000

# genau 500 € steuerpflichtigen Gewinn, nur aus einer Position
python -m gain_harvester.cli Transaktionsexport.csv --gain 500 --only IE00B4L5Y983

# Auszahlung: 2.000 € netto nach Gebühren und geschätzter Steuer
python -m gain_harvester.cli Transaktionsexport.csv --withdraw 2000

# Hilfe
python -m gain_harvester.cli --help
```

Weitere Optionen: `--church 0|8|9` (Kirchensteuer), `--used`, `--allowance-total` (Freibetrag für die Steuerschätzung bei `--withdraw`, Standard 1000), `--year`, `--tfs`, `--tfs-for ISIN=RATE`, `--sell-fee`, `--lang en`.

Server-Optionen: `python -m gain_harvester --port 8765 --no-browser --home <Ordner>` (`--home` legt fest, wo Einstellungen, Kurse und hochgeladene Exporte gespeichert werden; Standard: `userdata/`).

## Dateien & Datenschutz

```
Gain_Harvester/
├── gain_harvester/        der Programmcode (Python-Paket)
│   ├── __main__.py        Einstieg: python -m gain_harvester
│   ├── server.py          Web-Server (nur 127.0.0.1) + API
│   ├── portfolio.py       CSV-Import, FIFO, Planer
│   ├── prices.py          Kursabfrage (Tradegate, Yahoo)
│   ├── i18n.py            Texte Deutsch / Englisch
│   ├── cli.py             Kommandozeilen-Version
│   └── web/               Oberfläche (HTML/CSS/JS, keine externen Bibliotheken)
├── demo/
│   └── make_demo.py       erzeugt ein erfundenes Beispieldepot
├── docs/                  Screenshots und Animation für diese Anleitung
├── userdata/              deine persönlichen Daten (wird beim ersten Start angelegt)
├── start.bat              Start (Windows)
└── start_demo.bat         Demo starten (Windows)
```

Alles, was beim Benutzen entsteht, landet in **`userdata/`** – diesen Ordner solltest du **nie weitergeben** (er steht in `.gitignore`):

- `settings.json` – Einstellungen und Pfad zu deinem Export
- `prices.csv` – Kurse deiner Positionen
- `exports/` – Kopien hochgeladener Transaktionsexporte

Willst du das Projekt weitergeben, lösche vorher `userdata/` (bzw. gib nur die übrigen Dateien weiter).

Der Server lauscht ausschließlich auf `127.0.0.1` und lehnt Anfragen von anderen Hosts ab. Ins Internet gehen nur die Kursabfragen mit der jeweiligen ISIN.

## Grenzen

- **Vorabpauschale** (thesaurierende ETFs) ist nicht im Export enthalten und wird nicht berücksichtigt. Sie wurde bereits versteuert und mindert beim Verkauf den Gewinn – der tatsächlich steuerpflichtige Gewinn fällt also eher etwas **niedriger** aus.
- **Verlustverrechnung** ist vereinfacht: Der Aktienverlusttopf wird für die geplanten Verkäufe berücksichtigt, aber nicht Verlustvorträge aus Vorjahren oder Verluste, die du in diesem Jahr schon realisiert hast.
- **Steuerschätzung** nimmt an, dass die Bank die Steuer genau nach diesen Regeln einbehält. Die tatsächliche Abrechnung kann abweichen (z. B. anrechenbare Quellensteuer, Verlusttöpfe, Günstigerprüfung).
- Teilfreistellung gilt pauschal für alle ETFs (Standard 30 %). Für Misch- oder Anleihe-ETFs anpassen (CLI: `--tfs-for`).
- Nur das Trade-Republic-Exportformat wird unterstützt. Depotüberträge ohne Kauf-Transaktionen fehlen im Export und damit in der Rechnung.
- Derivate (Optionsscheine, Knock-outs) werden ignoriert.

## Haftungsausschluss

Gain Harvester ist ein privat entwickeltes Rechenwerkzeug und wird **ohne jede Gewährleistung** zur Verfügung gestellt.

- **Keine Beratung.** Die App und diese Anleitung stellen **keine Steuerberatung, Rechtsberatung, Anlageberatung oder Finanzberatung** dar und ersetzen diese nicht. Es werden keine Empfehlungen ausgesprochen, bestimmte Wertpapiere zu kaufen, zu verkaufen oder zu halten. Die angezeigten „Verkaufsorders“ sind reine Rechenergebnisse für das von dir eingestellte Ziel.
- **Keine Gewähr.** Alle Berechnungen sind Schätzungen. Für Richtigkeit, Vollständigkeit und Aktualität – insbesondere der Kurse, der steuerlichen Annahmen und der Ergebnisse – wird keine Gewähr übernommen. Steuerregeln können sich ändern und hängen von deiner persönlichen Situation ab.
- **Eigene Verantwortung.** Jede Entscheidung, Wertpapiere zu verkaufen oder zu kaufen, triffst du selbst und auf eigenes Risiko. Prüfe alle Zahlen vor dem Handeln selbst und wende dich bei steuerlichen Fragen an eine Steuerberaterin bzw. einen Steuerberater oder an das zuständige Finanzamt.
- **Keine Haftung.** Soweit gesetzlich zulässig, wird keine Haftung für Schäden, Verluste oder steuerliche Nachteile übernommen, die aus der Nutzung der App entstehen.
- **KI-generierter Code.** Die Software wurde mit KI (Claude Opus 5.5, Anthropic) erstellt und von mir geprüft, aber nicht unabhängig getestet. Trotz Sorgfalt können Programm- und Rechenfehler enthalten sein.
- **Keine Verbindung zu Trade Republic.** Gain Harvester ist ein unabhängiges Projekt und steht in keiner Verbindung zur Trade Republic Bank GmbH, zu Tradegate oder zu Yahoo.
