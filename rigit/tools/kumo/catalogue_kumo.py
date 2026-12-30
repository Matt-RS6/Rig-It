"""Every place on a Kumo a part can go, and every part made for it. The truck's list (../truck/catalogue.py) is the model: slots both have
keep their id, but what blocks what is the Kumo's own. Used by build_kumo.py, export_items.py and through them by the scripts."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'truck'))
from catalogue import SLOTS as TRUCK_SLOTS, CORNERS, FLUIDS, HOOD
BODIES = ('sedan', 'coupe', 'wagon', 'ute'); TRIMS = ('cloth', 'leather', 'bench'); ENGINES = {'224p': '224P 2.2 four-cylinder', '256p': '256P 2.5 V6', '306p': '306P 3.0 V6', '214d': '214D 2.1 diesel four'}
SLOTS = []
def slot(id, title, group, off='', on='', reach='', ride='', use='', opt=False): SLOTS.append(dict(id=id, title=title, group=group, off=off.split(), on=on.split(), reach=reach, ride=ride, use=use, opt=opt))
slot('cab', 'Body', 'Cab', use='The car itself. It has a number stamped in it and never comes off.')
slot('seat', 'Driver seat', 'Cab', '', 'cab'); slot('seat_pass', 'Passenger seat', 'Cab', '', 'cab', opt=True); slot('seat_rear', 'Rear seat', 'Cab', '', 'cab', opt=True)
slot('dash', 'Dashboard', 'Cab', 'steering_wheel console', 'cab', use='Gauges, radio, heater controls. The steering wheel and the console come out first.')
slot('steering_column', 'Steering column', 'Cab', 'steering_wheel', 'cab', use='Between the wheel and the rack.'); slot('steering_wheel', 'Steering wheel', 'Cab', '', 'steering_column')
slot('console', 'Center console', 'Cab', '', 'cab', opt=True)
for c, n in (('FL','Left'),('FR','Right'),('RL','Rear left'),('RR','Rear right')): slot('door_'+c, n+' door', 'Body', '', 'cab')
for c, n in (('FL','Left'),('FR','Right'),('RL','Rear left'),('RR','Rear right')): slot('panel_'+c, n+' door panel', 'Cab', '', 'cab')
for s, n in (('L','Left'),('R','Right')): slot('mirror_'+s, n+' mirror', 'Body', '', 'cab')
slot('hood', 'Hood', 'Body'); slot('trunk', 'Trunk lid', 'Body', '', 'cab')
slot('bumper_front', 'Front bumper', 'Body'); slot('bumper_rear', 'Rear bumper', 'Body')
slot('nose', 'Grille and headlights', 'Body', 'hood? bumper_front'); slot('fender_L', 'Left fender', 'Body', 'bumper_front'); slot('fender_R', 'Right fender', 'Body', 'bumper_front')
slot('engine', 'Engine', 'Engines', 'hood? oil coolant starter exhaust', use='Makes the power. It lies across the car.')
slot('head', 'Cylinder head', 'Engines', 'hood? coolant intake manifold', 'engine', ride='engine', use='Two camshafts, four valves for every cylinder.')
slot('intake', 'Intake manifold', 'Engines', 'hood?', 'head', ride='engine', use='Feeds the cylinders. Injectors and fuel rail are on it.')
slot('manifold', 'Exhaust manifold', 'Engines', 'hood? exhaust', 'head', ride='engine', use='Takes the fumes from the cylinders to the exhaust.')
slot('starter', 'Starter motor', 'Engines', '', 'engine trans', 'up', use='Turns the engine over until it catches.')
slot('radiator', 'Radiator', 'Engine bay', 'hood? coolant', use="Gets rid of the engine's heat. Two electric fans."); slot('battery', 'Battery', 'Engine bay', 'hood?', use='Turns the starter and feeds the lights.')
slot('exhaust', 'Exhaust', 'Engine bay', '', 'manifold', 'up', use='Takes the fumes to the tail and keeps the noise down.'); slot('fuel_tank', 'Fuel tank', 'Engine bay', '', '', 'up', use='Holds 18 gallons. What is in it comes along.')
slot('trans', 'Transmission', 'Drivetrain', 'fluid starter cv_L cv_R', '', 'up', use='Gearbox and differential in one housing.')
slot('rack', 'Steering rack', 'Suspension', '', '', 'up', use='Turns the front wheels. The tie rods are on it.')
for s, n in (('L','left'),('R','right')):
    slot('cv_'+s, 'Axle shaft, '+n, 'Drivetrain', f'wheel_F{s}', f'trans hub_{s}', 'up', use='Brings the power to the front wheel, whichever way it points.')
    slot('hub_'+s, f'Front {n} arm and knuckle', 'Suspension', f'wheel_F{s} pads_F{s} brake_F{s} coil_{s} cv_{s}', '', 'up', use='Holds the front wheel and steers it.'); slot('coil_'+s, f'Front {n} strut', 'Suspension', f'wheel_F{s}', f'hub_{s}', 'up', use='Spring and shock in one, bolted to the tower under the hood.')
    slot('rhub_'+s, f'Rear {n} links and knuckle', 'Suspension', f'wheel_R{s} pads_R{s} brake_R{s} rstrut_{s}', '', 'up', use='Two links across, one along, and the knuckle for the rear wheel.'); slot('rstrut_'+s, f'Rear {n} strut', 'Suspension', f'wheel_R{s}', f'rhub_{s}', 'up', use='Spring and shock in one.')
for c, n in CORNERS: slot('brake_'+c, n.capitalize()+' brake', 'Brakes', f'wheel_{c} pads_{c}', ('hub_' if c[0] == 'F' else 'rhub_')+c[1], 'air', use='Stops this wheel. It needs pads in it.')
for c, n in CORNERS: slot('pads_'+c, n.capitalize()+' brake pads', 'Brakes', f'wheel_{c}', 'brake_'+c, 'air', use='They wear a little with every stop.')
for c, n in CORNERS: slot('wheel_'+c, n.capitalize()+' wheel', 'Wheels', '', 'brake_'+c, 'air')
def check():
    S = {s['id']: s for s in SLOTS}; after = {i: set() for i in S}
    for i, s in S.items():
        for q in s['off']:
            assert q in S or q in FLUIDS or q == HOOD, (i, q)
            if q in S or q == HOOD: after[i].add('hood' if q == HOOD else q)
        for q in s['on']+[s['ride']]*bool(s['ride']): assert q in S, (i, q); after[q].add(i)
        for q in s['on']:
            hosts = [q]; [hosts.append(S[h]['ride']) for h in hosts if S[h]['ride']]
            for h in hosts: assert h == 'cab' or i in S[h]['off'] or s['ride'] == h, f'{i} sits on {q}, so it belongs in the "off" list of {h}'
    done = {}
    def walk(i, way):
        assert i not in way, way+[i]
        if i not in done: [walk(j, way+[i]) for j in after[i]]; done[i] = 1
    [walk(i, []) for i in S]
check()
NEW = [s for s in SLOTS if s['id'] not in {q['id'] for q in TRUCK_SLOTS}]                 # places the truck doesn't have

# kind, title, slots, kg, price, meshes for the loose part (without pickup_k_), what the shop says; needs: goes on these bodies only
KINDS = []
def kind(id, title, slots, kg, price, mesh, about, needs=''): KINDS.append(dict(id=id, title=title, slots=slots.split(), kg=kg, price=price, mesh=mesh.split(), about=about, needs=needs.split(), units=0))
FOUR = 'cab_kumo_sedan cab_kumo_wagon'
for b, t, kg, p, a in (('sedan','Kumo sedan body',330,2900,'Four doors and a trunk.'),('coupe','Kumo coupe body',310,3200,'Two doors, a short tail.'),('wagon','Kumo wagon body',365,3300,'Four doors and room for a dog.'),('ute','Kumo ute body',300,2800,'Two seats and a bed.')): kind('cab_kumo_'+b, t, 'cab', kg, p, f'{b}_shell {b}_headliner_cloth {b}_carpet_cloth', a)
T_ = dict(cloth='cloth', leather='leather', bench='velour')
for t in TRIMS:
    n = T_[t]
    if t != 'bench': kind('k_seat_'+t, 'Kumo front seat, '+n, 'seat seat_pass', 19, 150 if t == 'cloth' else 340, 'seat_FL_'+t, 'Fits either side.' if t == 'cloth' else 'Pleated leather, a little warmer in summer.')
    else: kind('k_bench', 'Kumo front bench, one half', 'seat seat_pass', 21, 190, 'seat_FL_bench', 'Two of these make a bench for three. Goes with the shifter on the column.')
    kind('k_rear_'+t, 'Kumo rear seat, '+n, 'seat_rear', 24, 140 if t == 'cloth' else 310 if t == 'leather' else 180, 'seat_rear_'+t, 'Seats three.', FOUR+' cab_kumo_coupe'); kind('k_panel_'+t, 'Kumo door panel, '+n, 'panel_FL panel_FR panel_RL panel_RR', 3, 45 if t == 'cloth' else 95, 'sedan_panel_FL_'+t, 'One door. '+('With real wood.' if t == 'leather' else 'Armrest and switches included.'))
    kind('k_dash_'+t, 'Kumo dashboard, '+('gray' if t == 'cloth' else 'wood trim' if t == 'leather' else 'slate'), 'dash', 17, 240 if t == 'cloth' else 520 if t == 'leather' else 260, 'dash_'+t, 'Gauges and radio included.' if t != 'leather' else 'Gauges that glow, and real wood.'); kind('k_swheel_'+t, 'Kumo steering wheel, '+('wood and leather' if t == 'leather' else 'gray' if t == 'cloth' else 'slate'), 'steering_wheel', 3, 70 if t != 'leather' else 180, 'steering_wheel_'+t, 'With the horn button.')
    if t != 'bench': kind('k_console_'+t, 'Kumo center console, '+('gray' if t == 'cloth' else 'wood trim'), 'console', 6, 80 if t == 'cloth' else 190, 'console_'+t, 'Shifter, cup holders, armrest.')
kind('k_column', 'Kumo steering column', 'steering_column', 7, 90, 'column_cloth', 'Shaft, stalks and pedals.')
for c, n in (('FL','left'),('FR','right')): kind('k_door_'+c, f'Kumo {n} door', 'door_'+c, 27, 230, f'sedan_door_{c}', 'For the sedan and the wagon. Glass included.', FOUR); kind(f'k_door_{c}_c', f'Kumo coupe {n} door', 'door_'+c, 32, 270, f'coupe_door_{c}', 'Longer, for the coupe only.', 'cab_kumo_coupe'); kind(f'k_door_{c}_u', f'Kumo ute {n} door', 'door_'+c, 27, 230, f'ute_door_{c}', 'For the ute only.', 'cab_kumo_ute')
for c, n in (('RL','rear left'),('RR','rear right')): kind('k_door_'+c, f'Kumo {n} door', 'door_'+c, 25, 220, f'sedan_door_{c}', 'For the sedan and the wagon. Glass included.', FOUR)
kind('k_mirror_L', 'Kumo left mirror', 'mirror_L', 1, 45, 'mirror_L', 'In the color of the car, if you paint it.'); kind('k_mirror_R', 'Kumo right mirror', 'mirror_R', 1, 45, 'mirror_R', 'In the color of the car, if you paint it.')
kind('k_hood', 'Kumo hood', 'hood', 16, 190, 'hood', 'One piece.'); kind('k_nose', 'Kumo grille and headlights', 'nose', 12, 260, 'nose', 'Grille, both headlights and the turn signals.')
for s, n in (('L','left'),('R','right')): kind('k_fender_'+s, f'Kumo {n} fender', 'fender_'+s, 9, 130, 'fender_'+s, 'Bolts on behind the bumper.')
for b, t in (('sedan','trunk lid'),('coupe','trunk lid, coupe'),('wagon','tailgate, wagon'),('ute','tailgate, ute')): kind('k_trunk_'+b, 'Kumo '+t, 'trunk', 16 if b != 'wagon' else 30, 200 if b != 'wagon' else 320, b+'_trunk', 'Lamps included.' if b != 'ute' else 'Folds down.', 'cab_kumo_'+b)
kind('k_bumper_front', 'Kumo front bumper', 'bumper_front', 13, 150, 'bumper_front', 'Fog lamps included.'); kind('k_bumper_front_s', 'Kumo sport front bumper', 'bumper_front', 13, 290, 'bumper_front_sport', 'With a lip. Standard on the coupe.')
kind('k_bumper_rear', 'Kumo rear bumper', 'bumper_rear', 12, 140, 'bumper_rear', 'Plain and square.', FOUR+' cab_kumo_ute'); kind('k_bumper_rear_s', 'Kumo coupe rear bumper', 'bumper_rear', 12, 260, 'bumper_rear_sport', 'Rounder, with a twin exhaust tip. For the coupe only.', 'cab_kumo_coupe')
EKG = {'224p': (92, 16, 5, 7, 690), '256p': (108, 24, 7, 9, 1080), '306p': (116, 25, 8, 9, 1390), '214d': (126, 22, 6, 8, 940)}; EAB = {'224p': 'Twin cam, 16 valves. Happy, light, hard to kill.', '256p': 'Small, smooth, and it likes to rev.', '306p': 'The big one. Quiet until you ask.', '214d': 'Slow to wake up, easy on fuel.'}
for f, n in ENGINES.items():
    e, h, i, m, p = EKG[f]; v = f in ('256p', '306p'); c = f.upper()
    kind('engine_'+f, n, 'engine', e, p, 'engine_'+f, EAB[f]+' Bare block.'); kind('head_'+f, ('Cylinder heads, ' if v else 'Cylinder head, ')+c, 'head', h, round(p*.42), 'head_'+f, 'Camshafts, valves and covers, ready to bolt on.')
    kind('intake_'+f, 'Intake manifold, '+c, 'intake', i, round(p*.20), 'intake_'+f, 'With the fuel rail and the injectors.' if f != '214d' else 'With the injection pump and its lines.'); kind('manifold_'+f, ('Exhaust manifolds, ' if v else 'Exhaust manifold, ')+c, 'manifold', m, round(p*.16), 'manifold_'+f, 'With the pipe down to the exhaust.')
for a in (('k_starter','Kumo starter motor','starter',5,95,'starter','Bolts to the bell housing.'), ('k_radiator','Kumo radiator','radiator',9,150,'radiator','With two electric fans.'), ('k_exhaust','Kumo exhaust system','exhaust',16,160,'exhaust','Catalytic converter and muffler included.'), ('k_tank','Kumo fuel tank','fuel_tank',17,170,'fuel_tank','18 gallons, straps included.'),
          ('k_a4','Kumo 4-speed automatic','trans',70,690,'trans_a4','Overdrive, shifts for itself.'), ('k_m5','Kumo 5-speed manual','trans',42,560,'trans_m5','Clutch included. Lighter, and you decide.'), ('k_rack','Kumo steering rack','rack',9,240,'rack tierod_L tierod_R','Power assisted, tie rods included.'),
          ('k_cv','Kumo axle shaft','cv_L cv_R',8,110,'cv_L','Both joints and their boots. Fits either side.'), ('k_hub','Kumo front arm and knuckle','hub_L hub_R',13,180,'arm_L knuckle_L','Control arm, ball joint, knuckle.'), ('k_strut','Kumo front strut','coil_L coil_R',9,130,'strut_L','Spring and shock in one.'), ('k_rhub','Kumo rear links and knuckle','rhub_L rhub_R',12,170,'links_L rhub_L','Three links and the knuckle.'), ('k_rstrut','Kumo rear strut','rstrut_L rstrut_R',8,120,'rstrut_L','Spring and shock in one.'),
          ('k_brake_front','Kumo disc brake','brake_FL brake_FR',9,90,'brake_FL','Disc and caliper for one front wheel. Pads are separate.'), ('k_brake_rear','Kumo drum brake','brake_RL brake_RR',7,75,'brake_RL','Drum for one rear wheel. Pads are separate.')): kind(*a)
WHEELS = {'wheel_k': (.317, .205, 'rim'), 'wheel_ka': (.317, .205, 'rim_alloy')}
kind('wheel_k', 'Kumo wheel, steel with cover', 'wheel_FR wheel_FL wheel_RR wheel_RL', 18, 130, '', '205/65 R15. Fits a Kumo, nothing else.'); kind('wheel_ka', 'Kumo wheel, alloy', 'wheel_FR wheel_FL wheel_RR wheel_RL', 15, 230, '', 'Five split spokes, a little lighter.')
SHARED = dict(battery='battery', pads='pads')                                              # the truck's fit here too
KIND = {k['id']: k for k in KINDS}
def stock(body='sedan', engine='224p', trans='k_a4', trim='cloth', alloy=False):
    """slot -> kind for a complete car"""
    d = {'sedan': '', 'wagon': '', 'coupe': '_c', 'ute': '_u'}[body]; four = body in ('sedan', 'wagon'); sport = '_s' if body == 'coupe' else ''
    o = dict(cab='cab_kumo_'+body, seat='k_seat_'+trim if trim != 'bench' else 'k_bench', dash='k_dash_'+trim, steering_column='k_column', steering_wheel='k_swheel_'+trim, hood='k_hood', trunk='k_trunk_'+body, bumper_front='k_bumper_front'+sport, bumper_rear='k_bumper_rear'+sport, nose='k_nose', engine='engine_'+engine, head='head_'+engine, intake='intake_'+engine, manifold='manifold_'+engine, starter='k_starter', radiator='k_radiator', battery='battery', exhaust='k_exhaust', fuel_tank='k_tank', trans=trans, rack='k_rack')
    o['seat_pass'] = o['seat']
    if trim != 'bench': o['console'] = 'k_console_'+trim
    if body != 'ute': o['seat_rear'] = 'k_rear_'+trim
    for s in 'LR': o.update({f'fender_{s}': f'k_fender_{s}', f'mirror_{s}': f'k_mirror_{s}', f'door_F{s}': f'k_door_F{s}{d}', f'panel_F{s}': 'k_panel_'+trim, f'cv_{s}': 'k_cv', f'hub_{s}': 'k_hub', f'coil_{s}': 'k_strut', f'rhub_{s}': 'k_rhub', f'rstrut_{s}': 'k_rstrut'}); four and o.update({f'door_R{s}': f'k_door_R{s}'}); body != 'ute' and o.update({f'panel_R{s}': 'k_panel_'+trim})
    for c, _ in CORNERS: o.update({'brake_'+c: 'k_brake_front' if c[0] == 'F' else 'k_brake_rear', 'pads_'+c: 'pads', 'wheel_'+c: 'wheel_ka' if alloy or body == 'coupe' else 'wheel_k'})
    S = {s['id'] for s in SLOTS}; assert not set(o)-S, set(o)-S
    for a, k in o.items(): assert k in SHARED or a in KIND[k]['slots'], (a, k)
    return {s['id']: o[s['id']] for s in SLOTS if s['id'] in o}
def config(f): return '+'.join(['f4', 'kumo']+[t for s, k in f.items() if s[:4] != 'pads' for t in (s, f'{s}.{k}')])
PRESETS = [('Kumo_sedan', {}), ('Kumo_sedan_V6', dict(engine='256p', trim='leather', alloy=True)), ('Kumo_coupe', dict(body='coupe', engine='306p', trans='k_m5', trim='leather')), ('Kumo_wagon', dict(body='wagon', engine='256p')), ('Kumo_ute', dict(body='ute', trans='k_m5')), ('Kumo_sedan_with_bench', dict(trim='bench')), ('Kumo_diesel_wagon', dict(body='wagon', engine='214d', trans='k_m5'))]
if __name__ == '__main__': print(len(SLOTS), 'places,', len(NEW), 'of them new;', len(KINDS), 'parts;', len(stock()), 'on a sedan')
