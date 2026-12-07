# Datenbank (SQL / PostgreSQL)

Zentrale Historie und Datenhaltung der Fabrik: Stationen, Teile/Chargen, Aufträge, Ereignishistorie und Kostensätze. Alle anderen Komponenten (`Simulation`, `Steuerung`, `Werksebene`, ...) schreiben/lesen hierüber, nie direkt gegenseitig.

## Inhalt

- `schema/` — SQL-Migrationen/Schema-Definitionen
- SQL-Logger-Node (später, Phase 2) — abonniert `Simulation`-Events und schreibt sie ins Schema

## Kostensätze

Umsatz- und Kostenparameter (Umsatz pro Steinart, Lohn, Strom, Material, Miete, Förderungen) werden hier als versionierte Tabelle gepflegt — SQL ist die einzige Quelle der Wahrheit. Snapshots pro Meilenstein liegen als CSV in `Dokumentation/Meilenstein_X/`.

## Stand

Phase 1 — Schema-Entwurf für Meilenstein 1 (siehe `schema/`).
