"""Run after export_pickup.py: adds a load floor to the bed at the height you see (0.70 m), so cargo rests on it."""
import os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content', 'pickup', 'rigit_pickup.truck')
L = open(P).read().split('\n')
if '; bed load floor' in L: raise SystemExit('already patched')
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
