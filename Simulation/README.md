# Simulation (ROS2)

Der digitale Zwilling der Fabrik: simuliert alles Physische, das es real (noch) nicht gibt — das virtuelle Lego-Teil, das durch die Stationen wandert, die Sensor-/Aktor-Signale jeder Station, und externe Faktoren, auf die die Fabrik keinen Einfluss hat. Läuft dauerhaft und parallel, unabhängig davon, welches externe Protokoll (OpenPLC/S7comm/MQTT) grade einen Trigger auslöst.

## Konzept

- Prozessausführung (z.B. "Waschvorgang") als ROS2 **Action** (Goal → Feedback während simulierter Dauer → Result "fertig")
- Einfache Werte auf Anfrage (z.B. aktueller Marktpreis) als ROS2 **Service**
- Bedienoberfläche: **RQT** (ROS2-Bordmittel, inkl. eigener Plugins zum manuellen Triggern/Beobachten) — ersetzt vorerst die SPS als manueller Auslöser, bis `Steuerung` (Phase 3) diese Rolle übernimmt

## Wer löst was aus?

Der Einkauf wird **nicht** von ROS ausgelöst, sondern **in SQL** — per `NOTIFY einkauf, '{"weight_g": ..., "supplier": "..."}'` (manuell, später durch ein Auto-Kauf-Skript nach Lagerbestand/Preis oder eine GUI). Grund: eine Batch-Zeile bekommt ihre ID erst beim echten `INSERT` in Postgres (`SERIAL`) — der Schreibvorgang muss also dort passieren, wo die ID entsteht, nicht vorher in ROS. ROS liefert über `price_service` nur den aktuellen Preis; den eigentlichen Einkauf (Preis abfragen + `t_purchase`/`t_batch`/Buchung schreiben) führt der SQL-Logger-Node aus, sobald er die `NOTIFY` empfängt. Details siehe `Datenbank/README.md`.

## Was wird simuliert?

Alles, was in echt ein physikalischer/externer Fakt wäre, den es ohne reale Anlage und ohne reale Marktdaten nicht gibt:

- **Einkaufs- und Verkaufspreise** — externer, nicht kontrollierbarer Marktwert (anders als die internen Kostensätze Lohn/Strom/Miete, die bewusst in SQL versioniert bleiben, siehe `Dokumentation/Entscheidungsprotokoll`)
- **Laufzeiten der Anlagen** — wie lange Waschen/Trocknen/Sortieren dauern
- **Fehlerwahrscheinlichkeiten** — ob/wann eine Anlage ausfällt oder ein Vorgang abbricht

## Architektur

Drei getrennte Schichten, damit es übersichtlich bleibt:

- **`factory_sim/simulation_core.py`** — reine Python-Funktionen ohne ROS-Abhängigkeit (Preiskurve, Prozessdauer, Fehlerwahrscheinlichkeit). Einzeln testbar, ein Ort für alle Simulations-Algorithmen.
- **Nodes** (Action-Server, Preis-Service, ...) — bewusst dünn: nehmen ROS-Anfragen entgegen, rufen `simulation_core` auf, geben das Ergebnis zurück. Keine Simulationslogik direkt im Node.
- **Launch-Datei** — startet alle Nodes zusammen und bündelt die Start-Parameter (Werte, nicht Algorithmen) an einer Stelle.

## Stationen (Meilenstein 1)

Input-Lager → Waschmaschine → Trocknungslager → Sortiermaschine → Output-Lager

## Container / Dev-Setup

- Läuft als eigener Container (`Simulation/Dockerfile`, Basis `ros:jazzy-ros-base` + `rqt` — bewusst kein `desktop`-Image, da RViz/Gazebo/Demos hier nicht gebraucht werden), als `ros2`-Service in der root `docker-compose.yml`
- VS Code Devcontainer (`.devcontainer/devcontainer.json`) hängt sich an denselben Service — Projekt in VS Code öffnen → "Reopen in Container"
- `network_mode: host`, damit DDS-Discovery (UDP-Multicast) und der Zugriff auf Postgres/X11 des Hosts ohne Port-Mapping funktionieren
- Für RQt-GUI aus dem Container: einmalig auf dem Host `xhost +local:docker` ausführen (Host-Setup, nicht Teil des Repos)

## Stand

- Container/Devcontainer-Grundgerüst steht
- Action-Interface `factory_sim_msgs/action/ProcessExecution` + Action-Server (`factory_sim/process_execution_server.py`) implementiert und getestet (Goal/Feedback/Result, Verzögerung, Ablehnung unbekannter Prozesse, Abbruch inkl. `Abort_reason`)
- `simulation_core.py` (Prozessdauer, Verzögerung, Fehlerwahrscheinlichkeit, Preiskurve) + Service-Interface `GetCurrentPrice` + `price_service.py` implementiert und getestet
- Launch-Datei (`launch/factory_sim.launch.py`) startet beide Nodes zusammen
- SQL-Logger-Node (`factory_sql_logger`, eigenes Package, `purchase_logger.py`) implementiert und Ende-zu-Ende getestet: `NOTIFY einkauf` in Postgres → Preis von `price_service` geholt → `t_purchase`/`t_batch`/Einkaufs-Buchung atomar geschrieben, inkl. Fehlerbehandlung bei ungültigem Payload. Details und Beispiel siehe `Datenbank/README.md`.
- Offen: Prozesskette (Waschen/Trocknen/Sortieren) ist nur in ROS getestet, noch nicht mit dem Logger verbunden (d.h. `t_process_execution` wird dafür noch nicht automatisch beschrieben) — ebenso der Einkauf-Auslöser selbst (Auto-Kauf-Skript/GUI) und RQT als Bedienoberfläche
