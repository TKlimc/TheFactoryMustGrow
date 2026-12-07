# Werksebene (MQTT, Sparkplug B)

Zentrale Verteilschicht direkt über der Linie (Unified-Namespace-Muster) — ersetzt hier die klassische OPC-UA-Rolle. SCADA/MES, SQL-Historian und Dashboards können sich alle an dieselbe Quelle anschließen, statt einzeln Punkt-zu-Punkt zu integrieren.

## Geplanter Aufbau

- Mosquitto-Broker
- Topic-Schema nach Sparkplug-B-Konvention
- Bridge-Node publiziert Linien-/Stationszustand aus `Simulation`/`Steuerung`

## Stand

Noch nicht implementiert — folgt in Phase 5.
