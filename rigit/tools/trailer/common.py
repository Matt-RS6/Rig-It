"""What all trailers behind the hitch ball share: the chassis (physics), the modelling tools of the truck, and how the files are written.

File coordinates, like the truck's: x to the back, y up, z to the left. x = 0 is the coupler, y = 0 the ground. In the modelling (Blender) it is x back, y right, z up.
Every trailer has these nodes, the scripts and the engine count on them:
  tl_C                coupler, takes the ball of any vehicle ('fr_HT', lock group 8) with hook group -8
  tl_r0R .. tl_r5L    the two rails, six cross-sections. tl_r0 is always at (1.50, .48, -+.45): every place on a trailer is reckoned from there (rigitSpot, haulFrame)
  tl_e0R .. tl_e5L    the edges of the deck, tl_e0 in front
  tl_jF               foot of the jack at the tongue
  tx_{a}{sd}I / O     axle ends, a = 0, 1 from the front. Wheels are numbered front right, front left, back right, back left
Commands: 1 jack up, 2 jack down. 3 and 4 are for what opens at the back (up / shut, down / open)
"""
import os, sys, math, collections, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'truck'))
import build_truck as BT
from build_truck import Section, lamp, G, SIDE, RAYS, WHEEL_K, WHEEL_D
OUT = os.path.join(HERE, '..', '..', 'content', 'trailers'); PFX = 'trailer_'
R0 = (1.50, .48, .45)                                      # tl_r0, see above
TIRE, RIM = .36, .215
# A frame this flat twists like a board: beams that are damped more than the truck's, a cross in the deck (see chassis), and tires that don't bounce on
G['chord'] = (1.0e7, 3000, 2.2e5, 2.5e6); G['frame'] = (3.6e6, 2500, 1.6e5, 1.8e6); G['wheel'] = (7.0e5, 100, 1.5e6, 4.0e6); WHEEL_D = 150

def chassis(length, half, deck, axles, rail=.45, kg=(24, 20), coupler=.50, springs=80000, damp=7000):
    """length of the deck, half its width, height of its top, x of the axles. Wheels stand outside of the deck. Returns the section and the places of its nodes"""
    s = Section(''); P = {}; X = [R0[0]+length*i/5 for i in range(6)]
    for i, x in enumerate(X):
        for sd, g in SIDE: P[f'tl_r{i}{sd}'] = (x, R0[1], rail*g); P[f'tl_e{i}{sd}'] = (x, deck, half*g)
    P['tl_C'] = (0, coupler, 0); P['tl_q'] = (R0[0], deck, 0)
    for sd, g in SIDE: P['tl_a'+sd] = (.55, .48, .17*g)
    for a, x in enumerate(axles):
        for sd, g in SIDE: P[f'tl_s{a}{sd}'] = (x, deck+.28, (half-.06)*g)
    for k, p in P.items(): s.node(k, *p, {'r': kg[0], 'e': kg[1], 'C': 30, 'q': 14, 'a': 20, 's': 22}[k[3]], 'hc' if k[3] == 'C' else 'c' if k[3] in 'ra' else '')
    N = list(P)
    for i, a in enumerate(N):
        for b in N[i+1:]:
            d = math.dist(P[a], P[b]); tongue = set('Ca') & {a[3], b[3]}
            if (d <= 1.55 and not (tongue and 's' in (a[3], b[3]))) or (tongue and d <= 1.95) or (a[3] == b[3] and a[3] in 're' and d <= 2*half+.02) : s.beam(a, b, 'mount' if 's' in (a[3], b[3]) else 'chord' if a[3] == b[3] == 'r' and a[5] == b[5] else 'frame')
    for i in range(5): s.beam(f'tl_e{i}R', f'tl_e{i+1}L', 'frame'); s.beam(f'tl_e{i}L', f'tl_e{i+1}R', 'frame')
    wheels(s, P, axles, half, springs, damp, deck)
    # the jack swings up behind itself, like the legs of the gooseneck
    s.node('tl_jF', .55, .02, 0, 16); s.contact.append('tl_jF'); s.beam('tl_jF', 'tl_aR', 'susp'); s.beam('tl_jF', 'tl_aL', 'susp')
    s.line('commands2', 'tl_q, tl_jF, 0.24, 0.24, 0.52, 1.04, 1, 2, n, Jack')
    s.line('hooks', 'tl_C, hookrange 0.7, speedcoef 0.4, maxforce 900000, hookgroup -8, lockgroup 8, shortlimit 0.004, norope')
    for i in range(5): s.quad(f'tl_e{i}R', f'tl_e{i}L', f'tl_e{i+1}L', f'tl_e{i+1}R')
    s.body('jack', ['tl_jF', 'tl_aR', 'tl_aL'])
    return s, P

def wheels(s, P, axles, half, springs, damp, deck):
    for a, x in enumerate(axles):
        A = {}
        for sd, g in SIDE: A[f'tx_{a}{sd}I'] = (x, TIRE, (half+.05)*g); A[f'tx_{a}{sd}O'] = (x, TIRE, (half+.28)*g); A[f'tx_{a}{sd}P'] = (x-.38, .44, .62*g)
        A[f'tx_{a}T'] = (x, .56, 0)
        for k, p in A.items(): s.node(k, *p, 16 if k[-1] in 'IO' else 11, 'c' if k[-1] in 'TP' else '')
        s.mesh(A, 'susp')
        near = sorted(range(6), key=lambda i: abs(P[f'tl_r{i}R'][0]-(x-.38)))[0]
        for sd in 'RL':
            for w in ('r', 'e'): s.beam(f'tx_{a}{sd}P', f'tl_{w}{near}{sd}', 'susp')
            s.beam(f'tx_{a}{sd}P', f'tl_r{near}{"L" if sd == "R" else "R"}', 'susp')
            for n in (near-1, near+1):                     # fore and aft: without these the axle steers by itself when the arm hangs right under a cross-section
                if 0 <= n < 6: s.beam(f'tx_{a}{sd}P', f'tl_r{n}{sd}', 'susp')
            s.line('shocks', f'tx_{a}{sd}I, tl_s{a}{sd}, {springs}, {damp}, 0.24, 0.16, 1.03, i')
            o = (f'tx_{a}{sd}O, tx_{a}{sd}I', 'r') if sd == 'R' else (f'tx_{a}{sd}I, tx_{a}{sd}O', 'l')
            s.line('wheels', f'{TIRE:.3f}, {RIM:.3f}, 0.205, {RAYS}, {o[0]}, 9999, 1, 0, tl_r{near}{sd}, 24, {WHEEL_K}, {WHEEL_D}, {o[1]}, {PFX}rim.mesh, {PFX}tire')
    s.grip = 1.5

def lights(s, a, b, up, fx, fy):
    """tail, brake and turn lights at the back, on the corner nodes: a right, b left, up what stands above them"""
    for sd, o in (('R', 'L'), ('L', 'R')):
        c, d = (a, b) if sd == 'R' else (b, a)
        for t in ('b', 't', 'r' if sd == 'R' else 'l', 'R'): lamp(s, 'flares', c, d, up+sd, sd == 'L', fx, fy, t)

def save(name, title, s, guid, brakes, ref=None):
    BT.PFX = PFX; BT.FLEXREF = ref or ('tl_r0R, tl_r1R, tl_r0L', R0[0], s.nodes['tl_r1R'][0]-R0[0], R0[1])
    L = [title,'','fileformatversion 450','','globals',f'0, 0, {PFX}hidden','','minimass','1','',f'guid {guid}','fileinfo RITRL2, 151, 1','author chassis -1 Rig_It','','brakes',f'{brakes}','','AntiLockBrakes 3, 9, 25, mode: ON & NODASH & NOTOGGLE','',
         'cameras','tl_r0R, tl_r1R, tl_r0L','','managedmaterials','set_managedmaterials_options 1','pickup_palette flexmesh_standard pickup_palette.png - -',f'{PFX}tire mesh_standard {PFX}tire.png -','']
    T = BT.write(s); n = len(s.nodes)+1; own = getattr(s, 'ties', None)
    if own: q = [l for l in T[1:n] if l.split(',')[0] in own[1]]; T = T[:1]+[l for l in T[1:n] if l not in q]+[own[0]]+q+T[n:]      # a hook gets its stiffness and strength from the defaults its node is written with: (defaults, nodes), car.py
    open(os.path.join(OUT, name+'.truck'), 'w').write('\n'.join(L+T+['','end','']))
    k = collections.Counter(); d = collections.Counter()
    for (a, b), g in s.beams.items():
        for q in (a, b): k[q] += G[g][0]; d[q] += G[g][1]
    w = sorted(((k[q]*.25e-6/s.nodes[q][3], d[q]*.5e-3/s.nodes[q][3], q) for q in s.nodes), reverse=True)[:4]; m = sum(v[3] for v in s.nodes.values())+24*len(s.raw['wheels'])
    print(f'{name} {len(s.nodes)} nodes {len(s.beams)} beams {m:.0f} kg  stiffest (must stay well below 4 / 2)', ', '.join(f'{q} {a:.2f}/{b:.2f}' for a, b, q in w)); return m
