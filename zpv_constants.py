"""Konstanten: Regler-Grenzen, feste Annahmen, Farben, Namen und Presets."""

# --- Hauptansicht: Paarfamilie --------------------------------------------------------------------------------------------------------
N_PAIR = 20                       # Knoten der Paarfamilie (fest). 2m' + 2 Restmengen je Verteilung, also höchstens 22.
M_MIN, M_MAX, DEFAULT_M = 1, 10, 1
K_OPTIONS = (1, 2, 3, 5, 10, 30, 100)
DEFAULT_K = 1
SEED_MAX, DEFAULT_SEED = 999999, 1
REPEAT_ENOUGH = 1.05              # „Wiederholen reicht“, wenn der beste von k im Mittel höchstens so viel mal OPT kostet
HIT_TARGET = 0.95                 # Trefferchance, für die K Läufe gesucht werden
CURVE_K_MAX = 100

# --- Experiment 2: Reihenfolgeregeln -----------------------------------------------------------------------------------------------------
N_CATALOG = 16                    # Knoten der Katalog-Instanzen (höchstens einige hundert bis 1 000 Restmengen)
N_BIG = 40                        # zweite Spalte der eingefrorenen Tabelle (nicht live)
CATALOG_SIZE = 30                 # Zufalls-Seeds 0 bis 29
PLANTED_GROUPS_E2 = 4
PLANTED_FLIPS_E2 = {16: 8, 40: 20}
LS_STARTS = 20                    # Pivot + einmal Nachbessern: so viele Starts

FAMILIES = ("pair", "p30", "p50", "p70", "planted")
FAMILY_LABELS = {
    "pair": "Paarfamilie aus der Hauptansicht (n = 20)",
    "p30": "Zufallsurteile, 30 % „+“ (n = 16)",
    "p50": "Zufallsurteile, 50 % „+“ (n = 16)",
    "p70": "Zufallsurteile, 70 % „+“ (n = 16)",
    "planted": "4 gepflanzte Gruppen, 8 falsche Urteile (n = 16)",
}
PLUS_PERCENT = {"p30": 30, "p50": 50, "p70": 70}
CELL_LABELS = {"p30": "30 % „+“", "p50": "50 % „+“", "p70": "70 % „+“", "planted": "gepflanzt"}
DEFAULT_FAMILY = "pair"

RULE_KEYS = ("asc", "desc", "greedy", "lp", "cond")
ROW_LABELS = {
    "random": "Zufalls-Pivot (Mittel)",
    "best100": "bester von 100 Zufallsläufen (im Mittel)",
    "asc": "Grad aufsteigend",
    "desc": "Grad absteigend",
    "greedy": "Gier je Dreieck",
    "lp": "Feste Regel mit LP-Schranke",
    "cond": "Bedingte Erwartung",
    "ls": "Pivot + einmal Nachbessern",
    "one": "eine Gruppe",
    "singles": "alle einzeln",
}
PIVOT_ROWS = ("random", "best100") + RULE_KEYS      # alle Zeilen, die nur den Pivot benutzen
TABLE_ROWS = PIVOT_ROWS + ("ls", "one", "singles")
EQUAL = 1e-9                      # „gleich“ und „gleichauf“: Unterschied höchstens so groß (in Widersprüchen)

# --- Experiment 3: Störung ----------------------------------------------------------------------------------------------------------------
KINDS = ("alle", "zu_minus", "zu_plus")
KIND_LABELS = {"alle": "jedes Paar kann kippen", "zu_minus": "nur „+“ wird „−“", "zu_plus": "nur „−“ wird „+“"}
EPS_OPTIONS = (0.005, 0.02, 0.05, 0.10)
DEFAULT_KIND, DEFAULT_EPS = "alle", 0.02
CLOUD_SIZE = 200                  # Zufalls-Seeds 0 bis 199: genau die Punkte der Punktwolke
LUCKY_TOL = 1.001                 # Verdikt (c): bester von 100 höchstens so viel mal OPT
GAIN_MIN = 0.05                   # Verdikt (d): E - bester von 100 mindestens so viel mal OPT

# --- Experiment 4: gepflanzte Gruppen ------------------------------------------------------------------------------------------------------
N_PLANTED = 40                    # höchstens rund 9 000 Restmengen je Verteilung in den 420 Instanzen des Katalogs
GROUP_OPTIONS = (2, 4)
FLIP_OPTIONS = (1, 2, 4, 8, 16, 32, 64)
DEFAULT_GROUPS, DEFAULT_FLIPS = 4, 1
BEST100_NEAR = 1.01               # „höchstens 1 % über dem Optimum“
FEW_RUNS_SHARE = 0.75             # ab diesem Anteil optimaler Läufe heißt es „aus wenigen teuren Läufen“
CLOSE = 0.1                       # Mittel und Median höchstens so viel mal OPT auseinander

# --- Farben ------------------------------------------------------------------------------------------------------------------------------
COLOR_MAIN = "#2F6B65"
COLOR_BAD = "#C0504D"
COLOR_LINE = "#4c78a8"
COLOR_GREY = "rgba(150,150,150,0.55)"
COLOR_E = "#E39B1F"
COLOR_MEDIAN = "#8E5EA2"
GROUP_COLORS = ("#2F6B65", "#C0504D", "#4c78a8", "#E39B1F", "#8E5EA2", "#6B8E23", "#8C564B", "#17BECF", "#D45087", "#7F7F7F", "#BCBD22",
                "#1F3A93", "#FF7F50", "#2E8B57", "#B8860B", "#9370DB", "#CD5C5C", "#20B2AA", "#708090", "#A0522D")

# --- Presets (Werte der Seitenleiste; die m'-Werte und k sind gewählt, nicht aus Daten) ---------------------------------------------------
PRESETS = {
    "Ein Streit unter 20": {"m": 1, "k": 1, "seed": DEFAULT_SEED},
    "Fünf Streitpaare": {"m": 5, "k": 10, "seed": DEFAULT_SEED},
    "Fast jeder hat jemanden": {"m": 9, "k": 10, "seed": DEFAULT_SEED},
    "Jeder hat jemanden": {"m": 10, "k": 10, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Ein Streit unter 20": "Ein störendes Paar, ein Lauf: In 90 % der Läufe optimal, in 10 % das 18-Fache. m' und k sind gewählt, Zufalls-Seed 1.",
    "Fünf Streitpaare": "Fünf störende Paare, bester von 10: Jeder zweite Lauf ist optimal, Wiederholen reicht. m' und k sind gewählt, Zufalls-Seed 1.",
    "Fast jeder hat jemanden": "Neun störende Paare, bester von 10: Nur jeder zehnte Lauf ist optimal, 10 Läufe reichen noch nicht für 95 % Trefferchance. m' und k sind gewählt, Zufalls-Seed 1.",
    "Jeder hat jemanden": "Zehn störende Paare: Jeder Lauf kostet 2,7-mal so viel wie nötig, auch der beste von 10. m' und k sind gewählt, Zufalls-Seed 1.",
}
