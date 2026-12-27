# TheFactoryMustGrow

Lernprojekt: eine simulierte Lego-Recycling-Fabrik, die über mehrere Geschäfts-Meilensteine wächst — genutzt, um SQL, SPS-Programmierung, Feldbus-Kommunikation (S7comm, optional EtherCAT), MQTT/Sparkplug B und später ROS2-Robotik/OPC UA praktisch zu lernen.

Der vollständige Plan (Architektur, Protokoll-Entscheidungen, Geschäfts-Roadmap) liegt in `Dokumentation/README.md`.

## Ordnerübersicht

| Ordner | Funktion | Technologie |
|---|---|---|
| [`Datenbank/`](Datenbank/README.md) | Historie, Schema, Aufträge, Kostensätze | SQL / PostgreSQL |
| [`Simulation/`](Simulation/README.md) | Digitaler Zwilling, virtuelles Lego-Teil, Prozesszeiten | ROS2 |
| [`ERP/`](ERP/README.md) | Bedienoberflächen für Geschäftsentscheidungen (Einkauf/Verkauf, ...) | ROS2 (rclpy) + Tkinter |
| [`Steuerung/`](Steuerung/README.md) | SPS-Logik (Stations-FSMs, Ampel) | OpenPLC, IEC 61131-3 |
| [`Feldbus/`](Feldbus/README.md) | Stationskopplung zwischen SPSen | S7comm (Alt.: EtherCAT) |
| [`Werksebene/`](Werksebene/README.md) | Verteilschicht Linie↔SCADA/MES | MQTT, Sparkplug B |
| [`Robotik/`](Robotik/README.md) | Montageroboter, Kamera (später) | ROS2, OPC UA |
| [`Dokumentation/`](Dokumentation/README.md) | Zusammenfassung, Diagramme, Meilenstein-Historie | — |

## Status

Aktuell: Grundgerüst (Phase 0) + Datenbank-Schema (Phase 1) für **Meilenstein 1 — Gebrauchthandel-Grundlinie**.
