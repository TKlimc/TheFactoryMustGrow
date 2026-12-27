# Entscheidungsprotokoll (ADRs)

Kurze "Warum X statt Y"-Einträge, projektweit gültig (nicht pro Meilenstein).

## Bisherige Entscheidungen

- **OpenPLC statt CODESYS** — CODESYS-IDE ist Windows-only, Linux-Runtime-Lizenzen außerhalb Raspberry Pi kostenpflichtig. OpenPLC ist komplett Open Source und läuft im Container.
- **S7comm statt EtherCAT für die Stationskopplung** — EtherCAT braucht für echte Slaves dedizierte Hardware (ESC-Chip, z.B. LAN9252) und Daisy-Chain-Verkabelung. S7comm (via `python-snap7`) simuliert Client UND Server rein in Software, ohne Hardware-Bedarf. EtherCAT bleibt als dokumentierte, hardwarepflichtige Alternative im Plan.
- **MQTT/Sparkplug B statt OPC UA für Linie↔SCADA/MES/Werksebene** — Unified-Namespace-Muster: eine zentrale Verteilschicht statt mehrerer Punkt-zu-Punkt-OPC-UA-Verbindungen.
- **OPC UA verschoben in die Robotik-Phase** — wird für Kamera↔Roboter-Kommunikation gebraucht, aktuell keine Priorität.
- **SQL zuerst als Einstiegspunkt** — niedrigste Einstiegshürde, Datenmodell steht fest, bevor andere Komponenten dagegen schreiben.
- **Kostensätze in SQL, nicht in Excel** — Excel als zweite editierbare Quelle würde unweigerlich von SQL abweichen. Excel/CSV-Exporte pro Meilenstein sind nur dokumentierte Snapshots.
- **Einkaufs-/Verkaufspreise in ROS simuliert, nicht in den SQL-Kostensätzen** — Kostensätze (Lohn, Strom, Miete, Förderungen) sind interne, von der Firma kontrollierte Parameter → SQL. Der Marktpreis pro Charge ist dagegen ein externer, nicht kontrollierbarer Fakt — wie eine Prozessdauer oder ein Anlagenausfall etwas, das es ohne reale Anlage/reale Marktdaten nicht gibt. ROS liefert diese "physische Realität" stellvertretend.
- **Simulationslogik getrennt von ROS-Nodes (`simulation_core.py`)** — Nodes bleiben dünne ROS-Wrapper (Goal-/Service-Handling); die eigentlichen Algorithmen (Preiskurve, Prozessdauer, Fehlerwahrscheinlichkeit) liegen in einem gemeinsamen, ROS-freien Python-Modul. Dadurch einzeln ohne laufendes ROS testbar, und alle Simulations-Parameter an einem Ort statt über mehrere Node-Dateien verteilt.
- **Einkauf wird in SQL ausgelöst (`NOTIFY`), nicht als ROS-Service** — eine Batch-Zeile bekommt ihre ID erst beim echten `INSERT` in Postgres (`SERIAL`); der Schreibvorgang muss also dort passieren, wo die ID entsteht, nicht vorher in ROS. Der SQL-Logger-Node hört per `LISTEN` auf den Kanal `einkauf`, fragt bei Eingang den `price_service` nach dem aktuellen Preis und schreibt danach `t_purchase`/`t_batch`/Einkaufs-Buchung. Spätere Auslöser (Auto-Kauf-Skript nach Lagerbestand/Preis, oder eine GUI) nutzen denselben Kanal, statt eigene Schreiblogik zu duplizieren.
