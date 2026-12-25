"""Rig It world layout: an island. Normalised map coords (u east 0..1, v south 0..1)."""
import math
W = 32768.0          # metres, square map (ocean all round the island)
N = 4097             # heightmap samples per side (8 m spacing)

ISLAND_C = (0.5, 0.5)
def island_r(ang):
    """Island radius (normalised) in direction ang; a few bays and capes."""
    return (0.415 + 0.030*math.sin(3*ang+0.7) + 0.020*math.sin(5*ang+2.1) + 0.012*math.sin(9*ang+0.3)
            - 0.035*math.exp(-((ang-0.05)/0.25)**2))      # east-facing bay for Ashburn

PEAK = (0.35, 0.31)        # Mount Utica, filling the north-west of the island
MOUNTAIN_R = 0.30          # radius of the volcano's base
RIDGE = (0.665, 0.19, 0.17, 1500.0)   # Haldane Ridge: older, worn volcano across the gorge (u, v, radius, height)
GORGE = [(0.505,0.06),(0.512,0.14),(0.522,0.22),(0.535,0.30),(0.55,0.37),(0.585,0.42)]   # Calder Gorge, north coast to the interior
GORGE_SOUTH = [(0.585,0.42),(0.605,0.438),(0.625,0.465),(0.635,0.50),(0.628,0.535),(0.605,0.556),(0.5712,0.5646)]   # Calder Valley: climbs 5% from the gorge to the I-195 interchange
PEAK_H = 3300.0            # metres above sea level

CITIES = {
    # name: (u, v, kind, radius_u)
    "Ashburn": (0.835, 0.515, "metro",  0.085),
    "Westfield":   (0.235, 0.705, "capital",0.06),
    "Pinecrest":   (0.4700, 0.5790,  "town",   0.016),
    "Millbrook":   (0.5370, 0.1330, "town",   0.016),
    "Northshore":  (0.7968, 0.2571,  "town",   0.022),
    "Elk Ridge":   (0.2920, 0.6000, "town",   0.016),
    "Dunmore":     (0.2870, 0.8080,  "town",   0.020),
    "Fairhaven":   (0.50,  0.83,  "town",   0.022),
    "Southport":   (0.7390, 0.7345, "town",   0.020),
    "Redfield":    (0.64,  0.65,  "town",   0.020),
    # south coast
    "Seabright":   (0.3835, 0.8800, "town",   0.016),
    "Gull Bay":    (0.47,  0.900, "town",   0.017),
    "Sandhaven":   (0.56,  0.912, "town",   0.016),
    "Cedar Point": (0.6320, 0.8960, "town",   0.015),
    # small towns in between, new ones always at the end: jobs and saves count them in this order
    "Copper Fork":   (0.3117, 0.6717, "town", 0.0115),
    "Sweetwater":    (0.4374, 0.6689, "town", 0.0115),
    "Alder Creek":   (0.4958, 0.6680, "town", 0.0110),
    "Maple Bend":    (0.5897, 0.7228, "town", 0.0120),
    "Whitecap":      (0.8466, 0.3480, "town", 0.0120),
    "Haldane":       (0.6336, 0.1643, "town", 0.0115),
    "Calder Falls":  (0.6125, 0.5098, "town", 0.0110),
    "Cape Ironwood": (0.1672, 0.6150, "town", 0.0115),
    "Pelican Point": (0.6555, 0.8342, "town", 0.0115),
    "Sunfield":      (0.4213, 0.7589, "town", 0.0110),
    # up in the mountains (0.4)
    "Timber Gap":    (0.6800, 0.2880, "town", 0.0085),
    "Bear Hollow":   (0.6120, 0.2270, "town", 0.0080),
    "Fern Hollow":   (0.7640, 0.2960, "town", 0.0085),
    "Stony Pass":    (0.2390, 0.5480, "town", 0.0085),
}
# towns nobody drew with a ruler: their streets follow the slope and the shore, and the highway is their main street. name: direction of the main street where the land is level
# what stands on the signs and the map, where the tools still know a road by its first number
NUMBER = {'I-95': 25, 'I-75': 15, 'I-195': 125, 'SR-95': 25, 'SR-75': 15, 'CR-15': 16, 'SR-16': 46, 'CR-16': 47}
def number(name):
    """Highway 'SR-21' -> 21, None for a road without a number"""
    n = name.split(' ')[0].rstrip('N'); return NUMBER.get(n) or (int(n.split('-')[1]) if n[:2] in ('I-', 'SR', 'CR', 'FR') and n.split('-')[-1].isdigit() else None)
ORGANIC = ["Seabright", "Gull Bay", "Sandhaven", "Cedar Point", "Southport", "Northshore", "Whitecap", "Haldane", "Calder Falls", "Cape Ironwood", "Pelican Point", "Timber Gap", "Bear Hollow", "Fern Hollow", "Stony Pass"]
NEW_TOWNS = list(CITIES)[14:24]
HOODS = [  # Ashburn: name, middle, how rough it is (0 .. 1). A place belongs to the nearest one
    ("Cascade Heights", .800, .415, .05), ("Northgate", .738, .425, .15), ("Old Mill", .772, .476, .40), ("Riverside", .812, .470, .25), ("Uptown", .853, .462, .10), ("Harbor Point", .890, .470, .05),
    ("Westgate", .772, .535, .35), ("Kensington", .728, .560, .30), ("Canal Street", .816, .543, .35), ("Downtown", .866, .540, .20), ("Bayfront", .897, .548, .10),
    ("Ironside", .814, .592, .85), ("The Flats", .862, .588, .80), ("Lakemoor", .752, .625, .55), ("Stockyards", .812, .640, .95), ("South Calumet", .858, .635, .75)]
def hood(u, v):
    """(name, how rough) for a place in Ashburn"""
    n, _, _, r = min(HOODS, key=lambda h: (h[1]-u)**2+(h[2]-v)**2); return n, r
CASCADES = (.768, .338, .070, .072)      # Cascades State Forest, north of Ashburn: middle and half width, half height
CAPITOL = (0.235, 0.705)
DOWNTOWN = (0.835, 0.885, 0.49, 0.545)   # u0,u1,v0,v1 of the dense grid by the shore

# Calder River: from Pine Lake at the mountains' east foot to the harbour
RIVER = [(0.505,0.06),(0.512,0.14),(0.522,0.22),(0.535,0.30),(0.55,0.37),(0.585,0.42),(0.63,0.445),(0.68,0.455),(0.715,0.462),(0.735,0.475),(0.77,0.49),(0.80,0.505),(0.83,0.513),(0.86,0.516),(0.92,0.518)]
SOUTH_BRANCH = [(0.80,0.505),(0.795,0.54),(0.79,0.58),(0.795,0.62),(0.805,0.65)]
LAKES = {  # name: (u, v, ru, rv)
    "Lake Merrin":  (0.715, 0.462, 0.022, 0.014),
    "Lake Calumet": (0.808, 0.662, 0.013, 0.010),
    "Lake Ashby":   (0.36,  0.74,  0.018, 0.012),
}

# Only a few interstates, US style: odd = north-south (bigger to the east), even = east-west.
INTERSTATES = {
    # I-75: up Calder Gorge from I-80 near Fairhaven to Millbrook on the north coast
    "I-75":  [(0.52,0.805),(0.535,0.74),(0.56,0.64),(0.575,0.54),(0.585,0.47),(0.578,0.43),(0.553,0.392),(0.542,0.33),(0.53,0.26),(0.522,0.20),(0.517,0.145)],
    # I-95: down the east side, cuts into Ashburn from the north-west, then due south past downtown
    "I-95":  [(0.785,0.215),(0.772,0.28),(0.755,0.345),(0.768,0.385),(0.80,0.425),(0.834,0.47),(0.834,0.50),(0.834,0.56),(0.834,0.62),(0.822,0.68),(0.79,0.74),(0.735,0.78)],
    # I-80: Westfield to I-95, past Fairhaven
    "I-80":  [(0.235,0.765),(0.32,0.795),(0.42,0.815),(0.52,0.805),(0.60,0.79),(0.68,0.76),(0.74,0.725),(0.79,0.705),(0.81,0.70)],
    # I-195 (spur of I-95): due west to Pinecrest, then Elk Ridge
    "I-195": [(0.834,0.585),(0.76,0.585),(0.68,0.578),(0.575,0.565),(0.49,0.545),(0.40,0.528),(0.30,0.55),(0.22,0.575),(0.155,0.585)],
}
BELTWAY = None   # scrapped

# State routes (two lanes)
STATE_ROUTES = {
    "SR-1":  None,    # coast highway, generated from the coastline (stops where the volcano meets the sea)
    "SR-7":  None,    # switchbacks up Mount Utica from Pinecrest, generated in roads.py
    "SR-9":  [(0.517,0.145),(0.58,0.12),(0.68,0.11),(0.775,0.20)],                        # Millbrook to Northshore along the north coast
    "SR-14": [(0.155,0.585),(0.17,0.64),(0.205,0.675)],                                     # Elk Ridge to Westfield
    "SR-21": [(0.715,0.462),(0.74,0.47),(0.79,0.49)],                                     # river road
    "SR-30": [(0.30,0.86),(0.30,0.80),(0.33,0.76),(0.30,0.72),(0.27,0.70)],
    "SR-52": [(0.50,0.83),(0.485,0.865),(0.47,0.90)],                                      # Fairhaven down to Gull Bay
    "SR-40": [(0.64,0.65),(0.70,0.62),(0.76,0.58),(0.815,0.56)],
    "SR-44": [(0.55,0.565),(0.60,0.61),(0.64,0.65)],                                      # I-195 to Redfield
    "SR-46": [(0.25,0.66),(0.27,0.60),(0.30,0.553)],                                      # Westfield to I-195
}
COAST_ROAD_INSET_M = 650

# Interchanges: (type, through road, crossing/ending road). Cloverleaf: crossing road bridges over.
# Trumpet: the ending road meets the through road.
INTERCHANGES = [
    ("cloverleaf", "I-75", "I-195"),
    ("trumpet",    "I-95", "I-195"),
    ("trumpet",    "I-95", "I-80"),
    ("trumpet",    "I-80", "I-75"),
]

# How each place fades out: (urban, suburbs, rural) radii as multiples of the city radius
FADE = {"metro": (1.0, 1.8, 2.6), "capital": (0.75, 1.5, 2.2), "town": (1.0, 2.0, 3.0)}

# Terrain-aware routing (roads.py + route.py): only the points a road MUST pass through.
# The pathfinder chooses the line between them within the road's grade limit.
JCT = {'I-75/I-195': (0.5712, 0.5646), 'I-95/I-195': (0.8343, 0.5851), 'I-95/I-80': (0.8117, 0.7006), 'I-80/I-75': (0.5201, 0.8050)}
ROUTE_WAYPOINTS = {
    'I-75':  [JCT['I-80/I-75'], (0.555, 0.70), JCT['I-75/I-195']],      # north of here: Calder Valley + gorge corridor
    'I-95':  [(0.785, 0.215), (0.760, 0.330), (0.785, 0.405), (0.812, 0.440), (0.834, 0.475), (0.834, 0.530), JCT['I-95/I-195'], (0.834, 0.640), JCT['I-95/I-80'], (0.785, 0.745), (0.735, 0.780)],
    'I-80':  [(0.245, 0.735), (0.33, 0.795), (0.42, 0.815), JCT['I-80/I-75'], (0.62, 0.785), (0.72, 0.735), JCT['I-95/I-80']],
    'I-195': [JCT['I-95/I-195'], (0.70, 0.578), JCT['I-75/I-195'], (0.48, 0.575), (0.40, 0.595), (0.155, 0.585)],
}

import os
WORLD = os.environ.get('RIGIT_WORLD', '/home/claude/world6')       # the work folder with the in-between files
RIGIT = os.environ.get('RIGIT_SRC', '/home/claude/rig-it')         # the game
