# Steuerung (OpenPLC, IEC 61131-3)

Die eigentliche SPS-Logik der Fabrik, programmiert in Structured Text/Ladder. Läuft als OpenPLC-Container, spricht nativ nur Modbus/DNP3 — ein Modbus-Bridge-Node übersetzt dazu nach ROS2 (bleibt rein intern, wird nie als "gezeigtes" Protokoll nach außen behandelt).

## Geplante Logik (Meilenstein 1)

- Waschmaschine als FSM: IDLE / FÜLLEN / WASCHEN / ABPUMPEN / FERTIG
- Ampel-Logik für Freigabe/Störung (Sicherheitsampel)

## Stand

Noch nicht implementiert — folgt in Phase 3.
