#!/usr/bin/env python3
"""Makes the Rig It sounds from scratch (all but the few in sounds_recorded.py) and writes rigit/sounds/*.wav.
Engines are built the way they make noise: one pressure pulse per firing, through the exhaust pipe and muffler (heard at the
tailpipe), the gulps of air each cylinder takes (heard at the intake), and valve train and fan (heard at the engine).
TARGET is the balance between deep and high tones each one should end up with."""
import os, sys, math, wave, zlib
import numpy as np
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sounds')
OCT = np.array([31.5*2**k for k in range(9)])
def seed(name): return np.random.default_rng(zlib.crc32(name.encode()))
RECORDED = tuple(f'rigit_{n}' for k in ('i4','v6','v8','d4','d6') for n in (f'starter_{k}', f'starter_{k}_in', f'starter_{k}_out'))+('rigit_i4_catch','rigit_v6_catch','rigit_v8_catch','rigit_key_on','rigit_lift_on','rigit_lift_up','rigit_lift_off','rigit_lift_down')  # sounds_recorded.py
def save(name, a, peak=.89, rms=None):
    if name in RECORDED: return
    a = np.asarray(a, float); a = a-a.mean()
    if rms: a = a*rms/np.sqrt((a**2).mean()); a = np.tanh(a*1.05)/1.05 if abs(a).max() > .95 else a
    else: a = a*peak/max(1e-9, abs(a).max())
    w = wave.open(os.path.join(OUT, name+'.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(a, -1, 1)*32767).astype('<i2').tobytes()); w.close()
def filt(a, H):                                           # circular, so a loop stays a loop
    f = np.fft.rfftfreq(len(a), 1/SR); return np.fft.irfft(np.fft.rfft(a)*H(f), len(a))
lp = lambda fc, n=2: (lambda f: 1/np.sqrt(1+(f/fc)**(2*n)))
hp = lambda fc, n=2: (lambda f: 1/np.sqrt(1+(fc/np.maximum(f, 1e-3))**(2*n)))
def bp(lo, hi, n=2): return lambda f: lp(hi, n)(f)*hp(lo, n)(f)
def peak(fc, q, gain): return lambda f: 1+gain/(1+(q*(f/fc-fc/np.maximum(f, 1e-3)))**2)
def balance(a, target, amount=.8):
    """nudge each octave towards the wanted level"""
    if target is None: return a
    A = np.fft.rfft(a); f = np.fft.rfftfreq(len(a), 1/SR); P = abs(A)**2; have = np.array([P[(f > c/1.414) & (f <= c*1.414)].sum()+1e-12 for c in OCT]); have = 10*np.log10(have/have.sum())
    t = np.array(target, float); t -= 10*np.log10((10**(t/10)).sum()); d = np.clip(t-have, -30, 30)*amount
    g = np.interp(np.log2(np.maximum(f, 1)), np.log2(OCT), d); return np.fft.irfft(A*10**(g/20), len(a))

# ---------------------------------------------------------------- engines
# i4, v8: gas. v6: gas, a bang every 120 degrees from alternate sides. d4, d6: diesels. t on the end: turbo, which swallows most of the bark
# The Kumo's own: same bones, other lungs. pipe: length of the exhaust, dull: how much the muffler swallows, even: how alike the firings are, runner: note of the
# intake, tap: valve gear, note: where the hump of the exhaust sits, ring: pitch of the diesel's knock
VOICE = dict(k224=dict(base='i4', pts=(800, 1600, 2700, 3900, 5300), pipe=.80, dull=.86, even=.70, runner=1.22, tap=1.25, note=1.12, body=(118, 330)),
             k256=dict(base='v6', pts=(750, 1500, 2600, 3900, 5400), pipe=.78, dull=1.08, even=.60, runner=1.30, tap=1.20, note=1.22, body=(135, 390)),
             k306=dict(base='v6', pts=(700, 1400, 2500, 3700, 5200), pipe=1.18, dull=.92, even=.75, runner=.95, tap=.90, note=.92, body=(82, 230)),
             k214=dict(base='d4', pts=(820, 1500, 2300, 3200, 4200), pipe=.82, dull=1.05, even=.85, runner=1.25, tap=1.10, note=1.15, body=(112, 300), ring=1.17))
PLAIN = dict(pipe=1., dull=1., even=1., runner=1., tap=1., note=1., body=(95, 260), ring=1.)
def voice(kind):
    v = VOICE.get(kind.rstrip('t')); return (v['base'], {**PLAIN, **v}) if v else (kind.rstrip('t'), PLAIN)
def engine(name, kind, rpm, load, target, rms, muffled=True, sec=2.2, part='exhaust'):
    turbo = kind.endswith('t'); kind, V = voice(kind); diesel = kind[0] == 'd'; four = kind[1] == '4'
    r = seed(name); cyc = 120/rpm; n = max(4, round(sec/cyc)); N = int(round(n*cyc*SR)); T = N/SR/n; t = np.arange(N)/SR
    if four: fire = [(k*180, k % 4, 0) for k in range(4)]
    elif kind in ('v6', 'd6'): fire = [(k*120, c, k % 2) for k, c in enumerate((1,6,5,4,3,2))]
    else: fire = [(k*90, c, (c-1) % 2) for k, c in enumerate((1,8,4,3,6,5,7,2))]          # each bank fires unevenly: the V8 burble
    trim = 1+r.normal(0, .05 if load else .09, 9); bank = [np.zeros(N), np.zeros(N)]; intake = np.zeros(N); gate = np.zeros(N); tick = np.zeros(N)
    wob = .05 if rpm > 1500 else .16                       # no two firings are alike, least of all at idle
    wob *= V['even']
    if diesel: wob *= .6                                   # full air every time, so they are even, and hard
    for c in range(n):
        for deg, cyl, b in fire:
            a = trim[cyl]*(1+r.normal(0, wob))*(1 if load else .8); t0 = (c+(deg+r.normal(0, 1.2))/720)*T; tau = .0011+.045*T*(.8 if load else 1.15)*(.72 if diesel else 1)
            k = np.arange(int(tau*9*SR)); x = k/SR/tau; p = x*np.exp(1-x)-.32*np.exp(-((x-4)/1.6)**2); i = (int(t0*SR)+k) % N
            bank[b][i] += a*p; gate[i] += a*np.exp(-x)*(x > .1)
            t1 = t0+T*(.27 if four else .25); k = np.arange(int(T*.22*SR)); x = k/len(k); intake[(int(t1*SR)+k) % N] += -np.sin(np.pi*x)**2*(1+r.normal(0, .06))
            for q, g in ((0,1.),(.24,.7),(.5,.8),(.73,.6)):          # valves and lifters tapping
                k = np.arange(150); i = int((t0+q*T+r.normal(0, .0002))*SR); tick[(i+k) % N] += g*trim[cyl]*r.normal(1, .25)*np.exp(-k/22)*np.sin(k*(.52+.09*cyl/8))
    pipe = lambda L, loss: (lambda f: 1/abs(1+loss*np.exp(-(f/900)**1.2)*np.exp(-2j*np.pi*f*2*L*V['pipe']/520)))
    raw6 = kind == 'v6' and not muffled                     # a V6 through nothing but pipe: both banks meet late and never quite alike, so there is a growl between the firings
    if raw6: bank[1] = bank[1]*.74
    A = filt(bank[0], pipe(3.1, .55)); B = filt(bank[1], pipe(3.9, .55)) if kind == 'v8' else filt(bank[1], pipe(*((3.6, .50) if kind == 'v6' else (3.2, .54)))) if not four else 0
    ex = A+B; gas = filt(r.normal(0, 1, N), bp(180, 2600, 1))*filt(gate, lp(400, 1))
    ex = ex/np.std(ex); gas = gas/np.std(gas)
    if turbo: ex = filt(ex, lp(170, 1)); ex = ex/np.std(ex); gas = filt(gas, bp(300, 1800, 1)); gas = gas/np.std(gas)*1.9     # the turbine smooths the pulses into a rush
    if muffled: ex = filt(ex, lp((420 if load else 330)*V['dull'], 1)); ex = filt(ex, peak(V['body'][0], 2.2, .9)); ex = filt(ex, peak(V['body'][1], 3, .7)); g = .16
    elif raw6: n_ = V['note']; ex = filt(ex, peak(188*n_, 2.4, 2.2)); ex = filt(ex, peak(330*n_, 2.6, 1.8)); ex = filt(ex, peak(520*n_, 3., 1.5)); ex = ex/np.std(ex); ex = np.tanh(ex*(1.5+.9*rpm/4000)+.25); ex = filt(ex, lp(1500+rpm*.45, 1)); g = .22+.16*rpm/5000
    else: ex = np.tanh(ex*1.5); ex = filt(ex, lp(2300, 1)); g = .4
    iv = filt(intake, bp(90, 700, 1)); iv = filt(iv, peak(320, 3, 1.5)); hiss = filt(r.normal(0, 1, N), bp(900, 5000, 1))*(1+.6*np.clip(-intake, 0, 1))
    fan = filt(r.normal(0, 1, N), bp(250, 1800, 1)); ph = 2*np.pi*round(rpm/60*.95*7*N/SR)*t/(N/SR); fan = fan*(1+.35*np.sin(ph))
    unit = lambda a: a/np.std(a)
    if part == 'intake':                                    # honk of the pipes at the gulps, air rushing past the throttle; a turbo's is mostly rush
        runner = filt(iv, peak(dict(i4=300, v6=260, v8=215, d4=190, d6=165)[kind]*V['runner']*(.8+.2*rpm/2500), 4, 2.2)); s = unit(runner)+(.55 if turbo else .30 if diesel else .22)*unit(hiss)*(1+.4*rpm/3000)
    elif part == 'mech': s = V['tap']*unit(tick)+.55*(rpm/2000)**1.1*unit(fan)
    else: s = unit(ex)+g*gas*(1.3 if load else .7)+(0 if muffled else .35*unit(iv)+.05*unit(hiss))
    save(name, balance(s, target, (.95 if raw6 and part == 'exhaust' else .8) if part != 'mech' else 0), rms=rms)
def env_in(rpm, kind):
    """the intake: a honk a bit above the firing note, then air"""
    turbo = kind.endswith('t'); kind, V = voice(kind); f0 = rpm/{'4': 30, '6': 20, '8': 15}[kind[1]]; main = min(max(f0*(2.1 if kind[1] == '4' else 1.6)*V['runner'], 120), 420*V['runner']); o = []
    for c in OCT:
        x = np.log2(c/main); y = -1-7*x*x if x < 0 else -1-min(4.5*x*x, 8+3.2*x)
        o.append(max(y+(4 if turbo and c >= 1000 else 0), -45))
    return o
# a V6 with a straight pipe, as measured on a real one (a recording Matt sent; only its balance is used, octave by octave): at idle it sits at 250, and the more it turns, the more it barks at 500 to 1000
RAW6 = ((750, 1500, 2700, 3900, 5400), ((-26,-7,-6,-3,-11,-20,-29,-35,-35), (-29,-12,-8,-3,-7,-15,-25,-31,-33), (-36,-20,-11,-5,-3,-9,-20,-25,-31), (-37,-26,-15,-7,-4,-5,-13,-15,-19), (-38,-29,-18,-9,-5,-4,-10,-12,-17)))
def env(rpm, kind, load, muffled):
    """octave levels: a hump round the firing note, a plateau a dozen dB down, then falling away"""
    turbo = kind.endswith('t'); kind, V = voice(kind); f0 = rpm/{'4': 30, '6': 20, '8': 15}[kind[1]]; o = []
    if kind == 'v6' and not muffled: d = np.log2(V['note']); L = [np.interp(rpm, RAW6[0], q) for q in zip(*RAW6[1])]; return [float(np.interp(k-d, range(9), L)) for k in range(9)]
    main = f0*dict(i4=1.6, v6=1.15, v8=.85, d4=1.25, d6=.95)[kind]*V['note'] if rpm > 1000 else max(f0*1.4, 78 if kind[0] != 'd' else 66)
    for c in OCT:
        x = np.log2(c/main); y = -1-9*x*x if x < 0 else -1-min(6.5*x*x, 12+1.2*x)
        if x < 0: y = max(y, -1+14*x if load else -1+11*x)
        if c >= 500: y = min(y, -11-(4 if not load else 0)-dict(v8=3, v6=1.5, d6=1).get(kind, 0)-(2 if turbo and c < 1000 else 0)-(6 if rpm < 1200 else 0)-1.5*np.log2(c/500))
        if c > 2000: y -= (6 if load else 8)*np.log2(c/2000)
        if muffled and c >= 500: y -= 4                    # what the intake and the engine itself add is heard over there
        if not muffled and c >= 250: y += min(8, 4+2*np.log2(c/250))
        o.append(y)
    return o
I4 = (750, 1500, 2500, 3500, 4700); V8 = (650, 1300, 2200, 3200, 4500); V6 = (700, 1400, 2400, 3400, 4700); D4 = (700, 1400, 2200, 3000, 3900); D6 = (700, 1300, 2100, 2900, 3700)
CLATTER = (700, 1500, 2500, 3800)
def clatter(name, kind, rpm, rms, sec=1.8):
    """What makes a diesel a diesel: the fuel goes off all at once and the whole block rings, plus the injection pump ticking along"""
    r = seed(name); cyc = 120/rpm; n = max(4, round(sec/cyc)); N = int(round(n*cyc*SR)); T = N/SR/n; kind, V = voice(kind); cyls = int(kind[1]); a = np.zeros(N); x = r.normal(0, 1, 4096); x = filt(x, bp(900, 6500, 1)); x /= np.std(x)
    M = [(m*(1 if cyls == 4 else .86)*V['ring'], d, g) for m, d, g in ((620,.0060,.55),(1180,.0050,.9),(1730,.0042,1.),(2480,.0034,.75),(3350,.0026,.5),(4700,.0018,.25))]; own = [[1+r.normal(0, .05) for _ in M] for _ in range(cyls)]; loud = 1+r.normal(0, .16, cyls)
    L = int(.036*SR); q = np.arange(L)/SR
    for c in range(n):
        for k in range(cyls):
            i = int((c*T+(k+r.normal(0, .006))/cyls*T)*SR); g = loud[k]*r.normal(1, .12); p = sum(w*np.sin(2*np.pi*f*o*q+j)*np.exp(-q/d) for j, ((f, d, w), o) in enumerate(zip(M, own[k]))); s = int(r.integers(0, 4096-L)); p = p+.55*x[s:s+L]*np.exp(-q/.0028)
            a[(i+np.arange(L)) % N] += g*p*np.minimum(1, q/.0002); j = int(i+.42*T/cyls*SR); a[(j+np.arange(L)) % N] += .16*g*p                     # knock, then the valve gear
    save(name, a, rms=rms)
def whistle(name, freq, rms, sec=1.6):
    """compressor wheel: a clean high note with a little beat in it, riding on rushing air"""
    r = seed(name); N = int(sec*SR); t = np.arange(N)/SR; k = lambda f: round(f*sec)/sec; f = k(freq); m = .35*np.sin(2*np.pi*k(5)*t)+.2*np.sin(2*np.pi*k(11)*t+1)
    s = np.sin(2*np.pi*f*t+m)*(1+.12*np.sin(2*np.pi*k(7)*t))+.22*np.sin(2*np.pi*2*f*t+2*m)+.10*np.sin(2*np.pi*k(freq*.5)*t+m); x = filt(r.normal(0, 1, N), bp(freq*.35, freq*1.4, 1)); save(name, s+.85*x/np.std(x), rms=rms)
def blower(name, rpm, rms, sec=1.5):
    """supercharger: lobes and gears whining along with the crank, 2.1 times as fast, and the air it chops up"""
    r = seed(name); N = int(sec*SR); t = np.arange(N)/SR; k = lambda f: round(f*sec)/sec; f0 = rpm/60*2.1; s = np.zeros(N)
    for m, g in ((6, .8), (12, 1.), (18, .35), (24, .28), (31, .22), (36, .10)): s += g*np.sin(2*np.pi*k(f0*m)*t+r.uniform(0, 6.28)+.25*np.sin(2*np.pi*k(f0)*t))*(1+.10*np.sin(2*np.pi*k(f0/2)*t+m))
    x = filt(r.normal(0, 1, N), bp(f0*5, f0*20, 1))*(1+.5*np.sin(2*np.pi*k(f0*6)*t)); s = s/np.std(s)+.45*x/np.std(x); save(name, s, rms=rms)
def turn(kind):
    """the moment it catches, and the last few turns after the key is off"""
    base, V = voice(kind); diesel = base[0] == 'd'; cyls = int(base[1]); r = seed('turn'+kind); N = int((1.1 if diesel else .8)*SR); a = np.zeros(N); ph = 0.; t = 0.; q = np.arange(int(.12*SR))/SR
    def bang(buf, at_, g, clat):
        p = np.exp(-q/.020)*np.sin(2*np.pi*(dict(i4=92, v6=80, v8=70, d4=74, d6=64)[base]*V['note']+45*np.exp(-q/.012))*q); at(buf, g*p, at_)
        if clat: at(buf, clat*click(r, 1, .05, ((1180,.005,.9),(1730,.004,1.),(2480,.003,.7),(640,.006,.6)), .6, (900, 6500), .003), at_)
    rate = 200/60*cyls/2; k = 0
    while t < (.75 if diesel else .5):                     # fires unevenly at first, then it pulls itself up to speed
        bang(a, t, (.55+.45*min(1, k/4))*r.uniform(.6, 1.1)*math.exp(-max(0, t-.35)/.18), (.75 if diesel else .10)*r.uniform(.6, 1.)*math.exp(-max(0, t-.35)/.20)); t += 1/rate; rate = min(rate*(1.16 if diesel else 1.28), 1100/60*cyls/2); k += 1
    x = filt(r.normal(0, 1, N), bp(200, 1800, 1)); e = np.arange(N)/SR; a += .16*x/np.std(x)*np.exp(-((e-.25)/.16)**2); save(f'rigit_{kind}_catch', np.tanh(a/np.std(a)*.55)*np.minimum(1, (N/SR-e)/.1), .80)
    N = int((1.5 if kind.endswith('t') else 1.15 if diesel else .8)*SR); a = np.zeros(N); t = .02; rate = 700/60*cyls/2; g = 1.                            # running down: slower and slower, a diesel shakes to a stop
    while t < N/SR-.15 and rate > cyls*.5: bang(a, t, g*r.uniform(.75, 1.), (.32 if diesel else .05)*g); t += 1/rate; rate *= .80 if diesel else .84; g *= .86
    e = np.arange(N)/SR; x = filt(r.normal(0, 1, N), bp(250, 1300, 1)); a += .10*x/np.std(x)*np.exp(-e/.16)
    if kind.endswith('t'): f = (3300 if cyls == 4 else 2600)*np.exp(-e/.55); w = np.sin(2*np.pi*np.cumsum(f)/SR); y = filt(r.normal(0, 1, N), bp(700, 3800, 1)); a += (.10*w+.07*y/np.std(y))*np.exp(-e/.5)*np.minimum(1, e/.05)          # the turbo coasting down
    save(f'rigit_{kind}_stop', np.tanh(a/np.std(a)*.55)*np.minimum(1, (N/SR-e)/.12), .62)
def near(kind, rpm):
    """what you hear with your head under the hood: intake, and for gas engines valves and fan (a diesel has its clatter)"""
    engine(f'rigit_{kind}_in_{rpm}', kind, rpm, 1, env_in(rpm, kind), .24, sec=1.7, part='intake')
    if voice(kind)[0][0] != 'd': engine(f'rigit_{kind}_mech_{rpm}', kind, rpm, 0, None, .14, sec=1.7, part='mech')
def engines():
    for kind, pts in (('i4', I4), ('v8', V8)):
        for rpm in pts:
            for load in (1, 0): engine(f'rigit_{kind}_{"on" if load else "off"}_{rpm}', kind, rpm, load, env(rpm, kind, load, True), .30 if load else .24)
            engine(f'rigit_{kind}_open_{rpm}', kind, rpm, 1, env(rpm, kind, 1, False), .36, muffled=False)
            near(kind, rpm)
    for kind in ('i4', 'v8'): starter(kind)
    more_engines()
def more_engines():
    for kind, pts in (('v6', V6), ('d4', D4), ('d6', D6)):
        for rpm in pts:
            for load in (1, 0): engine(f'rigit_{kind}_{"on" if load else "off"}_{rpm}', kind, rpm, load, env(rpm, kind, load, True), .30 if load else .24, sec=1.7)
            engine(f'rigit_{kind}_open_{rpm}', kind, rpm, 1, env(rpm, kind, 1, False), .36, muffled=False, sec=1.7)
            if kind != 'v6': engine(f'rigit_{kind}t_on_{rpm}', kind+'t', rpm, 1, env(rpm, kind+'t', 1, True), .28, sec=1.7)
            near(kind, rpm)
            if kind != 'v6': near(kind+'t', rpm)
        starter(kind)
    for kind in ('d4', 'd6'):
        for rpm in CLATTER: clatter(f'rigit_{kind}_clatter_{rpm}', kind, rpm, .20)
    for kind, f in (('d4t', 5200), ('d6t', 4100)):
        for v in (45, 90): whistle(f'rigit_{kind}_whistle_{v}', f*v/100, .16)
    for kind in ('i4', 'v6', 'v8', 'd4', 'd4t', 'd6', 'd6t'): turn(kind)
def wipers():
    """one stroke across the glass: a small motor, rubber sliding, a soft knock where it turns. Worn out: it stutters and squeaks"""
    for name, worn in (('rigit_wiper', 0), ('rigit_wiper_worn', 1)):
        r = seed(name); N = int(.74*SR); t = np.arange(N)/SR; e = np.sin(np.pi*np.clip(t/.70, 0, 1))**.7; x = filt(r.normal(0, 1, N), bp(500, 2600, 1)); a = .55*x/np.std(x)*e*(1+.25*np.sin(2*np.pi*23*t)); m = np.sin(2*np.pi*87*t+.4*np.sin(2*np.pi*11*t))+.5*np.sin(2*np.pi*174*t); a += .30*m*e
        if worn: f = 760+190*np.sin(np.pi*t/.70); g = (np.sin(2*np.pi*17*t) > -.2)*e; ph = 2*np.pi*np.cumsum(f)/SR; a += 1.1*g*(np.sin(ph)+.5*np.sin(2*ph)+.3*np.sin(3*ph))
        k = np.arange(int(.05*SR)); a[int(.66*SR):int(.66*SR)+len(k)] += 1.3*np.exp(-k/SR/.010)*np.sin(2*np.pi*150*k/SR); save(name, a*np.minimum(1, (N/SR-t)/.04)*np.minimum(1, t/.02), .40)
def blowoff():
    """the valve in the boost pipe opens: a sharp breath of air that falls in pitch, with a little flutter at the end"""
    r = seed('blowoff'); N = int(.62*SR); t = np.arange(N)/SR; x = r.normal(0, 1, N); hi = filt(x, bp(2600, 9000, 1)); lo = filt(x, bp(700, 2600, 1)); hi /= np.std(hi); lo /= np.std(lo)
    e = np.minimum(1, t/.006)*np.exp(-t/.13); f = 1+.55*np.clip((t-.12)/.10, 0, 1)*np.sign(np.sin(2*np.pi*(31*t-9*t*t))); save('rigit_blowoff', (hi*np.exp(-t/.09)+.75*lo)*e*f*np.clip((N/SR-t)/.08, 0, 1), .80)
def raw6():
    """just the V6s without a muffler, and the Kumo's starters"""
    for kind, pts, sec in (('v6', V6, 1.7), ('k256', VOICE['k256']['pts'], 1.5), ('k306', VOICE['k306']['pts'], 1.5)):
        for rpm in pts: engine(f'rigit_{kind}_open_{rpm}', kind, rpm, 1, env(rpm, kind, 1, False), .36, muffled=False, sec=sec)
    for kind in ('k224', 'k256', 'k306'): gear_starter(kind)
def kumo_engines():
    blowoff(); [whistle(f'rigit_kt_whistle_{w}', 7400*w/100, .15) for w in (45, 90)]
    for rpm in (1200, 2600, 4800): blower(f'rigit_blower_{rpm}', rpm, .17)
    for kind, v in VOICE.items():
        d = v['base'][0] == 'd'
        for rpm in v['pts']:
            for load in (1, 0): engine(f'rigit_{kind}_{"on" if load else "off"}_{rpm}', kind, rpm, load, env(rpm, kind, load, True), .29 if load else .23, sec=1.5)
            engine(f'rigit_{kind}_open_{rpm}', kind, rpm, 1, env(rpm, kind, 1, False), .36, muffled=False, sec=1.5); near(kind, rpm)
            if d: engine(f'rigit_{kind}t_on_{rpm}', kind+'t', rpm, 1, env(rpm, kind+'t', 1, True), .28, sec=1.5); near(kind+'t', rpm)
        if not d: gear_starter(kind)
        turn(kind)
        if d:
            turn(kind+'t'); [clatter(f'rigit_{kind}_clatter_{rpm}', kind, rpm, .20) for rpm in CLATTER]
            for w in (45, 90): whistle(f'rigit_{kind}t_whistle_{w}', 6100*w/100, .15)
def starter(kind):
    """solenoid clunk, then the starter motor pulling the engine over each compression"""
    diesel = kind[0] == 'd'; deep = .80 if diesel else 1.; heavy = .30 if diesel else .18
    r = seed('st'+kind); rate = dict(i4=6.4, v6=9.2, v8=11.5, d4=5.4, d6=7.8)[kind]; n = 8; N = int(n/rate*SR); t = np.arange(N)/SR; lab = np.sin(2*np.pi*rate*t); slow = 1-heavy*lab
    ph = 2*np.pi*np.cumsum(slow)/slow.sum()                                           # one turn over the loop
    m = sum(a*np.sin(round(f*deep*N/SR)*ph+p) for f, a, p in ((158,1,0),(316,.7,1),(474,.45,2),(1264,.35,.4),(1422,.3,1.4),(2528,.16,2.2)))
    grind = filt(r.normal(0, 1, N), bp(700, 4200, 1)); grind *= (.55+.45*np.sin(round(1264*deep*N/SR)*ph))/np.std(grind)
    thump = np.zeros(N)
    for k in range(n): i = int((k+.28)/rate*SR); q = np.arange(int(.09*SR)); thump[(i+q) % N] += np.exp(-q/SR/.022)*np.sin(2*np.pi*(62+20*np.exp(-q/SR/.02))*q/SR)
    s = (m*.5+grind*.42)*(1+(.62 if diesel else .42)*lab)+(3.0 if diesel else 2.1)*thump; save('rigit_starter_'+kind, s, rms=.2)
    a = click(r, 1., .16, ((410,.02,1),(880,.012,.7),(2300,.006,.6)), .5); q = np.arange(int(.1*SR))/SR; w = np.sin(2*np.pi*(90*q+600*q*q))*np.exp(-((q-.07)/.03)**2)*.5; a[:len(w)] += w[:len(a)]; save('rigit_starter_%s_in' % kind, a, .6)
    k = np.arange(int(.35*SR))/SR; w = np.sin(2*np.pi*(158*deep*k-140*k*k))*np.exp(-k/.09)+.5*np.sin(2*np.pi*(1200*k-1200*k*k))*np.exp(-k/.07); save('rigit_starter_%s_out' % kind, w+.25*r.normal(0, 1, len(k))*np.exp(-k/.03), .35)

def gear_starter(kind):
    """The Kumo's: a small motor behind a gear, pulling a heavy engine over. Mostly a growl around 330 and the chug of the compressions, hardly any whine: the first
    try had a clear note at 1750 and came round every second, and sounded like a robot (0.6.7). No two compressions are alike, and it takes almost five seconds to repeat.
    The V6s have a taller gear: two furry notes near 1320 and 2090 that sink and climb with every compression, over a dull thud (measured on two recordings Matt sent)"""
    base, V = voice(kind); six = base[1] == '6'; rate = 8.8 if six else 7.6; r = seed('gst3'+kind); n = 40 if six else 29; N = int(n/rate*SR); t = np.arange(N)/SR; each = 1+r.normal(0, .17, n)
    if six: each *= 1+.10*np.cos(2*np.pi*np.arange(n)/6+r.uniform(0, 6))+.06*np.cos(2*np.pi*np.arange(n)/3)                # one cylinder always seals better than the others
    smooth = lambda f, k: (lambda x: x/np.std(x))(filt(r.normal(0, 1, N), lp(f, k)))
    drift = .018*smooth(.9, 2)+.006*smooth(6, 1); ph = np.cumsum(rate*(1+drift)); ph *= n/ph[-1]; lift = np.interp(ph, np.arange(n+1)-.5, [*each, each[0]]); w = 2*np.pi*ph
    slow = (1+drift)*(1-(.075 if six else .115)*np.cos(w)*lift+.02*np.cos(2*w+.7)); pull = (.24+.76*(.62*(.5-.5*np.cos(w+.6))+.38*(.5-.5*np.cos(2*w+2.2)))*lift if six else .46+.54*(.5-.5*np.cos(w+.6))*lift)
    def tone(f, wide, clear):                              # a note with fur on it: noise of a certain width riding along with the motor
        p = np.cumsum(slow); p *= round(f*N/SR)/p[-1]*2*np.pi; a, b = smooth(f*wide, 2), smooth(f*wide, 2); return (clear+(1-clear)*a*.8)*np.cos(p)+(1-clear)*b*.8*np.sin(p)
    f = 332*V['note']**.35; whine = (1320 if kind == 'k306' else 1370)*.98; hum = .55*tone(whine*1.585, .030, .30)+.50*tone(whine, .032, .25)+.20*tone(whine*.49, .05, .12)+.20*tone(whine*3.14, .045, .08)+.16*tone(whine*1.25, .07, .0) if six else tone(f, .020, .45)+.34*tone(f*1.51, .05, .1)+.42*tone(f*2.2, .035, .22)+.17*tone(f*3.7, .06, .08)+.10*tone(f*5.1, .07, .05)
    grit = filt(r.normal(0, 1, N), bp(500, 2600, 1)); grit = grit/np.std(grit)*(1+.35*smooth(40, 1)*.5); chuff = filt(r.normal(0, 1, N), bp(110, 420, 1)); chuff = chuff/np.std(chuff)*np.maximum(0, np.cos(w-2.4))**3*lift
    q = np.arange(int(.13*SR))/SR; thump = np.zeros(N); at_ = np.searchsorted(ph, np.arange(n)+.80*1.-.0)
    for k in range(n): thump[(min(at_[k], N-1)+np.arange(len(q))) % N] += each[k]*np.minimum(1, q/.004)*np.exp(-q/.034)*np.sin(2*np.pi*((66 if six else 60)*V['body'][0]**.12/1.75+22*np.exp(-q/.02))*q)
    s = hum*.62*pull+grit*.30*pull+chuff*.42+1.25*thump; s = balance(s, (-7,-7,-12,-13,-8,-7.5,-11,-23,-34) if six else (-6,-8,-5,-9,-12,-13,-17,-24,-36), .8); save(f'rigit_starter_{kind}', s, rms=.088 if six else .125)
    M = int(.24*SR); q = np.arange(M)/SR; run = np.minimum(1, q/.09); g = (whine if six else f)*(.45+.60*run); a = np.sin(2*np.pi*np.cumsum(g)/SR)*(.13 if six else .30)*run*np.exp(-np.maximum(0, q-.10)/.06); x = filt(r.normal(0, 1, M), bp(260, 1700, 3)); a += .42*x/np.std(x)*np.exp(-((q-.06)/.05)**2)           # the pinion jumps in and the motor picks up
    c = click(r, 1., .14, ((180,.022,1),(410,.016,.7),(930,.008,.35)), .16, (400, 2400)); a[:len(c)] += c[:M]; save(f'rigit_starter_{kind}_in', a*np.minimum(1, (M/SR-q)/.05), .34)
    k = np.arange(int(.40*SR))/SR; g = np.sin(2*np.pi*np.cumsum((whine if six else f)*1.15*np.exp(-k/.22))/SR)*np.exp(-k/.11)*(.16 if six else .30); x = filt(r.normal(0, 1, len(k)), bp(250, 1500, 3)); save(f'rigit_starter_{kind}_out', g+.22*x/np.std(x)*np.exp(-k/.07), .16)

# ---------------------------------------------------------------- two-strokes
Z50 = (1800, 3000, 4500, 6200, 8200)
def two_stroke(name, rpm, load, how, rms, sec=1.9):
    """One small cylinder that fires every turn: a sharp puff when the port opens, and the pipe answers it. Off the throttle it only fires properly every second or third time: that is the
    ring-ding-ding. how: stock (a can full of pipes: dull), sport (an expansion chamber: brassy, a hum round 500), bare (no pipe at all: a crackle)"""
    r = seed(name); cyc = 60/rpm; n = round(sec/cyc); N = int(round(n*cyc*SR)); T = N/SR/n; a = np.zeros(N); gas = np.zeros(N); lazy = not load or rpm < 2400; last = 1.
    for c in range(n):
        g = r.normal(1, .07 if load and rpm > 2400 else .13)
        if lazy: g *= (1.15 if last < .6 else .42) if rpm < 2400 else (1.1 if last < .7 else r.choice((.35, .55, .8)))   # a charge full of old smoke burns badly, the next one all the better
        last = g; t0 = (c+r.normal(0, .010 if load else .022))*T; tau = .00042+.040*T; k = np.arange(int(tau*12*SR)); x = k/SR/tau; i = (int(t0*SR)+k) % N; a[i] += g*(x*np.exp(1-x)-.45*np.exp(-((x-3.6)/1.5)**2)); gas[i] += g*np.exp(-x*.7)
    pipe = lambda L, loss: (lambda f: 1/abs(1+loss*np.exp(-(f/2600)**1.1)*np.exp(-2j*np.pi*f*2*L/510)))
    ex = filt(a, pipe(.80 if how != 'bare' else .12, .62 if how == 'sport' else .45)); ex /= np.std(ex); h = filt(r.normal(0, 1, N), bp(500, 5200, 1))*filt(gas, lp(900, 1)); h /= np.std(h)
    if how == 'stock': ex = filt(ex, peak(240, 2., 1.2)); ex = filt(ex, peak(520, 2.4, .9)); ex = filt(ex, lp(1000 if load else 720, 1)); s = ex/np.std(ex)+.20*h
    elif how == 'sport': ex = np.tanh(ex*1.5+.2); ex = filt(ex, peak(470, 2.6, 1.9)); ex = filt(ex, peak(1050, 3., 1.3)); ex = filt(ex, lp(2600, 1)); s = ex/np.std(ex)+.30*h
    else: ex = np.tanh(ex*2.2); ex = filt(ex, lp(4200, 1)); s = ex/np.std(ex)+.7*h
    save(name, filt(s, hp(55, 2)), rms=rms)
def two_stroke_near(name, rpm, rms, sec=1.7):
    """next to it: the gulp of the carburetor, the fan, and a piston that rattles in its bore"""
    r = seed(name); cyc = 60/rpm; n = round(sec/cyc); N = int(round(n*cyc*SR)); T = N/SR/n; t = np.arange(N)/SR; suck = np.zeros(N); tick = np.zeros(N)
    for c in range(n):
        k = np.arange(int(T*.42*SR)); x = k/len(k); suck[(int((c+.35)*T*SR)+k) % N] -= np.sin(np.pi*x)**2*r.normal(1, .07)
        for q, g in ((0, 1.), (.52, .6)): k = np.arange(170); tick[(int((c+q+r.normal(0, .004))*T*SR)+k) % N] += g*r.normal(1, .22)*np.exp(-k/26)*(np.sin(k*.33)+.6*np.sin(k*.61+1))
    s = filt(suck, peak(360, 2.5, 2.)); s = filt(s, bp(110, 1500, 1)); fan = filt(r.normal(0, 1, N), bp(600, 3400, 1))*(1+.4*np.sin(2*np.pi*round(rpm/60*9*N/SR)*t/(N/SR))); save(name, s/np.std(s)+.45*tick/np.std(tick)+.30*(rpm/4000)*fan/np.std(fan), rms=rms)
def moped():
    for rpm in Z50:
        two_stroke(f'rigit_z50_on_{rpm}', rpm, 1, 'stock', .26); two_stroke(f'rigit_z50_off_{rpm}', rpm, 0, 'stock', .20); two_stroke(f'rigit_z50_sport_{rpm}', rpm, 1, 'sport', .30); two_stroke(f'rigit_z50_bare_{rpm}', rpm, 1, 'bare', .32); two_stroke_near(f'rigit_z50_near_{rpm}', rpm, .16)
    # the starter: a motor no bigger than a fist, two gears and a tiny engine that turns over nine times a second
    r = seed('z50start'); n = 19; rate = 9.4; N = int(n/rate*SR); t = np.arange(N)/SR; each = 1+r.normal(0, .12, n+1); each[-1] = each[0]; ph = t*rate; w = 2*np.pi*ph; lift = np.interp(ph, np.arange(n+1), each); slow = 1-.06*np.cos(w)*lift; p = np.cumsum(slow); p /= p[-1]
    fur = lambda f: (lambda x: x/np.std(x))(filt(r.normal(0, 1, N), lp(f, 2))); s = sum(g*(c+(1-c)*fur(f*.03))*np.sin(2*np.pi*round(f*N/SR)*p+q) for f, g, c, q in ((610, .8, .5, 0), (1220, .6, .35, 1), (1830, .35, .2, 2), (2560, .22, .1, .4)))*(.55+.45*(.5-.5*np.cos(w+.6))*lift)
    x = filt(r.normal(0, 1, N), bp(700, 4200, 1)); puff = filt(r.normal(0, 1, N), bp(140, 700, 1)); save('rigit_z50_starter', s/np.std(s)*.6+x/np.std(x)*.32+puff/np.std(puff)*np.maximum(0, np.cos(w-2.2))**3*.9, rms=.11)
    a = click(r, 1., .10, ((520, .012, 1), (1400, .006, .6)), .35); save('rigit_z50_starter_in', a, .34); k = np.arange(int(.28*SR))/SR; save('rigit_z50_starter_out', np.sin(2*np.pi*(900*k-1100*k*k))*np.exp(-k/.07)+.3*r.normal(0, 1, len(k))*np.exp(-k/.03), .22)
    # it catches, it dies, and the kick lever
    q = np.arange(int(.09*SR))/SR; puff = lambda b, at_, g: at(b, g*(np.exp(-q/.007)*np.sin(2*np.pi*(210+160*np.exp(-q/.004))*q)+.35*np.exp(-q/.010)*r.normal(0, 1, len(q))), at_)
    N = int(.75*SR); b = np.zeros(N); x = .03; f = 9.
    while x < .6: puff(b, x, r.uniform(.5, 1.)*math.exp(-max(0, x-.38)/.14)); x += 1/f; f = min(f*1.22, 46)
    save('rigit_z50_catch', filt(b, lp(1500, 1)), .55); N = int(.6*SR); b = np.zeros(N); x = .01; f = 28.; g = 1.
    while x < .48 and f > 5: puff(b, x, g*r.uniform(.6, 1.)); x += 1/f; f *= .80; g *= .84
    save('rigit_z50_stop', filt(b, lp(1300, 1)), .40)
    N = int(.72*SR); b = np.zeros(N)
    for i in range(15): at(b, click(r, .5*r.uniform(.5, 1.), .03, ((1900, .004, .8), (3300, .003, .5)), .5, (1200, 7000), .002), .03+.30*(i/15)**.72)
    [puff(b, .12+.085*i, .5*.8**i) for i in range(4)]; at(b, click(r, .8, .09, ((330, .012, 1), (980, .007, .6)), .4), .46); save('rigit_kick', b, .6)
    N = int(1.6*SR); t = np.arange(N)/SR; sq = np.tanh(3*np.sin(2*np.pi*round(415*1.6)/1.6*t))*.6+np.tanh(3*np.sin(2*np.pi*round(498*1.6)/1.6*t))*.4; s = filt(sq, bp(380, 2600, 1)); s = filt(s, peak(1300, 4, 2.)); save('rigit_horn_small', s, rms=.16)

# ---------------------------------------------------------------- things being hit, dropped, turned
def click(r, amp, sec, modes, noise, nb=(800, 7000), nt=.004):
    t = np.arange(int(sec*SR))/SR; a = np.zeros(len(t))
    for f, d, g in modes: a += g*np.sin(2*np.pi*f*r.normal(1, .01)*t+r.uniform(0, .6))*np.exp(-t/d)
    x = r.normal(0, 1, len(t)); x = filt(x, bp(*nb, 1)); a += noise*x/np.std(x)*np.exp(-t/nt); a *= np.minimum(1, t/.0006); return amp*a*np.minimum(1, (sec-t)/.01)
def at(buf, a, when):
    i = int(when*SR); e = min(len(buf), i+len(a)); buf[i:e] += a[:e-i]; return buf
def steps():
    for v in range(4):
        r = seed('step%d' % v); L = .30; t = np.arange(int(L*SR))/SR
        def foot(low, lowd, heel, scuffband, scuff, sd, grain=0):
            a = np.zeros(len(t)); at(a, click(r, heel, .1, ((low, lowd, 1.), (low*2.3, lowd*.5, .45)), .30, (300, 3500), .006), 0.); at(a, click(r, heel*.45, .1, ((low*1.35, lowd*.8, .8),), .30, (500, 4500), .008), .085+r.uniform(-.01, .02))
            x = filt(r.normal(0, 1, len(t)), bp(*scuffband, 1)); x /= np.std(x)
            if grain:                                      # gravel and grass: lots of tiny separate crunches
                g = np.zeros(len(t)); i = (r.beta(1.6, 3.2, grain)*len(t)*.85).astype(int); g[i] = r.exponential(1, grain); g = filt(g, lambda f: 1/(1+(f/160)**2)); x *= g/g.max()*2.6
            return a+scuff*x*np.exp(-((t-.05)/sd)**2)
        save(f'rigit_step_hard_{v}', foot(118, .016, 1., (900, 5200), .06, .06), .5)
        save(f'rigit_step_dirt_{v}', foot(82, .022, .7, (500, 5600), .30, .09, 46), .5)
        save(f'rigit_step_grass_{v}', foot(70, .024, .45, (1500, 8200), .24, .11, 90), .42)
        save(f'rigit_step_metal_{v}', foot(190, .05, .8, (900, 6000), .04, .05)+click(r, .35, L, ((431,.12,1),(1187,.07,.5),(2310,.04,.3)), 0), .5)
    r = seed('jump'); t = np.arange(int(.32*SR))/SR; x = filt(r.normal(0, 1, len(t)), bp(500, 3800, 1)); save('rigit_jump', x/np.std(x)*.18*np.exp(-((t-.10)/.07)**2)+click(r, .5, .32, ((95,.02,1),), .5, (700, 5000), .014), .34)
    r = seed('land'); a = np.zeros(int(.4*SR)); at(a, click(r, 1., .25, ((72,.045,1.),(130,.03,.6)), .4, (200, 2600), .018), 0); at(a, click(r, .7, .25, ((84,.04,1.),(160,.02,.5)), .4, (300, 3600), .02), .028); save('rigit_land', a, .7)
def items():
    r = seed('pick'); t = np.arange(int(.24*SR))/SR; x = filt(r.normal(0, 1, len(t)), bp(1200, 6500, 1)); a = x/np.std(x)*.16*(np.exp(-((t-.05)/.03)**2)+.7*np.exp(-((t-.14)/.04)**2)); a += click(r, .35, .24, ((620,.012,1),(1450,.008,.6)), .3); save('rigit_pick', a, .36)
    r = seed('light'); a = np.zeros(int(.35*SR)); at(a, click(r, 1, .2, ((240,.018,1),(610,.012,.7),(1320,.008,.4)), .5), 0); at(a, click(r, .4, .2, ((260,.015,1),(660,.012,.7)), .4), .075); save('rigit_drop_light', a, .45)
    r = seed('can'); a = np.zeros(int(.7*SR)); at(a, click(r, 1, .6, ((143,.06,1),(390,.10,.8),(742,.07,.5),(1290,.05,.35),(2140,.03,.2)), .5), 0); at(a, click(r, .45, .4, ((150,.05,1),(402,.09,.8),(760,.06,.5)), .4), .10)
    q = np.arange(int(.5*SR))/SR; w = np.sin(2*np.pi*(5*q))*np.exp(-q/.2); x = filt(r.normal(0, 1, len(q)), bp(300, 1500, 1)); at(a, .10*x/np.std(x)*np.abs(w), .15); save('rigit_drop_can', a, .5)
    r = seed('metal'); a = np.zeros(int(.8*SR)); M = ((187,.07,1),(512,.14,.7),(1021,.12,.55),(1733,.09,.4),(2870,.06,.25)); at(a, click(r, 1, .7, M, .7), 0); at(a, click(r, .5, .5, M, .5), .09); at(a, click(r, .25, .4, M, .4), .16); save('rigit_drop_metal', a, .55)
    r = seed('heavy'); a = np.zeros(int(1.*SR)); M = ((58,.09,1.2),(121,.10,1),(337,.16,.5),(803,.12,.3),(1490,.07,.18)); at(a, click(r, 1, .9, M, .6, (200, 3500), .012), 0); at(a, click(r, .5, .6, M, .4, (200, 3500), .012), .11); save('rigit_drop_heavy', a, .8)
    r = seed('tyre'); a = np.zeros(int(.8*SR)); M = ((66,.07,1.),(104,.06,.8),(188,.04,.5)); [at(a, click(r, g, .3, M, .25, (200, 1800), .012), w) for w, g in ((0,1),(.21,.5),(.36,.26),(.46,.13))]; save('rigit_drop_tyre', a, .7)
def tools():
    r = seed('ratchet'); L = 1.2; a = np.zeros(int(L*SR))                                  # back and forth: a click train, then the pull
    for s in range(3):
        for k in range(9): at(a, click(r, .8+.2*r.random(), .05, ((2900,.0035,1),(4600,.002,.7),(1500,.004,.4)), .6, (2000, 9000), .0015), s*.4+k*.021+r.normal(0, .001))
        q = np.arange(int(.15*SR))/SR; x = filt(r.normal(0, 1, len(q)), bp(400, 1900, 1)); at(a, .10*x/np.std(x)*np.sin(np.pi*q/.15), s*.4+.22)
    save('rigit_ratchet', a, .42)
    r = seed('off'); a = np.zeros(int(.9*SR)); M = ((232,.05,1),(640,.09,.7),(1370,.07,.5),(2510,.04,.3)); at(a, click(r, .5, .2, ((1900,.01,1),(3400,.006,.6)), .5), 0); at(a, click(r, 1, .7, M, .6), .10); at(a, click(r, .3, .3, ((3100,.03,1),(4700,.02,.6)), .1), .30); at(a, click(r, .22, .3, ((3150,.03,1),(4650,.02,.6)), .1), .38); save('rigit_part_off', a, .6)
    r = seed('on'); a = np.zeros(int(.8*SR)); M = ((150,.05,1.1),(420,.06,.7),(980,.05,.4)); at(a, click(r, 1, .5, M, .5), 0); [at(a, click(r, .5, .1, ((2700,.006,1),(4300,.003,.7),(1250,.006,.5)), .5), .22+k*.055) for k in range(4)]; at(a, click(r, .8, .2, ((900,.012,1),(1900,.008,.7)), .5), .47); save('rigit_part_on', a, .6)
    r = seed('spray'); N = int(1.2*SR); x = filt(r.normal(0, 1, N), bp(2600, 9500, 1)); save('rigit_spray', x*(1+.12*np.sin(2*np.pi*20*np.arange(N)/N)), rms=.12)
    r = seed('scrub'); N = int(.8*SR); t = np.arange(N)/SR; x = filt(r.normal(0, 1, N), bp(900, 5200, 1)); save('rigit_scrub', x*(.08+np.abs(np.sin(2*np.pi*2.5*t))**1.5), rms=.10)
    r = seed('rattle'); a = np.zeros(int(.7*SR)); [at(a, click(r, r.uniform(.5, 1), .06, ((3300,.006,1),(5200,.004,.7)), .3, (3000, 9000), .002), w) for w in np.sort(r.uniform(0, .6, 12))]; save('rigit_can_shake', a, .35)
def lift():
    """electric motor and gear pump: hum at the mains, the pump whining over it"""
    r = seed('lift'); N = int(2.*SR); t = np.arange(N)/SR; vib = 1+.01*np.sin(2*np.pi*3*t); base = 2*np.pi*t
    m = sum(a*np.sin(base*f+p+.4*np.sin(base*3)) for f, a, p in ((60,.7,0),(120,1.,1),(180,.35,2),(240,.4,.3),(29,.3,0),(406,.5,1),(812,.55,2),(1218,.28,.5),(1624,.2,1),(2436,.08,2)))
    x = filt(r.normal(0, 1, N), bp(300, 3200, 1)); s = m*vib+.75*x/np.std(x)*(1+.3*np.sin(base*29)); save('rigit_lift_up', s, rms=.17)
    q = np.arange(int(.45*SR))/SR; u = np.minimum(1, q/.3)**.7; ph = 2*np.pi*np.cumsum(u)/SR; a = sum(g*np.sin(ph*f) for f, g in ((60,.7),(120,1.),(406,.5),(812,.5),(1624,.2)))*u; a += click(r, 3., .45, ((520,.02,1),(1700,.008,.7)), .6); save('rigit_lift_on', a*np.minimum(1, (.45-q)/.06), .5)
    q = np.arange(int(.8*SR))/SR; u = np.exp(-q/.28); ph = 2*np.pi*np.cumsum(u)/SR; a = sum(g*np.sin(ph*f) for f, g in ((120,1.),(406,.5),(812,.5),(1624,.2)))*u; a += at(np.zeros(len(q)), click(r, 2.4, .6, ((96,.07,1.2),(310,.12,.8),(870,.08,.5)), .6), .08); save('rigit_lift_off', a, .5)
    x = filt(r.normal(0, 1, N), bp(600, 5200, 1)); y = filt(r.normal(0, 1, N), bp(80, 320, 1)); save('rigit_lift_down', x/np.std(x)+.7*y/np.std(y)*(1+.4*np.sin(base*7))+.18*np.sin(base*233), rms=.10)
def truck():
    r = seed('key'); a = np.zeros(int(1.9*SR)); at(a, click(r, 1, .1, ((1450,.008,1),(3200,.005,.8),(620,.01,.5)), .7), 0); at(a, click(r, .5, .1, ((2100,.005,1),(900,.008,.6)), .5), .09)     # key, relay, then the fuel pump primes
    q = np.arange(int(1.6*SR))/SR; e = np.minimum(1, q/.05)*np.minimum(1, (1.6-q)/.10); x = filt(r.normal(0, 1, len(q)), bp(250, 1500, 1)); at(a, e*(.055*np.sin(2*np.pi*287*q)+.04*np.sin(2*np.pi*574*q+1)+.02*np.sin(2*np.pi*1148*q)+.03*x/np.std(x)), .16); save('rigit_key_on', a, .45)
    a = np.zeros(int(.25*SR)); at(a, click(r, 1, .1, ((1250,.008,1),(2900,.005,.8),(560,.01,.5)), .7), 0); at(a, click(r, .5, .1, ((760,.01,1),), .4), .06); save('rigit_key_off', a, .4)
    a = np.zeros(int(.55*SR)); at(a, click(r, .7, .2, ((980,.014,1),(2200,.008,.7),(410,.02,.6)), .5), 0); x = filt(r.normal(0, 1, int(.3*SR)), bp(300, 1400, 2)); q = np.arange(len(x))/SR; at(a, .12*x/np.std(x)*np.sin(np.pi*q/.3)**2, .10); save('rigit_door_open', a, .5)
    a = np.zeros(int(.7*SR)); at(a, click(r, 1, .5, ((74,.05,1.3),(148,.05,1),(311,.05,.5),(690,.03,.3)), .7, (250, 3000), .014), 0); at(a, click(r, .5, .2, ((1150,.012,1),(2500,.008,.6)), .4), .035); save('rigit_door_shut', a, .75)
    a = np.zeros(int(.3*SR)); at(a, click(r, 1, .2, ((165,.02,1),(420,.018,.6),(1100,.01,.3)), .4, (300, 3000), .008), 0); at(a, click(r, .6, .2, ((140,.02,1),(360,.018,.6)), .3, (300, 3000), .008), .07); save('rigit_shift', a, .4)
    N = int(3.*SR); t = np.arange(N)/SR; x = filt(r.normal(0, 1, N), bp(60, 900, 1)); h = filt(r.normal(0, 1, N), bp(700, 1900, 1)); tread = np.sin(2*np.pi*round(410*3)*t/3)*(1+.5*np.sin(2*np.pi*4*t/3)); save('rigit_tyres', x/np.std(x)+.5*h/np.std(h)+.05*tread, rms=.22)
    x = filt(r.normal(0, 1, N), bp(260, 1500, 1)); g = filt(r.normal(0, 1, N), lp(1.6, 2)); g = 1+.25*g/np.std(g); save('rigit_wind', x/np.std(x)*g, rms=.22)
    N = int(1.6*SR); t = np.arange(N)/SR; x = filt(r.normal(0, 1, N), bp(480, 2100, 1)); fm = filt(r.normal(0, 1, N), lp(14, 1)); fm = np.cumsum(fm-fm.mean()); fm = fm/np.std(fm)*2.4; s = sum(g*np.sin(2*np.pi*round(f*1.6)*t/1.6+k*fm) for f, g, k in ((612,1.,1.),(925,.7,1.4),(1310,.4,1.9))); save('rigit_skid', x/np.std(x)*.75+s*.8, rms=.2)
    a = np.zeros(int(1.3*SR)); M = ((92,.08,1.2),(263,.12,1),(591,.10,.7),(1217,.08,.5),(2330,.05,.35)); at(a, click(r, 1, 1.2, M, 1., (200, 6000), .05), 0); [at(a, click(r, r.uniform(.1, .4), .3, ((r.uniform(1500, 5200),.03,1),), .4, (2000, 9000), .01), w) for w in np.sort(r.uniform(.05, .9, 16))]; save('rigit_crash', a, .85)
    N = int(1.*SR); t = np.arange(N)/SR; s = sum(g*np.sin(2*np.pi*f*k*t+k) for f in (415, 523) for k, g in ((1,.5),(2,1),(3,.9),(4,.55),(5,.4),(6,.25),(8,.12))); s = np.tanh(s*.6); save('rigit_horn', filt(s, bp(350, 4200, 1)), rms=.2)
def panels():
    """hood, tailgate, hatch, fold-down bed: a latch, then sheet metal, gas struts or springs"""
    latch = lambda r, g=1.: click(r, g, .12, ((1180,.010,1),(2650,.006,.7),(540,.014,.6)), .5)
    def hiss(r, sec, lo, hi, g): q = np.arange(int(sec*SR))/SR; x = filt(r.normal(0, 1, len(q)), bp(lo, hi, 1)); return g*x/np.std(x)*np.sin(np.pi*q/sec)**.7
    def creak(r, sec, f0, f1, g): q = np.arange(int(sec*SR))/SR; f = np.linspace(f0, f1, len(q))*(1+.03*np.sin(2*np.pi*9*q)); p = 2*np.pi*np.cumsum(f)/SR; return g*sum(np.sin(p*k)/k for k in (1, 2, 3, 5))*np.sin(np.pi*q/sec)**2
    THIN = ((118,.09,1.1),(236,.12,.9),(417,.11,.6),(765,.08,.4),(1530,.05,.2)); GATE = ((92,.10,1.2),(204,.14,1),(388,.16,.8),(910,.11,.5),(1840,.07,.3))
    r = seed('hoodo'); a = np.zeros(int(.95*SR)); at(a, latch(r), 0); at(a, click(r, .35, .3, THIN, .2), .05); at(a, creak(r, .5, 310, 390, .05), .15); at(a, latch(r, .4), .82); save('rigit_hood_open', a, .45)
    r = seed('hoods'); a = np.zeros(int(.9*SR)); at(a, click(r, 1, .8, THIN, .6, (250, 3500), .012), 0); at(a, latch(r, .5), .03); at(a, click(r, .3, .5, THIN, .2), .10); save('rigit_hood_shut', a, .7)
    r = seed('gateo'); a = np.zeros(int(1.3*SR)); at(a, latch(r), 0); at(a, creak(r, .4, 240, 200, .05), .08); at(a, click(r, .9, .8, GATE, .6, (250, 4000), .012), .50); at(a, click(r, .35, .5, GATE, .3), .60)
    for k in range(5): at(a, click(r, r.uniform(.08, .2), .08, ((2900,.006,1),(4300,.004,.6)), .3, (2500, 9000), .002), .52+k*.045+r.uniform(0, .02))
    save('rigit_gate_open', a, .62)
    r = seed('gates'); a = np.zeros(int(.9*SR)); at(a, click(r, 1, .7, GATE, .7, (250, 4000), .010), 0); at(a, latch(r, .8), .025); save('rigit_gate_shut', a, .7)
    r = seed('hatcho'); a = np.zeros(int(1.2*SR)); at(a, latch(r), 0); at(a, click(r, .3, .3, THIN, .2), .04); at(a, hiss(r, .95, 1400, 6000, .05), .10); at(a, click(r, .25, .2, ((150,.03,1),(330,.02,.5)), .2), 1.0); save('rigit_hatch_open', a, .4)
    r = seed('hatchs'); a = np.zeros(int(.9*SR)); at(a, click(r, 1, .6, ((84,.07,1.3),(171,.07,1),(342,.06,.5),(720,.04,.3)), .7, (250, 3200), .014), 0); at(a, latch(r, .6), .03); save('rigit_hatch_shut', a, .7)
    SOFT = ((96,.05,1),(188,.05,.7),(520,.03,.3))
    r = seed('bedd'); a = np.zeros(int(1.0*SR)); at(a, latch(r, .5), 0); at(a, creak(r, .45, 420, 330, .06), .12); at(a, click(r, .8, .4, SOFT, .4, (200, 1500), .03), .62); at(a, creak(r, .22, 700, 560, .03), .70); save('rigit_bed_down', a, .45)
    r = seed('bedu'); a = np.zeros(int(1.0*SR)); at(a, creak(r, .5, 330, 440, .06), .0); at(a, click(r, .6, .3, SOFT, .4, (200, 1500), .03), .62); at(a, latch(r, .6), .68); save('rigit_bed_up', a, .45)
    r = seed('hiss'); a = hiss(r, 1.6, 1500, 9000, .3); a *= np.exp(-np.arange(len(a))/SR/.7); save('rigit_hiss', a, .45)
    r = seed('pop'); n = int(1.2*SR); q = np.arange(n)/SR; a = r.normal(0, 1, n)*np.exp(-q/.018)+.8*np.sin(2*np.pi*(70+60*np.exp(-q/.03))*q)*np.exp(-q/.09)+.10*filt(r.normal(0, 1, n), bp(900, 7000, 1))*np.exp(-q/.30); save('rigit_tire_pop', a, .9)
    r = seed('air'); n = int(1.5*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(1200, 8000, 1)); y = filt(r.normal(0, 1, n), bp(300, 900, 1)); save('rigit_air', .16*x/np.std(x)+.06*y/np.std(y), .35)
    r = seed('jack'); n = int(.42*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(700, 3200, 1)); a = .5*x/np.std(x)*np.exp(-((q-.10)/.055)**2)*.5+sum(g*np.sin(2*np.pi*f*q)*np.exp(-q*d) for f, g, d in ((410, .5, 60), (1130, .35, 85), (2270, .2, 120)))+.5*np.where(q > .23, np.sin(2*np.pi*190*(q-.23))*np.exp(-np.maximum(q-.23, 0)*55), 0); save('rigit_jack', a, .5)
    r = seed('compressor'); n = 2*SR; q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(200, 3000, 1)); f = 23; e = (.5+.5*np.sin(2*np.pi*f*q))**4; a = .55*np.sin(2*np.pi*f*q)*.5+.6*np.sin(2*np.pi*3*f*q+.6)*e+.35*np.sin(2*np.pi*5*f*q)*e+.32*x/np.std(x)*(.25+e)+.12*np.sin(2*np.pi*120*q); save('rigit_compressor', a, .5)
    r = seed('generator'); n = 2*SR; q = np.arange(n)/SR; k = np.arange(0, n, SR//30); p = np.zeros(n); p[k] = r.uniform(.82, 1.1, len(k)); e = signal_decay(p, .010); y = filt(r.normal(0, 1, n), bp(160, 2600, 1)); y /= np.std(y); a = .9*signal_ring(p, 92, 60)+.5*signal_ring(p, 214, 95)+.30*y*np.minimum(1.4, e*1.6)+.10*np.sin(2*np.pi*120*q)+.06*np.sin(2*np.pi*240*q+.4)+.07*y; save('rigit_generator', np.tanh(a*.9), .5)
    r = seed('cord'); n = int(.9*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(500, 4200, 1)); save('rigit_pull_cord', .5*x/np.std(x)*np.exp(-((q-.22)/.12)**2)*(.6+.4*np.sin(2*np.pi*46*q))+.5*sum(np.sin(2*np.pi*88*(q-t))*np.exp(-np.maximum(q-t, 0)*40)*(q > t) for t in (.20, .32, .46, .62)), .5)
    r = seed('garage_door'); n = int(1.6*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(120, 900, 1)); x *= .55+.45*np.sin(2*np.pi*10*q)**2; h = .30*np.sin(2*np.pi*120*q)+.16*np.sin(2*np.pi*240*q+1)+.08*np.sin(2*np.pi*360*q); c = np.zeros(n)
    for i in range(16): k = int((i+.5)*n/16); m = min(n-k, 2600); c[k:k+m] += r.uniform(.5, 1)*np.exp(-np.arange(m)/420)*r.normal(0, 1, m)
    save('rigit_garage_door', .20*x/np.std(x)+.5*h+.35*filt(c, bp(700, 4200, 1)), .5)
    def roll(r, sec): q = np.arange(int(sec*SR))/SR; x = filt(r.normal(0, 1, len(q)), bp(180, 1700, 1)); return .10*x/np.std(x)*(1+.5*np.sin(2*np.pi*31*q))*np.sin(np.pi*q/sec)**.5      # rollers in a rail
    r = seed('slideo'); a = np.zeros(int(.95*SR)); at(a, latch(r), 0); at(a, roll(r, .55), .08); at(a, click(r, .5, .25, SOFT, .4, (250, 2500), .01), .60); save('rigit_slide_open', a, .5)
    r = seed('slides'); a = np.zeros(int(1.0*SR)); at(a, roll(r, .22), 0); at(a, click(r, 1, .7, GATE, .7, (250, 3600), .012), .18); at(a, latch(r, .7), .21); save('rigit_slide_shut', a, .7)
def gear():
    def bang(r, sec, low, crack, tail): n = int(sec*SR); q = np.arange(n)/SR; x = r.normal(0, 1, n); return crack*x*np.exp(-q/.006)+1.1*np.sin(2*np.pi*(low+low*1.6*np.exp(-q/.02))*q)*np.exp(-q/.06)+.55*filt(x, bp(180, 2600, 1))*np.exp(-q/.045)+tail*filt(r.normal(0, 1, n), bp(120, 1500, 1))*np.exp(-q/(sec*.28))
    r = seed('revolver'); save('rigit_gun', bang(r, 1.5, 95, 1.0, .10), .95)
    r = seed('shotgun'); save('rigit_shotgun', bang(r, 1.9, 62, .9, .17), .98)
    r = seed('gunclick'); save('rigit_gun_click', click(r, 1, .08, ((2300,.006,1),(5100,.003,.6)), .3, (2000, 9000), .001), .30)
    r = seed('pump'); a = np.zeros(int(.7*SR)); at(a, click(r, .8, .2, ((900,.012,1),(2100,.008,.7)), .7, (600, 7000), .006), .04); at(a, click(r, 1, .2, ((760,.014,1),(1800,.009,.7)), .7, (600, 7000), .006), .26); save('rigit_gun_pump', a, .55)
    r = seed('reload'); a = np.zeros(int(1.1*SR)); [at(a, click(r, r.uniform(.5, .9), .12, ((1500,.010,1),(3600,.006,.6)), .4, (1200, 9000), .002), .06+.15*k) for k in range(5)]; at(a, click(r, 1, .15, ((800,.014,1),(1900,.008,.7)), .6, (600, 7000), .004), .92); save('rigit_gun_load', a, .45)
    r = seed('cuffs'); a = np.zeros(int(.8*SR)); [at(a, click(r, .5+.04*k, .05, ((3100,.004,1),(5600,.003,.6)), .2, (2500, 10000), .001), .05+.028*k) for k in range(12)]; at(a, click(r, 1, .12, ((1700,.010,1),(3900,.006,.7)), .3, (1500, 9000), .002), .42); save('rigit_cuffs', a, .45)
    r = seed('swing'); n = int(.45*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(260, 1500, 1)); save('rigit_swing', x*np.sin(np.pi*np.clip(q/.45, 0, 1))**3, .30)
    r = seed('thump'); save('rigit_thump', click(r, 1, .30, ((95,.05,1.2),(190,.03,.6)), .7, (120, 1400), .015), .7)
    r = seed('batmetal'); save('rigit_clang', click(r, 1, .6, ((430,.12,1),(910,.10,.7),(1730,.06,.5),(2950,.04,.3)), .5, (300, 6000), .004), .65)
def misc():
    r = seed('cash'); a = np.zeros(int(1.*SR)); at(a, click(r, .6, .3, ((310,.03,1),(840,.02,.7)), .6), 0); [at(a, click(r, g, .8, ((2093,.22,1),(4190,.12,.5),(6270,.07,.25)), .1), w) for w, g in ((.12,1),(.21,.7))]; save('rigit_cash', a, .36)
    r = seed('ui'); save('rigit_click', click(r, 1, .06, ((1700,.004,1),(3400,.002,.5)), .3, (2000, 8000), .001), .22)
    r = seed('glug'); N = int(1.6*SR); a = np.zeros(N)                                     # pouring from a jug: big bubbles going up, a thin stream
    for w in np.arange(0, 1.6, .2):
        n = int(.16*SR); q = np.arange(n)/SR; f = r.uniform(170, 230)*(1+1.4*q/.16); b = np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*q/.16)**1.5; i = (int(w*SR)+np.arange(n)) % N; a[i] += r.uniform(.6, 1.)*b
    x = filt(r.normal(0, 1, N), bp(700, 3600, 1)); save('rigit_glug', a+.16*x/np.std(x), rms=.10)
    r = seed('stream'); N = int(2.4*SR); a = np.zeros(N)                                   # a thin stream into a pan: a soft hiss and small round drops
    for w in np.arange(0, 2.4, .031):
        n = int(r.uniform(.02, .05)*SR); q = np.arange(n)/SR; f = r.uniform(420, 1250)*(1+2.2*q/(n/SR)); b = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-q*70)*np.minimum(1, q/.003); i = (int((w+r.uniform(-.012, .012))*SR)+np.arange(n)) % N; a[i] += r.uniform(.2, 1.)*b
    x = filt(r.normal(0, 1, N), bp(500, 2600, 1)); save('rigit_stream', a/np.std(a)+.35*x/np.std(x), rms=.07)
    r = seed('grind'); N = int(.6*SR); q = np.arange(N)/SR; x = filt(r.normal(0, 1, N), bp(900, 5200, 1)); g = np.abs(np.sin(2*np.pi*96*q+.8*np.sin(2*np.pi*7*q)))**3          # gear teeth skating over each other
    save('rigit_grind', (x/np.std(x)*(.25+g)+.8*sum(np.sin(2*np.pi*f*q+k) for k, f in enumerate((620, 1130, 1710, 2480)))*g)*np.minimum(1, q/.02)*np.minimum(1, (.6-q)/.10), .6)
    r = seed('switch'); a = np.zeros(int(.12*SR)); at(a, click(r, 1, .1, ((1100,.005,1),(2600,.003,.7),(400,.01,.5)), .6), 0); at(a, click(r, .5, .05, ((1500,.004,1),), .4), .022); save('rigit_switch', a, .4)
    r = seed('pump'); N = int(1.*SR); t = np.arange(N)/SR; x = filt(r.normal(0, 1, N), bp(300, 2400, 1)); save('rigit_fuel', .6*np.sin(2*np.pi*98*t)+.5*np.sin(2*np.pi*196*t+1)+.25*np.sin(2*np.pi*588*t)+.8*x/np.std(x)*(1+.4*np.sin(2*np.pi*14*t)), rms=.11)
    a = np.zeros(int(.4*SR)); [at(a, click(r, g, .3, ((f,.06,1),(f*1.51,.04,.6),(f*2.24,.03,.3)), .1, (3000, 9000), .002), w) for w, f, g in ((0,3900,1),(.05,4700,.7),(.09,4200,.8),(.16,5100,.5),(.22,4400,.3))]; save('rigit_keys_up', a, .3)
def note(a, when, dur, f, amp=1., harm=(1., .12, .03), trem=0., tail=.12):
    """one whistled note: f is a list of pitches it slides through"""
    n = int(dur*SR); q = np.arange(n)/max(1, n-1); fr = np.interp(q, np.linspace(0, 1, len(f)), f); ph = 2*np.pi*np.cumsum(fr)/SR; e = np.minimum(1, q*dur/.012)*np.minimum(1, (1-q)*dur/min(.05, dur*.4)); e = e*(1-trem*(.5+.5*np.sin(2*np.pi*28*q*dur)))
    at(a, sum(h*np.sin((k+1)*ph) for k, h in enumerate(harm))*e*amp, when)
def outdoors(a, name, far=.35):
    """the woods answer a little, high tones less"""
    r = seed(name+'air'); n = int(.55*SR); t = np.arange(n)/SR; h = r.normal(0, 1, n)*np.exp(-t/.13); h = filt(h, bp(500, 5200, 1)); h /= np.sqrt((h**2).sum()); L = len(a)+n; w = np.fft.irfft(np.fft.rfft(a, L)*np.fft.rfft(h, L), L); return np.r_[a, np.zeros(n)]+far*w
def nature():
    # sirens, birds and crickets are recordings now: sounds_nature.py
    r = seed('by'); N = int(3*SR); T = np.arange(N)/SR; x = filt(r.normal(0, 1, N), lambda f: bp(120, 1500, 1)(f)*peak(720, 1.2, 1.4)(f)); h = sum(np.sin(2*np.pi*round(52*k*3)/3*T+r.uniform(0, 6))/k for k in range(1, 9)); save('rigit_car_by', x/np.std(x)+.28*h/np.std(h), rms=.16)
def fun():
    r = seed('fun'); n = int(1.5*SR); q = np.arange(n)/SR
    x = filt(r.normal(0, 1, n), bp(1400, 7000, 1)); save('rigit_fw_launch', (x/np.std(x)*.3*np.clip(q*9, 0, 1)*np.exp(-q*2.2)+.35*np.sin(2*np.pi*(1500*q+260*q*q))*np.exp(-q*2.8)*np.clip(q*5, 0, 1)), .6)
    n = int(2.6*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), lp(260, 1)); y = filt(r.normal(0, 1, n), bp(300, 2600, 1)); save('rigit_fw_boom', x/np.std(x)*np.exp(-q*3.1)*1.2+y/np.std(y)*np.exp(-q*11)*.8+.9*np.sin(2*np.pi*(62*q-9*q*q))*np.exp(-q*4.5), .92)
    n = int(1.8*SR); a = np.zeros(n)
    for k in range(120): i = int((r.uniform(0, 1)**.8)*(n-900)); e = np.exp(-np.arange(800)/r.uniform(40, 130)); a[i:i+800] += filt(r.normal(0, 1, 800), hp(1800, 1))*e*r.uniform(.2, 1)
    save('rigit_fw_crackle', a, .7)
    n = int(6*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(90, 700, 1)); a = .10*x/np.std(x)*(1+.35*np.sin(2*np.pi*q*3/6)+.25*np.sin(2*np.pi*q*7/6+1))
    for k in range(75): i = int(r.uniform(0, 1)*(n-1500)); w = int(r.uniform(300, 1400)); a[i:i+w] += filt(r.normal(0, 1, w), bp(700, 6000, 1))*np.exp(-np.arange(w)/(w*.13))*r.uniform(.08, .7)
    save('rigit_campfire', a, .5)
    n = int(.5*SR); q = np.arange(n)/SR; save('rigit_beep_low', np.sin(2*np.pi*520*q)*np.clip((.22-q)*40, 0, 1)*np.clip(q*200, 0, 1), .45); n = int(1.*SR); q = np.arange(n)/SR; save('rigit_beep_high', (np.sin(2*np.pi*1040*q)+.3*np.sin(2*np.pi*2080*q))*np.clip((.7-q)*8, 0, 1)*np.clip(q*200, 0, 1), .5)
    n = int(8*SR); q = np.arange(n)/SR; a = np.zeros(n)                                     # people talking all at once, no words in it
    for k in range(26):
        f0 = r.uniform(95, 240); syl = .5+.5*np.sign(np.sin(2*np.pi*q*np.round(r.uniform(2.2, 4.4)*8)/8+r.uniform(0, 6))); syl = filt(syl, lp(9, 1)); v = filt(r.normal(0, 1, n), bp(f0*2.4, f0*7, 2)); a += v/np.std(v)*np.clip(syl, 0, 1)*r.uniform(.3, 1)
    save('rigit_crowd', a, .4)

def city():
    """a city from a few blocks away: soft, dull, with the houses answering. Played by cityFrame in rigit_sound.as"""
    def far(a, name, cut, echo=.5): return outdoors(filt(np.r_[a, np.zeros(int(.6*SR))], lp(cut, 1)), name, echo)
    r = seed('hum'); n = int(14*SR); q = np.arange(n)/SR; w = lambda k, p: 1+.35*np.sin(2*np.pi*q*k/14+p)+.2*np.sin(2*np.pi*q*(k+3)/14+p*2)
    x = filt(r.normal(0, 1, n), bp(45, 260, 1)); y = filt(r.normal(0, 1, n), bp(260, 1100, 1)); z = filt(r.normal(0, 1, n), bp(900, 2600, 2)); h = sum(np.sin(2*np.pi*round(f*14)/14*q+r.uniform(0, 6))*(1+.6*np.sin(2*np.pi*q*k/14+k)) for k, f in ((1, 61.3), (2, 74.8), (3, 92.1), (2, 118.4)))
    save('rigit_city_hum', x/np.std(x)*w(1, 0)+.42*y/np.std(y)*w(2, 2)+.10*z/np.std(z)*w(3, 4)+.25*h/np.std(h), rms=.13)
    for k, (f1, f2, beats) in enumerate((((405, 510, ((0, .16), (.26, .55)))), ((352, 440, ((0, .9),))), ((430, 545, ((0, .12), (.2, .12), (.42, .32)))))):
        r = seed('fh%d' % k); a = np.zeros(int(1.4*SR))
        for w_, d in beats: m = int(d*SR); t = np.arange(m)/SR; at(a, np.tanh(1.6*(np.sin(2*np.pi*f1*t)+np.sin(2*np.pi*f2*t)+.4*np.sin(4*np.pi*f1*t+1)))*np.minimum(1, t/.008)*np.minimum(1, (d-t)/.03), w_)
        save('rigit_city_horn_%d' % (k+1), far(a, 'fh%d' % k, 900), .55)
    for k, (f0, n_) in enumerate(((330, 3), (240, 2), (430, 5))):
        r = seed('dog%d' % k); a = np.zeros(int((.5*n_+.4)*SR)); w_ = 0.
        for _ in range(n_):
            d = r.uniform(.13, .19); m = int(d*SR); t = np.arange(m)/SR; f = f0*r.uniform(.94, 1.06)*(1+.55*np.sin(np.pi*np.minimum(1, t/d))**.7); ph = 2*np.pi*np.cumsum(f)/SR; v = sum(np.sin(j*ph+j)/j**.8 for j in range(1, 9))+.7*r.normal(0, 1, m); v = filt(np.r_[v, np.zeros(800)], lambda q_: bp(350, 2600, 1)(q_)*peak(1050, 2.2, 2.4)(q_))[:m]
            at(a, v/np.std(v)*np.sin(np.pi*np.minimum(1, t/d))**.6, w_); w_ += d+r.uniform(.12, .42)
        save('rigit_city_dog_%d' % (k+1), far(a, 'dog%d' % k, 1500, .4), .5)
    n = int(5.4*SR); q = np.arange(n)/SR; f = np.where((q % 1.8) < .9, 760+520*((q*3.3) % 1), np.where((q*5) % 1 < .5, 1180, 820)); a = np.tanh(2*np.sin(2*np.pi*np.cumsum(f)/SR))*np.minimum(1, (5.4-q)/.05); save('rigit_city_alarm', far(a, 'alarm', 1000, .7), .5)
    r = seed('pops'); a = np.zeros(int(2.4*SR)); w_ = 0.
    for k in range(5): m = int(.5*SR); t = np.arange(m)/SR; x = filt(r.normal(0, 1, m), lp(420, 1)); at(a, (x/np.std(x)*np.exp(-t/.035)+.8*np.sin(2*np.pi*(95*t-60*t*t))*np.exp(-t/.05))*r.uniform(.7, 1.), w_); w_ += r.choice([.19, .22, .55])
    save('rigit_city_pops', far(a, 'pops', 480, 1.1), .6)
    a = np.zeros(int(11.5*SR))
    for w_, d in ((0, 2.7), (3.5, 2.6), (6.8, .7), (8.2, 3.1)):
        m = int(d*SR); t = np.arange(m)/SR; v = sum(np.tanh(1.5*np.sin(2*np.pi*f*t*(1-.012*np.exp(-t*7))+f))*g for f, g in ((311.1, 1), (370, .9), (415.3, .8), (493.9, .8), (622.3, .6))); at(a, v*np.minimum(1, t/.09)*np.minimum(1, (d-t)/.25), w_)
    save('rigit_city_train', far(a, 'train', 620, .9), .5)
    m = int(4.2*SR); t = np.arange(m)/SR; v = sum(np.sin(2*np.pi*f*t+f)/k for k, f in enumerate((73, 146, 219, 110, 292), 1)); save('rigit_city_ship', far(np.tanh(1.4*v)*np.minimum(1, t/.35)*np.minimum(1, (4.2-t)/.6), 'ship', 380, .8), .55)
    r = seed('club'); bpm = 96.; b = 60/bpm; n = int(8*b*SR); a = np.zeros(n+SR); q = np.arange(n)/SR                                   # somebody's stereo through a wall, mostly the bass of it
    for k in range(16):
        w_ = k*b/2
        if k % 4 in (0,) or k in (6, 11, 14): m = int(.24*SR); t = np.arange(m)/SR; at(a, 1.3*np.sin(2*np.pi*(52*t+3.2*(1-np.exp(-t*38))))*np.exp(-t*13), w_)
        if k % 8 == 4 or k == 12: m = int(.18*SR); t = np.arange(m)/SR; x = filt(r.normal(0, 1, m), bp(180, 900, 1)); at(a, .5*x/np.std(x)*np.exp(-t*24), w_)
        f = (55, 55, 65.4, 55, 49, 49, 58.3, 73.4)[k//2]; m = int(b/2*.86*SR); t = np.arange(m)/SR; at(a, .55*(np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t))*np.minimum(1, t/.01)*np.minimum(1, (m/SR-t)/.03), w_)
    a[:SR] += a[n:n+SR]; save('rigit_city_music', filt(a[:n], lp(230, 1)), rms=.16)

def animals():
    """a bear that would rather be alone, coyotes a few hills away"""
    n = int(1.7*SR); q = np.arange(n)/SR; r = seed('growl'); f = 62+14*np.sin(2*np.pi*.7*q)+6*filt(r.normal(0, 1, n), lp(9, 1))/.05*.02; ph = np.cumsum(f)/SR; x = sum(np.sin(2*np.pi*k*ph+k)/k**.7 for k in range(1, 14))*(1+.7*np.sin(2*np.pi*27*q+2*np.sin(9*q)))+1.6*filt(r.normal(0, 1, n), bp(120, 900, 1)); x = filt(x, bp(60, 1500, 1)); save('rigit_bear', x/np.std(x)*np.minimum(1, q/.12)*np.minimum(1, (n/SR-q)/.5), .6)
    n = int(4.2*SR); q = np.arange(n)/SR; x = np.zeros(n)
    for t0, f0, d, a in ((0, 520, 2.6, 1.), (.9, 640, 2.2, .7), (2.0, 580, 2.0, .6)):
        u = np.clip((q-t0)/d, 0, 1); f = f0*(1+.55*np.sin(np.pi*np.minimum(1, u*1.25))**.6+.012*np.sin(2*np.pi*5.5*q)); ph = np.cumsum(f)/SR; x += a*np.sin(np.pi*u)**.7*(np.sin(2*np.pi*ph)+.25*np.sin(4*np.pi*ph)+.08*np.sin(6*np.pi*ph))
    y = x.copy()
    for d, g in ((.11, .35), (.23, .25), (.41, .18)): k = int(d*SR); y[k:] += g*x[:-k]
    save('rigit_coyotes', filt(y, bp(250, 2600, 1)), .5)
def phone():
    n = int(.9*SR); q = np.arange(n)/SR; r = seed('splash'); x = filt(r.normal(0, 1, n), bp(500, 5200, 1)); save('rigit_splash_small', x/np.std(x)*np.minimum(1, q/.015)*np.exp(-q*6.5), .5)
    n = int(.85*SR); q = np.arange(n)/SR; on = np.clip(np.where(q < .32, np.minimum(q, .32-q), np.minimum(q-.48, .82-q))*60, 0, 1); save('rigit_phone_buzz', on*(np.sign(np.sin(2*np.pi*158*q))*.4+np.sin(2*np.pi*316*q)*.5+.25*np.sin(2*np.pi*948*q)), .45)
    r = seed('shutter'); a = np.zeros(int(.3*SR)); at(a, click(r, 1, .06, ((2600,.004,1),(5200,.003,.6)), .5, (1500, 9000), .001), 0); at(a, click(r, .8, .08, ((1700,.006,1),(3900,.004,.5)), .5, (1000, 8000), .001), .09); save('rigit_phone_shutter', a, .5)
    n = int(1.9*SR); q = np.arange(n)/SR; g = np.clip(np.minimum(q % 3, 1.6-q)*50, 0, 1); save('rigit_phone_ring', g*(np.sin(2*np.pi*440*q)+np.sin(2*np.pi*480*q))*.3, .35)
def hallway():
    r = seed('hallway'); a = np.zeros(int(1.5*SR)); [at(a, click(r, g, .05, ((f,.42,1),(f*2.76,.16,.28),(f*5.4,.05,.12)), .05), w) for f, g, w in ((1318,1.,0),(1047,.8,.30))]; save('rigit_lift_bell', a, .35)
    n = int(1.1*SR); q = np.arange(n)/SR; e = np.minimum(1, q/.12)*np.minimum(1, (1.1-q)/.2); x = filt(r.normal(0, 1, n), bp(220, 1600, 1)); y = np.sin(2*np.pi*96*q)*.5; a = e*(x/np.std(x)+y); at(a, click(r, 3.4, .3, ((130,.05,1),(410,.03,.6)), .5), int(.0)); at(a, click(r, 4., .3, ((110,.06,1),(350,.03,.6)), .5), .93); save('rigit_lift_door', a, .4)
    a = np.zeros(int(.9*SR)); [at(a, click(r, g, .4, ((190,.03,1),(420,.02,.8),(900,.01,.35)), .5, (200, 2500), .008), w) for g, w in ((1.,0),(.85,.17),(1.,.35))]; save('rigit_knock', a, .6)

def pastimes():
    """the metal detector and its spade, horseshoes"""
    n = int(.13*SR); q = np.arange(n)/SR; save('rigit_detector', (np.sin(2*np.pi*760*q)+.28*np.sin(2*np.pi*1520*q)+.10*np.sin(2*np.pi*2280*q))*np.clip(q*500, 0, 1)*np.clip((.085-q)*90, 0, 1), .42)      # played higher and higher by the script
    for i in range(3):
        r = seed(f'dig{i}'); n = int(.62*SR); q = np.arange(n)/SR; a = np.zeros(n); x = filt(r.normal(0, 1, n), bp(900, 6200, 1)); y = filt(r.normal(0, 1, n), bp(160, 900, 1)); g = .6+.4*np.clip(filt(r.normal(0, 1, n), lp(60, 1))*14, -1, 1)
        a += x/np.std(x)*g*np.clip(q*28, 0, 1)*np.exp(-np.clip(q-.07, 0, 9)*17)*.55+y/np.std(y)*np.clip(q*40, 0, 1)*np.exp(-q*19)*.8          # the blade goes in
        for _ in range(34): k = int(r.uniform(.24, .56)*SR); w = int(r.uniform(90, 420)); w = min(w, n-k); a[k:k+w] += filt(r.normal(0, 1, w), bp(700, 5200, 1))*np.exp(-np.arange(w)/(w*.25))*r.uniform(.15, .75)      # what was on it falls beside the hole
        save(f'rigit_dig_{i+1}', a, .55)
    r = seed('shoe'); a = np.zeros(int(1.1*SR)); at(a, click(r, 1., .9, ((1840,.20,1),(2710,.13,.7),(4390,.07,.5),(610,.05,.5),(6120,.03,.3)), .5, (1500, 9000), .002), 0); at(a, click(r, .45, .5, ((1840,.12,1),(2710,.09,.6),(4390,.05,.5)), .4, (1500, 9000), .002), .085); at(a, click(r, .2, .3, ((1840,.08,1),(4390,.04,.6)), .3, (1500, 9000), .002), .15); save('rigit_shoe_ring', a, .6)
    r = seed('sandfall'); n = int(.5*SR); q = np.arange(n)/SR; x = filt(r.normal(0, 1, n), bp(500, 4200, 1)); save('rigit_shoe_land', 1.1*np.sin(2*np.pi*(92*q-70*q*q))*np.exp(-q*24)+x/np.std(x)*(.5*np.exp(-q*34)+.16*np.exp(-q*9)), .62)

def signal_decay(p, sec):
    from scipy.signal import lfilter
    return lfilter([1.], [1., -math.exp(-1./(sec*SR))], np.tile(p, 2))[len(p):]          # twice round, so that the loop has no start
def signal_ring(p, f, d):
    """Every tap rings at f and dies away"""
    from scipy.signal import lfilter
    c = math.exp(-d/SR); w = 2*math.pi*f/SR; return lfilter([0., c*math.sin(w)], [1., -2*c*math.cos(w), c*c], np.tile(p, 2))[len(p):]

def horns():
    """The other horns the shop fits, see scripts/rigit_custom.as. All of them go round for as long as the button is held"""
    pipe = lambda f, t, bright=1.: sum(k**-.55*np.exp(-(f*k/(2600*bright))**1.3)*np.sin(2*np.pi*f*k*t+.7*k*k) for k in range(1, int(7000/f)))       # a trumpet: a long row of overtones
    def chord(name, F, sec, bright, rms):
        r = seed(name); N = int(sec*SR); t = np.arange(N)/SR; a = np.zeros(N)
        for f in F: f = round(f*sec)/sec; x = pipe(f, t, bright); a += x/np.std(x)*(1+.05*np.sin(2*np.pi*round(5*sec)/sec*t+f))
        air = filt(r.normal(0, 1, N), bp(900, 6000, 1)); a = np.tanh(a/np.std(a)*.9+air/np.std(air)*.10); save(name, filt(a, bp(120, 6500, 1)), rms=rms)
    chord('rigit_horn_air', (370, 466.2), 1., 1.15, .23); chord('rigit_horn_rig', (138.6, 174.6, 220, 277.2), 2., .8, .24)
    N = int(1.45*SR); t = np.arange(N)/SR; f = np.interp(t, (0,.10,.24,.42,.62,.80,.98,1.10,1.45), (150,250,285,430,560,470,330,250,190)); g = np.interp(t, (0,.05,.30,.36,.60,.95,1.12,1.20,1.45), (0,.8,.75,.95,1.,.8,.55,0,0)); ph = 2*np.pi*np.cumsum(f)/SR           # ahooga: a toothed wheel rattling a plate, wound up by hand
    a = np.zeros(N)
    for k in range(1, 16): a += k**-.35*np.exp(-(f*k/3400)**2)*np.sin(ph*k+k*k*.9)
    a = np.tanh(a*.8)*(1+.30*np.sign(np.sin(ph/8))); a = filt(a*g, lambda q: peak(1150, 3, 2.2)(q)*bp(260, 4200, 1)(q)); save('rigit_horn_ahooga', a, rms=.17)
    beat = .125; C, D, E_, F_, A_ = 523.25, 587.33, 659.26, 698.46, 880.; tune = [(C,1),(C,1),(C,1),(F_,2),(A_,2)]*2+[(0,1),(F_,1),(F_,1),(E_,1),(E_,1),(D,1),(D,1),(C,3),(0,3)]        # La Cucaracha, an old song that belongs to nobody
    a = np.zeros(int(sum(n for _, n in tune)*beat*SR)+1); at_ = 0
    for q, n in tune:
        m = int(n*beat*SR)
        if q: t = np.arange(int(m-.018*SR))/SR; x = pipe(q, t-.00024*(1-np.exp(-t/.02)), 1.1)+.55*pipe(q*1.004, t, .9); a[at_:at_+len(t)] += x/np.std(x)*np.minimum(1, t/.008)*np.minimum(1, (t[-1]-t)/.012)
        at_ += m
    save('rigit_horn_cucaracha', filt(np.tanh(a*.8), bp(260, 6500, 1)), rms=.17)

def belts():
    """An old serpentine belt slipping on its pulleys: a narrow shriek that catches and lets go. And the end of it"""
    r = seed('belt'); N = int(1.5*SR); t = np.arange(N)/SR; lap = 8/1.5                       # whole laps in the loop, so it closes
    f = 1380+60*np.sin(2*np.pi*lap*t)+25*np.sin(2*np.pi*2*lap*t+1); w = 2*np.pi*np.cumsum(f)/SR; w *= 2*np.pi*round(w[-1]/(2*np.pi))/w[-1]
    g = .55+.45*np.sin(2*np.pi*lap*t-.6)**2; rough = filt(r.normal(0, 1, N), bp(900, 3600, 1)); rough /= np.std(rough)
    s = (np.sin(w)+.42*np.sin(2*w+.4)+.22*np.sin(3*w+1))*(1+.25*filt(r.normal(0, 1, N), lp(60, 1))/.05*.02)*g+.13*rough*g; save('rigit_belt', s, rms=.10)
    r = seed('snap'); a = np.zeros(int(.9*SR)); at(a, click(r, 1., .22, ((210, .02, 1), (640, .012, .8), (1500, .006, .6)), .9, (500, 7000), .012), 0)
    for i, g in enumerate((.6, .45, .5, .3, .22, .12)): at(a, click(r, g, .12, ((160+30*i, .016, 1), (520, .01, .6)), .7, (300, 4200), .009), .07+.065*i+.01*i*i)
    save('rigit_belt_snap', a, .8)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); g = globals()
    for f in sys.argv[1:] or ('fun', 'city', 'engines', 'kumo_engines', 'wipers', 'steps', 'items', 'tools', 'lift', 'truck', 'panels', 'misc', 'gear', 'nature', 'hallway', 'phone', 'animals', 'pastimes', 'horns', 'moped', 'belts'): g[f]()
