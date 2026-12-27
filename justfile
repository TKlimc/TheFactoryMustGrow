# TheFactoryMustGrow — Befehle für den Alltag
# Aufruf aus der Nix-Shell (`nix develop`): just <rezept>
# Übersicht: just   (oder: just --list)

db_url := "postgresql://factory:factory@localhost:5432/factorymustgrow"

# Übersicht aller Befehle anzeigen
default:
    @just --list

# Arbeitstag starten: Datenbank hochfahren
start: db-up

# Datenbank starten
db-up:
    podman-compose up -d postgres

# Datenbank komplett neu aufsetzen (Schema + Stammdaten laufen beim Init automatisch)
db-reset:
    podman-compose down
    podman unshare rm -rf Datenbank/data
    podman-compose up -d postgres
    sleep 5
    podman logs factorymustgrow-postgres 2>&1 | grep -E 'running /docker-entrypoint|ERROR|init process complete' || true

# SQL-Dateien in die laufende DB neu laden (ohne Container-Neustart)
db-load:
    psql {{db_url}} -v ON_ERROR_STOP=1 \
      -f Datenbank/schema/001_init.sql \
      -f Datenbank/schema/002_stammdaten.sql

# Testdurchlauf (ein kompletter Batch) in die laufende DB laden
test-load:
    psql {{db_url}} -v ON_ERROR_STOP=1 -f Datenbank/testdaten/001_testlauf.sql

# Negativ-Tests: prüft, dass die Constraints greifen (nach "FAIL" in der Ausgabe suchen)
test-constraints:
    psql {{db_url}} -f Datenbank/testdaten/002_constraint_tests.sql

# SQL-Konsole öffnen
db:
    psql {{db_url}}

# Logs der Datenbank anzeigen
db-logs:
    podman logs -f factorymustgrow-postgres

# ROS2-Container starten und eine Shell darin öffnen
ros:
    podman-compose up -d ros2
    podman exec -it factorymustgrow-ros2 bash

# Trading-GUI Einkauf/Verkauf starten (xhost +local:docker einmalig auf dem Host nötig)
gui-einkauf:
    podman-compose up -d ros2
    podman exec -it factorymustgrow-ros2 bash -c \
      "colcon build && source install/setup.bash && ros2 run factory_hmi trading_gui"

# Laufende Container anzeigen
status:
    podman ps --format "table {{{{.Names}}\t{{{{.Status}}\t{{{{.Ports}}"

# Alles stoppen
down:
    podman-compose down
