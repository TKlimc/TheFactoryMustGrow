# Glossar

| Begriff | Bedeutung |
|---|---|
| **ISA-95** | Standard-Referenzmodell für die Automatisierungspyramide (Feldebene → Leitebene/SCADA → MES → ERP) |
| **Feldbus** | Kommunikationsnetz zwischen Steuerung und Sensoren/Aktoren bzw. zwischen Steuerungen auf Feldebene |
| **S7comm** | Siemens' proprietäres PLC-Protokoll (TIA Portal/HMI/PLC-zu-PLC), frei nutzbar über die Bibliothek Snap7 |
| **Sparkplug B** | Standardisierte Topic-/Payload-Struktur auf MQTT, speziell für Industrie-/IIoT-Kontexte |
| **Unified Namespace (UNS)** | Architekturmuster: eine zentrale MQTT-Verteilschicht, auf die alle Systeme (SCADA, MES, Dashboards) gleichzeitig zugreifen, statt einzelner Punkt-zu-Punkt-Integrationen |
| **OPC UA** | Herstellerneutraler, offener Automatisierungsstandard für strukturierten Datenaustausch (Client-Server und PubSub) |
| **EtherCAT** | Hart-echtzeitfähiger Industrial-Ethernet-Feldbus (Master-Slave), hier als optionale Hardware-Alternative zu S7comm |
| **IEC 61131-3** | Internationaler Standard für SPS-Programmiersprachen (u.a. Structured Text, Ladder) |
| **ROS2** | Robot Operating System 2 — hier als interner Nachrichtenbus (Topics/Services/Actions) genutzt, nicht nur für Robotik |
| **RQT** | Qt-basiertes ROS2-Bordwerkzeug zur Introspektion/Bedienung von ROS2-Systemen |

*Wird mit dem Projekt weiter ergänzt.*
