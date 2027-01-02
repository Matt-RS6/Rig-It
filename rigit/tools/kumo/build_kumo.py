"""Writes rigit/content/pickup/rigit_kumo.truck: every part a Kumo can have, each in its own section. The tools are the truck's (../truck/build_truck.py).

A unibody: ten stations of a stiff tub, a front subframe that carries engine, rack and arms, struts all round. Front-wheel drive.
File coordinates: x to the back (front axle at 0), y up, z to the car's left.
"""
import os, sys, math, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'truck')]
import build_truck as bt
from build_truck import Section, G, SIDE, lamp
from catalogue_kumo import stock, config, PRESETS; import catalogue_kumo as KU; T_ = bt.T_
import wheels as WHL
bt.SEC.clear(); SEC = bt.SEC; section = bt.section; OUT = bt.OUT; PFX = 'pickup_k_'; T_ = bt.T_
G.update(chord=(4.0e6, 700, 1.4e5, 2.0e6), frame=(1.7e6, 450, 9.0e4, 1.4e6), mount=(7.0e5, 280, 7.0e4, 1.0e6), body=(8.0e5, 280, 5.0e4, 8.0e5), panel=(3.0e5, 90, 1.8e4, 4.0e5), susp=(T_('KSK', 3.2e6), T_('KSD', 600), 1.0e6, 4.0e6), hub=(T_('KHK', 4.6e6), T_('KHD', 700), 1.2e6, 5.0e6), light=(5.0e5, 150, 3.5e4, 6.0e5), wheel=(T_("KRIM", 4.0e5), 26, 1.2e6, 3.5e6))
WB, R, TRACK, TW = 2.67, .317, .755, .205                  # wheelbase, tyre radius, half the track, tyre width
IN_, OUT_ = TRACK-TW/2, TRACK+TW/2
BODY = dict(sedan=dict(kg=330, tail=3.79, roof=(1.02,2.36), four=1), coupe=dict(kg=310, tail=3.60, roof=(1.02,2.12), four=0), wagon=dict(kg=365, tail=3.79, roof=(1.02,3.40), four=1), ute=dict(kg=300, tail=3.79, roof=(1.02,1.86), four=0))

# ---------------------------------------------------------------- the tub
ST = [('A0',-.70,.400,.50,.680,.56), ('A1',-.22,.400,.46,.800,.58), ('A2',.30,.340,.44,.860,.62), ('A3',.90,.305,.44,.700,.70), ('A4',1.45,.305,.44,.700,.70), ('A5',2.10,.305,.44,.720,.68), ('B0',2.47,.380,.44,.860,.64), ('B1',2.72,.420,.46,.900,.60), ('B2',3.10,.400,.48,.880,.62), ('B3',3.55,.400,.50,.860,.62)]
P = {}; s = section('kumo'); F = s
def nd(name, x, y, z, kg, opt=''): s.node(name, x, y, z, kg, opt); P[name] = (x, y, z)
for k, x, yd, zd, yu, zu in ST:
    for sd, g in SIDE: nd(f'fr_{k}{sd}d', x, yd, g*zd, 9.0); nd(f'fr_{k}{sd}u', x, yu, g*zu, 7.0, 'c')
for i, (k, *_) in enumerate(ST):
    for a, b in (('Rd','Ld'),('Ru','Lu'),('Ru','Ld'),('Rd','Lu')): s.beam(f'fr_{k}{a}', f'fr_{k}{b}', 'frame')
    for sd in 'RL': s.beam(f'fr_{k}{sd}u', f'fr_{k}{sd}d', 'frame')
    if i+1 < len(ST):
        m = ST[i+1][0]
        for sd, o in (('R','L'),('L','R')):
            for a, b, g in (('d','d','chord'),('u','u','chord'),('d','u','frame'),('u','d','frame')): s.beam(f'fr_{k}{sd}{a}', f'fr_{m}{sd}{b}', g)
            s.beam(f'fr_{k}{sd}d', f'fr_{m}{o}d', 'frame'); s.beam(f'fr_{k}{sd}u', f'fr_{m}{o}u', 'frame')
    if i+2 < len(ST):
        for sd in 'RL':
            for v in 'ud': s.beam(f'fr_{k}{sd}{v}', f'fr_{ST[i+2][0]}{sd}{v}', 'frame')
def tie(s, a, at, g='mount', near=2, only=None, across=True):
    """To the tub around it: the nearest stations, both heights, and one across"""
    for k, *_ in sorted((q for q in ST if not only or q[0] in only), key=lambda q: abs(q[1]-at[0]))[:near]:
        for sd in ('RL' if abs(at[2]) < .2 else 'R' if at[2] < 0 else 'L'):
            for v in 'ud': s.beam(a, f'fr_{k}{sd}{v}', g)
        if across and abs(at[2]) >= .2: s.beam(a, f"fr_{k}{'L' if at[2] < 0 else 'R'}d", g)
# subframe points: arms, rack; and the strut towers
for sd, g in SIDE:
    for k, x, y, z in (('LF',-.20,.215,.36),('LR',.20,.215,.36),('RK',.185,.3165,.240)): nd(f'fr_{k}{sd}', x, y, z*g, 6, 'c')
    for k, x, y, z in (('UF',-.17,.560,.30),('UR',.17,.560,.30),('ST',.03,.810,.54),('RT',WB+.02,.850,.55),('RS',WB-.13,.265,.20),('RQ',WB+.10,.265,.20),('RV',WB,.520,.24),('TP',WB-.55,.300,.60),('TU',WB-.55,.520,.62)): nd(f'fr_{k}{sd}', x, y, z*g, 6, 'c')
for sd in 'RL':
    for k in ('LF','LR','UF','UR','ST','RK'): tie(s, f'fr_{k}{sd}', P[f'fr_{k}{sd}'], 'frame', only=('A0','A1','A2'))
    for k in ('RT','RS','RQ','RV'): tie(s, f'fr_{k}{sd}', P[f'fr_{k}{sd}'], 'frame', only=('B0','B1','B2'))
    for k in ('TP','TU'): tie(s, f'fr_{k}{sd}', P[f'fr_{k}{sd}'], 'frame', only=('A5','B0'))
for a, b in [(f'fr_{k}R', f'fr_{k}L') for k in ('LF','LR','UF','UR','ST','RK','RT','RS','RQ','RV')]+[('fr_LFR','fr_LRR'),('fr_LFL','fr_LRL'),('fr_LFR','fr_LRL'),('fr_LFL','fr_LRR'),('fr_LRR','fr_RKR'),('fr_LRL','fr_RKL')]: s.beam(a, b, 'frame')
nd('ax_DB', WB-.02, .275, 0, 8); nd('ax_DT', WB, .420, 0, 6)                                  # the rear subframe: what a jack goes under. With all-wheel drive the differential hangs here
for a in ('ax_DB','ax_DT'):
    for k in ('RS','RQ','RV'):
        for sd in 'RL': s.beam(a, f'fr_{k}{sd}', 'frame')
s.beam('ax_DB','ax_DT','frame')
nd('fr_HT', 3.80, .42, 0, 6); [s.beam('fr_HT', f'fr_{k}{sd}{v}', 'mount') for k in ('B2','B3') for sd in 'RL' for v in 'ud']
nd('fr_HF', -.82, .36, 0, 6); [s.beam('fr_HF', f'fr_{k}{sd}{v}', 'mount') for k in ('A0','A1') for sd in 'RL' for v in 'ud']
s.contact += [f'fr_{k}{sd}d' for k, *_ in ST for sd in 'RL']+['fr_HT','fr_HF']; s.lock[8] = ['fr_HF','fr_HT']; s.lock[7] = ['fr_A3Rd','fr_A3Ld','fr_A5Rd','fr_A5Ld']
TUB = [f'fr_{k}{sd}{v}' for k, *_ in ST for sd in 'RL' for v in 'ud']; FRONT = [q for q in TUB if q[3:5] in ('A0','A1','A2')]; BACK = [q for q in TUB if q[3] == 'B']
UNDER = FRONT+[f'fr_{k}{sd}' for k in ('LF','LR','RK') for sd in 'RL']
section('subframe').body('subframe', UNDER); s.body('subframe_rear', BACK+['ax_DB']+[f'fr_{k}{sd}' for k in ('RS','RQ') for sd in 'RL'])

# ---------------------------------------------------------------- running gear
def travel(a, b, up, down): d = math.dist(a, b); return f'{up/d:.3f}, {down/d:.3f}'
def tyre(slot, side, inner, outer, arm, driven, grip):
    t = section(slot); a, b, lr = (outer, inner, 'r') if side == 'R' else (inner, outer, 'l')
    for k, (rim, tr) in WHL.WHEELS.items():
        if WHL.RIMS[rim][0] != 'k': continue
        T = WHL.TIRES[tr]
        for cond, on in (((f'{slot}.{k}', driven),) if driven is not None else ((f'{slot}.{k}&!awd', 0), (f'{slot}.{k}&awd', 1))): q = section(cond); q.grip = round(grip*T[8], 3); q.line('wheels', f'{T[3]}, {WHL.inner(rim):.4f}, {T[4]}, {bt.RAYS}, {a}, {b}, 9999, 1, {on}, {arm}, {T_("KWM", 22.)+min(0, WHL.kg(k)-18):g}, {T_("KWK", 150000)}, {T_("KWD", 150)}, {lr}, pickup_{WHL.mesh(rim)}.mesh, pickup_tire')
LOCK, BIN = T_('KLOCK', .23), {}
for sd, g in SIDE:
    s = section(f'hub_{sd}'); H = {}
    for k, x, y, z in (('BL',.005,.195,.655),('BU',0,.545,.625),('AI',0,R,IN_),('AO',0,R,OUT_),('SA',.165,.300,.650),('SF',-.150,.300,.600)): H[f'h{sd}_{k}'] = (x, y, z*g)
    for k, p in H.items(): s.node(k, *p, 9 if k[-2:] in ('AI','AO') else 6)
    s.mesh(H, 'hub')
    for a, b in (('LF','BL'),('LR','BL'),('UF','BU'),('UR','BU')): s.beam(f'fr_{a}{sd}', f'h{sd}_{b}', 'susp')
    s.line('hydros', f"h{sd}_SA, fr_RK{sd}, {-LOCK*g:.3f}, i"); s.line('stops', f'h{sd}_BL, fr_ST{sd}, 100, 20, {travel(H[f"h{sd}_BL"], P[f"fr_ST{sd}"], .085, .080)}, 1.0, i')
    # steering stops, as on a real knuckle. Without them the outer wheel went past the point where rod and arm are in line, and the hub folded (0.6)
    p, q, k0 = H[f'h{sd}_SA'], H[f'h{sd}_BL'], H[f'h{sd}_BU']; n = math.dist(q, k0); u = [(b-a)/n for a, b in zip(q, k0)]
    def turned(deg):
        t = math.radians(deg)*(1 if sd == 'R' else -1); v = [a-b for a, b in zip(p, q)]; c, i = math.cos(t), math.sin(t); d = sum(a*b for a, b in zip(u, v)); w = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); return [q[m]+v[m]*c+w[m]*i+u[m]*d*(1-c) for m in range(3)]
    inward = max((40, -40), key=lambda d: abs(p[2])-abs(turned(d)[2])); LF_, LR_ = P[f'fr_LF{sd}'], P[f'fr_LR{sd}']; a, b = math.dist(p, LF_), math.dist(p, LR_)
    s.line('stops', f"h{sd}_SA, fr_LF{sd}, 1, 1, {1-math.dist(turned(inward*1.08), LF_)/a:.3f}, 0.4, 1.0, i"); s.line('stops', f"h{sd}_SA, fr_LR{sd}, 1, 1, 0.6, {math.dist(turned(-inward*1.03), LR_)/b-1:.3f}, 1.0, i")
    s.contact += [f'h{sd}_AO', f'h{sd}_BL']; UP = [f'h{sd}_{k}' for k in ('BL','BU','AI','AO','SA','SF')]
    s.body('arm_'+sd, [f'fr_LF{sd}', f'fr_LR{sd}', f'h{sd}_BL']); s.body('knuckle_'+sd, UP); section(f'hub_{sd}&rack').body('tierod_'+sd, [f'fr_RK{sd}', f'h{sd}_SA', f'h{sd}_BL', f'fr_LR{sd}'])
    section(f'coil_{sd}&hub_{sd}').body('strut_'+sd, [f'fr_ST{sd}', f'h{sd}_BL', f'h{sd}_BU', f'h{sd}_AI', f'h{sd}_SA']); section(f'coil_{sd}&!hub_{sd}').body('strut_'+sd, [f'fr_ST{sd}', f'fr_A1{sd}u', f'fr_A2{sd}u', f'fr_A2{sd}d'])      # the subframe is out: the strut hangs in its tower
    section(f'coil_{sd}&hub_{sd}').body('strut_bolts_'+sd, UP); section(f'brake_F{sd}').body('brake_F'+sd, UP)
    section(f'cv_{sd}&trans').body('cv_'+sd, UP+['tr_L','tr_R','tr_T','tr_K'])
    if T_("NOFW", 0) == 0: tyre('wheel_F'+sd, sd, f'h{sd}_AI', f'h{sd}_AO', f'fr_A3{sd}d', T_('KDRV', 1), T_('KGF', .88))
    # behind: every side on its own
    s = section(f'rhub_{sd}'); A = {}
    for k, x, y, z in (('I',WB,R,IN_),('O',WB,R,OUT_),('U',WB,.520,.615),('P',WB-.13,.255,.610),('Q',WB+.10,.255,.610)): A[f'ax_{sd}{k}'] = (x, y, z*g)
    for k, p in A.items(): s.node(k, *p, 9 if k[-1] in 'IO' else 6)
    s.mesh(A, 'susp')
    for a, b in (('RS','P'),('RQ','Q'),('RV','U'),('TP','P'),('TU','U')): s.beam(f'fr_{a}{sd}', f'ax_{sd}{b}', 'susp')
    s.line('stops', f'ax_{sd}I, fr_RT{sd}, 100, 20, {travel(A[f"ax_{sd}I"], P[f"fr_RT{sd}"], .090, .080)}, 1.0, i'); s.contact.append(f'ax_{sd}O')
    s.body('links_'+sd, [f'fr_RS{sd}', f'fr_RQ{sd}', f'fr_TP{sd}', f'ax_{sd}P', f'ax_{sd}Q']); s.body('rhub_'+sd, list(A)); section(f'rcv_{sd}&diff').body('rcv_'+sd, list(A)+['ax_DB','ax_DT']); section(f'rstrut_{sd}').body('rstrut_'+sd, [f'fr_RT{sd}']+list(A)); section(f'brake_R{sd}').body('brake_R'+sd, list(A))
    tyre('wheel_R'+sd, sd, f'ax_{sd}I', f'ax_{sd}O', f'fr_TP{sd}', None, T_('KGR', 1.22))
section('rack').body('rack', UNDER)

# ---------------------------------------------------------------- engine bay: the engine lies across, gearbox on the left
KG = dict(engine_224p=126, engine_256p=148, engine_306p=158, engine_214d=162); IS = lambda s, k: f'{s}.{k}'                 # the section for one certain part in a place
def bay(cond, nodes, kg, inner, g, only, meshes=(), opt='c'):
    s = section(cond)
    for k, p in nodes.items(): s.node(k, *p, kg/len(nodes), opt)
    s.mesh(nodes, inner)
    for k, p in nodes.items(): tie(s, k, p, g, only=only)
    for m in meshes: s.body(m, list(nodes))
    return s
EN = {'en_FL':(-.15,.40,-.03),'en_FR':(-.15,.40,-.40),'en_RL':(.13,.40,-.03),'en_RR':(.13,.40,-.40),'en_T':(0,.74,-.22)}; TR = {'tr_L':(-.05,.40,.34),'tr_K':(.14,.32,.14),'tr_T':(0,.50,.10),'tr_R':(.14,.32,.02)}
for e, kg in KG.items():
    f = e[7:]; bay(IS('engine', e), EN, kg, 'mount', 'mount', ('A0','A1','A2'), (e,))
    for k in KU.KINDS:
        if k['slots'][0] in ('head', 'intake', 'manifold') and re.fullmatch(r'\w+_'+f+r'(c|t)?(_s)?', k['id']): section(IS(k['slots'][0], k['id'])+'&engine').body(k['mesh'][0], list(EN)+(UNDER if k['slots'][0] == 'manifold' else []))
    section('serp_belt&'+IS('engine', e)).body('belt_'+f, list(EN))
    if f != '256p': section('oil_filter&'+(IS('engine', e) if f != '306p' else 'engine&!engine.engine_224p&!engine.engine_214d')).body('oilfilter_'+('6' if f == '306p' else '4'), list(EN)) if f != '214d' else section('oil_filter&engine.engine_214d').body('oilfilter_4', list(EN))
# sway bars: the bar is on the body, its ends hang on the wheels. What they do is worked out by the engine, see Actor::setSway and swayOf() in rigit_tune.as
for v, hub, on, own in (('f', 'hub_', FRONT, 'h{}_BL h{}_BU h{}_AI'), ('r', 'rhub_', BACK, 'ax_{}I ax_{}P ax_{}Q ax_{}U')):
    for t in ('', '1', '2'):
        both = f'&{hub}L&{hub}R'; slot_ = 'sway_'+v.upper(); section(IS(slot_, f'k_sway_{v}{t}')+both).body(f'sway_{v}{t}', on+[q.format(sd) for q in own.split() for sd in 'RL'])
        for no in (f'&!{hub}L', f'&{hub}L&!{hub}R'): section(IS(slot_, f'k_sway_{v}{t}')+no).body(f'sway_{v}{t}', on)
# the way of the air: half of the box belongs to the car (it is in 'bay'), lid and ducts come with the filter. With a turbo there are an intercooler and its pipes, too
WAY = {'224p': 'i4', '224p_s': 'itb', '224pc': 'i4c', '214d': 'i4', '214d_s': 'i4', **{v+q: w for v in ('256p', '306p') for q, w in (('', 'v6'), ('_s', 'v6h'), ('c', 'v6h'))}}; section('air_filter').body('airlid', FRONT)
for k, w in WAY.items(): section(f'air_filter&engine&!turbo&intake.intake_{k}').body('air_'+w, FRONT+list(EN)); section(f'turbo&engine&manifold&intake.intake_{k}').body('boost_'+w, FRONT+list(EN))
for f, w in (('224p', 'i4'), ('214d', 'i4'), ('256p', 'v6'), ('306p', 'v6')):
    for q in ('', '_s'): section(f'manifold.manifold_{f}t{q}&engine').body(f'ic_{w}{q}', FRONT+list(EN)); section(f'air_filter&engine&manifold.manifold_{f}t{q}').body('air_t'+w, FRONT+list(EN))
section('starter&engine').body('starter', list(EN)); section('inj_pump&engine').body('inj_pump', list(EN)); section('ecu').body('ecu', FRONT); section('fuel_pump').body('fuel_pump', [q for q in TUB if q[3:5] in ('A4','A5','B0','B1')])
UPR = [f'fr_ST{sd}' for sd in 'RL']                         # what connects engine and car. rigit_drop.as hides a piece as soon as it is undone, and shows the other end of it (_off)
section('kumo').body('bay', FRONT+UPR); section('engine&radiator').body('hoses', list(EN)+['ra_TR','ra_TL','ra_BR','ra_BL','fr_A2Ru','fr_A2Lu']); section('battery').body('battery_cables', FRONT); section('rack').body('steer_shaft', FRONT+['fr_RKR','fr_RKL'])
for k in ('harness', 'fuel_line', 'top_mount'): section('engine').body(k, list(EN)+['fr_A1Ru','fr_A1Lu','fr_A2Ru','fr_A2Lu']+UPR)
for k in ('harness_off', 'fuel_line_off', 'steer_shaft_off'): section('kumo').body(k, FRONT)
section('coupler&trans').body('coupler', list(TR)+UNDER); section('driveshaft').body('driveshaft', TUB+['ax_DB']); section('diff').body('diff', BACK+['ax_DB','ax_DT']+[f'fr_{k}{sd}' for k in ('RS','RQ') for sd in 'RL'])
bay('trans', TR, 58, 'mount', 'mount', ('A0','A1','A2')); section('trans.k_a4').body('trans_a4', list(TR)); section('trans.k_m5').body('trans_m5', list(TR)); section('trans.k_m6').body('trans_m6', list(TR))
bay('radiator', {f'ra_{v}{sd}': (-.62, y, .36*g) for v, y in (('B',.27),('T',.64)) for sd, g in SIDE}, 11, 'light', 'light', ('A0','A1'), ('radiator',)); section('battery').body('battery', FRONT)
s = section('exhaust'); q = {'ex_T': (3.78,.262,-.46), 'ex_D': (3.40,.300,-.44)}; [s.node(k, *p, 3) for k, p in q.items()]; s.beam('ex_T','ex_D','mount'); [tie(s, k, p, 'light', only=('B2','B3')) for k, p in q.items()]; s.line('exhausts', 'ex_T, ex_D, 1, default'); t = section(IS('exhaust', 'k_exhaust_d')); q2 = {'ex_U': (3.78,.262,.46), 'ex_V': (3.40,.300,.44)}; [t.node(k, *p, 3) for k, p in q2.items()]; t.beam('ex_U','ex_V','mount'); [tie(t, k, p, 'light', only=('B2','B3')) for k, p in q2.items()]; t.line('exhausts', 'ex_U, ex_V, 1, default'); [section(IS('exhaust', 'k_exhaust'+v)+c).body(m+'exhaust'+v, TUB) for v in ('', '_s', '_d', '_x') for c, m in (('&!cab.cab_kumo_coupe', ''), ('&cab.cab_kumo_coupe', 'coupe_'))]; section('fuel_tank').body('fuel_tank', [q for q in TUB if q[3:5] in ('A4','A5','B0','B1')])

# ---------------------------------------------------------------- sheet metal in front
N_ = {f'ns_{v}{sd}': (-.80, y, .62*g) for v, y in (('0',.42),('1',.74)) for sd, g in SIDE}; s = bay('nose', N_, 13, 'panel', 'light', ('A0','A1'), ()); [section('nose.k_nose'+q).body('nose'+q, list(N_)) for q in ('', '_x', '_s')]; s.quad('ns_0R','ns_0L','ns_1L','ns_1R')
for a, b, u, right in (('ns_0R','ns_0L','ns_1R',True),('ns_0L','ns_0R','ns_1L',False)):
    for y in (.43,.535): lamp(s, 'flares', a, b, u, right, (.62-y)/1.24, (.640-.42)/.32, 'f')
    lamp(s, 'flares', a, b, u, right, (.62-.68)/1.24, (.640-.42)/.32, 'r' if right else 'l')
for sd, g in SIDE:
    f = {f'f{sd}_{k}': (x, y, z*g) for k, x, y, z in (('F0',-.62,.50,.76),('F1',-.62,.72,.76),('R0',.50,.32,.82),('R1',.50,.86,.80),('T',0,.80,.84))}; s = bay(f'fender_{sd}', f, 11, 'panel', 'panel', ('A0','A1','A2','A3'), ('fender_'+sd,)); a = f'f{sd}_'; s.tris += [(a+'F0', a+'T', a+'F1'), (a+'T', a+'R0', a+'R1')]          # clear of the wheel
s = bay('hood', {f'hd_{v}{sd}': (x, y, .58*g) for v, x, y in (('F',-.70,.80),('R',.42,.95)) for sd, g in SIDE}, 16, 'panel', 'panel', ('A0','A1','A2','A3'), ('hood',)); s.quad('hd_FR','hd_FL','hd_RL','hd_RR')
for tok, x, dx, ks in (('bumper_front',-.93,.12,('A0','A1')),('bumper_rear',3.86,-.12,('B2','B3'))):
    b = {f"{'bf_' if x < 0 else 'br_'}{v}{sd}": (x+(dx if v != 'p' else 0), y, z*g) for v, y, z in (('o',.36,.72),('p',.44,.45),('i',.54,.60)) for sd, g in SIDE}; s = bay(tok, b, 14, 'light', 'light', ks); s.contact += list(b)
    section(f'{tok}.k_{tok}').body(tok, list(b)+[q for q in TUB if q[3:5] in ks]); section(f'{tok}.k_{tok}_x').body(tok+'_x', list(b)+[q for q in TUB if q[3:5] in ks]); section(f'{tok}.k_{tok}_s').body(tok+'_sport', list(b)+[q for q in TUB if q[3:5] in ks])

# ---------------------------------------------------------------- the four bodies: a cage each, for what you run into, for the eyes inside and the lamps at the back
def cockpit(s, low=0.):
    """low: how much deeper he sits"""
    fx, fz = lambda x: (x-.60)/(2.45-.60), lambda z: (z+.76)/1.52; at = lambda x, y, z: f'cb_F0R, cb_R0R, cb_F0L, {fx(x):.5f}, {fz(z):.5f}, {y-.30:.4f}'
    s.line('props', at(1.500+low*.6, .515-low, .36)+', 0, 0, 0, seat2_rigit.mesh')
    q = section(s.cond+'&dash&steering_wheel')
    for t in ('cloth','leather','bench'): section(f'{s.cond}&dash&steering_wheel.k_swheel_{t}').line('props', at(1.0, 1.0, 0)+f', 0, -90, 0, dashboard_k.mesh, {PFX}steering_wheel_{t}.mesh, 0.36, -0.155, -0.06, -420')
    for t in ('sport','wood'): section(f'{s.cond}&dash&steering_wheel.swheel_{t}').line('props', at(1.0, 1.0, 0)+f', 0, -90, 0, dashboard_k.mesh, pickup_swheel_{t}.mesh, 0.36, -0.155, -0.06, -420')
    import cabin_mods as CM, extras_at as EX; q = section(s.cond+'&dash&gauges'); w = 240
    for dy, link in CM.POD: q.line('props', at(EX.POD[0]+.0050, EX.POD[2], -EX.POD[1]-dy)+f", {w/2}, 0, 0, rigit_needle_small.mesh"); q.line('props', f'add_animation {-w}, 0, 0, source: dashboard, link: {link}, mode: x-rotation')
    import cluster_at as CL; q = section(s.cond+'&dash')                     # the cluster (cluster.py): its axes lean back, so what turns about x is tilted about z after that
    def hang(u, w, d, turn, mesh): x, y, z = CL.spot(u, w, d); q.line('props', at(x, z, -y)+f', {turn:g}, 0, {CL.TILT:g}, {PFX}{mesh}.mesh')
    def turn(by, link, axle='x'): q.line('props', f'add_animation {by:g}, 0, 0, source: dashboard, link: {link}, mode: {axle}-rotation')
    def move(u, w, d, link):                                              # an offset, in shares of the frame at() counts in
        a, b = CL.spot(0, 0, 0), CL.spot(u, w, d); q.line('props', f'add_animation {(b[0]-a[0])/(2.45-.60):.6f}, 0, 0, source: dashboard, link: {link}, mode: x-offset'); q.line('props', f'add_animation {b[2]-a[2]:.6f}, 0, 0, source: dashboard, link: {link}, mode: z-offset')
    for c, link in ((CL.TACH, 'engine_tacho8'), (CL.SPEED, 'engine_speed140')): hang(*c, .0015, CL.SWEEP/2, 'needle_big'); turn(-CL.SWEEP, link)
    hang(*CL.WATER, .0015, -90-CL.ARC, 'needle_small'); turn(2*CL.ARC, 'engine_water'); hang(*CL.FUEL, .0015, 90+CL.ARC, 'needle_small'); turn(-2*CL.ARC, 'engine_fuel')
    for i in range(6): hang(CL.LCD[0]+CL.LCD[2]/2-.0042-(5-i)*CL.DIG_STEP, CL.LCD[1], CL.OUT-CL.AP, 0, 'lcd_drum'); turn(36, f'odometer_lcd_{i}', 'z')
    for name, link, u, w in CL.LAMPS: hang(u, w, CL.OUT-CL.LAMP_D, 0, 'lamp_'+name); move(0, 0, CL.LAMP_D, link)
    q = section(s.cond+'&dash&trans.k_a4'); hang(0, CL.GTOP-CL.GSTEP, CL.OUT, 0, 'gear_mark'); move(0, -CL.GSTEP, 0, 'engine_auto_gear')          # PARK is -1, reverse 0
for b, q in BODY.items():
    x1, x2 = q['roof']; tail = q['tail']; C = {}
    for sd, g in SIDE:
        for k, x, y, z in (('F0',.60,.30,.76),('F1',.60,.90,.76),('M0',1.60,.30,.78),('M1',1.60,.92,.78),('R0',2.45,.30,.76),('R1',2.45,.95,.76),('E0',tail-.10,.36,.72),('E1',tail-.10,.94,.70),('TF',x1,1.33,.55),('TM',(x1+x2)/2,1.39,.56),('TR',x2,1.33,.52)): C[f'cb_{k}{sd}'] = (x, y, z*g)
    s = bay('cab.cab_kumo_'+b, C, q['kg'], 'body', 'mount', None)
    drop = [e for e in s.beams if e[0] in C and e[1] in C and math.dist(C[e[0]], C[e[1]]) > 2.15]; [s.beams.pop(e) for e in drop]
    for sd in 'RL':
        for a_, b_ in (('F','M'),('M','R')): s.quad(f'cb_{a_}0{sd}', f'cb_{b_}0{sd}', f'cb_{b_}1{sd}', f'cb_{a_}1{sd}')
        s.tris.append((f'cb_R1{sd}', f'cb_E0{sd}', f'cb_E1{sd}'))
        s.quad(f'cb_F1{sd}', f'cb_M1{sd}', f'cb_TM{sd}', f'cb_TF{sd}'); s.quad(f'cb_M1{sd}', f'cb_R1{sd}', f'cb_TR{sd}', f'cb_TM{sd}')
    for a_, b_ in (('TF','TM'),('TM','TR'),('F1','TF'),('R1','TR'),*((('R1','E1'),) if b != 'ute' else (('R0','R1'),)),('E0','E1'),('F0','F1')): s.quad(f'cb_{a_}R', f'cb_{a_}L', f'cb_{b_}L', f'cb_{b_}R')
    low = .050 if b == 'coupe' else 0.; s.line('cinecam', f'{1.46+low*.6:.3f}, {1.115-low*.8:.3f}, 0.36, cb_F0R, cb_F0L, cb_M0R, cb_M0L, cb_F1R, cb_F1L, cb_M1R, cb_M1L, 14000, 700'); cockpit(s, low)      # the coupe's roof is an inch and a half lower
    for sd, o in (('R','L'),('L','R')):
        for fy, t in ((.735,'b'),(.735,'t'),(.735,'r' if sd == 'R' else 'l'),(.735,'R')): z = .60 if t != 'R' else .40; lamp(s, 'flares', 'cb_E0'+sd, 'cb_E0'+o, 'cb_E1'+sd, sd == 'L', (.72-z)/1.44, (fy-.36)/.58, t)
    ALL = TUB+list(C); s.body(f'{b}_shell', ALL); s.body(f'{b}_headliner_cloth', [k for k in C if k[3] == 'T']+[f'cb_{a}1{sd}' for a in 'FMR' for sd in 'RL']); s.body(f'{b}_carpet_cloth', TUB+[f'cb_{a}0{sd}' for a in 'FMR' for sd in 'RL'])
    c = 'cab.cab_kumo_'+b; section(f'trunk&{c}').body(f'{b}_trunk', [f'cb_{a}{v}{sd}' for a in 'RE' for v in '01' for sd in 'RL']+[f'cb_TR{sd}' for sd in 'RL'])
    top = [k for k in C if k[3] == 'T']+[f'cb_{a}1{sd}' for a in 'FMR' for sd in 'RL']; lid = [f'cb_{a}{v}{sd}' for a in 'RE' for v in '01' for sd in 'RL']+[f'cb_TR{sd}' for sd in 'RL']
    section(f'skirts&{c}').body('skirts_'+b, TUB); section(f'roof&{c}').body('roof_rack_'+b, top); section(f'roof.k_roofbox&{c}').body('roof_box_'+b, top)
    if b in ('sedan', 'coupe'): [section(f'wing.k_wing_{q}&trunk&{c}').body(f'wing_{q}_{b}', lid) for q in ('lip', 'tall')]
    if b == 'wagon': section(f'wing&trunk&{c}').body('wing_roof', lid)
    if b == 'ute': section(f'topper&{c}').body('topper_ute', lid+top)
    for m in ('soft','quilt'): section(f'headliner.headliner_{m}&{c}').body(f'headliner_{m}_{b}', top)
    for sd in 'RL':
        side = [f'cb_{a}{v}{sd}' for a in 'FMR' for v in '01']+[f'cb_T{a}{sd}' for a in 'FMR']
        for row in 'FRQ':
            if row == 'R' and not q['four'] or row == 'Q' and not os.path.exists(os.path.join(OUT, f'{PFX}chrome_Q{sd}_{b}.mesh')): continue
            section(f'chrome&{c}'+(f'&door_{row}{sd}' if row != 'Q' else '')).body(f'chrome_{row}{sd}_{b}', side+([f'cb_{a}{v}{sd}' for a in 'E' for v in '01'] if row == 'Q' else []))
    for sd in 'RL':
        side = [f'cb_{a}{v}{sd}' for a in 'FMR' for v in '01']+[f'cb_T{a}{sd}' for a in 'FMR']
        for row in 'FR' if q['four'] else 'F': section(f'door_{row}{sd}&{c}').body(f'{b}_door_{row}{sd}', side)
        section(f'mirror_{sd}&door_F{sd}&{c}').body('mirror_'+sd, side)
        for t in ('cloth','leather','bench'):
            for row in 'FR' if b != 'ute' else 'F': section(f'panel_{row}{sd}.k_panel_{t}&{c}'+(f'&door_{row}{sd}' if row == 'F' or q['four'] else '')).body(f'{b}_panel_{row}{sd}_{t}', side)
CB = [f'cb_{a}{v}{sd}' for a in 'FMR' for v in '01' for sd in 'RL']+[q for q in TUB if q[3:5] in ('A2','A3','A4','A5')]
for p in ('dash','console','seat_FL','seat_FR','seat_rear'):
    for t in ('cloth','leather','bench'):
        k = 'k_bench' if t == 'bench' and p[:6] == 'seat_F' else f"k_{ {'dash': 'dash', 'console': 'console', 'seat_rear': 'rear'}.get(p, 'seat')}_{t}"
        if p != 'console' or t != 'bench': section(IS({'seat_FL': 'seat', 'seat_FR': 'seat_pass'}.get(p, p), k)).body(f'{p}_{t}', CB)
section('steering_column').body('column_cloth', CB)
section('console&!trans.k_m5&!trans.k_m6').body('selector_cloth', CB); section('dash&!trans.k_m5&!trans.k_m6').body('gears', CB)
for t in ('k_m5', 'k_m6'): section(f'console&trans.{t}').body('boot_cloth', CB)
for b in BODY:                                              # the lever of a manual goes where the gear is
    for t in ('k_m5', 'k_m6'):
        q = section(f'console&trans.{t}&cab.cab_kumo_{b}'); q.line('props', f'cb_F0R, cb_R0R, cb_F0L, {(1.095-.60)/1.85:.5f}, {.76/1.52:.5f}, {.480-.30:.4f}, 8, 0, -12, {PFX}lever_cloth.mesh'); q.line('props', 'add_animation 7, 0, 0, source: shifterman1, mode: x-rotation'); q.line('props', 'add_animation 24, 0, 0, source: shifterman2, mode: z-rotation')
for m in ('gauges','nav','cb','stickers'): section(f'{m}&dash').body(m, CB)
for m in ('wood','silver','black'): section(f'trim.trim_{m}&dash').body('trim_'+m, CB)
import wipers as WI                                         # they turn on their spindles as far as the engine says (Actor::ar_wipers): 102 degrees there, a bit less on this glass
for b in BODY:
    for sd, q in WI.data()[b].items():
        t = section(f'wipers&cab.cab_kumo_{b}'); x, y, z = q['at']; a = q['axis']; x, y, z = x+a[0]*.002, y+a[1]*.002, z+a[2]*.002; ry, rz = WI.turn(a)
        t.line('props', f"cb_F0R, cb_R0R, cb_F0L, {(x-.60)/1.85:.5f}, {(-y+.76)/1.52:.5f}, {z-.30:.4f}, {WI.FIRST}, {ry:.3f}, {rz:.3f}, {PFX}{'coupe_' if b == 'coupe' else ''}wiper_{sd}.mesh"); t.line('props', f'add_animation {WI.SWEEP/102:.4f}, 0, 0, source: dashboard, link: wipers, mode: x-rotation')
section('antenna&fender_R').body('antenna', FRONT+['cb_F1R','cb_F0R']); section('pa').body('pa_horn', FRONT)

# ---------------------------------------------------------------- weight, springs
need = collections.Counter()
for _, ch in PRESETS+[('', dict(body=b, engine=e[7:])) for b in BODY for e in KG]:
    n_, k = bt.tension(config(stock(**ch)))
    for q in n_: need[q] = max(need[q], k[q]*.25e-6/bt.LIMIT)
for s in SEC:
    for q, (x, y, z, m, o) in s.nodes.items():
        if need[q] > m: s.nodes[q] = (x, y, z, need[q], o)
nom, kg, cx = bt.weigh(config(stock())); un_f = sum(v[3] for k, v in nom.items() if k[:2] in ('hR','hL')); un_r = sum(v[3] for k, v in nom.items() if k[:3] in ('ax_',) and k[3] in 'RL'); front, rear = kg*(1-cx/WB)-un_f+25, kg*cx/WB-un_r+45
KF, KR = T_('KKF', 27000), T_('KKR', 24000)
for sd, g in SIDE:
    lf = math.dist(P[f'fr_ST{sd}'], (.005,.195,.655*g)); lr = math.dist(P[f'fr_RT{sd}'], (WB,R,IN_*g)); vf, vr = (.810-.195)/lf, (.850-R)/lr
    pf, pr = 1+front/2*9.81/vf*T_('KPF', .99)/(KF*lf), 1+rear/2*9.81/vr*T_('KPR', .96)/(KR*lr)
    section(f'coil_{sd}').line('shocks', f'h{sd}_BL, fr_ST{sd}, {KF}, {T_("KDF", 2300)}, 0.60, 0.60, {pf:.3f}, i'); section(f'rstrut_{sd}').line('shocks', f'ax_{sd}I, fr_RT{sd}, {KR}, {T_("KDR", 2000)}, 0.60, 0.60, {pr:.3f}, i')

# ---------------------------------------------------------------- engines. DOHC, so they breathe up top: other numbers than the truck's
A4, M5, M6 = '2.30, 0.0, 2.81, 1.55, 1.00, 0.70, -1.0', '3.17, 0.0, 3.54, 1.96, 1.26, 0.97, 0.76, -1.0', '3.17, 0.0, 3.54, 2.13, 1.52, 1.16, 0.91, 0.69, -1.0'
ENG = {'engine_214d&turbo': (bt.eng(1150, 4500, 372, 46, .24, 2000, 2.0, 5.4, 9.0, 420, (.38,.55,.82,.98,1.,.97,.91,.82,.66,.42,.12), 1, (1.0, .46, 1600)), 'k214t', 3.42, 3.42)}; ENG.update({
    'engine_224p&turbo': (bt.eng(1500, 6100, 286, 39, .15, 2450, 2.0, 3.9, 7.0, 400, (.38,.48,.60,.76,.91,.98,1.,1.,.99,.96,.91,.84,.70), 0, (.80, .36, 2500)), 'k224', 3.94, 4.10),
    'engine_256p&turbo': (bt.eng(1480, 6400, 334, 45, .17, 2450, 1.9, 4.7, 8.5, 380, (.38,.48,.60,.75,.90,.98,1.,1.,.99,.97,.93,.87,.77,.62), 0, (.58, .34, 1950)), 'k256', 3.62, 3.94),
    'engine_306p&turbo': (bt.eng(1420, 6200, 412, 51, .19, 2350, 1.9, 4.7, 9.0, 380, (.42,.53,.66,.81,.94,1.,1.,.99,.97,.93,.87,.79,.66), 0, (.62, .33, 1850)), 'k306', 3.42, 3.62)}); ENG.update(
    engine_224p = (bt.eng(1500, 6200, 197, 38, .14, 2300, 2.0, 3.9, 7.0, 400, (.50,.62,.74,.83,.90,.95,.98,1.,1.,.97,.91,.82,.70)), 'k224', 3.94, 4.10),
    engine_256p = (bt.eng(1480, 6500, 232, 44, .16, 2350, 1.9, 4.7, 8.5, 380, (.48,.60,.71,.81,.88,.93,.97,.99,1.,.99,.96,.90,.81,.68)), 'k256', 3.62, 3.94),
    engine_306p = (bt.eng(1420, 6300, 290, 50, .18, 2250, 1.9, 4.7, 9.0, 380, (.52,.65,.77,.86,.92,.97,1.,1.,.99,.96,.91,.83,.71)), 'k306', 3.42, 3.62),
    engine_214d = (bt.eng(1150, 4600, 214, 42, .22, 1900, 2.1, 5.0, 8.0, 420, (.50,.70,.88,.98,1.,.98,.93,.86,.76,.55,.20)  , 1), 'k214', 3.42, 3.42))
for e in ('214d', '224p', '256p', '306p'): ENG[f'engine_{e}&!turbo'] = ENG.pop('engine_'+e)
for k, l in __import__('json').load(open(os.path.join(HERE, 'spin.json'))).items():      # pulleys turn with the crank
    for q, x, y, z, r in l: t = section(IS('engine', 'engine_'+k)); t.line('props', f'en_FR, en_RR, en_FL, {(x+.15)/.28:.4f}, {(.40-y)/.37:.4f}, {z-.40:.4f}, 0, 0, 0, {PFX}spin_{q}.mesh'); t.line('props', f'add_animation {360*l[0][4]/r:.1f}, 0, 0, source: dashboard, link: engine_{"crank" if (x, z) == (l[0][1], l[0][3]) else "belt"}, mode: z-rotation')
for e, (q, snd, fa, fm) in ENG.items():
    line = f"{q['shift']}, {q['red']}, {q['Nm']:.1f}"; tail = f"{q['oil']}, {q['water']}, {q['die']}, {750 if not q['diesel'] else 820}, 0.12, 0.06, {q['drag']}, {q['diesel']}, 1450"
    for t, gears, final, opt in (('!trans.k_m5&!trans.k_m6', A4, fa, f"{q['J']}, a, {q['stall']}, {q['ratio']}, {tail}"), ('trans.k_m5', M5, fm, f"{q['J']+.02:.2f}, m, 0, 0, {tail}"), ('trans.k_m6', M6, fm, f"{q['J']+.02:.2f}, m, 0, 0, {tail}")): s = section(IS('engine', e)+f'&{t}'); s.line('engine', f'{line}, {final}, {gears}'); s.line('engoption', opt)
    s = section(IS('engine', e)); [s.line('torquecurve', f'{i*500}, {v:.2f}') for i, v in enumerate(q['curve'])]; s.line('soundsources', f'en_T, rigit/starter_{snd}'); s.line('soundsources', f'en_T, rigit/{snd}_turn'); s.line('soundsources', f"en_T, rigit/{snd.rstrip('t')}_{'clatter' if q['diesel'] else 'mech'}")
    if q['turbo']: t = section(IS('engine', e)+'&manifold'); t.line('engturbo', f"3, {q['turbo'][0]}, 1, {q['turbo'][1]}, {q['turbo'][2]}"); t.line('soundsources', 'en_T, rigit/k214t_whistle' if q['diesel'] else 'en_T, rigit/kt_whistle'); t.line('soundsources', 'en_T, rigit/blowoff') if not q['diesel'] else None
    if not q['diesel']: section(IS('engine', e)+f'&intake.intake_{e[7:11]}c').line('soundsources', 'en_T, rigit/blower')
    section(IS('engine', e)+f"&intake.intake_{e[7:11]}_s").line('soundsources', f'en_T, rigit/{snd}_in2')
    for v, w in (('_s', 'sport'), ('_d', 'dual'), ('_x', 'open')): section(IS('engine', e)+f'&exhaust.k_exhaust{v}&manifold').line('soundsources', f'ex_T, rigit/{snd}_{w}')      # instead of the plain one: two at a time sound like two engines
    for c, at, w in (('&exhaust.k_exhaust&manifold', 'ex_T', 'on'), ('&exhaust.k_exhaust&manifold', 'ex_T', 'off'), ('&intake', 'en_T', 'in'), ('&!exhaust', 'en_T', 'open'), ('&!exhaust', 'en_T', 'off'), ('&exhaust&!manifold', 'en_T', 'open'), ('&exhaust&!manifold', 'en_T', 'off')): section(IS('engine', e)+c).line('soundsources', f'{at}, rigit/{snd}_{w}')
section('!engine').line('engine', f'1500, 6000, 50.0, 3.94, {A4}')

def main():
    bt.PFX = PFX
    L = ['Morizaki Kumo','','fileformatversion 450','','globals','0, 0, pickup_hidden','','minimass','1','','guid 8c1f6a52-3d0e-4a7b-b1c4-5e92d7f0a364','fileinfo RH02UID, 146, 1','author chassis -1 Rig_It','author texture -1 Rig_It','',
         'brakes','2100, 4200','','AntiLockBrakes 3, 9, 25, mode: ON & NODASH & NOTOGGLE','disabledefaultsounds','','soundsources']+[f'fr_{q}, {w}' for q, w in (('A3Ru','rigit/key'),('A3Rd','rigit/tyres'),('A3Ru','rigit/wind'),('A3Rd','rigit/skid'),('A1Rd','rigit/crash'),('A1Ru','rigit/horn'),('A3Rd','rigit/shift'),('A3Rd','rigit/grind'),('A3Ru','tracks/default_creak'),('A3Ru','tracks/default_turn_signal'))]+['','cameras','fr_A3Rd, fr_A4Rd, fr_A3Ld','','managedmaterials','set_managedmaterials_options 1','pickup_palette flexmesh_standard pickup_palette.png - -','pickup_kpal flexmesh_standard pickup_kpal.png - -','pickup_belt flexmesh_standard pickup_belt.png - -','pickup_glass flexmesh_transparent pickup_glass.png - -','pickup_klens flexmesh_transparent pickup_klens.png - -','pickup_tire mesh_standard pickup_tire.png -','']
    for name, ch in PRESETS: L += [f'section -1 {name}={config(stock(**ch))}','end_section']
    for s in SEC: L += ['', f'section -1 {s.cond}']+bt.write(s)+['end_section']
    open(os.path.join(OUT, 'rigit_kumo.truck'), 'w').write('\n'.join(L+['','end','']))
    print(f'{len(SEC)} sections; {kg:.0f} kg without wheels, front {100*(1-cx/WB):.0f}%, springs {pf:.3f} {pr:.3f}'); have = set(os.listdir(OUT))
    for s in SEC:
        for m, *_ in s.flex: assert f'{PFX}{m}.mesh' in have, m
    for name, ch in PRESETS:
        cfg = config(stock(**ch)); N, m, x = bt.weigh(cfg); k = collections.Counter(); d = collections.Counter()
        for s in bt.chosen(cfg):
            for (a, b), g in s.beams.items():
                for q in (a, b): assert q in N, (name, s.cond, q); k[q] += G[g][0]; d[q] += G[g][1]
            if 'wheels' in s.raw:
                for q in s.raw['wheels'][0].split(', ')[4:6]: k[q] += 32*210000; d[q] += 32*70
            for m_, ns, *_ in s.flex:
                for q in ns: assert q in N, (name, s.cond, m_, q)
        w = sorted(((k[q]*.25e-6/N[q][3], d[q]*.5e-3/N[q][3], q) for q in N), key=lambda a: -a[0]-a[1])[:3]; print(f'  {name:14s} {len(N):3d} nodes {sum(len(s.beams) for s in bt.chosen(cfg)):4d} beams {m:5.0f} kg cg {x:.2f} stiffest', ', '.join(f'{q} {a:.2f}/{b:.2f}' for a, b, q in w))
if __name__ == '__main__': main()
