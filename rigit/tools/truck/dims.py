"""Sizes shared by the truck's model (model.py) and its physics (build_truck.py). Metres.

Everything is built on a ladder frame that comes in four lengths, one STEP apart. The cab sits at the front of the
frame, the bed at its tail, so a longer frame leaves more room between them:
    cab units + bed units <= frame units          (single 0, extended 1, crew 2;  short 0, long 1, extra long 2)
Coordinates here: x to the back with the front axle at 0, y to the right, z up (Blender). In the game: x, z, -y.
"""
STEP = .48
R = .39                                      # tyre radius
FRAMES = ['Short', 'Standard', 'Long', 'Extended']
CABS = {'single': 0, 'ext': 1, 'crew': 2}
SUVS = {'suv2': 0, 'suv4': 2, 'suvx': 3}         # closed bodies, each made for one frame
BEDS = {'short': 0, 'long': 1, 'xlong': 2, 'flat': 1, 'tow': 1, 'fifth': 1}
XD = .71                                     # firewall
def XR(n): return 3.94 + STEP*n              # tail of the bed
def AX(n): return XR(n) - 1.08               # rear axle
def XBK(k): return 2.13 + STEP*k             # back wall of the cab
def BL(j): return 1.79 + STEP*j              # length of a bed
RAIL_Y = .44
def rail(n):
    """Centre line of a frame rail, (x, height)"""
    e = XR(n)
    return [(-.72, .50), (-.45, .50), (-.30, .56), (.35, .56), (.68, .37), (e-1.80, .37), (e-1.47, .60), (e-.67, .60), (e-.42, .53), (e+.04, .53)]
def rail_z(n, x):
    p = rail(n)
    if x <= p[0][0]: return p[0][1]
    for (a, b), (c, d) in zip(p, p[1:]):
        if x <= c: return b + (d-b)*(x-a)/(c-a)
    return p[-1][1]
def stations(n):
    """Named cross-sections of the frame. A0..A5 never move, B0..B3 follow the tail, M fills the gap."""
    e = XR(n)
    s = [('A0', -.72), ('A1', -.22), ('A2', .30), ('A3', .90), ('A4', 1.45), ('A5', 2.10)]
    s += {0: [], 1: [], 2: [('M0', 2.60)], 3: [('M0', 2.60), ('M1', 3.09)]}[n]
    if n > 0: s.append(('B0', e-1.80))
    return s + [('B1', e-1.08), ('B2', e-.42), ('B3', e+.04)]
PALETTE = ['paint_main', 'paint_lower', 'chrome', 'black_trim', 'steel', 'frame_black', 'rubber', 'lamp_clear', 'lamp_red', 'lamp_amber', 'interior', 'cast_metal', 'wheel_paint', 'wood', 'engine_red', 'yellow']
