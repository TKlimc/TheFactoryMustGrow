# Datenbank (SQL / PostgreSQL)

Zentrale Historie und Datenhaltung der Fabrik: Stationen, Teile/Chargen, Aufträge, Ereignishistorie und Kostensätze. Alle anderen Komponenten (`Simulation`, `Steuerung`, `Werksebene`, ...) schreiben/lesen hierüber, nie direkt gegenseitig.

## Inhalt

- `schema/` — SQL-Migrationen/Schema-Definitionen
- SQL-Logger-Node (`Simulation/src/factory_sql_logger`) — Brücke zwischen Postgres und ROS

## Einkauf auslösen

Der Einkauf wird in SQL ausgelöst, nicht in ROS (siehe `Simulation/README.md`, Abschnitt "Wer löst was aus?"):

```sql
NOTIFY einkauf, '{"weight_g": 5000, "supplier": "Resteverwertung GmbH"}';
```

Der Logger-Node hört per `LISTEN einkauf`, fragt bei Eingang den ROS-Service `price_service` nach dem
aktuellen Preis und schreibt danach `t_purchase` + `t_batch` + die Einkaufs-Buchung in `t_inventory_transaction`.
Spätere Auslöser (Auto-Kauf-Skript nach Lagerbestand/Preis, oder eine GUI) nutzen denselben Kanal.

## Kostensätze

Umsatz- und Kostenparameter (Umsatz pro Steinart, Lohn, Strom, Material, Miete, Förderungen) werden hier als versionierte Tabelle gepflegt — SQL ist die einzige Quelle der Wahrheit. Snapshots pro Meilenstein liegen als CSV in `Dokumentation/Meilenstein_X/`.

## Stand

- Schema + Stammdaten für Meilenstein 1 stehen (siehe `schema/`), inkl. `Abort_reason` für fehlgeschlagene Prozessausführungen
- Testdurchlauf und Constraint-Tests grün (siehe `Datenbank/testdaten/`)
- Einkauf-Pfad Ende-zu-Ende getestet: `NOTIFY einkauf` → `purchase_logger` (ROS) fragt `price_service` ab → schreibt `t_purchase`/`t_batch`/Buchung
- Offen: Prozesskette (Waschen/Trocknen/Sortieren) schreibt `t_process_execution` noch nicht automatisch — der Logger deckt bisher nur den Einkauf ab
