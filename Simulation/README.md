# Simulation (ROS2)

Der digitale Zwilling der Fabrik: simuliert das virtuelle Lego-Teil, das durch die Stationen wandert, sowie die Sensor-/Aktor-Signale jeder Station. Läuft dauerhaft und parallel, unabhängig davon, welches externe Protokoll (OpenPLC/S7comm/MQTT) grade einen Trigger auslöst.

## Konzept

- Prozessausführung (z.B. "Waschvorgang") als ROS2 **Action** (Goal → Feedback während simulierter Dauer → Result "fertig")
- Services für einfache Ereignisse ("Einkauf", "verkauft")
- Bedienoberfläche: **RQT** (ROS2-Bordmittel, inkl. eigener Plugins zum manuellen Triggern/Beobachten)

## Stationen (Meilenstein 1)

Input-Lager → Waschmaschine → Trocknungslager → Sortiermaschine → Output-Lager

## Container / Dev-Setup

- Läuft als eigener Container (`Simulation/Dockerfile`, Basis `ros:jazzy-ros-base` + `rqt` — bewusst kein `desktop`-Image, da RViz/Gazebo/Demos hier nicht gebraucht werden), als `ros2`-Service in der root `docker-compose.yml`
- VS Code Devcontainer (`.devcontainer/devcontainer.json`) hängt sich an denselben Service — Projekt in VS Code öffnen → "Reopen in Container"
- `network_mode: host`, damit DDS-Discovery (UDP-Multicast) und der Zugriff auf Postgres/X11 des Hosts ohne Port-Mapping funktionieren
- Für RQt-GUI aus dem Container: einmalig auf dem Host `xhost +local:docker` ausführen (Host-Setup, nicht Teil des Repos)

## Stand

Container/Devcontainer-Grundgerüst vorbereitet — eigentliche Implementierung (Stationen, Actions/Services) folgt in Phase 2.
