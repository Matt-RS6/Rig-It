#!/usr/bin/env python3
"""What work pays and what things cost, straight from the scripts. One table to look at before anybody turns a knob. Minutes: the drive at SPEED plus LOAD minutes for each stop."""
import os, re, statistics as st
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts')+'/'; rd = lambda f: open(S+f).read(); SPEED = 42.; LOAD = {'HAUL': 3.5, 'TOWN': 2.5, 'FRAGILE': 4., 'HEAVY': 4., 'TAXI': 1., 'TOW': 3., 'LIFT': 4., 'TRAILER': 3., 'BLAST': 3.5, 'CHEM': 3.5, 'BOUNTY': 4., 'REPO': 3., 'CLEAR': 4.}
J = rd('rigit_jobs.as'); PAY = float(re.search(r'const float PAY = ([\d.]+)f', J)[1]); P = [tuple(map(float, q)) for q in re.findall(r'vector3\(([-\d.]+)f?, ([-\d.]+)f?, ([-\d.]+)f?\)', re.search(r'DEPOT_PARK\s*=\s*\{(.*?)\}', ''.join(rd(f) for f in sorted(os.listdir(S)) if f.endswith('.as')), re.S)[1])]
def miles(level):                                        # how long a trip from an average depot is: the first of 40 draws that is near enough
    import random; r = random.Random(4); far = 6000+3000*level; o = []
    for _ in range(4000):
        a = r.choice(P)
        for t in range(40):
            b = r.choice(P)
            if b is a: continue
            km = ((a[0]-b[0])**2+(a[2]-b[2])**2)**.5*1.35/1000
            if km*1000 < far+t*500: break
        o.append(km)
    return o
T = {}
for src in (J, rd('rigit_law.as')):
    for m in re.finditer(r'type == J_(\w+)\)\s*\{([^{}]*?j\.pay = ([^;]+);)', src): T.setdefault(m[1], (m[2], m[3]))
print('%-9s %8s %8s %8s %9s   %s' % ('job', 'miles', 'pay', 'minutes', '$ an hour', '(reputation 1, and 5)'))
all_ = []
for k, (body, pay) in T.items():
    row = []
    for lev in (0, 4):
        c = re.search(r'j\.count = (\d+)(?: \+ int\(game\.rangeRandom\(0(?:\.f)?, ([\d.]+)f?\)\))?', body); n = (int(c[1])+(float(c[2] or 0)//1)/2) if c else 1; D = miles(lev) if k != 'TOWN' else [2.2, 3., 4.1]
        km = st.mean(D); v = eval(re.sub(r'(\d)f\b', r'\1', pay).replace('j.km', str(km)).replace('j.count', str(n)).replace('level(4)', str(lev)))*(PAY*(1+.12*lev) if k not in ('BOUNTY', 'REPO', 'CLEAR') or True else 1); mi = km/1.609; mins = mi/SPEED*60+LOAD.get(k, 3); row.append((mi, v, mins, v/mins*60))
    print('%-9s %8.1f %8.0f %8.1f %9.0f   %6.1f mi $%.0f, $%.0f an hour' % (k, *row[0], row[1][0], row[1][1], row[1][3])); all_.append(row[0][3])
H = st.median(all_); print('\nthe middle job brings $%.0f an hour of play. For that:' % H)
def show(t, v): print('  %-34s $%-7.0f %5.1f hours' % (t, v, v/H))
d = rd('rigit_parts_data.as'); price = [int(v) for v in re.search(r'KD_PRICE = \{([^}]*)\}', d)[1].split(',')]; title = re.findall(r'"([^"]*)"', re.search(r'KD_TITLE = \{(.*?)\};', d, re.S)[1])
for t, v in sorted(zip(title, price), key=lambda q: -q[1])[:8]: show(t, v)
show('an average part', st.mean(price)); show('all wear parts below $150, average', st.mean([v for v in price if v < 150]))
for r, t in ((130, 'a week of rent in the country'), (210, 'a week of rent in the city')): show(t, r*.8)
show('that apartment, bought', 210*.8*52); show('a house, bought', 130*.8*2.1*52); show('a ticket, 15 over', 75+6*15); show('a ticket after a chase', 250+400)
