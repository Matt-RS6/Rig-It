"""Run after export_pickup.py: adds a load floor to the bed at the height you see (0.70 m), so cargo rests on it."""
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content', 'pickup', 'rigit_pickup.truck')
L = open(P).read().split('\n')
import re
if '; bed load floor' not in L:
    i = L.index('nodes')+1; N = []
    while L[i].strip(): N.append([float(x) for x in L[i].split(',')[1:4]]); i += 1
    n0 = len(N); new = [(x, .70, z) for x in (2.18, 3.28, 4.36) for z in (-.76, .76)]
    L[i:i] = [f'{n0+k}, {x:.3f}, {y:.3f}, {z:.3f}, n' for k, (x, y, z) in enumerate(new)]
    b = L.index('beams')+1
    while L[b].strip(): b += 1
    B = ['set_beam_defaults 1600000, 1200, 500000, 2400000, 0.05']
    for k, p in enumerate(new):
        near = sorted(range(16, 48), key=lambda j: sum((a-c)**2 for a, c in zip(N[j], p)))[:10]
        B += [f'{n0+k}, {j}, i' for j in near] + [f'{n0+k}, {n0+m}, i' for m in range(k+1, 6) if abs(new[m][0]-p[0]) < 1.2]
    L[b:b] = B
    for t in ('16,19,43, c', '16,43,40, c'):
        if t in L: L.remove(t)
    c = L.index('cab')+1; a = [n0+k for k in range(6)]
    L[c:c] = ['; bed load floor'] + [f'{x},{y},{z}, c' for x, y, z in ((a[0],a[1],a[3]), (a[0],a[3],a[2]), (a[2],a[3],a[5]), (a[2],a[5],a[4]))]
    t = L.index('texcoords')+1; L[t:t] = [f'{x}, 0, 0' for x in a]
    open(P, 'w').write('\n'.join(L)); print('bed floor: nodes', a)

# ---- front suspension: with the short upper arm the hub flipped to a second position whenever a wheel dropped ----
# (landing, a kerb, the lift). Longer upper arm mounted further in, less droop, and arm mounts that don't bend.
s = open(P).read()
if '; arm mounts' not in s:
    for n, z in ((57, -1), (58, -1), (72, 1), (73, 1)):
        s, c = re.subn(rf'(?m)^{n}, (-?[\d.]+), 0\.600, (-?)0\.460, n$', lambda m: f'{n}, {m[1]}, 0.580, {m[2]}0.360, n', s); assert c == 1, n
    for a, b in (('61,59, 68000, 5400, 0.26, 0.16, 1.18', '61,59, 92000, 6200, 0.24, 0.01, 1.13'), ('76,74, 68000, 5400, 0.26, 0.16, 1.18', '76,74, 92000, 6200, 0.24, 0.01, 1.13')):
        assert a in s; s = s.replace(a, b)
    L = s.split('\n'); i = L.index('beams')+1; keep, arms = [], []
    mount = set(range(55, 61)) | set(range(70, 76)); j = i; cur = ''
    while L[j].strip():
        m = re.match(r'(\d+), (\d+), i', L[j])
        if L[j].startswith('set_beam'): cur = L[j]
        if m and {int(m[1]), int(m[2])} & mount and not cur.startswith('set_beam_defaults 5000000'): arms.append(L[j])
        else: keep.append(L[j])
        j += 1
    L[i:j] = keep + ['; arm mounts', 'set_beam_defaults 4000000, 1800, 600000, 4000000, 0.02'] + arms
    open(P, 'w').write('\n'.join(L)); print('front suspension:', len(arms), 'mount beams')
s = open(P).read()
if '; rear tyres' not in s:
    # smoother tyres (16 segments), more grip behind than in front so full throttle can't spin it,
    # and the tie rod's inner end in line with the arm pivots (no steering by itself over bumps)
    for a, b in (('0.390, 0.228, 0.24, 12,', '0.390, 0.228, 0.24, 16,'), ('set_node_defaults -1, 1.7, -1, -1', 'set_node_defaults -1, 1.6, -1, -1'),
                 ('60, 0.170, 0.455, -0.406, n', '60, 0.170, 0.455, -0.371, n'), ('75, 0.170, 0.455, 0.406, n', '75, 0.170, 0.455, 0.371, n')):
        assert a in s, a; s = s.replace(a, b)
    L = s.split('\n'); i = L.index('meshwheels2'); L[i+3:i+3] = ['; rear tyres', 'set_node_defaults -1, 2.2, -1, -1']
    open(P, 'w').write('\n'.join(L)); print('tyres done')
