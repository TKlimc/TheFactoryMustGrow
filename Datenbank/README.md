# Datenbank (SQL / PostgreSQL)

Zentrale Historie und Datenhaltung der Fabrik: Stationen, Teile/Chargen, Aufträge, Ereignishistorie und Kostensätze. Alle anderen Komponenten (`Simulation`, `Steuerung`, `Werksebene`, ...) schreiben/lesen hierüber, nie direkt gegenseitig.

## Inhalt

- `schema/` — SQL-Migrationen/Schema-Definitionen
- SQL-Logger-Node (`Simulation/src/factory_sql_logger`) — Brücke zwischen Postgres und ROS

## Einkauf & Verkauf auslösen

Einkauf und Verkauf werden in SQL ausgelöst, nicht in ROS (siehe `Simulation/README.md`, Abschnitt
"Wer löst was aus?"):

```sql
NOTIFY einkauf, '{"weight_g": 5000, "supplier": "Resteverwertung GmbH"}';
NOTIFY verkauf, '{"quantity": 500}';
```

Der Logger-Node (`trade_logger.py`, vormals `purchase_logger.py`) hört per `LISTEN einkauf`/`LISTEN verkauf`,
fragt bei Eingang den ROS-Service `price_service` nach dem aktuellen Preis (Einkauf: EUR/kg, Verkauf:
EUR/Stück) und schreibt **zweiphasig**, da der Preis zwar sofort fixiert wird, die physische
Lagerbewegung aber erst nach einer simulierten Verzögerung passiert (Lieferzeit bzw.
Versand-Vorbereitungszeit, siehe `Simulation/README.md`):
- Einkauf: `t_purchase` entsteht **sofort** (Preis fix, "gekauft, noch nicht da"); `t_batch` +
  Buchung in `t_inventory_transaction` (Input-Lager) erst nach der Lieferzeit
- Verkauf: `t_sale` entsteht **sofort** (Preis fix, "verkauft, noch nicht raus"); Buchung(en) in
  `t_inventory_transaction` (Output-Lager, über mehrere Chargen/Varianten verteilt, FIFO nach
  `BatchID`) erst nach der Versand-Vorbereitungszeit — schlägt dann fehl, wenn der Bestand nicht
  mehr ausreicht

"Bestellt/verkauft, aber noch nicht da/raus" ist dadurch einfach abfragbar (z. B. `t_purchase` ohne
zugehörigen `t_batch`-Eintrag) — keine zusätzliche Status-Spalte nötig.

Auslöser dafür ist die Trading-GUI in `ERP/` (manuell, oder automatisierter Einkauf sobald Input-Lager
Kapazität hat — siehe `t_warehouse.Capacity_g`); jeder andere Auslöser (z. B. `psql`) nutzt denselben Kanal.

## Prozessausführungen auslösen

`Waschen`/`Trocknen`/`Sortieren` werden manuell über das CLI-Tool `process_logger`
(`Simulation/src/factory_sql_logger`) ausgelöst — simuliert den künftigen realen Auslöser
(Mitarbeiter an der Station, später evtl. automatisiert z. B. per QR-Code):

```
ros2 run factory_sql_logger process_logger --process Waschen --batch-id 5
```

Das Tool startet die `ProcessExecution`-Action, schreibt sofort eine `running`-Zeile in
`t_process_execution` und bei Abschluss `Status='done'`/`'aborted'` + die passenden
`t_inventory_transaction`-Buchungen (Verlustanteil bei Waschen/Trocknen, Gewicht→Stückzahl bei
Sortieren nach `t_component_variant`).

## Kostensätze

Umsatz- und Kostenparameter (Umsatz pro Steinart, Lohn, Strom, Material, Miete, Förderungen) werden hier als versionierte Tabelle gepflegt — SQL ist die einzige Quelle der Wahrheit. Snapshots pro Meilenstein liegen als CSV in `Dokumentation/Meilenstein_X/`.

## Stand

- Schema + Stammdaten für Meilenstein 1 stehen (siehe `schema/`), inkl. `Abort_reason` für fehlgeschlagene Prozessausführungen, `t_warehouse.Capacity_g` und `t_sale`
- Testdurchlauf und Constraint-Tests grün (siehe `Datenbank/testdaten/`)
- Einkauf- und Verkauf-Pfad Ende-zu-Ende implementiert, zweiphasig (Preis/Commitment sofort, Lagerbewegung nach Lieferzeit/Versandzeit): `NOTIFY einkauf`/`NOTIFY verkauf` → `trade_logger` (ROS) fragt `price_service` ab → schreibt Buchungen
- Prozesskette (Waschen/Trocknen/Sortieren) schreibt `t_process_execution` + Lagerbuchungen jetzt über `process_logger` (CLI-Tool, manuell ausgelöst)
- Offen: echter Auslöser statt CLI-Tool (z. B. Steuerung/QR-Code), RQT als Bedienoberfläche
