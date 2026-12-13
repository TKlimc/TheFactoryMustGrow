# Meilenstein 0 — Gründung

Alles, was vor dem ersten Wareneinkauf passiert: Projekt-/Firmensetup selbst, noch kein Geschäftsbetrieb. Enthält die technische Grundlage (Repo-Struktur, Tooling, Git/GitHub-Anbindung), nicht die eigentliche Lego-Verarbeitungslinie.

## Inhalt dieses Meilensteins

- Projektstruktur (funktionale Ordner + README-Platzhalter)
- Nix-Flake für System-Tools
- Git-Repository + GitHub-Verknüpfung, Branch-Workflow (ein Branch pro Meilenstein, Merge via Pull Request)
- `docker-compose.yml`-Grundgerüst

## Diagramme

Entfällt größtenteils für diesen Meilenstein — es gibt noch keinen Prozessfluss/Floorplan, da der Geschäftsbetrieb erst mit Meilenstein 1 beginnt.

## Stand

Abgeschlossen. Erledigt:
- Projektstruktur (funktionale Ordner + README-Platzhalter) angelegt
- `flake.nix` (System-Tools: podman, podman-compose, psql-Client) angelegt — Python läuft separat über `.venv`/VS Code
- Git-Repo initialisiert, GitHub-Repo `TKlimc/TheFactoryMustGrow` (öffentlich) angelegt
- Branch-Workflow etabliert: `main` + ein Branch pro Meilenstein, Merge via Pull Request, Branches bleiben nach Merge erhalten
- Branch `meilenstein-0-gruendung` gepusht, PR #1 offen: https://github.com/TKlimc/TheFactoryMustGrow/pull/1
- `docker-compose.yml`-Grundgerüst mit Postgres-Service angelegt (`.env.example` für Zugangsdaten), per `podman-compose up -d` getestet und via `psql` verbunden — läuft über Podman, daher einmalig lokale `~/.config/containers/policy.json` (insecureAcceptAnything) angelegt, nicht Teil des Repos
- Postgres-Daten per Bind-Mount in `Datenbank/data/` (gitignored) statt Named Volume — Daten liegen sichtbar im Projektordner
- ROS2-Container (`Simulation/Dockerfile`) + VS Code Devcontainer für die Simulation vorbereitet
- Erster Entwurf des ER-Diagramms (`Entity-Relationship-Diagramm.drawio`) als Grundlage für das Schema in Meilenstein 1
- Weitere Container (OpenPLC, Mosquitto) folgen erst in späteren Phasen (3 bzw. 5)

### Übergabe an Meilenstein 1
- Branch `meilenstein-1-grundlinie` von `main` abzweigen und mit Phase 1 (Datenbank-Schema) starten
- ER-Diagramm überarbeiten (Tippfehler, fehlende Namensspalten, Stationen/Kostensätze, Bestand vs. Transaktionen) und in `Datenbank/schema/` als SQL umsetzen
- Offen: `id_ed25519` ist als Deploy-Key für ein anderes Repo registriert, deshalb läuft der GitHub-Remote über HTTPS statt SSH — ggf. später klären
