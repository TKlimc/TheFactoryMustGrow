# ERP (Bedienoberflächen, ROS2 + PostgreSQL)

Die oberste ISA-95-Ebene (Feldebene → Leitebene/SCADA → MES → **ERP**): hier sitzen die
Menschen, die Geschäftsentscheidungen treffen — aktuell die Einkaufsabteilung, die
Rohware kauft und Lagerbestand verkauft. Bewusst getrennt von `Simulation` (digitaler
Zwilling/Feldebene) und `Datenbank` (Historie/Kostensätze), damit künftige
Bedienoberflächen (Qualitätskontrolle, Montage/Verkauf, ...) einen eigenen,
unabhängig wachsenden Ort haben, statt sich in andere Packages zu mischen.

## Konzept

- Jede GUI ist ein eigenständiges Fenster (Tkinter), kein RQT-Plugin — da sie direkt
  gegen Postgres liest/schreibt (Lagerbestand, Kapazität, Buchungen auslösen) und nicht
  nur gegen ROS-Services/Topics
- Lagerbestand wird direkt per SQL abgefragt (`v_inventory`, `t_warehouse.Capacity_g`) —
  wie eine echte Firma ihr ERP befragt, nicht über ROS
- Markt-/Simulationswerte (aktueller Preis) kommen weiterhin per ROS-Service aus
  `Simulation` (`factory_sim`/`price_service`)
- Käufe/Verkäufe werden wie in `Datenbank/README.md` beschrieben per `NOTIFY` ausgelöst,
  nicht direkt in Tabellen geschrieben — dieselbe Schnittstelle wie bei jedem anderen
  Auslöser (`psql`, später ggf. Steuerung)

## Packages

- `src/factory_hmi` — `trading_gui.py`: Trading-Arbeitsplatz Einkauf/Verkauf (Meilenstein 1)

## Container / Dev-Setup

Läuft im selben `ros2`-Container wie `Simulation` (siehe `docker-compose.yml`, zusätzlicher
Mount `./ERP:/workspace/ERP`) — ein `colcon build` im Container baut beide Verzeichnisse.
X11-Setup wie in `Simulation/README.md` (`xhost +local:docker` auf dem Host).

## Stand

- `factory_hmi/trading_gui.py` implementiert: Preis-/Bestandsanzeige, manueller
  Kauf-/Verkauf-Button, automatischer Kauf-Modus (löst aus, sobald Input-Lager Kapazität
  hat)
- Offen: weitere Bedienoberflächen für spätere Meilensteine (Qualitätskontrolle,
  Montage/Verkauf)
