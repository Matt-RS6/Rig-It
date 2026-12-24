"""Instruments for the radio stations: everything is computed here, no samples. Mono, float, 44.1 kHz."""
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, fftconvolve
SR = 44100; rng = np.random.default_rng(7)
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(n):
    s = NOTE[n[0]]; i = 1
    while n[i] in '#b': s += 1 if n[i] == '#' else -1; i += 1
    return 12*(int(n[i:])+1)+s
def hz(m): return 440.*2**((m-69)/12)
def T(sec): return np.arange(int(sec*SR))/SR
def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x)
def lp(x, f, o=2): return filt(x, 'low', f, o)
def hp(x, f, o=2): return filt(x, 'high', f, o)
def bp(x, a, b, o=2): return filt(x, 'band', [a, b], o)
def peak(x, f, db, q=1.):
    A = 10**(db/40); w = 2*np.pi*f/SR; al = np.sin(w)/2/q; c = np.cos(w); a0 = 1+al/A
    return lfilter([(1+al*A)/a0, -2*c/a0, (1-al*A)/a0], [1, -2*c/a0, (1-al/A)/a0], x)
def env(n, a, r):                                       # attack, release in seconds around a flat middle
    e = np.ones(n); a = min(max(int(a*SR), 1), n); r = min(max(int(r*SR), 1), n); e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r)**1.5; return e
def bend(x, semis):
    """x played with a pitch curve (semitones over time)"""
    p = np.cumsum(2**(np.resize(semis, len(x))/12)); return np.interp(p, np.arange(len(x)), x, right=0.)
def vib(n, depth, rate=5.4, delay=.25):
    t = np.arange(n)/SR; return depth*np.clip((t-delay)/.25, 0, 1)*np.sin(2*np.pi*rate*t)

# ---- strings
def pluck(m, dur, bright=.5, damp=.996, pick=.13, soft=0.):
    """A plucked string: noise going round in a delay line that dulls it a little every time"""
    f = hz(m); n = int((dur+.05)*SR); per = SR/f; d = .5*(1-bright)+.04; D = per-d; N = int(D); fr = D-N; g = damp**(110./max(f, 60))*1.
    ex = np.zeros(n); k = int(per)+1; b = rng.uniform(-1, 1, k); b = lfilter([1-soft], [1, -soft], b); b -= b.mean(); ex[:min(k, n)] = b[:n]
    s = int(max(1, per*pick)); e2 = ex.copy(); e2[s:] -= ex[:-s]                       # where it is picked
    a = np.zeros(N+3); a[0] = 1; a[N] = -g*(1-d)*(1-fr); a[N+1] = -g*((1-d)*fr+d*(1-fr)); a[N+2] = -g*d*fr
    y = lfilter([1], a, e2); return y*env(n, .0008, .05)/ (np.abs(y).max()+1e-9)
def body(x): return peak(peak(peak(hp(x, 85), 110, 4, 1.4), 220, 3, 1.5), 2800, 3, .8)     # the box of an acoustic guitar
SHAPE = dict(G='320003', C='x32010', D='xx0232', Em='022000', Am='x02210', A='x02220', E='022100', F='133211', Bm='x24432', B7='x21202', A7='x02020', E7='020100', D7='xx0212', Dm='xx0231', F_='xx3211', Asus='x02230', Dsus='xx0233', Cadd='x32030', Gb='320033')
OPEN = [40, 45, 50, 55, 59, 64]
def shape(ch): return [o+int(c) for o, c in zip(OPEN, SHAPE[ch]) if c != 'x']
def strum(ch, dur, up=False, bright=.55, spread=.011, mute=False, top=None):
    ns = shape(ch); ns = ns[-(top or 6):]; out = np.zeros(int((dur+.2)*SR))
    for i, m in enumerate(reversed(ns) if up else ns):
        y = pluck(m, .09 if mute else dur, bright*(.8 if up else 1), .93 if mute else .9965, .16)*rng.uniform(.75, 1)*(.7 if up else 1.); o = int(i*spread*SR*rng.uniform(.8, 1.2)); y = y[:len(out)-o]; out[o:o+len(y)] += y
    return out*.32
def drive(x, g, cab=4200): return lp(peak(hp(np.tanh(g*x), 90), 1900, 4, .8), cab, 4)      # tube amp and its speaker
# ---- keys, winds, synths
def sine(f, n, ph=0.): return np.sin(2*np.pi*f*np.arange(n)/SR+ph)
def rhodes(m, dur, v=.7):
    f = hz(m); n = int((dur+.12)*SR); t = np.arange(n)/SR; tine = np.exp(-t*7)*v*1.1; bark = np.exp(-t*2.2)*v*.9
    y = np.sin(2*np.pi*f*t+bark*np.sin(2*np.pi*f*t))+.35*tine*np.sin(2*np.pi*f*7.02*t); return y*np.exp(-t*(1.1+f/900))*env(n, .003, .1)*(1+.18*np.sin(2*np.pi*4.7*t))*.5
def organ(m, dur, bars=(8, 8, 8, 3, 0, 2, 0, 0, 3), fast=True):
    f = hz(m); n = int((dur+.03)*SR); r = 6.6 if fast else .9; t = np.arange(n)/SR; w = .0011*np.sin(2*np.pi*r*t)
    y = sum(b/8*np.sin(2*np.pi*f*h*(t+w/h**.3*.35)) for b, h in zip(bars, (.5, 1.5, 1, 2, 3, 4, 5, 6, 8)) if b and f*h < 9000); return np.tanh(y*.35)*env(n, .006, .03)*(1+.22*np.sin(2*np.pi*r*t+1))
def saw(f, n, det=0., ph=None):
    p = (np.arange(n)*f*2**(det/1200)/SR+(rng.random() if ph is None else ph))%1.; return 2*p-1
def supersaw(m, n, w=11, k=5): f = hz(m); return sum(saw(f, n, d) for d in np.linspace(-w, w, k))/k**.6
def pad(ms, dur, cut=1500, a=.5, r=.7):
    n = int((dur+r)*SR); y = sum(supersaw(m, n, 13, 5) for m in ms); return lp(hp(y, 120), cut)*env(n, a, r)*.22
def synthbass(m, dur, cut=700, res=5): n = int((dur+.03)*SR); f = hz(m); y = saw(f, n)+.6*np.sign(sine(f, n)); t = np.arange(n)/SR; d, b = lp(y, cut*.45), peak(lp(y, cut*2.2), cut*1.4, res, 1.5); e = np.exp(-t*9); return (d*(1-e)+b*e+.5*sine(f, n))*env(n, .003, .03)*.42
def synthpluck(m, dur, cut=2600): n = int((dur+.25)*SR); y = saw(hz(m), n)+saw(hz(m), n, 9); t = np.arange(n)/SR; e = np.exp(-t*13); return (lp(y, cut)*e+lp(y, cut*.3)*np.exp(-t*4.5)*.6)*env(n, .002, .1)*.35
def lead(m, dur, slide=0., cut=3000): n = int((dur+.08)*SR); y = .6*np.sign(sine(hz(m), n)+.25)+saw(hz(m), n, 6)+saw(hz(m), n, -6); return bend(lp(y, cut), vib(n, .16)+slide*np.exp(-np.arange(n)/SR*22))*env(n, .012, .09)*.3
def steel(m, dur, slide=-2.):
    """Pedal steel: sings into the note from below"""
    n = int((dur+.35)*SR); f = hz(m); t = np.arange(n)/SR; y = sum(sine(f*h, n)*a*np.exp(-t*(.5+h*.28)) for h, a in ((1, 1), (2, .62), (3, .4), (4, .22), (5, .13), (6, .07)) if f*h < 9000)
    return bend(y, slide*np.exp(-t*13)+vib(n, .22, 5.8, .22))*env(n, .035, .33)*.42
def harp(m, dur, slide=-.6):
    """Harmonica"""
    n = int((dur+.06)*SR); f = hz(m); t = np.arange(n)/SR; y = sum(sine(f*h, n, h)*a for h, a in ((1, .8), (2, .7), (3, .62), (4, .3), (5, .26), (6, .14), (7, .1), (8, .06)) if f*h < 9500)
    y = bend(y+.02*rng.normal(size=n), slide*np.exp(-t*16)+vib(n, .1, 5.5, .2)); return peak(y, 1700, 5, 1.)*(1+.2*np.sin(2*np.pi*5.5*t)*np.clip(t*3-.4, 0, 1))*env(n, .03, .06)*.27
def horn(m, dur, slide=-.7):
    """Muted trumpet"""
    n = int((dur+.05)*SR); t = np.arange(n)/SR; y = saw(hz(m), n, 0, 0.)+.03*rng.normal(size=n); y = bend(bp(y, 700, 3600, 1)+.25*lp(y, 700), slide*np.exp(-t*24)+vib(n, .17, 5.3, .22)); return peak(y, 1500, 7, 2.)*env(n, .022, .05)*(.8+.2*np.exp(-t*10))*.42
def upright(m, dur): n = int((dur+.06)*SR); y = pluck(m, dur, .12, .985, .3, .86)[:n]; return lp(y, 900)*.75+.25*lp(np.resize(y, len(y)), 220)
def ebass(m, dur): return np.tanh(1.4*lp(pluck(m, dur, .3, .9945, .2, .55), 1500))*.62
# ---- drums
def kick(v=1., f0=150, f1=47, dec=7.5, click=.25): t = T(.42); return v*(np.sin(2*np.pi*(f1*t+(f0-f1)/34*(1-np.exp(-34*t))))*np.exp(-t*dec)+click*lp(rng.normal(size=len(t)), 4500)*np.exp(-t*170))
def snare(v=1., tone=190, dec=13, body_=.55): t = T(.34); return v*(body_*(np.sin(2*np.pi*tone*t)+.6*np.sin(2*np.pi*tone*1.58*t))*np.exp(-t*24)+.62*bp(rng.normal(size=len(t)), 900, 8500, 1)*np.exp(-t*dec))
def gated(v=1.): t = T(.36); x = bp(rng.normal(size=len(t)), 350, 7000, 1)*(t < .21)*np.exp(-t*2.6); return snare(v)[:len(t)].copy()*.7+v*.5*lp(x, 6500) if False else v*(.5*lp(x, 6500)+.75*np.pad(snare(1.), (0, max(0, len(t)-int(.34*SR))))[:len(t)])
def brush(v=1.): t = T(.2); return v*.55*bp(rng.normal(size=len(t)), 1500, 7500, 1)*np.minimum(t*70, 1)*np.exp(-t*19)
def rim(v=1.): t = T(.07); return v*(np.sin(2*np.pi*1720*t)*.6+np.sin(2*np.pi*810*t)*.5)*np.exp(-t*85)
def hat(v=1., dec=58): t = T(min(.5, 5.5/dec)); return v*.36*hp(rng.normal(size=len(t)), 6500)*np.exp(-t*dec)
def ride(v=1.): t = T(.8); y = sum(np.sin(2*np.pi*f*t+p) for f, p in ((3270, 0), (4110, 1), (5230, 2), (6170, .5), (7390, 1.7))); return v*(.028*y*np.exp(-t*5)+.12*hp(rng.normal(size=len(t)), 5500)*(np.exp(-t*7)*.55+np.exp(-t*70)))
def crash(v=1.): t = T(1.9); return v*.3*hp(rng.normal(size=len(t)), 3300)*np.exp(-t*2.5)
def clap(v=1.): t = T(.26); e = sum(np.exp(-np.maximum(t-d, 0)*150)*(t >= d) for d in (0, .011, .022))+np.exp(-t*16)*.6; return v*.33*bp(rng.normal(size=len(t)), 900, 3600, 1)*e
def tom(f=110, v=1.): t = T(.45); return v*np.sin(2*np.pi*(f*t+f*.6/20*(1-np.exp(-20*t))))*np.exp(-t*8)
def shaker(v=1.): t = T(.09); return v*.2*bp(rng.normal(size=len(t)), 4500, 9500, 1)*np.minimum(t*90, 1)*np.exp(-t*45)
# ---- the desk
class Mix:
    """Tracks by name, positions in beats; swing moves the off-beat eighths (.5 straight, .66 shuffle)"""
    def __init__(s, bpm, beats, swing=.5, human=.006): s.b = 60./bpm; s.n = int((beats*s.b+3.)*SR); s.t = {}; s.sw = swing; s.h = human; s.beats = beats
    def at(s, beat): w = int(np.floor(beat+1e-6)); f = beat-w; f = f*2*s.sw if f < .5 else s.sw+(f-.5)*2*(1-s.sw); return (w+f)*s.b
    def add(s, tr, beat, y, v=1., tight=False):
        o = int((s.at(beat)+(0 if tight else rng.normal()*s.h))*SR); o = max(o, 0); T_ = s.t.setdefault(tr, np.zeros(s.n)); e = min(s.n, o+len(y)); T_[o:e] += y[:e-o]*v
    def line(s, tr, beat, text, fn, v=1., up=0, gate=.96, **k):
        """'E4 G4:.5 r:2' : note or rest, length in beats (1 if left out); ~ in front slides, ' behind accents"""
        for w in text.split():
            if w == '|': continue
            nm, _, l = w.partition(':'); l = float(l or 1); d = (s.at(beat+l)-s.at(beat))*gate; acc = 1.25 if nm.endswith("'") else 1.; nm = nm.rstrip("'")
            if nm != 'r': m = midi(nm)+up; s.add(tr, beat, fn(m, d, **k), v*acc*rng.uniform(.88, 1.04))
            beat += l
        return beat
    def fx(s, tr, f): s.t[tr] = f(s.t[tr])[:s.n] if tr in s.t else None
    def echo(s, tr, beats, fb=.35, wet=.3, cut=3000):
        d = int(beats*s.b*SR); x = s.t[tr]; y = np.zeros_like(x); g = wet
        for k in range(1, 6):
            if d*k >= len(x): break
            y[d*k:] += lp(x[:-d*k], cut)*g; g *= fb
        s.t[tr] = x+y
    def out(s, gains, room=.10, size=1.3, tone=5200):
        dry = sum(np.zeros(s.n) if s.t.get(k) is None else s.t[k]*g for k, g in gains.items()); wetin = sum(np.zeros(s.n) if s.t.get(k) is None or k in ('bass', 'kick') else s.t[k]*g for k, g in gains.items())
        t = T(size); ir = rng.normal(size=len(t))*np.exp(-t*6.9/size); ir[:int(.012*SR)] = 0; ir = lp(hp(ir, 250), tone); ir /= np.sqrt((ir**2).sum())
        return dry+room*fftconvolve(wetin, ir)[:s.n]
def duck(x, beats_at, b, depth=.55, rel=.22):           # everything dips when the kick lands
    g = np.ones(len(x)); k = int(rel*2.2*SR); c = 1-depth*np.exp(-np.arange(k)/SR/rel*2.2)
    for q in beats_at: o = int(q*b*SR); e = min(len(x), o+k); g[o:e] = np.minimum(g[o:e], c[:e-o]) if o < len(x) else 1
    return x*g
def master(x, lo=62, hi=9200, loud=.17, end=None):
    """What a station does before it goes out: even level, no rumble, never over the top"""
    x = lp(hp(x, lo), hi); w = int(.05*SR); lev = np.sqrt(np.maximum(lfilter([1/w/6], [1, -(1-1/w/6)], x**2), 1e-9)); ref = np.percentile(lev, 85); x = x/np.maximum(lev/ref, .35)**.45
    x *= loud/np.sqrt((x**2).mean()); x = np.tanh(x*1.25)/1.25*1.0
    if end: n = int(end*SR); x = x[:n]; k = int(1.2*SR); x[-k:] *= np.linspace(1, 0, k)**1.6
    return x*min(1., .93/np.abs(x).max())
