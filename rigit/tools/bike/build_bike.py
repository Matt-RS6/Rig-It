"""Writes rigit/content/bikes/rigit_bike_<name>.truck: everything on two wheels. What keeps it upright is in source/main/physics/RigItBike.cpp.

File coordinates, like the cars': x to the back (front axle at 0), y up from the ground, z to the left. Every bike has these nodes, the engine and the scripts count on them:
  fr_A3Rd/Ld, fr_A5Rd/Ld  under the rider's feet and behind them. fr_A3Rd is always at (0.40, 0.25, -0.10): places on a bike are reckoned from there
  hd_B, hd_T              the steering head, bottom and top. Everything that turns with the bars hangs on these two
  bk_GL, bk_GR            the grips
  fw_L/R, rw_L/R          ends of the axles
  st_0 .. st_3            under the seat; the rider's weight goes in here
"""
import os, sys, math, collections, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck')]
import build_truck as BT
from build_truck import Section, SIDE, lamp
OUT = os.path.join(HERE, '..', '..', 'content', 'bikes'); PFX = 'bike_'; RAYS = int(os.environ.get('RAYS', 16)); TK, TD = float(os.environ.get('TK', 50000)), float(os.environ.get('TD', 60))
A3, A5 = (.40, .25, .10), (.80, .27, .10)
STIFF = dict(frame=(3.2e5, 55, 6.0e4, 9.0e5), fork=(3.0e5, 50, 6.0e4, 9.0e5), swing=(3.4e5, 60, 6.0e4, 9.0e5), light=(1.2e5, 30, 2.0e4, 4.0e5), susp=(3.0e5, 50, 6.0e4, 9.0e5), wheel=(4.0e4, 14, 2.5e5, 8.0e5))
BIKES = {}
def bike(name, **k): BIKES[name] = k
# base: wheelbase. tire: radius, width. rake in degrees, trail. bars: x, y, half the width. seat: x front, x back, height. kg: what it weighs without wheels and fluids.
# sag: how far the springs go down under bike and rider, damp: share of critical. gear: engine turns per wheel turn, short end; spread: how much longer it gets
bike('skeeter', title='Morizaki Skeeter 50', guid='b1c0a001-50cc-4b1e-9a01-5ee7e2b1a001', base=1.19, front=(.230, .115), rear=(.235, .125), rake=25., trail=.080, bars=(.37, .965, .31), seat=(.70, 1.04, .72), eye=(.74, 1.46), kg=74, engine_kg=17,
     sag=(.028, .030), travel=(.055, .060), damp=(.36, .34), grip=(1.02, 1.02), wheel_kg=(5.0, 6.0), brakes=230, motor=dict(shift=5200, red=8300, Nm=5.4, drag=1.5, J=.0032, idle=1800, die=900, bite=2900, low=33.0, spread=2.75, oil=.12, curve=(.30,.36,.42,.48,.55,.62,.69,.76,.82,.88,.93,.97,1.,.99,.93,.80,.58,.30)), tank=5., price=1290, about='Fifty cubic centimeters, two strokes, no gears. Thirty-five miles an hour, and every part of it can be changed.', voice='z50', lamp_at=(0.103, 1.465),
     # per part: where its lamps are: across, up, which
     lamps=dict(sk_shield=(.24, .56, ((0, .663, 'f'), (-.13, .757, 'r'), (.13, .757, 'l')), dict(f=.45, r=.16, l=.16)), sk_tail=(1.2, .60, ((0, .722, 't'), (0, .722, 'b'), (-.10, .676, 'r'), (.10, .676, 'l')), dict(t=.16, b=.30, r=.14, l=.14))),
     sounds=(('sk_starter', 'en_T', 'starter'), ('sk_podfilter', 'en_T', 'pod'), ('sk_pipe', 'ex_D', 'on'), ('sk_pipe', 'ex_D', 'off'), ('sk_pipe_sport', 'ex_D', 'sport'), ('sk_pipe_sport', 'ex_D', 'off'), ('sk_pipe_race', 'ex_D', 'race'), ('sk_pipe_race', 'ex_D', 'off'), ('!exhaust', 'ex_T', 'bare')))

def springs(load, lever, k_sag, damp, mass): k = load/k_sag/lever**2; return k, 2*damp*math.sqrt(k*mass/lever**2)
def build(name):
    B = BIKES[name]; BT.SEC.clear(); G = BT.G; G.clear(); G.update(STIFF); s = Section('bike'); BT.SEC[:] = [s]; P = {}; L = B['base']; Rf, Wf = B['front']; Rr, Wr = B['rear']; t = math.tan(math.radians(B['rake']))
    ax = lambda y: -B['trail']+t*y                        # where the steering axis is at this height
    def nd(k, x, y, z, kg, opt=''): s.node(k, x, y, z, kg, opt); P[k] = (x, y, z)
    def both(k, x, y, z, kg, opt='c'):
        for sd, g in SIDE: nd(k.replace('*', sd), x, y, z*g, kg, opt)
    bx, by, bz = B['bars']; s0, s1, sy = B['seat']; f = B['kg']/74
    both('fr_A3*d', *A3, 3.4*f); both('fr_A5*d', *A5, 4.0*f); both('fr_B1*d', L+.04, .60, .09, 2.8*f); both('ls_*', .24, .56, .17, 2.4*f); nd('hd_B', ax(.50), .50, 0, 2.6*f); nd('hd_T', ax(.86), .86, 0, 2.6*f)
    for i, (x, g) in enumerate(((s0, -1), (s0, 1), (s1, -1), (s1, 1))): nd(f'st_{i}', x, sy-.06, .10*g, 1.8*f, 'c')
    frame = [k for k in P]; s.mesh(P, 'frame')
    # what turns: two arms behind the wheel that the axle swings on, close enough to a telescopic fork. What you see are legs and sliders, see model.py
    S = {}
    for sd, g in SIDE: S['sp_'+sd] = (.31, Rf+.06, .07*g); S['su_'+sd] = (ax(.62)-.03, .62, .075*g); S['bk_G'+sd] = (bx, by, bz*g)
    for k, p in S.items(): nd(k, *p, 1.5*f if k[:2] == 'bk' else 1.1*f, 'c' if k[:2] == 'bk' else '')
    s.mesh({**S, 'hd_B': P['hd_B'], 'hd_T': P['hd_T']}, 'fork')
    F = {'fw_L': (0, Rf, Wf/2+.03), 'fw_R': (0, Rf, -Wf/2-.03), 'fw_T': (.03, Rf*2+.02, 0)}
    for k, p in F.items(): nd(k, *p, 2.0*f if k != 'fw_T' else 1.0*f)
    s.mesh({**F, 'sp_L': P['sp_L'], 'sp_R': P['sp_R']}, 'fork')
    # behind: engine, belt case and wheel are one piece that swings on the frame
    W = {'rw_L': (L, Rr, Wr/2+.03), 'rw_R': (L, Rr, -Wr/2-.03), 'en_T': (L-.22, .42, 0), 'en_F': (L-.33, .28, 0)}; e = B['engine_kg']
    for k, p in W.items(): nd(k, *p, {'rw_L': .28, 'rw_R': .18, 'en_T': .28, 'en_F': .26}[k]*e, 'c' if k[0] == 'e' else '')
    s.mesh({**W, 'fr_A5Ld': P['fr_A5Ld'], 'fr_A5Rd': P['fr_A5Rd']}, 'swing')
    # springs: loads with a rider on it
    N_, kg, cx = BT.weigh('bike'); cx = (cx*kg+76*(s0*.55+s1*.45))/(kg+76); kg += 76; back = kg*cx/L-e*.75; front = kg*(1-cx/L)-5*f
    def spring(load, a, b, piv, axle, i):
        d = math.dist(P[a], P[b]); r = [P[axle][q]-piv[q] for q in (0, 1)]; rl = math.hypot(*r); h = [P[a][q]-piv[q] for q in (0, 1)]; u = [(P[b][q]-P[a][q])/d for q in range(3)]; lever = abs(h[0]*u[1]-h[1]*u[0])/abs(r[0])       # how much the spring moves when the axle does
        k = load*9.81/2/B['sag'][i]/lever**2; c = 2*B['damp'][i]*math.sqrt(k*load/2/lever**2); pre = 1+load*9.81/2/lever/k/d; tr = B['travel'][i]*lever/d
        s.line('shocks', f'{a}, {b}, {k:.0f}, {c:.0f}, {tr:.3f}, {tr*.9:.3f}, {pre:.4f}, i'); return k, c, lever
    for sd, g in SIDE:
        both_ = spring(front, 'fw_'+sd, 'su_'+sd, P['sp_'+sd], 'fw_'+sd, 0)
        nd('sh_'+sd, L-.10, .62, .085*g, 1.0*f); [s.beam('sh_'+sd, q, 'frame') for q in ('st_0','st_1','st_2','st_3','fr_B1Rd','fr_B1Ld','fr_A5Rd','fr_A5Ld')]
        rear_ = spring(back, 'rw_'+sd, 'sh_'+sd, P['fr_A5'+sd+'d'], 'rw_'+sd, 1)
    for ax_, (R, Wd), arm, grip, m, drive, rim in (('fw', B['front'], 'sp_R', B['grip'][0], B['wheel_kg'][0], 0, 'f'), ('rw', B['rear'], 'fr_A5Rd', B['grip'][1], B['wheel_kg'][1], 1, 'r')):
        import catalogue_bike as CB
        for k in next(z for z in CB.SLOTS[name] if z['id'] == 'wheel_'+rim.upper())['kinds']:
            q = Section(f"bike&{k['id']}"); BT.SEC.append(q); q.grip = round(grip*k['n']['grip'], 3)
            q.line('wheels', f"{R:.3f}, .135, {Wd*.55:.3f}, {RAYS}, {ax_}_R, {ax_}_L, 9999, 1, {drive}, {arm}, {m}, {TK:.0f}, {TD:.0f}, r, {PFX}{name}_{k['meshes'][0]}.mesh, {PFX}hidden")      # the tire you see belongs to the wheel's mesh
    s.contact += ['bk_GL','bk_GR','ls_L','ls_R','fr_A3Rd','fr_A3Ld','fr_A5Rd','fr_A5Ld','fr_B1Rd','fr_B1Ld','st_0','st_1','st_2','st_3','en_F']; s.lock[7] = ['fr_A3Rd','fr_A3Ld','fr_A5Rd','fr_A5Ld']
    ex, ey = B['eye']; s.line('cinecam', f'{ex}, {ey}, 0, st_0, st_1, st_2, st_3, hd_T, hd_B, ls_L, ls_R, 3000, 90, 1.0')
    s.line('props', at(s0+.14, sy-.02, 0)+', 0, 0, 0, seat2_bike.mesh')
    nd('ex_T', L+.20, .36, -.15, 1.0*f); nd('ex_D', L+.02, .34, -.15, 1.0*f); s.beam('ex_T','ex_D','swing'); [s.beam(a, b, 'light') for a in ('ex_T','ex_D') for b in W]; s.line('exhausts', 'ex_T, ex_D, 1, default')
    # every part in a section of its own, so it can come off. What nobody sees as long as the cover is on isn't drawn
    ON = importlib.import_module(name).ON; import catalogue_bike as CB; left = set(ON); HID = dict(variator='belt_cover', rollers='variator', belt='belt_cover', clutch='belt_cover', gears='clutch', piston='cylinder'); lamps = {}
    lh, lt = B['lamp_at']
    for k, (x, y, z) in dict(lh_R=(lh, .60, -.10), lh_L=(lh, .60, .10), lh_U=(lh, .78, -.10), lt_R=(lt, .60, -.09), lt_L=(lt, .60, .09), lt_U=(lt, .76, -.09)).items():
        nd(k, x, y, z, .8*f); [s.beam(k, q, 'light') for q in (('ls_R','ls_L','hd_B','hd_T') if k[1] == 'h' else ('fr_B1Rd','fr_B1Ld','st_2','st_3','sh_R','sh_L'))]
    for n in 'ht': s.beam(f'l{n}_R', f'l{n}_L', 'light'); s.beam(f'l{n}_R', f'l{n}_U', 'light'); s.beam(f'l{n}_L', f'l{n}_U', 'light')
    for q in CB.SLOTS[name]:
        for k in q['kinds']:
            c = f"bike&{k['id']}"+(f"&!{HID[q['id']]}" if q['id'] in HID else ''); t = Section(c); BT.SEC.append(t); lamps[k['id']] = t
            for m_ in k['meshes']:
                if m_[:4] != 'rim_': t.body(f'{name}_{m_}', ON[m_]); left.discard(m_)
    for k, (x0, y0, kinds, size) in B['lamps'].items():
        for fx, fy, ty in kinds: n = 'lh' if x0 < .6 else 'lt'; w_, h_ = (.20, .18) if n == 'lh' else (.18, .16); lamp(lamps[k], 'flares', n+'_R', n+'_L', n+'_U', n == 'lh', (fx+w_/2)/w_, (fy-.60)/h_, [f'{ty}, -1, -1, {size[ty]}, default'])
    t = Section('bike&tied'); BT.SEC.append(t); t.body(f'{name}_ties', ON['ties']); left.discard('ties')      # only while it is strapped down on a trailer
    [s.body(f'{name}_{q}', ON[q]) for q in ON if q in left]; s.line('soundsources', 'fr_A3Rd, rigit/key')
    for q in ('tyres','wind','skid','crash','horn_small','kick'): s.line('soundsources', f'fr_A3Rd, rigit/{q}')
    v = B['voice']; s.line('soundsources', f'en_T, rigit/{v}_near'); s.line('soundsources', f'en_T, rigit/{v}_turn')
    for c, n_, w_ in B['sounds']: t = Section('bike&'+c); BT.SEC.append(t); t.line('soundsources', f'{n_}, rigit/{v}_{w_}')
    m = B['motor']; s.line('engine', f"{m['shift']}, {m['red']}, {m['Nm']}, 1.0, {m['low']}, 0.0, {m['low']}, {m['low']/m['spread']:.2f}, -1.0")
    s.line('engoption', f"{m['J']}, v, {m['bite']}, {m['spread']}, {m['oil']}, 1.0, {m['die']}, {m['idle']}, 0.12, 0.06, {m['drag']}, 0, {m['idle']+400}")
    for i, v in enumerate(m['curve']): s.line('torquecurve', f'{i*500}, {v:.2f}')
    return s, P, (kg, cx, front, back, both_, rear_)
def at(x, y, z): return f'fr_A3Rd, fr_A5Rd, fr_A3Ld, {(x-A3[0])/(A5[0]-A3[0]):.5f}, {(z+A3[2])/(2*A3[2]):.5f}, {y-A3[1]-(x-A3[0])/(A5[0]-A3[0])*(A5[1]-A3[1]):.4f}'

def write(name):
    s, P, info = build(name); B = BIKES[name]; BT.PFX = PFX; BT.FLEXREF = ('fr_A3Rd, fr_A5Rd, fr_A3Ld', A3[0], A5[0]-A3[0], A3[1])
    L = [B['title'], '', 'fileformatversion 450', '', 'globals', '0, 0, bike_hidden', '', 'minimass', '0.12', '', f"guid {B['guid']}", 'fileinfo RH20UID, 146, 1', 'author chassis -1 Rig_It', '', 'brakes', f"{B['brakes']}, 900", '', 'AntiLockBrakes 3, 9, 25, mode: ON & NODASH & NOTOGGLE', 'disabledefaultsounds', '',
         'cameras', 'fr_A3Rd, fr_A5Rd, fr_A3Ld', '', 'managedmaterials', 'set_managedmaterials_options 1', 'bike_palette flexmesh_standard bike_palette.png - -', '']
    import catalogue_bike as CB; L += ['section -1 Standard='+'+'.join(['bike']+[f'{a}+{b}' for a, b in CB.stock(name).items()]), 'end_section']
    for q in BT.SEC: L += ['', f'section -1 {q.cond}']+BT.write(q)+['end_section']
    open(os.path.join(OUT, f'rigit_bike_{name}.truck'), 'w').write('\n'.join(L+['end', '']))
    N, kg, cx = BT.weigh('bike'); k = collections.Counter(); d = collections.Counter()
    for (a, b), g in s.beams.items():
        for q in (a, b): k[q] += BT.G[g][0]; d[q] += BT.G[g][1]
    w = sorted(((k[q]*.25e-6/N[q][3], d[q]*.5e-3/N[q][3], q) for q in N), key=lambda a: -a[0]-a[1])[:3]
    print(f"{name}: {len(N)} nodes, {len(s.beams)} beams, {kg:.0f} kg without wheels; with a rider {100*(1-info[1]/B['base']):.0f}% on the front; springs", [tuple(round(v, 2) for v in q) for q in info[4:]], 'stiffest', ', '.join(f'{q} {a:.2f}/{b:.2f}' for a, b, q in w))
if __name__ == '__main__': [write(n) for n in (sys.argv[1:] or BIKES)]
