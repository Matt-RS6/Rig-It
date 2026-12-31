"""Where everything in the Kumo's cluster sits: cluster.py models it, build_kumo.py hangs the needles, lamps and digits"""
import math
YD = -.36; TILT = 16.; SHIFT = -.105                      # the driver's middle; how far it leans back; the dash was moved after it was modelled (cabin.build)
HW, HH, CUT = .176, .059, .022                            # half its width and height, how round its corners are
SWEEP = 240.; A0 = 210.                                   # degrees from one end of a big scale to the other, and where it begins
TACH, SPEED, BIG = (-.0690, .0000), (.0665, .0000), .0535
WATER, FUEL, SMALL = (-.1690, -.0010), (.1690, -.0010), .0390; ARC = 50.
RPM, MPH = 8000., 140.                                    # the ends of the scales: DD_ENGINE_TACHO8 and DD_ENGINE_SPEED140 (Actor.cpp) are 1 there
GEARS, GSTEP, GTOP = 'PRND2L', .0145, .0350
LCD = (.0665, -.0420, .0540, .0098)                       # the odometer: middle, width, height
DIG_H, DIG_STEP, DIG_F = .0076, .0060, 1.29                  # a digit, the next one, how much of its face is empty above and below
MID = (1.0295, YD, .8935); NORMAL = (math.cos(math.radians(TILT)), 0, math.sin(math.radians(TILT)))
AP = (DIG_H*DIG_F)/2/math.tan(math.radians(18))            # from the axle of a digit to its face
LAMPS = (('left', 'signal_turnleft', -.0200, .0500), ('right', 'signal_turnright', .0200, .0500), ('high', 'highbeams', .1050, -.0500), ('battery', 'engine_battery', -.1090, -.0500), ('oil', 'engine_battery', -.0960, -.0500), ('brake', 'parkingbrake', -.0420, -.0500))      # name, dashboard link, where
LAMP_D = .0180; OUT = .0045                              # OUT: how far what the game hangs there stands off the face. The body flexes a little, closer than this it would sink in
def spot(u, w, d=0.):
    """in the finished car: x back, y right, z up"""
    n = NORMAL; return MID[0]+SHIFT-n[2]*w+n[0]*d, MID[1]+u, MID[2]+n[0]*w+n[2]*d
