"""Every street has a name.   python3 names.py   (after finish5.py; reads roads5.pkl)   ->  names.pkl: one name per road piece, and which pieces are one street
Pieces that go on straight into each other are one street, also over the gap a park or a river leaves. Ashburn: avenues run north and south and have names,
streets run east and west and are numbered from the north, except the big ones; what runs at an angle is a road of its own. Other towns: Main Street, trees, people."""
import pickle, collections, hashlib, math, numpy as np
from common import *
from scipy.spatial import cKDTree as KD
R = pickle.load(open('roads5.pkl', 'rb')); unit = lambda v: v/(np.linalg.norm(v)+1e-9); par = list(range(len(R)))
def root(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
length = lambda r: float(np.linalg.norm(np.diff(r['xz'], axis=0), axis=1).sum())
named = [k for k, r in enumerate(R) if r['cls'] in ('street', 'arterial') and r['name'] not in ('SR-1', 'CR-15', 'Capitol Circle')]
def out(k, e):                                          # the end of a piece and the way out of it, over the last 40 m
    p = R[k]['xz'] if e else R[k]['xz'][::-1]; q = p[-1]; i = len(p)-2
    while i > 0 and np.linalg.norm(p[i]-q) < 40: i -= 1
    return q, unit(q-p[i])
E_ = [(k, e, *out(k, e)) for k in named for e in (0, 1)]; P = np.array([q[2] for q in E_]); T = KD(P); best = {}
for gap, bend, side in ((14., .90, 14.), (420., .985, 16.)):    # what touches first; then across a gap, if it lies dead ahead
    cand = []
    for i, (k, e, p, d) in enumerate(E_):
        if i in best: continue
        for j in T.query_ball_point(p, gap):
            k2, e2, p2, d2 = E_[j]
            if j in best or root(k2) == root(k) or R[k2]['town'] != R[k]['town'] or -(d@d2) < bend: continue
            v = p2-p; a = v@d
            if gap > 100 and (a < 0 or abs(v@np.array([-d[1], d[0]])) > side): continue
            cand.append((np.linalg.norm(v)-60*(-(d@d2)), i, j))
    for _, i, j in sorted(cand):
        if i in best or j in best or root(E_[i][0]) == root(E_[j][0]): continue
        best[i] = j; best[j] = i; par[root(E_[i][0])] = root(E_[j][0])
G = collections.defaultdict(list)
for k in named: G[root(k)].append(k)
SUR = 'Miller Baker Fletcher Cooper Hanson Olson Weaver Porter Sawyer Tanner Mason Harper Collier Fisher Parker Turner Walker Hooper Carver Potter Gardner Shepherd Thatcher Wheeler Barker Chandler Draper Farrow Granger Hayward Kessler Larkin Mercer Nolan Osborn Pruitt Quimby Rawlins Stroud Talbot Underhill Varner Whitlock Yates Abbott Brandt Crane Dalton Ellison Foley Garrity Holcomb Ingram Jarvis Keating Lockhart Marsh Norwood Overton Pickett Ramsey Sinclair Tillman Upton Vance Winslow Ashby Bristow Colby Dunning Everett Faulkner Gibbons Hathaway'.split()
TREE = 'Oak Maple Elm Pine Cedar Birch Walnut Chestnut Willow Spruce Hickory Sycamore Poplar Linden Ash Beech Cherry Dogwood Hawthorn Juniper Laurel Locust Magnolia Mulberry Aspen Alder Cypress Hazel Holly Ivy'.split()
CIVIC = 'Washington Jefferson Lincoln Franklin Madison Monroe Jackson Adams Harrison Grant Hamilton Church School Market Water Mill Park Bridge River Court Union Liberty Front Spring High Pearl Canal Depot Railroad College'.split()
LAND = 'Meadow Ridge Valley Prospect Highland Orchard Summit Brook Glen Forest Sunset Clover Fern Heather Lark Quail Robin Heron Falcon Fox Deer Otter Beaver Pebble Stone Creek Willowbrook Hillcrest Lakeview Foxglove Primrose Bluebell Briar Thistle Sage Juniper Hollow Bayberry Cobble Copper Shady Whisper Wren Finch Sparrow Partridge Timber Trail Wagon Mustang Lantern'.split()
AVE = 'Archer Ashby Barrow Bellamy Birchwood Blackstone Burnham Calumet Campbell Carver Clifton Colfax Compton Crandall Cullen Damen Dearborn Delancey Dorset Drake Eberhart Edison Ellis Emerald Everett Fairfield Farrell Fielding Garfield Gilmore Greenwood Halloran Halsey Hamlin Harbor Hartley Hawley Hollis Homer Hudson Ingalls Irving Jasper Justine Kedron Kendall Kenmore Kimball Kingsley Lafayette Langley Latrobe Lawndale Leland Lockwood Loomis Lowell Luella Marlowe Marshall Mayfield Merrill Merrin Michigan Millard Mohawk Morgan Mozart Nashua Natoma Newland Oakley Orleans Osage Paxton Paulina Peoria Phillips Prairie Princeton Quincy Racine Ravenswood Ridgeway Rockwell Sangamon Sawyer Shields Spaulding Springfield Stewart Talman Throop Torrence Tripp Troy Union Vernon Vincennes Wabash Wallace Warren Washtenaw Wentworth Whipple Wolcott Woodlawn Yale Yates Ada Aberdeen Albany Ambrose Bishop Bristol Canal Carlisle Clinton Coles Dayton Elston Exeter Fulton Graham Hastings Howe'.split()
BIG = 'Harbor Lake Calder State Capitol Front Commerce Exchange Foundry Grand Central Bayfront Riverside Northgate Southgate Meridian Island Merchant Union Kensington Steel Liberty Pacific'.split()
DIAG = ['Old Portage Road', 'Millbrook Road', 'Archer Road', 'Clybourne Road', 'Stockyard Road', 'Lincoln Road', 'Ferry Road', 'Quarry Road', 'Tollgate Road', 'Beacon Road', 'Hillside Road', 'Plank Road', 'Rand Road', 'Ogden Road', 'Drover Road', 'Wagner Road']
h = lambda s: int(hashlib.md5(s.encode()).hexdigest()[:8], 16)
def nth(n): return '%d%s' % (n, 'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))
def deal(words, seed, n, tails=('',)):                  # n different ones, in an order of its own for every town
    r = np.random.default_rng(h(seed)); a = [words[i] for i in r.permutation(len(words))]; o = []; t = 0
    while len(o) < n: o += [w+' '+tails[t % len(tails)] for w in a]; t += 1; assert t < 60
    return o[:n]
class C: pass
S = []
for q, ks in G.items():
    c = C(); c.ks = ks; X = np.vstack([R[k]['xz'] for k in ks]); c.len = sum(length(R[k]) for k in ks); c.town = R[ks[0]]['town']; c.art = any(R[k]['cls'] == 'arterial' for k in ks); c.m = X.mean(0); c.farm = 'farm' in R[ks[0]]['name']; c.sub = 'suburb' in R[ks[0]]['name']
    d = X-c.m; w, v = np.linalg.eigh(d.T@d); u = v[:, 1]; c.ang = math.degrees(math.atan2(abs(u[1]), abs(u[0]))); c.ew = c.ang < 45; c.bend = math.sqrt(max(w[0], 0)/max(w[1], 1e-9)); S.append(c)                                        # 0 = east and west
for town in sorted({c.town for c in S}):
    L = [c for c in S if c.town == town]; F = [c for c in L if c.farm]
    for c, n in zip(sorted(F, key=lambda c: -c.len), deal(SUR, 'farm'+town, len(F), ('Road', 'Farm Road', 'Lane'))): c.name = n
    L = [c for c in L if not c.farm]
    if town == 'Ashburn':
        D = [c for c in L if 14 < c.ang < 76 and c.len > 700 and c.bend < .2]; [setattr(c, 'name', n) for c, n in zip(sorted(D, key=lambda c: -c.len), deal([d.rsplit(' ', 1)[0] for d in DIAG], 'diag', len(D), ('Road', 'Way', 'Drive')))]; L = [c for c in L if c not in D]
        A = [c for c in L if c.art]; [setattr(c, 'name', n) for c, n in zip(sorted(A, key=lambda c: -c.len), deal(BIG, 'big', len(A), ('Boulevard', 'Parkway', 'Avenue', 'Drive', 'Place')))]; L = [c for c in L if not c.art]
        rows = []                                       # one number for everything on one line across the city
        for c in sorted((c for c in L if c.ew and not c.sub), key=lambda c: c.m[1]):
            if rows and c.m[1]-rows[-1][-1].m[1] < 45 and all(abs(c.m[1]-o.m[1]) < 60 for o in rows[-1]): rows[-1].append(c)
            else: rows.append([c])
        for i, row in enumerate(rows): [setattr(c, 'name', nth(i+1)+' Street') for c in row]
        N = sorted((c for c in L if not c.ew and not c.sub), key=lambda c: c.m[0]); cols = []
        for c in N:
            if cols and c.m[0]-cols[-1][-1].m[0] < 45 and all(abs(c.m[0]-o.m[0]) < 60 for o in cols[-1]): cols[-1].append(c)
            else: cols.append([c])
        for row, n in zip(cols, deal(AVE, 'ave', len(cols), ('Avenue', 'Place', 'Court'))): [setattr(c, 'name', n) for c in row]
        U = [c for c in L if c.sub]; [setattr(c, 'name', n) for c, n in zip(U, deal(LAND+TREE, 'sub'+town, len(U), ('Lane', 'Drive', 'Court', 'Way', 'Terrace')))]
        print('Ashburn: %d numbered streets, %d avenues, %d big ones, %d at an angle, %d in the suburbs' % (len(rows), len(cols), len(A), len(D), len(U)))
    else:
        A = sorted((c for c in L if c.art), key=lambda c: -c.len); B = sorted((c for c in L if not c.art), key=lambda c: -c.len); names = ['Main Street']+deal(CIVIC, 'art'+town, max(0, len(A)-1), ('Street', 'Avenue')); [setattr(c, 'name', n) for c, n in zip(A, names)]
        used = {n.rsplit(' ', 1)[0] for n in names}; r = h(town) % 3; Z = [c for c in B if c.sub]; Y = [c for c in B if not c.sub]
        if r == 0 and len(Y) > 12:                      # some towns count their avenues
            K = sorted((c for c in Y if not c.ew), key=lambda c: c.m[0]); [setattr(c, 'name', nth(i+1)+' Avenue') for i, c in enumerate(K)]; Y = [c for c in Y if c.ew]
        [setattr(c, 'name', n) for c, n in zip(Y, deal([w for w in TREE+SUR if w not in used], 'str'+town, len(Y), ('Street', 'Avenue')))]; [setattr(c, 'name', n) for c, n in zip(Z, deal([w for w in LAND if w not in used], 'sub'+town, len(Z), ('Lane', 'Drive', 'Court', 'Way', 'Circle')))]
NAME = [''] * len(R); ONE = [-1]*len(R)
for i, c in enumerate(S):
    for k in c.ks: NAME[k] = c.name; ONE[k] = i
for k, r in enumerate(R):
    n = r['name']
    if n == 'SR-1': NAME[k] = 'Ocean Drive' if r['town'] == 'Ashburn' else 'The Calder Coastal'
    elif n == 'CR-15': NAME[k] = 'Sixteenth Mile Road' if False else 'State Route 16'
    elif n == 'Capitol Circle': NAME[k] = n
    elif r['cls'] == 'state': NAME[k] = {'S': 'State Route ', 'C': 'County Road ', 'F': 'Forest Road '}[n[0]]+str(number(n)) if n[:3] in ('SR-', 'CR-', 'FR-') else n
SHORT = {'Street': 'St', 'Avenue': 'Ave', 'Boulevard': 'Blvd', 'Road': 'Rd', 'Lane': 'Ln', 'Drive': 'Dr', 'Court': 'Ct', 'Place': 'Pl', 'Parkway': 'Pkwy', 'Terrace': 'Ter', 'Circle': 'Cir'}
short = lambda n: ' '.join(n.split()[:-1]+[SHORT.get(n.split()[-1], n.split()[-1])]) if n else n
if __name__ == '__main__':
    miss = [k for k, r in enumerate(R) if not NAME[k] and r['cls'] not in ('interstate', 'ramp')]; print(len(S), 'streets out of', len(named), 'pieces;', len(set(NAME)), 'names; without one:', [(R[k]['name'], R[k]['cls']) for k in miss][:5])
    dup = collections.Counter((c.town, c.name) for c in S); print('same name twice in a town, not on one line:', [(k, n) for k, n in dup.items() if n > 1 and k[0] != 'Ashburn'][:8])
    pickle.dump(dict(name=NAME, one=ONE, short=[short(n) for n in NAME]), open('names.pkl', 'wb'))
