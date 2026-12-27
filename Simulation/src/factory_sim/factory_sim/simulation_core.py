"""Reine Simulationslogik ohne ROS-Abhängigkeit: Prozessdauer, Fehlerwahrscheinlichkeit, Marktpreis.

Alles hier simuliert einen physikalischen oder externen Fakt, den es ohne reale Anlage
bzw. ohne reale Marktdaten nicht gibt. Nodes rufen diese Funktionen nur auf, enthalten
selbst keine Simulationslogik (siehe Simulation/README.md, Abschnitt "Architektur").
"""

import math
import random

# ===== Prozessdauer (Fabrikzeit, Sekunden) =====
# Defaults passend zu Datenbank/testdaten/001_testlauf.sql

DEFAULT_DURATIONS_S = {
    'Waschen': 3600.0,
    'Trocknen': 14400.0,
    'Sortieren': 5400.0,
}

# ===== Fehlerwahrscheinlichkeit pro Prozess =====
# Chance, dass ein einzelner Durchlauf fehlschlägt (Status 'aborted' statt 'done')

DEFAULT_FAILURE_P = {
    'Waschen': 0.02,
    'Trocknen': 0.02,
    'Sortieren': 0.02,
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
