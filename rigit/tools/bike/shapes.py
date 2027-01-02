"""Modelling helpers for bikes, on top of the truck's (../truck/model.py). Blender axes: x back, y to the bike's right, z up; the front axle is at x = 0, the ground at z = 0."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck'), os.path.join(HERE, '..', 'kumo')]
import model as T
from model import Soup, V, Matrix, PA, PB, CH, BK, ST, FR, RB, LM, RD, AM, IN, AL, WH, WD, ER, YE, lerp, frange
import body as KB                                          # its Soup.to() (smooth shading with sharp edges) and grid()
grid = KB.grid; parts = T.parts; SIDES = ((-1, 'L'), (1, 'R'))
def pw(x, *p):
    """a smooth line through points"""
    p = list(p)
    if x <= p[0][0]: return p[0][1]
    for i, ((a, b), (c, d)) in enumerate(zip(p, p[1:])):
        if x <= c:
            m = lambda k: (p[min(k+1, len(p)-1)][1]-p[max(k-1, 0)][1])/max(1e-6, p[min(k+1, len(p)-1)][0]-p[max(k-1, 0)][0]); h = c-a; t = (x-a)/h
            return (2*t**3-3*t*t+1)*b+(t**3-2*t*t+t)*h*m(i)+(-2*t**3+3*t*t)*d+(t**3-t*t)*h*m(i+1)
    return p[-1][1]
def rod(s, a, b, r, m, n=10): s.tube([a, b], r, n, m); return s
def bolt(s, at, d, r=.006, h=.005, m=ST): d = V(d).normalized(); s.tube([V(at), V(at)+d*h], r, 6, m)
def bend(pts, r, k=4):
    """a line with its corners rounded off, for tubes"""
    P = [V(p) for p in pts]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a-b), (c-b); q = min(r, u.length*.48, w.length*.48); p0, p1 = b+u.normalized()*q, b+w.normalized()*q
        out += [p0*(1-t)**2+b*2*t*(1-t)+p1*t*t for t in frange(0, 1, k)]
    return out+[P[-1]]
def pipe(s, pts, r, m, round_=.05, n=10, k=4): s.tube(bend(pts, round_, k), r, n, m); return s
def coil(s, a, b, r, wire, turns, m, n=10, sides=5):
    a, b = V(a), V(b); d = (b-a); u = d.normalized(); p = u.orthogonal().normalized(); q = u.cross(p); N = int(turns*n); s.tube([a+d*(i/N)+(p*math.cos(i*2*math.pi/n)+q*math.sin(i*2*math.pi/n))*r for i in range(N+1)], wire, sides, m)
def stadium(x0, z0, r0, x1, z1, r1, n=10, grow=0.):
    """outline around two wheels of different size: a belt case. (x, z), counted once round"""
    dx, dz = x1-x0, z1-z0; L = math.hypot(dx, dz); base = math.atan2(dz, dx); t = math.acos(max(-1, min(1, (r0-r1)/L))); r0 += grow; r1 += grow
    A = [(x0+r0*math.cos(a), z0+r0*math.sin(a)) for a in frange(base+t, base+2*math.pi-t, n*2)]; return A+[(x1+r1*math.cos(a), z1+r1*math.sin(a)) for a in frange(base-t, base+t, n)]
def slab(s, outline, y0, y1, m, edge=.008, steps=2):
    """an outline pulled along y with a rounded edge on the y1 side"""
    cx = sum(p[0] for p in outline)/len(outline); cz = sum(p[1] for p in outline)/len(outline); g = 1 if y1 > y0 else -1; rows = [[(x, y0, z) for x, z in outline]]
    for i in range(steps+1):
        a = math.pi/2*i/steps; q = edge*(1-math.cos(a)); rows.append([(x-(x-cx)/max(1e-6, math.hypot(x-cx, z-cz))*q, y1-g*edge*(1-math.sin(a)), z-(z-cz)/max(1e-6, math.hypot(x-cx, z-cz))*q) for x, z in outline])
    grid(s, [r+[r[0]] for r in rows], m); n = len(s.v); s.v += [V(p) for p in rows[-1]]+[V(p) for p in rows[0]]; k = len(outline); s.f += [tuple(range(n, n+k)), tuple(range(n+k, n+2*k))[::-1]]; s.m += [m, m]
def arc_strip(R, a0, a1, prof, n=18):
    """a mudguard: prof = [(across, out)] round a wheel at (0, R0). Angles from straight ahead (0) over the top (90) to the back (180)"""
    return [[(-math.cos(math.radians(a))*(R+o), y, math.sin(math.radians(a))*(R+o)) for y, o in prof] for a in frange(a0, a1, n)]
def moved(rows, x, z): return [[(a+x, b, c+z) for a, b, c in r] for r in rows]
def tire(s, R, W, rim, blocks=28, m=RB, lug=.006):
    """a fat tire with blocks on it. Around y, in the middle of the wheel"""
    h = R-rim; prof = [(-.40,rim-.002), (-.47,rim+h*.16), (-.50,rim+h*.45), (-.455,rim+h*.72), (-.33,R-h*.085), (-.16,R-.004), (0,R), (.16,R-.004), (.33,R-h*.085), (.455,rim+h*.72), (.50,rim+h*.45), (.47,rim+h*.16), (.40,rim-.002)]; n = 32
    grid(s, [[(r*math.cos(a), y*W, r*math.sin(a)) for y, r in prof] for a in frange(0, 2*math.pi, n)], m)
    for i in range(blocks):
        a = 2*math.pi*i/blocks; w = 2*math.pi/blocks*.30
        for y0, y1, r0, r1, sh in ((-.15,.15,R-.003,R-.003,0), (-.40,-.20,R-h*.14,R-.007,.5), (.20,.40,R-.007,R-h*.14,.5)):
            b = a+sh*2*math.pi/blocks; P = [(rr*math.cos(t), y*W, rr*math.sin(t)) for dr in (0, lug) for t, y, rr in ((b-w, y0, r0+dr), (b+w, y0, r0+dr), (b+w, y1, r1+dr), (b-w, y1, r1+dr))]; s.add(P, [(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], m)
