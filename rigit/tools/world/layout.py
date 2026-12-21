"""Rig It world layout: an island. Normalised map coords (u east 0..1, v south 0..1)."""
import math
W = 32768.0          # metres, square map (ocean all round the island)
N = 4097             # heightmap samples per side (8 m spacing)

ISLAND_C = (0.5, 0.5)
def island_r(ang):
    """Island radius (normalised) in direction ang; a few bays and capes."""
    return (0.415 + 0.030*math.sin(3*ang+0.7) + 0.020*math.sin(5*ang+2.1) + 0.012*math.sin(9*ang+0.3)
            - 0.035*math.exp(-((ang-0.05)/0.25)**2))      # east-facing bay for Harbor City

PEAK = (0.47, 0.43)        # Mount Rigby, middle of the island
MOUNTAIN_R = 0.23          # mountainous region around it

CITIES = {
    # name: (u, v, kind, radius_u)
    "Harbor City": (0.835, 0.515, "metro",  0.085),
    "Westfield":   (0.215, 0.60,  "capital",0.065),
    "Pinecrest":   (0.42,  0.27,  "town",   0.016),
    "Millbrook":   (0.62,  0.19,  "town",   0.020),
    "Northshore":  (0.79,  0.22,  "town",   0.022),
    "Elk Ridge":   (0.22,  0.30,  "town",   0.018),
    "Dunmore":     (0.24,  0.84,  "town",   0.020),
    "Fairhaven":   (0.50,  0.83,  "town",   0.022),
    "Southport":   (0.75,  0.82,  "town",   0.022),
    "Redfield":    (0.64,  0.65,  "town",   0.020),
}
CAPITOL = (0.215, 0.60)
DOWNTOWN = (0.835, 0.885, 0.49, 0.545)   # u0,u1,v0,v1 of the dense grid by the shore

# Calder River: from Pine Lake at the mountains' east foot to the harbour
RIVER = [(0.625,0.40),(0.66,0.43),(0.70,0.46),(0.735,0.475),(0.77,0.49),(0.80,0.505),(0.83,0.513),(0.86,0.516),(0.92,0.518)]
SOUTH_BRANCH = [(0.80,0.505),(0.795,0.54),(0.79,0.58),(0.795,0.62),(0.805,0.65)]
LAKES = {  # name: (u, v, ru, rv)
    "Pine Lake":    (0.612, 0.392, 0.020, 0.013),
    "Lake Merrin":  (0.715, 0.462, 0.022, 0.014),
    "Lake Calumet": (0.808, 0.662, 0.013, 0.010),
    "Lake Ashby":   (0.30,  0.735, 0.016, 0.011),
}

# Only a few interstates, US style: odd = north-south (bigger to the east), even = east-west.
INTERSTATES = {
    "I-75":  [(0.212,0.205),(0.21,0.26),(0.215,0.40),(0.215,0.52),(0.215,0.68),(0.225,0.78),(0.24,0.835)],
    "I-95":  [(0.785,0.215),(0.795,0.26),(0.80,0.32),(0.815,0.44),(0.822,0.515),(0.81,0.62),(0.77,0.74),(0.75,0.82)],
    "I-80":  [(0.215,0.68),(0.30,0.72),(0.40,0.77),(0.50,0.80),(0.60,0.78),(0.68,0.73),(0.76,0.66),(0.815,0.60)],
}
BELTWAY = ("I-475", CAPITOL, 0.05)

# State routes (two lanes)
STATE_ROUTES = {
    "SR-1":  None,    # coast highway round the whole island, generated from the coastline
    "SR-7":  [(0.42,0.27),(0.43,0.31),(0.445,0.35),(0.455,0.385),(0.465,0.415)],     # up Mount Rigby
    "SR-9":  [(0.21,0.26),(0.30,0.27),(0.42,0.27),(0.52,0.235),(0.62,0.19),(0.70,0.19),(0.775,0.20)],  # northern route over the shoulder
    "SR-21": [(0.625,0.40),(0.66,0.43),(0.70,0.45),(0.74,0.47),(0.79,0.49)],            # river road
    "SR-30": [(0.24,0.84),(0.28,0.79),(0.31,0.755),(0.30,0.70),(0.255,0.64)],
    "SR-40": [(0.64,0.65),(0.70,0.62),(0.76,0.58),(0.815,0.56)],
    "SR-44": [(0.64,0.65),(0.62,0.55),(0.625,0.40),(0.60,0.30),(0.62,0.19)],            # east of the mountains
}
COAST_ROAD_INSET_M = 650
