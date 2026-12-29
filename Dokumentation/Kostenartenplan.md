# Kostenartenplan

Sammlung möglicher Kostenarten, die später simuliert werden sollen — projektweit gültig,
nicht an einen Meilenstein gebunden. Erster Schritt der Kosten- und Leistungsrechnung
(KLR): Kostenartenrechnung (hier) → Kostenstellenrechnung/BAB → Kostenträgerrechnung.

Reines Planungsdokument. Die tatsächlichen, aktuell gültigen Sätze werden erst bei
Umsetzung als versionierte Tabelle in SQL gepflegt (siehe `Entscheidungsprotokoll` —
"Kostensätze in SQL, nicht in Excel"); Snapshots davon landen dann als CSV in den
jeweiligen `Meilenstein_X/`-Ordnern.

## Spalten

- **Kostenart** — Name der Kostenart
- **Beschreibung** — was genau darunter fällt
- **Fix/Variabel** — ändert sich die Kostenart mit der Produktionsmenge (variabel, z.B. Strom pro Charge) oder nicht (fix, z.B. Miete)?
- **Einzel-/Gemeinkosten** — direkt einem Produkt zurechenbar (Einzelkosten, z.B. Rohmaterial) oder nur indirekt verteilbar (Gemeinkosten, z.B. Verwaltung)?
- **Kostenstelle** — wo entsteht sie (z.B. Waschmaschine, Lager, Verwaltung)?
- **Einheit** — Bezugsgröße (z.B. EUR/kg, EUR/Stunde, EUR/Monat)

## Kostenarten

| Kostenart | Beschreibung | Fix/Variabel | Einzel-/Gemeinkosten | Kostenstelle | Einheit |
|---|---|---|---|---|---|
| Lohn | Gehalt der einen Person, die aktuell alle Stationen + Einkauf/Verkauf bedient | fix | Gemeinkosten | Gesamtbetrieb | EUR/Monat |
| Strom (Facility) | Beleuchtung, Büro, Sozialräume | fix | Gemeinkosten | Gebäude | EUR/Monat |
| Wasser/Abwasser (Facility) | Mitarbeiter-Sanitäranlagen | fix | Gemeinkosten | Gebäude | EUR/Monat |
| Strom (Fertigung) | Motorstrom während Waschen/Sortieren (feste Laufzeit pro Prozesstyp, unabhängig vom Gewicht) | variabel | Einzelkosten | je Station | EUR/Batch |
| Wasser (Fertigung) | Wasserverbrauch beim Waschvorgang | variabel | Einzelkosten | Waschmaschine | EUR/kg |
| Heizenergie (Trocknung) | Energie für den Trocknungsprozess (feste Laufzeit, unabhängig vom Gewicht) | variabel | Einzelkosten | Trocknungslager | EUR/Batch |
| Reinigungsmittel | Waschmittel/Reiniger für den Waschvorgang | variabel | Einzelkosten | Waschmaschine | EUR/kg |
| Verpackungsmaterial | Verpackung sortierter Ware vor dem Verkauf | variabel | Einzelkosten | Output-Lager | EUR/Stück |
| Miete | Miete für die Fabrikhalle | fix | Gemeinkosten | Gebäude | EUR/Monat |
| Versicherung | Betriebshaftpflicht, Gebäude-/Maschinenversicherung | fix | Gemeinkosten | Gebäude | EUR/Monat |
| Instandhaltung/Wartung | Service, Reparaturen an den Anlagen | variabel | Gemeinkosten | je Station | EUR/Monat |
| Zinsen | Finanzierungskosten, falls Investition über Kredit statt Eigenkapital/Zuschuss | fix | Gemeinkosten | Gesamtbetrieb | EUR/Monat |
| Entsorgung (Schmutzwasser/Abfall) | Reststoffe aus dem Waschvorgang | variabel | Einzelkosten | Waschmaschine | EUR/kg |

*Wird mit dem Projekt weiter ergänzt.*

## Investitionen

Maschinenkäufe sind keine laufende Kostenart, sondern eine einmalige Anschaffung — sie
werden über die Nutzungsdauer verteilt (**Abschreibung/AfA**). Ein Fördermittel/Zuschuss
(z.B. Gründungszuschuss) ist dabei kein eigener Kostenposten, sondern mindert die
Anschaffungskosten, *bevor* die Abschreibung berechnet wird (Nettomethode nach HGB):

```
Nettoinvestition = Anschaffungskosten − Fördermittel
Abschreibung (EUR/Monat) = Nettoinvestition / Nutzungsdauer (Monate)
```

Nur die errechnete Abschreibung wandert als eigene Zeile (fix, je nach Maschine
Einzel- oder Gemeinkosten, Kostenstelle = Station, Einheit EUR/Monat) in die
`Kostenarten`-Tabelle oben — Anschaffungskosten und Fördermittel selbst nicht.

| Investition | Anschaffungskosten | Fördermittel | Nettoinvestition | Nutzungsdauer | Abschreibung (EUR/Monat) |
|---|---|---|---|---|---|
| Waschmaschine | | | | | |
| Trocknungsanlage | | | | | |
| Sortiermaschine | | | | | |

*Wird mit dem Projekt weiter ergänzt.*
