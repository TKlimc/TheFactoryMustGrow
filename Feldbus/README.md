# Feldbus (S7comm, Alternative: EtherCAT)

Kopplung zwischen zwei eigenständigen, unabhängigen SPSen innerhalb der Linie (Anlage↔Anlage, "Feldebene"). Simuliert über **S7comm** (`python-snap7`, Client und Server rein in Python, kein Hardware-Bedarf) — die technisch "korrektere", aber hardwarepflichtige Alternative wäre ein gemeinsames **EtherCAT**-Netzwerk (Arduino/ESP32 + LAN9252), optional und später nachrüstbar.

## Geplanter Aufbau (Meilenstein 1)

- Simulierte zweite SPS-Stelle (z.B. Sortiermaschine) als `snap7`-Server
- S7comm-Bridge koppelt `Steuerung` und diese zweite Stelle per Handshake ("Teil bereit zur Übergabe" / "übernommen")

## Stand

Noch nicht implementiert — folgt in Phase 4.
