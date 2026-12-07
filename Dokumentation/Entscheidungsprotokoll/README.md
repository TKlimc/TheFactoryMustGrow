# Entscheidungsprotokoll (ADRs)

Kurze "Warum X statt Y"-Einträge, projektweit gültig (nicht pro Meilenstein).

## Bisherige Entscheidungen

- **OpenPLC statt CODESYS** — CODESYS-IDE ist Windows-only, Linux-Runtime-Lizenzen außerhalb Raspberry Pi kostenpflichtig. OpenPLC ist komplett Open Source und läuft im Container.
- **S7comm statt EtherCAT für die Stationskopplung** — EtherCAT braucht für echte Slaves dedizierte Hardware (ESC-Chip, z.B. LAN9252) und Daisy-Chain-Verkabelung. S7comm (via `python-snap7`) simuliert Client UND Server rein in Software, ohne Hardware-Bedarf. EtherCAT bleibt als dokumentierte, hardwarepflichtige Alternative im Plan.
- **MQTT/Sparkplug B statt OPC UA für Linie↔SCADA/MES/Werksebene** — Unified-Namespace-Muster: eine zentrale Verteilschicht statt mehrerer Punkt-zu-Punkt-OPC-UA-Verbindungen.
- **OPC UA verschoben in die Robotik-Phase** — wird für Kamera↔Roboter-Kommunikation gebraucht, aktuell keine Priorität.
- **SQL zuerst als Einstiegspunkt** — niedrigste Einstiegshürde, Datenmodell steht fest, bevor andere Komponenten dagegen schreiben.
- **Kostensätze in SQL, nicht in Excel** — Excel als zweite editierbare Quelle würde unweigerlich von SQL abweichen. Excel/CSV-Exporte pro Meilenstein sind nur dokumentierte Snapshots.
