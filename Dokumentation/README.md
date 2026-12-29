# Dokumentation

Zusammenfassung, Diagramme und die Entwicklung der Fabrik über die Zeit.

## Inhalt

- [`Glossar.md`](Glossar.md) — Fachbegriffe (ISA-95, Sparkplug B, Unified Namespace, S7comm, ...)
- [`Kostenartenplan.md`](Kostenartenplan.md) — Sammlung möglicher Kostenarten für die spätere Simulation (projektweit gültig)
- `Entscheidungsprotokoll/` — ADRs: warum wurde X statt Y gewählt (projektweit gültig)
- `Meilenstein_*/` — pro Geschäfts-Meilenstein: Prozessflussdiagramm, Floorplan, Netzwerktopologie, Zustandsdiagramme, Kostensätze-Snapshot (Stand zu diesem Zeitpunkt)

## Geschäfts-Roadmap (Übersicht)

0. **Gründung** — Projekt-/Firmensetup, noch kein Geschäftsbetrieb
1. **Grundlinie** — Input-Lager → Waschmaschine → Trocknungslager → Sortiermaschine → Output-Lager, nur Einkauf
2. **Sortenvielfalt** — mehrere Steinarten statt nur einer, Sortiermaschine sortiert jetzt nach Typ und Farbe
3. **Kundenaufträge & Chargentrennung** — Kundenaufträge neben Einkauf, keine Vermischung der Chargen
4. **Qualitätskontrolle** — Pass/Fail-Station, Rework/Ausschuss
5. **Automatische Montage & Verkauf** — Montageroboter baut Produkte zusammen und verkauft sie
6. **Varianten & Build-to-Order** — mehrere Produktvarianten nach Kundenwunsch

Details und die zugehörigen technischen Phasen: siehe Plan-Historie (dieses Projekt wurde im Vorfeld ausführlich in einer Planungssession durchdacht — Protokollwahl, Architektur, Roadmap).

## Stand

Meilenstein 1 in Arbeit (Phase 0-1 der technischen Umsetzung).
