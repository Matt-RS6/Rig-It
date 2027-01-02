"""Writes rigit/content/pickup/rigit_pickup.truck: every part the truck can have, each in its own section.

How it holds together: a ladder frame (two rails, each a stiff truss, tied by cross-members) carries everything.
Each part has its own weight on its own nodes and is bolted to the nearest frame nodes, so a part can go and the
rest stays put. source/main/physics/RigItRebuild.cpp picks the sections that belong to the fitted parts.
File coordinates: x to the back (front axle at 0), y up, z to the truck's left. Node names: 'fr_A3Ld' = frame,
station A3, left rail, down (rail) node.
"""
import os, math, collections
import cabin_mods as CM
from dims import *
from catalogue import *
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'content', 'pickup'); PFX = 'pickup_'

#            stiffness, damping, bends at (N), breaks at (N)
G = dict(chord=(1.0e7, 1200, 2.2e5, 2.5e6), frame=(3.6e6, 800, 1.6e5, 1.8e6), mount=(1.1e6, 450, 1.2e5, 1.5e6), body=(1.8e6, 600, 9.0e4, 1.2e6), panel=(5.0e5, 150, 2.6e4, 6.0e5),
         susp=(5.0e6, 1000, 1.5e6, 6.0e6), light=(8.0e5, 250, 6.0e4, 8.0e5), wheel=(7.0e5, 40, 1.5e6, 4.0e6))
T_ = lambda k, d: type(d)(os.environ.get('RIG_'+k, d))      # to try numbers from the shell
WHEEL_K, WHEEL_D, RAYS, WHEEL_KG = T_('WK', 250000), T_('WD', 80), T_('RAYS', 16), T_('WM', 30)      # tyre spokes, 32 of them end on each axle node; the tread is light, or it wastes half the engine hitting the road
if 'RIG_RIM' in os.environ: G['wheel'] = (float(os.environ['RIG_RIM']), T_('RIMD', 500), 1.5e6, 4.0e6)
SIDE = (('R', -1), ('L', 1))

class Section:
    def __init__(s, cond): s.cond = cond; s.nodes = {}; s.beams = collections.OrderedDict(); s.raw = collections.OrderedDict(); s.tris = []; s.flex = []; s.contact = []; s.lock = {}
    def node(s, name, x, y, z, kg, opt=''): s.nodes[name] = (x, y, z, kg, opt); return name
    def beam(s, a, b, g):
        if a != b and (a, b) not in s.beams and (b, a) not in s.beams: s.beams[(a, b)] = g
    def mesh(s, ns, g, reach=99, at=None):
        ns = list(ns)
        for i, a in enumerate(ns):
            for b in ns[i+1:]:
                if math.dist(at(a), at(b)) <= reach if at else True: s.beam(a, b, g)
    def quad(s, a, b, c, d): s.tris += [(a, b, c), (a, c, d)]
    def line(s, block, text): s.raw.setdefault(block, []).append(text)
    def body(s, mesh, nodes, dx=0., dy=0.): s.flex.append((mesh, list(nodes), dx, dy))

SEC = []
LOCK = float(os.environ.get('RIG_LOCK', .275))                      # how far the steering arms travel: 32 degrees
RACK = float(os.environ.get('RACK', .04))                           # the rack sits behind the arms: tie rod and arm only line up at 70 degrees, so a bump can't throw a wheel over to the other side of that point
def section(cond): s = Section(cond); SEC.append(s); return s

# ---------------------------------------------------------------- the frame, four lengths
FR = []                                                  # per length: name -> position of every frame node
def build_frame(n):
    s = section('f%d' % n); st = stations(n); P = {}
    def nd(name, x, y, z, kg, opt=''): s.node(name, x, y, z, kg, opt); P[name] = (x, y, z)
    for k, x in st:
        yc = rail_z(n, x)
        for sd, g in SIDE: nd(f'fr_{k}{sd}d', x, yc-.065, g*RAIL_Y, 8.0); nd(f'fr_{k}{sd}u', x, yc+.235, g*RAIL_Y, 6.5, 'c')
    for i, (k, _) in enumerate(st):
        s.beam(f'fr_{k}Rd', f'fr_{k}Ld', 'frame'); s.beam(f'fr_{k}Ru', f'fr_{k}Lu', 'frame'); s.beam(f'fr_{k}Ru', f'fr_{k}Ld', 'frame'); s.beam(f'fr_{k}Rd', f'fr_{k}Lu', 'frame')
        for sd in 'RL': s.beam(f'fr_{k}{sd}u', f'fr_{k}{sd}d', 'frame')
        if i+1 < len(st):
            m = st[i+1][0]
            for sd, o in (('R','L'),('L','R')):
                s.beam(f'fr_{k}{sd}d', f'fr_{m}{sd}d', 'chord'); s.beam(f'fr_{k}{sd}u', f'fr_{m}{sd}u', 'chord')
                s.beam(f'fr_{k}{sd}d', f'fr_{m}{sd}u', 'frame'); s.beam(f'fr_{k}{sd}u', f'fr_{m}{sd}d', 'frame')
                s.beam(f'fr_{k}{sd}d', f'fr_{m}{o}d', 'frame'); s.beam(f'fr_{k}{sd}u', f'fr_{m}{o}u', 'frame')
        if i+2 < len(st):
            m = st[i+2][0]
            for sd in 'RL': s.beam(f'fr_{k}{sd}d', f'fr_{m}{sd}d', 'frame'); s.beam(f'fr_{k}{sd}u', f'fr_{m}{sd}u', 'frame')
    # brackets for the front suspension; a lift kit hangs all but the spring towers lower
    for c, L, _ in LIFT:
        t = section(f'f{n}&{c}')
        for sd, g in SIDE:
            M = []; o = 'L' if sd == 'R' else 'R'
            for k, x, y, z in (('LF',-.22,.36,.38),('LR',.22,.36,.38),('UF',-.18,.58,.36),('UR',.18,.58,.36),('ST',0,.92,.50),('RK',RACK,.455,.371)):
                M.append(f'fr_{k}{sd}')
                if k != 'ST': t.node(M[-1], x, y-L, z*g, 7, 'c')
                elif not L: nd(M[-1], x, y, z*g, 7, 'c')
            t.mesh(M, 'frame')
            for m in M:
                for k in ('A1','A2'):
                    for v in 'ud': t.beam(m, f'fr_{k}{sd}{v}', 'frame')
                t.beam(m, f'fr_A1{o}d', 'mount'); t.beam(m, f'fr_A2{o}d', 'mount')
        for a, b in (('LFR','LFL'),('LRR','LRL'),('UFR','UFL'),('URR','URL'),('STR','STL'),('RKR','RKL'),('LFR','LRL'),('LRR','LFL')): t.beam('fr_'+a, 'fr_'+b, 'frame')
        if L: t.body(c+'_f', [f'fr_{k}{sd}{v}' for k in ('A1','A2') for sd in 'RL' for v in 'ud']+[f'fr_{k}{sd}' for k in ('LF','LR','UF','UR') for sd in 'RL'])
    for sd, g in SIDE: nd(f'fr_RT{sd}', AX(n), .95, .50*g, 8, 'c')
    back = [k for k, x in st if x < AX(n)-.3][-1]          # station ahead of the axle
    far = min(st, key=lambda q: abs(q[1]-(AX(n)-1.21)))[0]  # station the axle's long links reach to
    for sd in 'RL':
        o = 'L' if sd == 'R' else 'R'
        for k in (back, 'B1', 'B2'):
            for v in 'ud': s.beam(f'fr_RT{sd}', f'fr_{k}{sd}{v}', 'frame')
        s.beam(f'fr_RT{sd}', f'fr_B1{o}u', 'frame'); s.beam(f'fr_RT{sd}', f'fr_B1{o}d', 'frame')
    s.beam('fr_RTR', 'fr_RTL', 'frame')
    nd('fr_HT', XR(n)+.09, .54, 0, 8)                     # hitch ball
    for sd in 'RL':
        for k in ('B2','B3'):
            for v in 'ud': s.beam('fr_HT', f'fr_{k}{sd}{v}', 'mount')
    nd('fr_HF', -.82, .47, 0, 8)                          # front tow eye
    for sd in 'RL':
        for k in ('A0','A1'):
            for v in 'ud': s.beam('fr_HF', f'fr_{k}{sd}{v}', 'mount')
    s.body('frame_%d' % n, P)
    s.contact += [f'fr_{k}{sd}d' for k, _ in st for sd in 'RL']+['fr_HT','fr_HF']; s.lock[8] = ['fr_HF','fr_HT']; s.lock[7] = ['fr_A3Rd','fr_A3Ld','fr_A5Rd','fr_A5Ld']
    FR.append(dict(at=P, st=st, back=back, far=far, sec=s))
for n in range(4): build_frame(n)

TIP = -1                                                 # which side the tailpipe is on: 1 = left
def bolt(n, s, nodes, g='mount', near=2, across=True, only=None):
    """Tie each node to the frame around it: the nearest stations, both rail nodes, and one across for sideways hold"""
    F = FR[n]
    for a, p in nodes.items():
        ks = sorted((k for k in F['st'] if not only or k[0] in only), key=lambda q: abs(q[1]-p[0]))[:near]
        for k, _ in ks:
            for sd in ('RL' if abs(p[2]) < .2 else 'R' if p[2] < 0 else 'L'):
                for v in 'ud': s.beam(a, f'fr_{k}{sd}{v}', g)
        if across and abs(p[2]) >= .2:
            o = 'L' if p[2] < 0 else 'R'
            for k, _ in ks: s.beam(a, f'fr_{k}{o}d', g)

def part(token, nodes, kg, inner=None, reach=99, tail=False, near=2, g='mount', opt='', opts={}, shape=None, meshes=(), only=None, weights={}, extra=''):
    """A part with its own nodes, bolted to whichever frame it meets"""
    each = (kg-sum(weights.values()))/max(1, len(nodes)-len(weights))
    if tail or True:
        for n in range(4):
            s = section(f'{token}&f{n}'); dx = XR(n) if tail else 0.
            at = {k: (x+dx, y, z) for k, (x, y, z) in nodes.items()}
            if tail or n == 0 or True:
                for k, (x, y, z) in at.items(): s.node(k, x, y, z, weights.get(k, each), opts.get(k, opt))
            if inner: s.mesh(at, inner, reach, lambda k: at[k])
            bolt(n, s, at, g, near, only=only)
            if shape: shape(s)
            for m in meshes: s.body(m, list(nodes)+extra.split(), dx)
            yield n, s, at

# ---------------------------------------------------------------- running gear
# Everything that hangs on the axles comes once for each lift height (LIFT); the springs' travel stays about the same.
BUMP, DROOP = (.145, .0966), (.157, .0966)                        # rear, front: metres until the rubber
def travel(a, b, k, L): d = math.dist(a, b); return f'{BUMP[k]/d:.3f}, {(DROOP[k]+L*.25)/d:.3f}'
def tyre(s, slot, side, inner, outer, arm, driven, hang, place, grip):
    """The wheels that fit one hub. s: section condition around it; place(y out) = where a node that far out sits; hang: nodes that hold it"""
    for tr, T in WHL.TIRES.items():
        r, w = T[3:5]
        if T[0] != 'u': continue
        if w > .24:                                        # a wide one gets its own outer end, for every lift height
            for c, L, _ in LIFT:
                t = section('&'.join([f'{slot}.{tr}']+s+[c])); t.node(outer[:-1]+'W', *place(Y_HUB+w, L), 14)
                for h in hang: t.beam(outer[:-1]+'W', h, 'susp')
        o = outer[:-1]+'W' if w > .24 else outer; a, b, lr = (o, inner, 'r') if side == 'R' else (inner, o, 'l')
        for k, (rim, q) in WHL.WHEELS.items():
            if q != tr: continue
            t = section('&'.join([f'{slot}.{k}']+s)); t.grip = round(grip*T[8], 2)
            t.line('wheels', f"{r:.3f}, {WHL.inner(rim):.4f}, {w}, {RAYS}, {a}, {b}, 9999, 1, {driven}, {arm}, {round(WHEEL_KG*(r/.39)**2*(.7+.3*w/.24), 1):g}, {WHEEL_K}, {WHEEL_D}, {lr}, {PFX}{WHL.mesh(rim)}.mesh, {PFX}tire")
for n in range(4):
    F = FR[n]; x = AX(n)
    for c, L, q in LIFT:
        s = section(f'axle&f{n}&{c}'); P = {}; y = .39-L
        for sd, g in SIDE: P[f'ax_{sd}I'] = (x,y,.725*g); P[f'ax_{sd}O'] = (x,y,.965*g); P[f'ax_{sd}U'] = (x,.60-L,.60*g)
        for sd, g in SIDE: P[f'ax_{sd}P'] = (x-.34,.44-L,.60*g)         # keeps the wheel ends from bending fore and aft
        P['ax_DT'] = (x,.62-L,0); P['ax_DB'] = (x-.22,y,0)
        for k, p in P.items(): s.node(k, *p, 14 if k[-1] in 'IO' else 8, 'c' if k in ('ax_DT','ax_RU','ax_LU','ax_RP','ax_LP') else '')
        s.mesh(P, 'susp'); s.body('axle', P, XR(n), -L)
        if L: s.body(c+'_r', ['ax_RI','ax_LI','ax_RU','ax_LU','ax_DT'], XR(n))
        for sd, g in SIDE:
            s.beam(f'ax_{sd}I', f"fr_{F['far']}{sd}d", 'susp'); s.beam('ax_DT', f"fr_{F['back']}{sd}u", 'susp')
            s.line('stops', f'ax_{sd}I, fr_RT{sd}, 100, 20, {travel(P[f"ax_{sd}I"], F["at"][f"fr_RT{sd}"], 0, L)}, 1.0, i')          # bump stop and droop limit
            s.contact.append(f'ax_{sd}O')
            section(f'leaf_{sd}&f{n}&{c}').body('leaf_'+sd+q, [f'fr_{k}{sd}{v}' for k in (F['back'],'B1','B2') for v in 'ud']+[f'ax_{sd}I', f'ax_{sd}U', 'ax_DT'], XR(n))
            section(f'shock_{sd}&f{n}&{c}').body('shock_'+sd+q, [f'fr_RT{sd}', f'fr_B1{sd}u', f'fr_B1{sd}d', f'ax_{sd}I', f'ax_{sd}U', 'ax_DT', 'ax_DB']+([f'ax_{sd}P', f'fr_B2{sd}u', f"fr_{F['back']}{sd}u"] if L else []), XR(n))
            section(f'brake_R{sd}&f{n}&{c}').body('brake_R'+sd, [f'ax_{sd}I', f'ax_{sd}O', f'ax_{sd}U', 'ax_DT'], XR(n), -L)
        section(f'diff&f{n}&{c}').body('diff', ['ax_DB','ax_DT','ax_RI','ax_LI','ax_RU','ax_LU'], XR(n), -L)
        section(f'driveshaft&f{n}&{c}').body(f'driveshaft_{n}{q}', ['tr_R','tr_T','tr_L','tr_K','ax_DB','ax_DT','ax_RI','ax_LI','ax_RU','ax_LU','fr_A3Rd','fr_A3Ld','fr_A4Rd','fr_A4Ld']+[f"fr_{F['back']}{sd}d" for sd in 'RL'])
    fr = [f'fr_{k}{sd}{v}' for k, _ in F['st'] for sd in 'RL' for v in 'ud']
    section(f'exhaust&!exhaust_s&!exhaust_d&!exhaust_x&!exhaust_k&f{n}').body('exhaust_%d' % n, fr); [section(f'exhaust_{q}&f{n}').body(f'exhaust_{q}_{n}', fr) for q in 'sdx']
    def pipes(cond, ends):                                  # the end of each tailpipe, where the smoke and the sound come out, and a place a bit further in
        q = section(cond+f'&f{n}')
        for a, b, T, D in ends:
            q.node(a, *T, 2); q.node(b, *D, 2); q.beam(a, b, 'mount'); bolt(n, q, {a: T, b: D}); q.line('exhausts', f'{a}, {b}, 1, default')
    tail_ = lambda g: ((XR(n)-.30,.41,g*.97), (XR(n)-.42,.41,g*.70))
    pipes('exhaust&!exhaust_x&!exhaust_k', [('ex_T','ex_D')+tail_(TIP)]); pipes('exhaust_d', [('ex_U','ex_V')+tail_(-TIP)]); pipes('exhaust_x', [('ex_T','ex_D',(XR(n)-1.62,.28,TIP*.98),(XR(n)-1.68,.28,TIP*.72))])
    for b_ in PICKUP:
        k_ = n-BEDS[b_]
        if 0 <= k_ < 3: x_ = XBK(k_)+.17; pipes(f'exhaust_k&bed_{b_}', [(a, d, (x_+.09,2.07,g*.665), (x_,1.70,g*.665)) for a, d, g in (('ex_T','ex_D',TIP), ('ex_U','ex_V',-TIP))]); section(f'exhaust_k&bed_{b_}&f{n}').body(f'exhaust_k_{k_}', fr+[f'bd_{i}{v}{sd}' for i in '01' for v in '01' for sd in 'RL'])
    section(f'fuel_tank&f{n}').body('fuel_tank', fr, XR(n))
    for sd, g in SIDE: tyre([f'f{n}'], 'wheel_R'+sd, sd, f'ax_{sd}I', f'ax_{sd}O', f"fr_{F['back']}{sd}d", 1, [f'ax_{sd}{v}' for v in 'IOUP']+['ax_DT'], lambda y, L, g=g: (x, .39-L, y*g), T_('GR', 1.32))
for sd, g in SIDE:
    for c, L, q in LIFT:
        s = section(f'hub_{sd}&{c}'); H = {}
        for k, x, y, z in (('BL',0,.26,.70),('BU',0,.54,.68),('AI',0,.39,.725),('AO',0,.39,.965),('SA',.17,.39,.70-T_('ACK', .048))): H[f'h{sd}_{k}'] = (x, y-L, z*g)
        for k, p in H.items(): s.node(k, *p, 14 if k[-2:] in ('AI','AO') else 9)
        s.mesh(H, 'susp')
        for a, b in (('LF','BL'),('LR','BL'),('UF','BU'),('UR','BU')): s.beam(f'fr_{a}{sd}', f'h{sd}_{b}', 'susp')
        s.line('hydros', f"h{sd}_SA, fr_RK{sd}, {-LOCK*g:.3f}, i"); s.line('stops', f'h{sd}_BL, fr_ST{sd}, 100, 20, {travel(H[f"h{sd}_BL"], (0,.92,.50*g), 1, L)}, 1.0, i')
        if RACK < .1:                                      # steering stops, as on a real knuckle: 40 to 50 degrees either way
            p = H[f'h{sd}_SA']; a, b = math.dist(p, (-.22,.36-L,.38*g)), math.dist(p, (.22,.36-L,.38*g))
            s.line('stops', f'h{sd}_SA, fr_LF{sd}, 1, 1, {(a-.36)/a:.3f}, 0.4, 1.0, i'); s.line('stops', f'h{sd}_SA, fr_LR{sd}, 1, 1, 0.6, {(.425-b)/b:.3f}, 1.0, i')
        s.contact += [f'h{sd}_AO', f'h{sd}_BL']
        s.body('arm_low_'+sd, [f'fr_LF{sd}', f'fr_LR{sd}', f'h{sd}_BL'], dy=-L); s.body('arm_up_'+sd, [f'fr_UF{sd}', f'fr_UR{sd}', f'h{sd}_BU'], dy=-L); s.body('knuckle_'+sd, H, dy=-L); s.body('tierod_'+sd, [f'fr_RK{sd}', f'h{sd}_SA', f'h{sd}_BL', f'fr_LR{sd}'], dy=-L)
        section(f'coil_{sd}&{c}').body('coil_'+sd+q, [f'fr_ST{sd}', f'h{sd}_BL', f'fr_LF{sd}', f'fr_LR{sd}', f'fr_UF{sd}']+([f'fr_UR{sd}', f'fr_A1{sd}u', f'fr_A2{sd}u'] if L else [])); section(f'brake_F{sd}&{c}').body('brake_F'+sd, H, dy=-L)
    for fwd, on in (('!4wd', 0), ('4wd', 1)): tyre([fwd], 'wheel_F'+sd, sd, f'h{sd}_AI', f'h{sd}_AO', f'fr_LR{sd}', on, [f'h{sd}_{v}' for v in ('BL','BU','AI','AO','SA')], lambda y, L, g=g: (0, .39-L, y*g), T_('GF', 1.05))

# ---------------------------------------------------------------- engine bay and drivetrain
E = {'en_FL':(-.15,.56,.22),'en_FR':(-.15,.56,-.22),'en_RL':(.30,.56,.22),'en_RR':(.30,.56,-.22),'en_T':(.06,.90,0)}
ENGINES = [k['id'] for k in KINDS if 'engine' in k['slots']]
for k in ENGINES:                                         # the block carries the weight of everything that is bolted to it
    for _ in part(k, E, KIND[k]['kg']+sum(KIND[q]['kg'] for q in FAMILY(k).values()), 'mount', opt='c', only=('A1','A2'), meshes=(k,)): pass
for k, l in __import__('json').load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spin.json'))).items():      # what turns with the crank, faster the smaller it is
    for q, x, y, z, r in l:
        t = section('engine_'+k); t.line('props', f'en_FR, en_RR, en_FL, {(x+.15)/.45:.4f}, {(.22-y)/.44:.4f}, {z-.56:.4f}, 0, 0, 0, pickup_spin_{q}.mesh'); t.line('props', f'add_animation {360*l[2 if len(l) > 2 else 0][4]/r:.1f}, 0, 0, source: dashboard, link: engine_{"crank" if (x, y, z) == tuple(l[2][1:4]) else "belt"}, mode: x-rotation')
for k in KINDS:
    if k['slots'][0] in ('head','intake','manifold','starter'): section(k['id']+'&engine').body(k['id'], list(E))
for f in ('d4','d6'):
    for q in ('', '_s'): section(f'intake_{f}{q}&engine&!manifold_{f}t&!manifold_{f}t_s').body('airfilter_'+f, list(E))      # a turbo breathes through its own
for k in ENGINES:
    section(f'oil_filter&{k}').body('oilfilter_'+k[7:], list(E)); section(f'serp_belt&{k}').body('belt_'+k[7:], list(E))
    if k[7] == 'd': section(f'inj_pump&{k}').body('inj_'+k[7:], list(E))
    elif k != 'engine_v6s': f_ = FAM(k[7:]); section(f'intake_{f_}c&engine').line('soundsources', 'en_T, rigit/blower')
section('ecu').body('ecu', ['fr_A2Rd','fr_A2Ld','fr_A2Ru','fr_A2Lu','fr_A3Rd','fr_A3Ld','fr_A3Ru','fr_A3Lu']); section('fuel_pump').body('fuel_pump', ['fr_A4Rd','fr_A4Ld','fr_A5Rd','fr_A5Ld','fr_A4Ru','fr_A4Lu','fr_A5Ru','fr_A5Lu'])
T = {'tr_L':(.52,.56,.15),'tr_K':(.52,.56,-.15),'tr_T':(1.0,.62,0),'tr_R':(1.27,.47,0)}
TX = 'fr_A2Rd fr_A2Ld fr_A3Rd fr_A3Ld fr_A3Ru fr_A3Lu fr_A4Rd fr_A4Ld'
for _ in part('trans', T, 60, 'mount', opt='c', only=('A2','A3','A4')): pass
section('trans&!trans_m5').body('trans', list(T)+TX.split()); section('trans_m5').body('trans_m5', list(T)+TX.split())
section('transfer&trans').body('transfer', list(T)+TX.split())
for c, L, q in LIFT:
    X_ = ['fr_A1Rd','fr_A1Ld','fr_A2Rd','fr_A2Ld','fr_LFR','fr_LFL','fr_LRR','fr_LRL']; section(f'diff_front&{c}').body('diff_front', X_, dy=-L); section(f'shaft_front&{c}').body('shaft_front', X_+['tr_L','tr_K','fr_A3Rd','fr_A3Ld'], dy=-L/2)
    for sd in 'RL': section(f'cv_{sd}&hub_{sd}&{c}').body('cv_'+sd, [f'h{sd}_{v}' for v in ('BL','BU','AI','SA')]+[f'fr_LF{sd}', f'fr_LR{sd}', 'fr_LFL' if sd == 'R' else 'fr_LFR'], dy=-L)
Q = {f'ra_{v}{sd}': (-.57, y, .40*g) for v, y in (('B',.57),('T',.99)) for sd, g in SIDE}
for _ in part('radiator', Q, 14, 'light', opt='c', only=('A0','A1'), g='light', meshes=('radiator',)): pass
section('battery').body('battery', ['fr_A0Ru','fr_A0Rd','fr_A1Ru','fr_A1Rd','fr_UFR'])

# ---------------------------------------------------------------- front sheet metal
N = {f'ns_{v}{sd}': (-.75, y, .86*g) for v, y in (('0',.48),('1',1.06)) for sd, g in SIDE}
def lamp(s, block, r, inner, up, right, fx, fy, kinds):
    """a flare faces along the normal of its two edges, so mirrored sides list the edges the other way round"""
    for t in kinds: s.line(block, f'{r}, {inner}, {up}, {fx:.4f}, {fy:.4f}, {t}' if right else f'{r}, {up}, {inner}, {fy:.4f}, {fx:.4f}, {t}')
def nose_shape(s):
    s.quad('ns_0R','ns_0L','ns_1L','ns_1R')
    lamp(s, 'flares', 'ns_0R','ns_0L','ns_1R', True, .0872, .805, 'f'); lamp(s, 'flares', 'ns_0R','ns_0L','ns_1R', True, .0872, .569, 'r')
    lamp(s, 'flares', 'ns_0L','ns_0R','ns_1L', False, .0872, .805, 'f'); lamp(s, 'flares', 'ns_0L','ns_0R','ns_1L', False, .0872, .569, 'l')
for _ in part('nose', N, 24, 'panel', only=('A0','A1'), g='light', shape=nose_shape): pass
for k in KINDS:
    if 'nose' in k['slots']: section('nose&!nose_x&!nose_s&!nose_r&!nose_q' if k['id'] == 'nose' else k['id']).body(k['id'], list(N))
for sd, g in SIDE:
    f = {f'f{sd}_{k}': (x, y, z*g) for k, x, y, z in (('F0',-.72,.50,.90),('F1',-.72,1.05,.90),('R0',.66,.50,.92),('R1',.66,1.12,.90),('T',0,.90,.93))}
    def shape(s, a=f'f{sd}_'): s.quad(a+'F0', a+'R0', a+'R1', a+'F1')
    for _ in part('fender_'+sd, f, 20, 'panel', g='panel', meshes=('fender_'+sd,), shape=shape, extra=f'fr_ST{sd} fr_A0{sd}u fr_A0{sd}d fr_A3{sd}u'): pass
H = {f'hd_{v}{sd}': (x, y, .80*g) for v, x, y in (('F',-.70,1.09),('R',.50,1.15)) for sd, g in SIDE}
for _ in part('hood', H, 22, 'panel', g='panel', only=('A0','A1','A2','A3'), meshes=('hood',), shape=lambda s: s.quad('hd_FR','hd_FL','hd_RL','hd_RR')): pass
for tok, x, ks in (('bumper_front',-.95,('A0','A1')),('bumper_rear',.13,('B2','B3'))):
    a = 'bf_' if tok == 'bumper_front' else 'br_'; b = {f'{a}{v}{sd}': (x if v == 'i' else x-(-.10 if x < 0 else .10), y, z*g) for v, y, z in (('o',.51,.93),('p',.67,.93),('i',.59,.38)) for sd, g in SIDE}
    own = [k['id'] for k in KINDS if tok in k['slots'] and k['id'] != tok]; ex_ = [f'fr_{k}{sd}{v}' for k in ks for sd in 'RL' for v in 'ud']
    for n, s, at in part(tok, b, 28, 'light', tail=x > 0, only=ks, g='light', extra=' '.join(ex_)):
        s.contact += list(b); dx = XR(n) if x > 0 else 0.; section('&'.join([tok]+['!'+k for k in own]+[f'f{n}'])).body(tok, list(b)+ex_, dx); [section(f'{k}&f{n}').body(k, list(b)+ex_, dx) for k in own]
t = section('bumper_front_bar'); [lamp(t, 'flares', 'bf_o'+sd, 'bf_o'+o, 'bf_p'+sd, sd == 'R', .258, .90, 'f') for sd, o in (('R','L'),('L','R'))]      # its lamps burn with the headlights

def cockpit(s, xr):
    """Dashboard, steering wheel and the driver's place, hung on the cage of the cab (made by tools/person/build_cockpit.py)"""
    at = lambda x, y, z: f'cb_F0R, cb_R0R, cb_F0L, {(x-.76)/(xr-.76):.5f}, {(z+.88)/1.76:.5f}, {y-.47:.4f}'
    base = s; s.line('props', at(1.71, .86, .40)+', 0, 0, 0, seat2_rigit.mesh'); s = section(f'{base.cond}&dash'); s.line('props', at(1.0, 1.0, 0)+', 0, -90, 0, rigit_dash_u.mesh'); section(f'{base.cond}&steering_column').line('props', at(1.0, 1.0, 0)+', 0, -90, 0, rigit_column_u.mesh')
    for k, m in (('swheel_u', 'rigit_steer'), ('swheel_sport', 'pickup_swheel_sport'), ('swheel_wood', 'pickup_swheel_wood')): section(f'{base.cond}&steering_wheel&{k}').line('props', at(1.0, 1.0, 0)+f', 0, -90, 0, dashboard_k.mesh, {m}.mesh, 0.40, 0.15, -0.30, -300')
    q = section(f'{base.cond}&dash&gauges'); w = 240
    for dy, link in CM.POD: q.line('props', at(CM.POD_TRUCK[0]+.0050, CM.POD_TRUCK[2], -CM.POD_TRUCK[1]-dy)+f", {w/2}, 0, 0, rigit_needle_small.mesh"); q.line('props', f'add_animation {-w}, 0, 0, source: dashboard, link: {link}, mode: x-rotation')
    for x, y, r, link in ((.468,.105,.056,'engine_speed'), (.332,.105,.056,'engine_tacho'), (.564,.138,.030,'engine_water'), (.564,.072,.030,'engine_oil_pressure'), (.236,.105,.030,'engine_fuel')):
        w = 240                                          # same dials as in tools/person/build_cockpit.py
        s.line('props', at(1.0575, 1+y, x)+f", {w/2}, 0, 0, rigit_needle_{'big' if r > .04 else 'small'}.mesh"); s.line('props', f'add_animation {-w}, 0, 0, source: dashboard, link: {link}, mode: x-rotation')
    for i in range(7):                                   # odometer: number drums, the last one counts tenths of a mile
        h = .0108; ap = h/2/math.tan(math.radians(18)); s.line('props', at(1.0563-ap, 1+.0735, .468+(3-i)*.0072)+f", 0, -90, 0, rigit_odo_{'tenth' if i == 6 else 'drum'}.mesh"); s.line('props', f'add_animation 36, 0, 0, source: dashboard, link: odometer_{i}, mode: x-rotation')
    s = base; q = section(f'{s.cond}&steering_column&!trans_m5'); q.line('props', at(1.2143, 1.0985, .40)+', 14, 0, 31, rigit_lever_col.mesh'); q.line('props', 'add_animation -7, 0, 0, source: dashboard, link: engine_auto_gear, mode: x-rotation')      # P R N D 2 1
    q = section(f'{s.cond}&trans_m5'); q.line('props', at(1.36, .60, 0)+', 8, 0, -12, rigit_lever_floor.mesh'); q.line('props', 'add_animation 7, 0, 0, source: shifterman1, mode: x-rotation'); q.line('props', 'add_animation 24, 0, 0, source: shifterman2, mode: z-rotation')
# ---------------------------------------------------------------- cabs
for c, k in CABS.items():
    xs = [('F',.76)]+([('M',XC_)] if (XC_ := 1.87) and k else [])+[('R',XBK(k)-.05)]; C = {}
    for a, x in xs:
        for sd, g in SIDE: C[f'cb_{a}0{sd}'] = (x,.47,.88*g); C[f'cb_{a}1{sd}'] = (x,1.13,.90*g)
    for sd, g in SIDE: C['cb_TF'+sd] = (1.20,1.75,.74*g); C['cb_TR'+sd] = (XBK(k)-.17,1.75,.74*g)
    def shape(s, xs=xs):
        for (a, _), (b, _) in zip(xs, xs[1:]):
            for sd in 'RL': s.quad(f'cb_{a}0{sd}', f'cb_{b}0{sd}', f'cb_{b}1{sd}', f'cb_{a}1{sd}')
            s.quad(f'cb_{a}0R', f'cb_{b}0R', f'cb_{b}0L', f'cb_{a}0L')
        for sd in 'RL': s.quad('cb_F1'+sd, 'cb_R1'+sd, 'cb_TR'+sd, 'cb_TF'+sd)
        s.quad('cb_TFR','cb_TFL','cb_TRL','cb_TRR'); s.quad('cb_F1R','cb_F1L','cb_TFL','cb_TFR'); s.quad('cb_R1R','cb_R1L','cb_TRL','cb_TRR'); s.quad('cb_R0R','cb_R0L','cb_R1L','cb_R1R'); s.quad('cb_F0R','cb_F0L','cb_F1L','cb_F1R')
        s.line('cinecam', '1.52, 1.42, 0.40, cb_F0R, cb_F0L, cb_R0R, cb_R0L, cb_F1R, cb_F1L, cb_R1R, cb_R1L, 20000, 900')
        cockpit(s, xs[-1][1])
    for n, s, at in part('cab_'+c, C, KIND['cab_'+c]['kg'], 'body', reach=2.75, meshes=('cab_'+c,), shape=shape): pass
# closed SUV bodies: a longer cage, with a load floor inside and the tail lamps on its back corners
for c, f in {**SUVS, **VANS}.items():
    van = c in VANS; YT, ZT = (1.99, .82) if van else (1.75, .74)
    XB, W = XR(f), AX(f); xs = [('F',.76),('M',1.87)]+([('N',2.85)] if XB > 4.5 else [])+[('W',W-.05)] if XB > 4.5 else [('F',.76),('M',1.87),('W',W-.05)]; xs = xs+[('R',XB-.02)]; C = {}
    for a, x in xs:
        for sd, g in SIDE: C[f'cb_{a}0{sd}'] = (x,.47,.88*g); C[f'cb_{a}1{sd}'] = (x,1.13,.90*g)
    tops = [('TF',1.20),('TM',1.95)]+([('TN',2.95)] if XB > 4.5 else [])+[('TW',W-.10),('TR',XB-.20)]
    for sd, g in SIDE:
        for a, x in tops: C[f'cb_{a}{sd}'] = (x,YT,ZT*g)
        C['cb_K0'+sd] = (2.13 if van else W-.60,.69,.58*g); C['cb_K1'+sd] = (XB-.04,.69,.58*g)
        if van: C['cb_KM'+sd] = ((2.09+XB)/2,.69,.58*g)
    def shape(s, xs=xs, tops=tops, van=van):
        for (a, _), (b, _) in zip(xs, xs[1:]):
            for sd in 'RL': s.quad(f'cb_{a}0{sd}', f'cb_{b}0{sd}', f'cb_{b}1{sd}', f'cb_{a}1{sd}')
        for (a, _), (b, _) in list(zip(xs, xs[1:]))[:-2]: s.quad(f'cb_{a}0R', f'cb_{b}0R', f'cb_{b}0L', f'cb_{a}0L')
        for (a, _), (b, _) in zip(tops, tops[1:]): s.quad(f'cb_{a}R', f'cb_{a}L', f'cb_{b}L', f'cb_{b}R')
        for sd in 'RL': s.quad('cb_F1'+sd, 'cb_R1'+sd, 'cb_TR'+sd, 'cb_TF'+sd)
        for a, b in ((('K0','KM'),('KM','K1')) if van else (('K0','K1'),)): s.quad(f'cb_{a}R',f'cb_{a}L',f'cb_{b}L',f'cb_{b}R')
        s.quad('cb_F1R','cb_F1L','cb_TFL','cb_TFR'); s.quad('cb_R1R','cb_R1L','cb_TRL','cb_TRR'); s.quad('cb_R0R','cb_R0L','cb_R1L','cb_R1R'); s.quad('cb_F0R','cb_F0L','cb_F1L','cb_F1R')
        s.line('cinecam', '1.52, 1.42, 0.40, cb_F0R, cb_F0L, cb_M0R, cb_M0L, cb_F1R, cb_F1L, cb_M1R, cb_M1L, 20000, 900')
        cockpit(s, xs[-1][1])
        for sd, o in (('R','L'),('L','R')):
            for fy, t in ((.72,'b'),(.72,'t'),(.63,'r' if sd == 'R' else 'l'),(.68,'R')): lamp(s, 'flares', 'cb_R0'+sd, 'cb_R0'+o, 'cb_R1'+sd, sd == 'L', .003, fy, t)
    for n, s, at in part('cab_'+c, C, KIND['cab_'+c]['kg'], 'body', reach=2.05 if van else 1.95, meshes=('cab_'+c,), shape=shape): pass
CN = lambda sd: [f'cb_{a}{v}{sd}' for a in 'FR' for v in '01']+['cb_TF'+sd, 'cb_TR'+sd]
for sd in 'RL':
    section(f'door_F{sd}&!door_F{sd}_van').body('door_F'+sd, CN(sd)); [section('door_R'+sd+'&'+q).body('door_R'+sd, CN(sd)+['cb_M0'+sd, 'cb_M1'+sd]) for q in FOUR_DOORS]
    [section(f'{p}&door_F{sd}&!door_F{sd}_van').body(p, CN(sd)) for p in ('mirror_'+sd, 'panel_F'+sd)]; [section(f'panel_R{sd}&door_R{sd}&{q}').body('panel_R'+sd, CN(sd)+['cb_M0'+sd, 'cb_M1'+sd]) for q in FOUR_DOORS]
VN = lambda sd: [f'cb_{a}{v}{sd}' for a in 'FMNW' for v in '01']+[f'cb_{a}{sd}' for a in ('TF','TM','TN','TW')]
for sd in 'RL': section(f'door_F{sd}_van').body(f'door_F{sd}_van', [q for q in VN(sd) if q[3] in 'FM' or q[3:5] in ('TF','TM')])
for k in ('door_RR_van','door_RR_vanp'): section(k).body(k, VN('R'))
for c, f in VANS.items():
    for sd in 'RL': section(f'door_B{sd}_van&cab_{c}').body(f'door_B{sd}_van', [f'cb_R{v}{q}' for v in '01' for q in 'RL']+[f'cb_TR{q}' for q in 'RL']+[f'cb_K1{q}' for q in 'RL'], XR(f))
# wide fenders sit on whatever sheet metal there is
for sd in 'RL':
    section('flare_F'+sd).body('flare_F'+sd, [f'f{sd}_{k}' for k in ('F0','F1','R0','R1','T')]+[f'fr_ST{sd}', f'fr_A1{sd}u', f'fr_A2{sd}u'])
    for c, f in {**SUVS, **VANS}.items(): section(f'flare_R{sd}&cab_{c}').body('flare_R'+sd, [f'cb_{a}{v}{sd}' for a in 'WR' for v in '01'], XR(f))
CB = [f'cb_{a}{v}{sd}' for a in 'FR' for v in '01' for sd in 'RL']
for m in ('gauges','nav','cb','stickers'): section(f'{m}&dash').body(m, CB)
for m in ('wood','silver','black'): section(f'trim_{m}&dash').body('trim_'+m, CB)
section('antenna&cab').body('antenna', CB); section('pa&pa_horn').body('pa_horn', ['fr_A0Ru','fr_A0Rd','fr_A1Ru','fr_A1Rd','fr_UFR'])
for c in (*CABS, *SUVS):
    for m in ('soft','quilt'): section(f'headliner_{m}&cab_{c}').body(f'headliner_{m}_{c}', CB+[f'cb_TF{sd}' for sd in 'RL']+[f"cb_{'TR' if c in CABS else 'TW'}{sd}" for sd in 'RL'])
for c, k in CABS.items(): section(f'roofrack&cab_{c}').body('roof_rack_'+c, CB+[f'cb_{a}{sd}' for a in ('TF','TR') for sd in 'RL'])
for c in (*CABS, *SUVS): [section(f'{k}&cab_{c}').body(f'{k}_{c}', CB) for k in ('steps_tube','steps_board')]
t = section('wipers&cab')                                  # on the plane of the windshield: along it to the left, up it, and out of it; the angle comes from the engine (Actor::ar_wiper)
for m, f in (('wiper_L', .665), ('wiper_R', .315)): t.line('props', f'cb_F1R, cb_F1L, cb_TFR, {f}, .035, -.020, 0, 0, 0, pickup_{m}.mesh'); t.line('props', 'add_animation 1, 0, 0, source: dashboard, link: wipers, mode: y-rotation')
for c, L, q in LIFT: section(f'rack&{c}').body('rack_u', [f'fr_{k}{sd}' for k in ('RK','LF','LR') for sd in 'RL'], dy=-L)
for k in KINDS:                                            # seats, bed and hatch hang in the cage of the cab
    if 'seat' in k['slots']: section('seat&'+('!seat_cloth&!seat_bucket&!seat_bucket_cloth&!seat_leather' if k['id'] == 'seat' else k['id'])).body(k['id'], CB)
for c, room in ROOM.items():
    f = {**SUVS, **VANS}.get(c[4:]); wide = CB if f is None else CB+[f'cb_{a}{sd}' for a in ('TR','TW') for sd in 'RL']
    for sl, ks in room.items():
        for k in ks.replace('-', '').split():
            dx, dz = PLACE.get((c, sl), (0, 0))
            for m in ([k, 'sleeper_legs'] if k == 'sleeper' else [k]): section(f'{c}&{sl}&{k}' if k != sl else f'{c}&{sl}').body(m, wide, XR(f) if m in ('hatch','sleeper','sleeper_legs') else dx, dz)

# ---------------------------------------------------------------- beds, measured from the tail
for b in PICKUP+STEPSIDE:
    step = b in STEPSIDE; yo, yi = (.64, .58) if step else (.90, .76); L = BL(BEDS[b]); xs = [-L+.04]+([-1.90] if BEDS[b] == 2 else [])+[-1.08,-.02]; D = {}; m = len(xs)-1
    for i, x in enumerate(xs):
        for sd, g in SIDE: D[f'bd_{i}0{sd}'] = (x,.50,yo*g); D[f'bd_{i}1{sd}'] = (x,1.13,yo*g); D[f'bd_{i}2{sd}'] = (x,.70,yi*g)
    if step:                                               # round fenders outside the box
        for sd, g in SIDE: D['bd_wF'+sd] = (-1.57,.60,.98*g); D['bd_wT'+sd] = (-1.08,.96,.98*g); D['bd_wR'+sd] = (-.50,.60,.98*g)
    def shape(s, m=m, step=step):
        for i in range(m):
            for sd in 'RL': s.quad(f'bd_{i}0{sd}', f'bd_{i+1}0{sd}', f'bd_{i+1}1{sd}', f'bd_{i}1{sd}')
            s.quad(f'bd_{i}2R', f'bd_{i}2L', f'bd_{i+1}2L', f'bd_{i+1}2R')
        s.quad('bd_00R','bd_00L','bd_01L','bd_01R')
        for sd, o in (('R','L'),('L','R')):
            for fy, t in ((.72,'b'),(.72,'t'),(.63,'r' if sd == 'R' else 'l'),(.68,'R')) if not step else ((.56,'b'),(.56,'t'),(.56,'r' if sd == 'R' else 'l'),(.44,'R')): lamp(s, 'flares', f'bd_{m}0{sd}', f'bd_{m}0{o}', f'bd_{m}1{sd}', sd == 'L', .0139 if not step else -.0664, fy, t)
        if step:
            for sd in 'RL':
                for a in 'FTR': s.contact.append(f'bd_w{a}{sd}')
    for _ in part('bed_'+b, D, KIND['bed_'+b]['kg'], 'body', reach=1.95, tail=True, meshes=('bed_'+b,), shape=shape): pass
    t = section('tailgate&bed_'+b); t.quad(f'bd_{m}0R', f'bd_{m}0L', f'bd_{m}1L', f'bd_{m}1R')
    for n in range(4): section(f'tailgate&bed_{b}&f{n}').body('tailgate_step' if step else 'tailgate', [f'bd_{m}{v}{sd}' for v in '012' for sd in 'RL'], XR(n))
for b in PICKUP:                                           # what stands on it (gear.py)
    m = 3 if BEDS[b] == 2 else 2; on = [f'bd_{i}{v}{sd}' for i in range(m+1) for v in '012' for sd in 'RL']; a = -BL(BEDS[b])
    for n in range(4):
        [section(f'{k}&bed_{b}&f{n}').body(f'{k}_{b}', on, XR(n)) for k in ('shell','rack_ladder','rollbar')]
        if b == 'short': continue
        t = section(f'camper&bed_{b}&f{n}'); q = {f'cm_{i}{sd}': (XR(n)+x, 1.72, .82*g) for i, x in enumerate((a+.10, -.10)) for sd, g in SIDE}; [t.node(k, *p, 50) for k, p in q.items()]; t.body(f'camper_{b}', on+list(q), XR(n))
        for i, e in ((0, (0, 1)), (1, (m-1, m))):
            for sd in 'RL': [t.beam(f'cm_{i}{sd}', f'bd_{j}{v}{o}', 'body') for j in e for v in '01' for o in 'RL']
        for u, w in (('0R','0L'),('1R','1L'),('0R','1R'),('0L','1L'),('0R','1L'),('0L','1R')): t.beam('cm_'+u, 'cm_'+w, 'body')
for b, y in (('flat',.96),('tow',.93),('fifth',.96)):
    L = BL(1); xs = [-L+.04,-1.08,-.02]; D = {}
    for i, x in enumerate(xs):
        for sd, g in SIDE: D[f'dk_{i}o{sd}'] = (x,y,.95*g); D[f'dk_{i}i{sd}'] = (x,y,.40*g)
    W = {}; O = {}
    for sd, g in SIDE: D['dk_s'+sd] = (-.02,.60,.72*g)
    if b != 'tow':
        for sd, g in SIDE: D['dk_r'+sd] = (-L+.03,1.69,.80*g)
    else:
        for i, x in enumerate(xs):
            for sd, g in SIDE: D[f'dk_{i}t{sd}'] = (x,1.22,.95*g)
        D['bm_M'] = (-1.02,2.02,0); D['bm_T'] = (.40,2.17,0); W.update(bm_M=45, bm_T=35)
    def shape(s, b=b):
        for i in range(2):
            s.quad(f'dk_{i}oR', f'dk_{i}oL', f'dk_{i+1}oL', f'dk_{i+1}oR')
            if b == 'tow':
                for sd in 'RL': s.quad(f'dk_{i}o{sd}', f'dk_{i+1}o{sd}', f'dk_{i+1}t{sd}', f'dk_{i}t{sd}')
        if b != 'tow': s.quad('dk_0oR','dk_0oL','dk_rL','dk_rR')
        up = lambda sd: f'dk_2o{sd}'
        for sd, o in (('R','L'),('L','R')):                 # tail lamps between the skirt and the deck corner
            fy = (.905-.60)/(y-.60) if b != 'tow' else (.93-.60)/(y-.60); fx = (-.04)/(1.44)
            for t in ('b', 't', 'r' if sd == 'R' else 'l', 'R'): lamp(s, 'flares', 'dk_s'+sd, 'dk_s'+o, up(sd), sd == 'L', fx, fy, t)
    for n, s, at in part('bed_'+b, D, KIND['bed_'+b]['kg']-(60 if b == 'fifth' else 0), 'body', reach=1.75, tail=True, meshes=('bed_'+b,), shape=shape, weights=W, opts=O):
        if b == 'fifth':                                   # the plate grabs a trailer's kingpin; on a lifted truck it sits lower on its stand, trailers don't grow
            for c, L, _ in LIFT:
                t = section(f'bed_fifth&f{n}&{c}'); p = t.node('fw_P', XR(n)-1.12, 1.16-.9*L, 0, 60, 'h')
                for q, v in at.items():
                    if math.dist(v, t.nodes[p][:3]) <= 1.75: t.beam(q, p, 'body')
                bolt(n, t, {p: t.nodes[p][:3]}); t.body('fifth_plate', at, XR(n), -.9*L)
                t.line('hooks', 'fw_P, hookrange 0.7, speedcoef 0.4, maxforce 900000, hookgroup -7, lockgroup 5, shortlimit 0.03, norope')
        if b == 'tow':                                     # lifting bar: hinged on the end of the frame, raised and lowered by the winch (keys 3 and 4)
            s.node('tb_T', XR(n)+1.15, .43, 0, 28, 'h')
            for q in ('fr_B3Rd','fr_B3Ld'): s.beam('tb_T', q, 'susp')
            L0 = math.dist((.40,2.17), (1.15,.43)); a = 1.15-.04; up = math.dist((.40,2.17), (.04+math.sqrt(a*a-.60**2), .465+.60))
            for c, L, _ in LIFT: section(f'bed_tow&f{n}&{c}').line('commands2', f'bm_T, tb_T, 0.11, 0.11, {up/L0:.3f}, {1.03+(math.dist((.40,2.17), (1.15-L*.4,.43-L*1.25))-L0)/L0:.3f}, 3, 4, n, Tow_bar')      # more cable for a tall truck
            s.line('hooks', 'tb_T, hookrange 1.1, speedcoef 0.6, maxforce 900000, hookgroup -6, lockgroup 8, shortlimit 0.03, norope')
            s.body('tow_bar', ['tb_T','bm_T','bm_M','fr_B3Rd','fr_B3Ld','fr_B2Rd','fr_B2Ld'], XR(n)); s.contact.append('tb_T')

for sd in 'RL':
    for b in PICKUP:
        m = 3 if b == 'xlong' else 2
        for n in range(BEDS[b], 4): section(f'flare_R{sd}&bed_{b}&f{n}').body('flare_R'+sd, [f'bd_{i}{v}{sd}' for i in (m-2,m-1,m) for v in '01'], XR(n))
    for n in range(1, 4): section(f'flare_R{sd}&bed_tow&f{n}').body('flare_R'+sd, [f'dk_{i}{v}{sd}' for i in range(3) for v in 'ot'], XR(n))

# ---------------------------------------------------------------- loads, springs, stability
LAST = {}
def chosen(cfg):
    have = set(cfg.split('+')); out = []
    for s in SEC:
        if all((t[1:] not in have) if t[0] == '!' else t in have for t in s.cond.split('&')): out.append(s)
    return out
def weigh(cfg):
    N_ = {}
    for s in chosen(cfg):
        for k, v in s.nodes.items(): assert k not in N_, (cfg, k, s.cond); N_[k] = v
    m = sum(v[3] for v in N_.values()); x = sum(v[0]*v[3] for v in N_.values())/m
    return N_, m, x
# Frame nodes that many things bolt to get the weight they need: sum of stiffness * dt^2 / mass stays below 1.8
LIMIT = 1.4
def tension(cfg):
    N_, _, _ = weigh(cfg); k = collections.Counter()
    for s in chosen(cfg):
        for (a, b), g in s.beams.items(): k[a] += G[g][0]; k[b] += G[g][0]
    return N_, k
need = collections.Counter()
for c, ch in [(n, stock(**ch)) for _, n, ch in PRESETS]+[(n, stock(engine=e)) for n in range(4) for e in ENGINES]+[(n, stock(engine=e, lift=l, **dict.fromkeys(WHEEL_SLOTS.split(), 'wheel_35'))) for n in range(4) for l in LIFTS for e in ('engine_v8', 'engine_d6t')]:
    N_, k = tension(config(c, ch))
    for q in N_: need[q] = max(need[q], k[q]*.25e-6/LIMIT)
for s in SEC:
    for q, (x, y, z, m, o) in s.nodes.items():
        if need[q] > m: s.nodes[q] = (x, y, z, need[q], o)

nominal, kg, cx = weigh(config(1, stock())); wb = AX(1); un_f = sum(v[3] for k, v in nominal.items() if k[:2] in ('hR','hL')); un_r = sum(v[3] for k, v in nominal.items() if k[:3] == 'ax_')
front = kg*(1-cx/wb)-un_f+20; rear = kg*cx/wb-un_r+20                   # sprung weight on each axle, a little fuel and driver on top
KF, KR = T_('KF', 80000), T_('KR', 54000)
for c, L, _ in LIFT:
    kf, kr, df, dr = KF*(1-L*.9), KR*(1-L*.9), T_('DF', 6000)*(1+L*1.2), 4600*(1+L*1.2)        # a lift kit comes with softer springs and firmer shocks; what keeps it upright are the sway bars, see ActorRigIt.cpp
    lf, lr = math.dist((.92, .50), (.26-L, .70)), math.dist((.95, .50), (.39-L, .725))
    pf = 1+front/2*9.81*1.455*lf/(.66+L)/(kf*lf); pr = 1+rear/2*9.81*1.0015*lr/(.56+L)/(kr*lr)
    for sd in 'RL':
        section(f'coil_{sd}&{c}').line('shocks', f'h{sd}_BL, fr_ST{sd}, {kf:.0f}, {df:.0f}, 0.60, 0.60, {pf:.3f}, i')
        section(f'leaf_{sd}&{c}').line('shocks', f'ax_{sd}I, fr_RT{sd}, {kr:.0f}, 700, 0.80, 0.80, {pr:.3f}, i'); section(f'shock_{sd}&{c}').line('shocks', f'ax_{sd}U, fr_RT{sd}, 200, {dr:.0f}, 0.90, 0.90, 1.0, i')
for sd in 'RL':
    for b, k in (('tow', 110000), ('fifth', 120000)): section(f'bed_{b}&axle').line('shocks', f'ax_{sd}I, fr_RT{sd}, {k}, 2500, 0.80, 0.80, 1.0, i')      # helper springs, they carry nothing until it's loaded

# ---------------------------------------------------------------- engines and gearing
GEARS = '2.60, 0.0, 3.06, 1.63, 1.00, 0.70, -1.0'         # a four-speed automatic with a long top gear for the highway
GEARS5 = '3.35, 0.0, 3.83, 2.33, 1.44, 1.00, 0.79, -1.0'  # the five-speed manual
# For our own drivetrain (gameplay/Powertrain). shift = the automatic's light-foot shift points come from this (rpm / 1.6), red = redline, Nm = most torque,
# drag = engine braking at the redline, J = inertia, stall/ratio = torque converter, oil and coolant litres, die = stalls below, turbo = seconds to spool, share of the torque that is boost, rpm with full boost
# curve = share of full torque every 500 rpm. The gas engines pull from low down and run out of breath up top; the diesels are done by 4000
def eng(shift, red, Nm, drag, J, stall, ratio, oil, water, die, curve, diesel=0, turbo=None): return dict(locals())
ENG = dict(
    engine_i4 = eng(1250, 4800, 283, 52.4, .18, 2050, 2.1, 4.7, 10.0, 350, (.55,.68,.80,.88,.94,.98,1.,.98,.92,.82,.68,.50)),
    engine_v6s = eng(1260, 5200, 302, 58,  .21, 2050, 2.0, 4.9, 11.5, 340, (.52,.66,.78,.88,.95,.99,1.,.99,.95,.87,.75,.58)),
    engine_v6 = eng(1180, 4800, 378, 66,   .24, 1900, 2.0, 5.2, 12.5, 330, (.56,.72,.85,.93,.98,1.,.99,.95,.88,.77,.62,.45)),
    engine_v8 = eng(1090, 4500, 491, 91,   .30, 1750, 1.9, 5.7, 15.0, 320, (.60,.78,.90,.97,1.,.99,.96,.90,.80,.67,.52,.36)),
    engine_d4 = eng(1120, 3900, 251, 46,   .30, 1700, 2.2, 6.6, 11.5, 380, (.62,.84,.95,1.,.99,.95,.89,.80,.62,.30,.0,.0), 1),
    engine_d4t = eng(1060, 3900, 464, 50,  .32, 1750, 2.0, 7.0, 13.0, 380, (.42,.62,.84,1.,1.,.96,.89,.79,.60,.28,.0,.0), 1, (1.1, .46, 1500)),
    engine_d6 = eng(1070, 3800, 402, 70,   .42, 1600, 2.0, 8.6, 16.5, 360, (.62,.85,.96,1.,.99,.94,.87,.76,.56,.25,.0,.0), 1),
    engine_d6t = eng(1070, 3700, 648, 76,  .46, 1650, 1.9, 9.2, 18.5, 360, (.42,.62,.85,1.,1.,.95,.87,.75,.52,.22,.0,.0), 1, (1.3, .46, 1450)),
    # the gas engines with a kit on them: nothing much below 2000, a shove in the middle, and out of breath in the same place
    engine_i4t = eng(1260, 4900, 392, 53,  .19, 2150, 2.1, 4.7, 10.0, 350, (.44,.56,.70,.86,.97,1.,1.,.97,.90,.79,.64,.44), 0, (.85, .33, 2150)),
    engine_v6st = eng(1270, 5300, 420, 59, .22, 2150, 2.0, 4.9, 11.5, 340, (.43,.56,.70,.86,.97,1.,1.,.98,.93,.84,.70,.52), 0, (.62, .33, 1800)),
    engine_v6t = eng(1190, 4900, 522, 67,  .25, 2000, 2.0, 5.2, 12.5, 330, (.46,.60,.76,.91,.99,1.,.98,.93,.85,.73,.58,.40), 0, (.65, .32, 1700)),
    engine_v8t = eng(1100, 4600, 668, 92,  .31, 1850, 1.9, 5.7, 15.0, 320, (.50,.66,.83,.96,1.,.99,.95,.88,.77,.63,.48,.32), 0, (1.05, .31, 1900)))
BASE = lambda e: e if e[7:] in CODE else e[:-1]          # engine_d4t is an engine_d4 with a turbo kit; the config says "turbo" then
IDLE, COLD_IDLE = 700, 1500                               # warm, and until the coolant is at 55 C
assert sorted({BASE(e) for e in ENG}) == sorted(ENGINES)
for e, q in ENG.items():
    b_ = BASE(e); t_ = b_ != e; f_ = FAM(b_[7:]); k = f_+'t' if t_ and q['diesel'] else f_; SEC_ = f'{b_}&turbo' if t_ else f'{b_}&!turbo'; line = f"{q['shift']}, {q['red']}, {q['Nm']:.1f}"; tail = f"{q['oil']}, {q['water']}, {q['die']}, {IDLE}, 0.12, 0.06, {q['drag']}, {q['diesel']}, {COLD_IDLE}"
    for t, g, opt in (('!trans_m5', GEARS, f"{q['J']}, a, {q['stall']}, {q['ratio']}, {tail}"), ('trans_m5', GEARS5, f"{q['J']+.02:.2f}, m, 0, 0, {tail}")):
        for d in ('diff_273','diff_342','diff_410'): s = section(f'{SEC_}&{d}&{t}'); s.line('engine', f'{line}, {d[5]}.{d[6:]}, {g}')
        s = section(f'{SEC_}&!diff&{t}'); s.line('engine', f'{line}, 3.42, {g}'); section(f'{SEC_}&{t}').line('engoption', opt)
    s = section(SEC_); [s.line('torquecurve', f'{i*500}, {v:.2f}') for i, v in enumerate(q['curve'])]
    s.line('soundsources', f'en_T, rigit/starter_{k}'); s.line('soundsources', f'en_T, rigit/{k}_turn')
    PLAIN = '&exhaust&!exhaust_s&!exhaust_d&!exhaust_x&!exhaust_k&manifold'      # the others have a voice of their own. Played on top of this one they sounded like two engines
    for c, at, w in ((PLAIN, 'ex_T', 'on'), (PLAIN, 'ex_T', 'off'), ('&intake', 'en_T', 'in'), ('&!exhaust', 'en_T', 'open'), ('&!exhaust', 'en_T', 'off'), ('&exhaust&!manifold', 'en_T', 'open'), ('&exhaust&!manifold', 'en_T', 'off')):      # with the exhaust off it's a different animal
        section(SEC_+c).line('soundsources', f'{at}, rigit/{k}_{w}')
    section(SEC_+'&exhaust_s&manifold').line('soundsources', f'ex_T, rigit/{k}_sport'); [section(SEC_+f'&exhaust_{q}&manifold').line('soundsources', f'{at}, rigit/{k}_{w}') for q, at, w in (('d','ex_T','dual'),('x','ex_T','side'),('k','ex_T','stack'))]; section(f"{SEC_}&intake_{f_}_s").line('soundsources', f'en_T, rigit/{k}_in2')      # upgrades you can hear
    if not q['diesel']: s.line('soundsources', f'en_T, rigit/{k}_mech')
    if q['diesel']: s.line('soundsources', f'en_T, rigit/{k.rstrip("t")}_clatter')
    if q['turbo']: t = section(SEC_+'&manifold'); t.line('engturbo', f"3, {q['turbo'][0]}, 1, {q['turbo'][1]}, {q['turbo'][2]}"); t.line('soundsources', f"en_T, rigit/{'d6t' if f_ in ('v8', 'd6') else 'd4t'}_whistle")
section('!engine').line('engine', f'1500, 4300, 50.0, 3.42, {GEARS}')

# ---------------------------------------------------------------- write
BLOCKS = {'wheels': 'meshwheels2', 'stops': 'shocks'}
FLEXREF = ('fr_A3Rd, fr_A4Rd, fr_A3Ld', .90, .55, .305)          # nodes meshes hang on, and where those are
def write(s):
    o = []
    if s.nodes: o += ['nodes2']+[f"{k}, {x:.3f}, {y:.3f}, {z:.3f}, l{opt}, {m:.1f}" for k, (x, y, z, m, opt) in s.nodes.items()]
    if s.beams:
        o.append('beams')
        for g in G:
            b = [k for k, v in s.beams.items() if v == g]
            if b: q = G[g]; o += [f'set_beam_defaults {q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f}, {q[3]:.0f}, 0.02']+[f'{x}, {y}, i' for x, y in b]
    for k, L in s.raw.items():
        if k == 'stops': o.append('set_beam_defaults 260000, 3200, 1500000, 6000000, 0.02')          # rubber, not steel: running out of travel is a thump, not a bang
        if k in ('shocks','hydros','commands2'): q = G['susp'] if k != 'commands2' else (1.6e6, 4000, 4e6, 6e6); o.append(f'set_beam_defaults {q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f}, {q[3]:.0f}, 0.02')
        if k == 'wheels': q = G['wheel']; o += [f'set_beam_defaults {q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f}, {q[3]:.0f}', f'set_node_defaults -1, {s.grip}, -1, -1']
        o += [BLOCKS.get(k, k)]+L
        if k == 'wheels': o.append('set_node_defaults -1, -1, -1, -1')
    if s.contact: o += ['contacters']+s.contact
    if s.lock: o += ['lockgroups']+[f'{g}, '+', '.join(v) for g, v in s.lock.items()]
    for m, ns, dx, dy in s.flex:
        # placed on the front of the frame, which every length shares; 'fr_A3Rd' is (0.90, 0.305, -0.44)
        o += ['flexbodies', f'{FLEXREF[0]}, {(dx-FLEXREF[1])/FLEXREF[2]:.6f}, 0.500000, {dy-FLEXREF[3]:.6f}, 0, 0, 0, {PFX}{m}.mesh', 'forset names '+' '.join(ns)]
    if s.tris:
        tn = sorted({a for t in s.tris for a in t}); o += ['submesh','texcoords']+[f'{a}, 0, 0' for a in tn]+['cab']+[f'{a}, {b}, {c}, c' for a, b, c in s.tris]
    return o
def main():
    L = ['Solide U1500','','fileformatversion 450','','globals',f'0, 0, {PFX}hidden','','minimass','1','', 'guid 5d0b3c1e-7a55-4c51-9a3e-2f6f0c9a7712','fileinfo RH01UID, 146, 2','author chassis -1 Rig_It','author texture -1 Rig_It','',
         'brakes','3200, 6000','','AntiLockBrakes 3, 9, 25, mode: ON & NODASH & NOTOGGLE','disabledefaultsounds','','soundsources']+[f'fr_{q}, {w}' for q, w in (('A3Ru','rigit/key'),('A3Rd','rigit/tyres'),('A3Ru','rigit/wind'),('A3Rd','rigit/skid'),('A1Rd','rigit/crash'),('A1Ru','rigit/horn'),('A3Rd','rigit/shift'),('A3Rd','rigit/grind'),('A3Ru','tracks/default_creak'),('A3Ru','tracks/default_turn_signal'))]+['','cameras','fr_A3Rd, fr_A4Rd, fr_A3Ld','','managedmaterials','set_managedmaterials_options 1',f'{PFX}palette flexmesh_standard {PFX}palette.png - -',f'{PFX}belt flexmesh_standard {PFX}belt.png - -',f'{PFX}glass flexmesh_transparent {PFX}glass.png - -',f'{PFX}tire mesh_standard {PFX}tire.png -','']
    for name, n, ch in PRESETS: L += [f'section -1 {name}={config(n, stock(**ch))}','end_section']
    for s in SEC: L += ['', f'section -1 {s.cond}']+write(s)+['end_section']
    open(os.path.join(OUT, 'rigit_pickup.truck'), 'w').write('\n'.join(L+['','end','']))
    print(f'{len(SEC)} sections; stock truck {kg:.0f} kg without wheels, weight on front {100*(1-cx/wb):.0f}%; front spring {pf:.3f}, rear {pr:.3f}')
    # stability: the solver runs at 0.5 ms; sum of k*dt^2/m and d*dt/m at a node must stay well below 4 and 2
    for name, n, ch in PRESETS:
        cfg = config(n, stock(**ch)); N_, m, x = weigh(cfg); k = collections.Counter(); d = collections.Counter()
        for s in chosen(cfg):
            for (a, b), g in s.beams.items():
                for q in (a, b): assert q in N_, (name, s.cond, q); k[q] += G[g][0]; d[q] += G[g][1]
            if 'wheels' in s.raw:
                for q in s.raw['wheels'][0].split(', ')[4:6]: k[q] += 32*WHEEL_K; d[q] += 32*WHEEL_D
            for m_, ns, *_ in s.flex:
                for q in ns: assert q in N_, (name, s.cond, m_, q)
        w = sorted(((k[q]*.25e-6/N_[q][3], d[q]*.5e-3/N_[q][3], q) for q in N_), key=lambda a: -a[0]-a[1])[:3]
        weak = [q for q in N_ if k[q] and sum(1 for s in chosen(cfg) for e in s.beams if q in e) < 3]
        print(f'  {name:20s} {len(N_):3d} nodes {sum(len(s.beams) for s in chosen(cfg)):4d} beams {m:5.0f} kg  cg {x:.2f}  stiffest', ', '.join(f'{q} {a:.2f}/{b:.2f}' for a, b, q in w), 'weak '+str(weak) if weak else '')

# ---------------------------------------------------------------- the trailer that goes with the fifth wheel
def trailer():
    global FLEXREF
    s = Section(''); X = [2.4, 3.9, 5.4, 6.9, 8.4]; P = {}
    for i, x in enumerate(X):
        for sd, g in SIDE: P[f'tl_e{i}{sd}'] = (x, 1.0, 1.08*g); P[f'tl_r{i}{sd}'] = (x, .66, .45*g); P[f'tl_t{i}{sd}'] = (x, 1.38, 1.08*g)
    for sd, g in SIDE:
        P['tl_n0'+sd] = (-.15, 1.55, .27*g); P['tl_n1'+sd] = (2.05, 1.55, .45*g); P['tl_h'+sd] = (2.4, .66, .82*g); P['tl_u'+sd] = (3.3, 1.0, .62*g)
        for a, x in ((0, 6.20), (1, 7.12)): P[f'tl_s{a}{sd}'] = (x, 1.0, .62*g)
    P['tl_K'] = (0, 1.20, 0)
    for k, p in P.items(): s.node(k, *p, {'t': 9, 'K': 40, 'n': 40, 'h': 18, 'u': 22}.get(k[3], 32), 'c' if k[3] in 'nKr' else '')
    N = list(P); reach = {k: 1.95 for k in N}
    for i, a in enumerate(N):
        for b in N[i+1:]:
            if math.dist(P[a], P[b]) <= 1.95 or (set('nK') & set(a[3]+b[3]) and math.dist(P[a], P[b]) <= 3.1): s.beam(a, b, 'light' if 't' in (a[3], b[3]) else 'mount' if math.dist(P[a], P[b]) > 1.2 else 'frame')
    for a, x in ((0, 6.20), (1, 7.12)):
        A = {}
        for sd, g in SIDE: A[f'tx_{a}{sd}I'] = (x, .39, .81*g); A[f'tx_{a}{sd}O'] = (x, .39, 1.05*g); A[f'tx_{a}{sd}P'] = (x-.36, .46, .60*g)
        A[f'tx_{a}T'] = (x, .60, 0)
        for k, p in A.items(): s.node(k, *p, 15 if k[-1] in 'IO' else 10, 'c' if k[-1] in 'TP' else '')
        s.mesh(A, 'susp')
        for sd in 'RL':
            s.beam(f'tx_{a}{sd}I', f'tl_r2{sd}', 'susp'); s.beam(f'tx_{a}T', f'tl_e2{sd}', 'susp')
            s.line('shocks', f'tx_{a}{sd}I, tl_s{a}{sd}, 85000, 4500, 0.24, 0.12, 1.035, i')
            o = (f'tx_{a}{sd}O, tx_{a}{sd}I', 'r') if sd == 'R' else (f'tx_{a}{sd}I, tx_{a}{sd}O', 'l')
            s.line('wheels', f'0.390, 0.228, 0.24, {RAYS}, {o[0]}, 9999, 1, 0, tl_r2{sd}, {WHEEL_KG}, {WHEEL_K}, {WHEEL_D}, {o[1]}, {PFX}rim.mesh, {PFX}tire')
    s.grip = 1.5
    for sd, g in SIDE:                                     # landing legs swing up behind the bulkhead (keys 1 up, 2 down)
        s.node('tl_f'+sd, 2.4, .02, .62*g, 24); s.beam('tl_f'+sd, 'tl_r0'+sd, 'susp'); s.beam('tl_f'+sd, 'tl_h'+sd, 'susp')
        s.line('commands2', f'tl_u{sd}, tl_f{sd}, 0.22, 0.22, 0.46, 1.04, 1, 2, n, Landing_legs'); s.contact.append('tl_f'+sd)
        s.body('trailer_leg_'+sd, ['tl_f'+sd, 'tl_r0'+sd, 'tl_h'+sd, 'tl_r1'+sd])
    for i in range(4):
        s.quad(f'tl_e{i}R', f'tl_e{i}L', f'tl_e{i+1}L', f'tl_e{i+1}R')
        for sd in 'RL': s.quad(f'tl_e{i}{sd}', f'tl_e{i+1}{sd}', f'tl_t{i+1}{sd}', f'tl_t{i}{sd}')
    s.quad('tl_e0R','tl_e0L','tl_t0L','tl_t0R'); s.quad('tl_e4R','tl_e4L','tl_t4L','tl_t4R')
    s.lock[5] = ['tl_K']; s.body('trailer', [k for k in P if k[3] in 'ernKs']+[f'tx_{a}{sd}{v}' for a in (0,1) for sd in 'RL' for v in 'IP'])
    for sd, o in (('R','L'),('L','R')):
        for t in ('b', 't', 'r' if sd == 'R' else 'l', 'R'): lamp(s, 'flares', 'tl_e4'+sd, 'tl_e4'+o, 'tl_t4'+sd, sd == 'L', .098, -.16, t)
    FLEXREF = ('tl_r0R, tl_r1R, tl_r0L', 2.4, 1.5, .66)
    L = ['Solide Gooseneck Trailer','','fileformatversion 450','','globals',f'0, 0, {PFX}hidden','','minimass','1','','guid 1f7d2a90-0c4b-4e63-a1c5-93d0c2b6e2f4','fileinfo RITRL1, 151, 1','author chassis -1 Rig_It','','brakes','4200','',
         'cameras','tl_r0R, tl_r1R, tl_r0L','','managedmaterials','set_managedmaterials_options 1',f'{PFX}palette flexmesh_standard {PFX}palette.png - -',f'{PFX}tire mesh_standard {PFX}tire.png -','']
    open(os.path.join(OUT, 'rigit_trailer.truck'), 'w').write('\n'.join(L+write(s)+['','end','']))
    k = collections.Counter(); d = collections.Counter()
    for (a, b), g in s.beams.items():
        for q in (a, b): k[q] += G[g][0]; d[q] += G[g][1]
    w = sorted(((k[q]*.25e-6/s.nodes[q][3], d[q]*.5e-3/s.nodes[q][3], q) for q in s.nodes), reverse=True)[:4]
    print(f'trailer {len(s.nodes)} nodes {len(s.beams)} beams {sum(v[3] for v in s.nodes.values()):.0f} kg  stiffest', ', '.join(f'{q} {a:.2f}/{b:.2f}' for a, b, q in w))
if __name__ == '__main__':
    import sys
    if 'engines' in sys.argv:                              # the numbers for tools/drivetrain/sim.cpp
        for e, q in ENG.items():
            kg = KIND[BASE(e)]['kg']+sum(KIND[k]['kg'] for k in FAMILY(BASE(e)).values())+(12 if BASE(e) != e else 0); print(e[7:], *(q[k] for k in ('shift','red','Nm','drag','J','stall','ratio','oil','water','die')), kg, q['diesel'], *((q['turbo']) or (1, 0, 1500)), *q['curve'])
    else: main(); trailer()
