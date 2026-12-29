"""Reine Simulationslogik ohne ROS-Abhängigkeit: Prozessdauer, Fehlerwahrscheinlichkeit, Marktpreis.

Alles hier simuliert einen physikalischen oder externen Fakt, den es ohne reale Anlage
bzw. ohne reale Marktdaten nicht gibt. Nodes rufen diese Funktionen nur auf, enthalten
selbst keine Simulationslogik (siehe Simulation/README.md, Abschnitt "Architektur").
"""

import math
import random
from datetime import datetime, timezone

# ===== Prozessdauer (Fabrikzeit, Sekunden) =====
# Defaults passend zu Datenbank/testdaten/001_testlauf.sql

# TODO (spätere Aufgabe, sobald Kostensätze/Energie-Tracking existieren): Trocknen mit
# Wärme heizt die Halle über Abwärme mit -- sollte im Winter die allgemeinen
# Facility-Heizkosten senken (nicht die Trocknungskosten selbst). Noch nicht umsetzbar,
# da es aktuell keine Kosten-/Energie-Berechnung im Code/SQL gibt.
DEFAULT_TROCKNEN_MIT_WAERME = False  # Schalter -- hier ändern, wirkt auf DEFAULT_DURATIONS_S['Trocknen']
DEFAULT_DURATION_TROCKNEN_MIT_WAERME_S = 3600.0    # 1h
DEFAULT_DURATION_TROCKNEN_OHNE_WAERME_S = 21600.0  # 6h

DEFAULT_DURATIONS_S = {
    'Waschen': 3600.0,
    'Trocknen': DEFAULT_DURATION_TROCKNEN_MIT_WAERME_S if DEFAULT_TROCKNEN_MIT_WAERME
                else DEFAULT_DURATION_TROCKNEN_OHNE_WAERME_S,
    'Sortieren': 7200.0,
    'Einlagern': 3600.0,
    'Versand': 1200.0,
}

# ===== Fehlerwahrscheinlichkeit pro Prozess =====
# Chance, dass ein einzelner Durchlauf fehlschlägt (Status 'aborted' statt 'done')

DEFAULT_FAILURE_P = {
    'Waschen': 0.02,
    'Trocknen': 0.02,
    'Sortieren': 0.02,
    'Einlagern': 0.02,
    'Versand': 0.02,
}


def rolls_failure(probability: float) -> bool:
    """True, wenn ein Durchlauf (zufällig) fehlschlägt."""
    return random.random() < probability


# ===== Verzögerung pro Prozess =====
# Chance, dass ein Durchlauf zwar fertig wird, aber deutlich länger braucht
# (z. B. Störung, die behoben wird, statt zum Abbruch zu führen)

DEFAULT_DELAY_P = {
    'Waschen': 0.1,
    'Trocknen': 0.1,
    'Sortieren': 0.1,
    'Einlagern': 0.1,
    'Versand': 0.1,
}

# Verzögerter Durchlauf dauert das 1,5- bis 3-fache der normalen Dauer
DEFAULT_DELAY_FACTOR_RANGE = (1.5, 3.0)


def rolls_delay(probability: float) -> bool:
    """True, wenn ein Durchlauf (zufällig) verzögert wird."""
    return random.random() < probability


def delay_factor(low: float = DEFAULT_DELAY_FACTOR_RANGE[0],
                  high: float = DEFAULT_DELAY_FACTOR_RANGE[1]) -> float:
    """Faktor, um den sich die Dauer bei einer Verzögerung verlängert."""
    return random.uniform(low, high)


# ===== Marktpreis (Geometric Brownian Motion, wie ein Aktienkurs) =====
# Standardmodell für Preisverläufe: bleibt immer > 0, schwankt sonst frei nach oben/unten.
# mu = Drift (0 = kein Trend), sigma = Volatilität, dt = simulierte Sekunden seit dem letzten Schritt.

DEFAULT_PRICE_START = {
    'kauf': 50.0,      # passend zu Datenbank/testdaten/001_testlauf.sql
    'verkauf': 80.0,   # Platzhalter, in Meilenstein 1 noch ungenutzt (kein Kunde)
}
DEFAULT_PRICE_MU = 0.0
DEFAULT_PRICE_SIGMA = 0.05
# Wie oft (simulierte Sekunden) ein Preis-Tick stattfindet -- unabhängig von dt in next_price()
DEFAULT_PRICE_TICK_S = 60.0


def next_price(price: float, mu: float = DEFAULT_PRICE_MU, sigma: float = DEFAULT_PRICE_SIGMA,
                dt: float = 1.0) -> float:
    """Ein GBM-Schritt (dt = 1 Zeiteinheit). Wie oft real/simuliert getickt wird, bestimmt der Aufrufer."""
    z = random.gauss(0.0, 1.0)
    return price * math.exp((mu - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z)


# ===== Rüstzeit & Transport =====
# Wartezeit vor Beginn eines Prozesses: ein Mitarbeiter muss den nächsten Prozess erst
# starten (variabel) und die Charge muss zwischen Stationen transportiert werden (fix).

DEFAULT_WORKER_START_DELAY_RANGE_MIN = (5.0, 60.0)
DEFAULT_TRANSPORT_TIME_MIN = 10.0


def pre_execution_delay_s() -> float:
    """Wartezeit vor Beginn eines Prozesses: Transport (fix) + Rüstzeit (variabel)."""
    worker_delay_min = random.uniform(*DEFAULT_WORKER_START_DELAY_RANGE_MIN)
    return (DEFAULT_TRANSPORT_TIME_MIN + worker_delay_min) * 60.0


# ===== Temperatur/Jahreszeit =====
# Grundlage für später geplante Heiz-/Stromkosten (folgen erst, sobald es überhaupt
# Kostensätze im Code/SQL gibt). Wirkt schon jetzt auf die Dauer von "Trocknen ohne Wärme".

DEFAULT_TEMP_MEAN_C = 10.0
DEFAULT_TEMP_AMPLITUDE_C = 10.0  # Winter ~0°C, Sommer ~20°C bei den Defaults
DEFAULT_TEMP_COLDEST_DAY_OF_YEAR = 15  # Mitte Januar


def ambient_temperature_c(epoch_seconds: float) -> float:
    """Simulierte Außentemperatur (°C) nach Jahreszeit, aus epoch-artiger Sim-Zeit."""
    day_of_year = datetime.fromtimestamp(epoch_seconds, tz=timezone.utc).timetuple().tm_yday
    phase = 2 * math.pi * (day_of_year - DEFAULT_TEMP_COLDEST_DAY_OF_YEAR) / 365.0
    return DEFAULT_TEMP_MEAN_C - DEFAULT_TEMP_AMPLITUDE_C * math.cos(phase)


# Trocknen ohne Wärme: Dauer hängt zusätzlich von der Außentemperatur ab (kälter -> länger)
DEFAULT_TROCKNEN_OHNE_WAERME_REFERENCE_TEMP_C = 10.0  # bei dieser Temperatur gilt der Basiswert exakt
DEFAULT_TROCKNEN_OHNE_WAERME_TEMP_SENSITIVITY = 0.03  # +3% Dauer je °C kälter als Referenz
DEFAULT_TROCKNEN_OHNE_WAERME_MIN_S = 14400.0  # 4h Untergrenze
DEFAULT_TROCKNEN_OHNE_WAERME_MAX_S = 43200.0  # 12h Obergrenze


def trocknen_ohne_waerme_duration_s(epoch_seconds: float) -> float:
    """Dauer von 'Trocknen ohne Wärme' (Sekunden), temperaturabhängig, geclampt."""
    temp_c = ambient_temperature_c(epoch_seconds)
    deviation = DEFAULT_TROCKNEN_OHNE_WAERME_REFERENCE_TEMP_C - temp_c
    duration = DEFAULT_DURATION_TROCKNEN_OHNE_WAERME_S * (
        1 + DEFAULT_TROCKNEN_OHNE_WAERME_TEMP_SENSITIVITY * deviation
    )
    return min(max(duration, DEFAULT_TROCKNEN_OHNE_WAERME_MIN_S), DEFAULT_TROCKNEN_OHNE_WAERME_MAX_S)


# ===== Lieferzeit Einkauf =====
# Zeit zwischen Bestellung (NOTIFY einkauf) und tatsächlicher Ankunft der Charge.

DEFAULT_PURCHASE_DELIVERY_MEAN_DAYS = 14.0
DEFAULT_PURCHASE_DELIVERY_STD_DAYS = 3.5
DEFAULT_PURCHASE_DELIVERY_MIN_DAYS = 1.0  # Untergrenze, verhindert negative/unrealistische Ausreißer


def purchase_delivery_delay_s() -> float:
    """Normalverteilte Lieferzeit (Tage -> Sekunden), nach unten geclampt."""
    days = random.gauss(DEFAULT_PURCHASE_DELIVERY_MEAN_DAYS, DEFAULT_PURCHASE_DELIVERY_STD_DAYS)
    return max(days, DEFAULT_PURCHASE_DELIVERY_MIN_DAYS) * 86400.0


# ===== Materialverlust pro Prozess =====
# Anteil des Gewichts, der bei einem Prozess verloren geht (Schmutz beim Waschen,
# Wasser beim Trocknen) -- Werte passend zu Datenbank/testdaten/001_testlauf.sql hergeleitet.

DEFAULT_LOSS_FRACTION = {
    'Waschen': 0.01,     # 50g von 5000g in den Testdaten
    'Trocknen': 0.0505,  # 250g von 4950g in den Testdaten (Wasserverlust)
}

# Für die Gewicht -> Stückzahl-Umrechnung bei Sortieren (2x4 Stein, siehe Testdaten)
DEFAULT_WEIGHT_PER_PIECE_G = 2.5
