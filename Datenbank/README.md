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
EUR/Stück) und schreibt danach:
- Einkauf: `t_purchase` + `t_batch` + Buchung in `t_inventory_transaction` (Input-Lager)
- Verkauf: `t_sale` + Buchung(en) in `t_inventory_transaction` (Output-Lager, je nach Bedarf über mehrere
  Chargen/Varianten verteilt, FIFO nach `BatchID`); schlägt fehl, wenn der Bestand nicht ausreicht

Auslöser dafür ist die Trading-GUI in `ERP/` (manuell, oder automatisierter Einkauf sobald Input-Lager
Kapazität hat — siehe `t_warehouse.Capacity_g`); jeder andere Auslöser (z. B. `psql`) nutzt denselben Kanal.

## Kostensätze

Umsatz- und Kostenparameter (Umsatz pro Steinart, Lohn, Strom, Material, Miete, Förderungen) werden hier als versionierte Tabelle gepflegt — SQL ist die einzige Quelle der Wahrheit. Snapshots pro Meilenstein liegen als CSV in `Dokumentation/Meilenstein_X/`.

## Stand

- Schema + Stammdaten für Meilenstein 1 stehen (siehe `schema/`), inkl. `Abort_reason` für fehlgeschlagene Prozessausführungen, `t_warehouse.Capacity_g` und `t_sale`
- Testdurchlauf und Constraint-Tests grün (siehe `Datenbank/testdaten/`)
- Einkauf- und Verkauf-Pfad Ende-zu-Ende implementiert: `NOTIFY einkauf`/`NOTIFY verkauf` → `trade_logger` (ROS) fragt `price_service` ab → schreibt Buchungen
- Offen: Prozesskette (Waschen/Trocknen/Sortieren) schreibt `t_process_execution` noch nicht automatisch — der Logger deckt bisher nur Einkauf/Verkauf ab
