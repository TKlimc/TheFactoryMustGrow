# Simulation (ROS2)

Der digitale Zwilling der Fabrik: simuliert das virtuelle Lego-Teil, das durch die Stationen wandert, sowie die Sensor-/Aktor-Signale jeder Station. Läuft dauerhaft und parallel, unabhängig davon, welches externe Protokoll (OpenPLC/S7comm/MQTT) grade einen Trigger auslöst.

## Konzept

- Prozessausführung (z.B. "Waschvorgang") als ROS2 **Action** (Goal → Feedback während simulierter Dauer → Result "fertig")
- Services für einfache Ereignisse ("Einkauf", "verkauft")
- Bedienoberfläche: **RQT** (ROS2-Bordmittel, inkl. eigener Plugins zum manuellen Triggern/Beobachten)

## Stationen (Meilenstein 1)

Input-Lager → Waschmaschine → Trocknungslager → Sortiermaschine → Output-Lager

## Stand

Noch nicht implementiert — folgt in Phase 2.
