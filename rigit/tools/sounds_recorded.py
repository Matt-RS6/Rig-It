#!/usr/bin/env python3
"""Starter, engine catching, key chime and garage lift, cut from recordings (by freesound_community on pixabay.com, picked by Matt).
Usage: sounds_recorded.py <car start> <hydraulic hoist> <beep beep>. The recordings themselves are not kept here, only what the game uses.
sounds.py leaves these names alone (see RECORDED there)."""
import sys, subprocess, numpy as np
from sounds import SR, save, filt, lp, hp, bp, seed
import sounds
def load(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').astype(float)
def cut(x, a, b): return x[int(a*SR):int(b*SR)].copy()
def fade(x, i=.004, o=.02):
    n, m = max(1, int(i*SR)), max(1, int(o*SR)); x = x.copy(); x[:n] *= np.sin(np.linspace(0, np.pi/2, n))**2; x[-m:] *= np.cos(np.linspace(0, np.pi/2, m))**2; return x
def slow(x, k):                                        # k < 1: deeper and slower
    return np.interp(np.arange(0, len(x)-1, k), np.arange(len(x)), x)
def join(parts, over=.012):                            # one after the other, crossfaded; the end goes into the beginning
    n = int(over*SR); w = np.sin(np.linspace(0, np.pi/2, n)); out = np.zeros(sum(len(p)-n for p in parts)); at = 0
    for p in parts:
        p = p.copy(); p[:n] *= w; p[-n:] *= w[::-1]; idx = (np.arange(len(p))+at) % len(out); np.add.at(out, idx, p); at += len(p)-n
    return out
def put(name, x, **k): sounds.RECORDED = (); save('rigit_'+name, x, **k)

car, hoist, beep = (load(p) for p in sys.argv[1:4])
# ---- starter: it engages, then the engine is pulled over one compression after another
bite = fade(cut(car, .095, .300), .003, .05); tail = cut(car, .640, .724)
hit = [cut(car, .577, .731), np.concatenate([cut(car, .730, .840), tail[:int(.044*SR)]])]
def even(x): return x/np.sqrt((x**2).mean())
hit = [even(h) for h in hit]
for kind, k, n in (('i4', 1., 8), ('v6', .95, 9), ('v8', .90, 10), ('d4', .80, 8), ('d6', .76, 9)):
    r = seed('crank'+kind); seq = [slow(hit[i % 2 if r.random() < .8 else (i+1) % 2], k*(1+.018*r.normal()))*(1+.10*r.normal()) for i in range(n)]
    if kind in ('v6', 'v8', 'd6'): seq = [q[:int(len(q)*.80)] for q in seq]          # more cylinders, closer together
    put('starter_'+kind, filt(join(seq), hp(70)), rms=.17)
    put(f'starter_{kind}_in', slow(bite, k), rms=.16)
    whine = fade(slow(cut(car, .335, .480), k), .01, .09); run = np.arange(len(whine)); put(f'starter_{kind}_out', whine[np.minimum((run**1.0*(1-.28*run/len(run))).astype(int), len(whine)-1)]*np.linspace(1, 0, len(whine))**1.5, rms=.08)
# ---- the engine catches (gas engines; the diesels keep their own clatter)
for kind, k in (('i4', 1.), ('v6', .94), ('v8', .85)):
    c = slow(cut(car, .842, 2.30), k); t = np.arange(len(c))/SR; c *= np.minimum(1, t/.01)*np.exp(-np.maximum(0, t-.35)/.38); put(kind+'_catch', fade(c, .004, .15), rms=.13)
# ---- key: the switch, and the chime that reminds you it is in
on = np.zeros(int(1.0*SR)); a = np.argmax(abs(beep) > .3*abs(beep).max()); chime = filt(np.pad(beep[max(0, a-int(.01*SR)):a+int(.62*SR)], (0, 2000)), hp(900)); click = fade(cut(car, .100, .128), .001, .02)
on[:len(click)] += click/abs(click).max()*.8; c = fade(chime, .005, .1); c = c/abs(c).max()*.34; on[int(.16*SR):int(.16*SR)+len(c)] += c[:len(on)-int(.16*SR)]; put('key_on', on, peak=.5)
# ---- garage lift: motor runs up, pulls, runs down
def edge(x, lo, hi, thr=.5):                           # where the motor's loudness crosses
    e = np.sqrt(np.convolve(x**2, np.ones(882)/882, 'same')); return e
up = cut(hoist, 3.0, 8.2); n = int(.35*SR); body = up[:-n].copy(); w = np.sin(np.linspace(0, np.pi/2, n)); body[:n] = body[:n]*w+up[-n:]*w[::-1]
put('lift_up', filt(body, hp(45)), rms=.15)
put('lift_on', fade(cut(hoist, 1.02, 1.95), .003, .30), rms=.15); put('lift_off', fade(cut(hoist, 8.95, 9.75), .06, .12), rms=.14)
r = seed('lift down'); low = slow(body, .5)[:int(4.0*SR)]; m = int(.3*SR); low = low[:len(low)//2*2]; q = low[:-m].copy(); v = np.sin(np.linspace(0, np.pi/2, m)); q[:m] = q[:m]*v+low[-m:]*v[::-1]
hiss = filt(r.normal(0, 1, len(q)), bp(900, 4200, 1)); put('lift_down', filt(q, lp(420))/np.std(filt(q, lp(420)))*.7+hiss/np.std(hiss)*.42*(1+.12*np.sin(2*np.pi*3*np.arange(len(q))/len(q))), rms=.10)
