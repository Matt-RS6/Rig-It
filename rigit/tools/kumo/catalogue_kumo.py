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
slot('dash', 'Dashboard', 'Cab', 'steering_wheel console trim gauges nav cb stickers', 'cab', use='Gauges, radio, heater controls. The steering wheel and the console come out first.')
slot('steering_column', 'Steering column', 'Cab', 'steering_wheel', 'cab', use='Between the wheel and the rack.'); slot('steering_wheel', 'Steering wheel', 'Cab', '', 'steering_column')
slot('console', 'Center console', 'Cab', '', 'cab', opt=True)
for c, n in (('FL','Left'),('FR','Right'),('RL','Rear left'),('RR','Rear right')): slot('door_'+c, n+' door', 'Body', '', 'cab')
for c, n in (('FL','Left'),('FR','Right'),('RL','Rear left'),('RR','Rear right')): slot('panel_'+c, n+' door panel', 'Cab', '', 'cab')
for s, n in (('L','Left'),('R','Right')): slot('mirror_'+s, n+' mirror', 'Body', '', 'cab')
slot('hood', 'Hood', 'Body'); slot('trunk', 'Trunk lid', 'Body', 'wing', 'cab')
slot('bumper_front', 'Front bumper', 'Body'); slot('bumper_rear', 'Rear bumper', 'Body')
slot('nose', 'Grille and headlights', 'Body', 'hood? bumper_front'); slot('fender_L', 'Left fender', 'Body', 'bumper_front'); slot('fender_R', 'Right fender', 'Body', 'bumper_front antenna')
slot('engine', 'Engine', 'Engines', 'hood? oil coolant starter exhaust', use='Makes the power. It lies across the car.')
slot('head', 'Cylinder head', 'Engines', 'hood? coolant intake manifold cams', 'engine', ride='engine', use='Four valves for every cylinder.')
slot('intake', 'Intake manifold', 'Engines', 'hood? air_filter', 'head', ride='engine', use='Feeds the cylinders. Injectors and fuel rail are on it.')
slot('manifold', 'Exhaust manifold', 'Engines', 'hood? exhaust', 'head', ride='engine', use='Takes the fumes from the cylinders to the exhaust.')
slot('starter', 'Starter motor', 'Engines', '', 'engine trans', 'up', use='Turns the engine over until it catches.')
slot('radiator', 'Radiator', 'Engine bay', 'hood? coolant', use="Gets rid of the engine's heat. Two electric fans."); slot('battery', 'Battery', 'Engine bay', 'hood?', use='Turns the starter and feeds the lights.')
slot('exhaust', 'Exhaust', 'Engine bay', '', 'manifold', 'up', use='Takes the fumes to the tail and keeps the noise down.'); slot('fuel_tank', 'Fuel tank', 'Engine bay', '', '', 'up', use='Holds 18 gallons. What is in it comes along.')
slot('trans', 'Transmission', 'Drivetrain', 'fluid starter cv_L cv_R coupler', '', 'up', use='Gearbox and differential in one housing.')
slot('rack', 'Steering rack', 'Suspension', '', '', 'up', use='Turns the front wheels. The tie rods are on it.')
for s, n in (('L','left'),('R','right')):
    slot('cv_'+s, 'Axle shaft, '+n, 'Drivetrain', f'wheel_F{s}', f'trans hub_{s}', 'up', use='Brings the power to the front wheel, whichever way it points.')
    slot('hub_'+s, f'Front {n} arm and knuckle', 'Suspension', f'wheel_F{s} pads_F{s} brake_F{s} coil_{s} cv_{s}', '', 'up', use='Holds the front wheel and steers it.'); slot('coil_'+s, f'Front {n} strut', 'Suspension', f'wheel_F{s}', f'hub_{s}', 'up', use='Spring and shock in one, bolted to the tower under the hood.')
    slot('rhub_'+s, f'Rear {n} links and knuckle', 'Suspension', f'wheel_R{s} pads_R{s} brake_R{s} rstrut_{s} rcv_{s}', '', 'up', use='Two links across, one along, and the knuckle for the rear wheel.'); slot('rstrut_'+s, f'Rear {n} strut', 'Suspension', f'wheel_R{s}', f'rhub_{s}', 'up', use='Spring and shock in one.')
for c, n in CORNERS: slot('brake_'+c, n.capitalize()+' brake', 'Brakes', f'wheel_{c} pads_{c}', ('hub_' if c[0] == 'F' else 'rhub_')+c[1], 'air', use='Stops this wheel. It needs pads in it.')
for c, n in CORNERS: slot('pads_'+c, n.capitalize()+' brake pads', 'Brakes', f'wheel_{c}', 'brake_'+c, 'air', use='They wear a little with every stop.')
for c, n in CORNERS: slot('wheel_'+c, n.capitalize()+' wheel', 'Wheels', '', 'brake_'+c, 'air')
slot('cams', 'Camshafts', 'Engines', 'hood?', 'head', ride='engine', use='Two over every row of cylinders, four valves each.'); slot('serp_belt', 'Serpentine belt', 'Engines', 'hood?', 'engine', ride='engine', use='Turns the water pump, the alternator and the power steering. Snaps when it gets old.'); slot('oil_filter', 'Oil filter', 'Engines', 'oil', 'engine', 'up', ride='engine', use='Keeps the oil clean. A new one with every oil change.')
slot('air_filter', 'Air filter', 'Engines', 'hood?', 'intake', ride='engine', use='Dust stays out. A clogged one costs power.'); slot('inj_pump', 'Injection pump', 'Engines', 'hood?', 'engine', ride='engine', use='Meters the diesel. No pump, no engine.')
slot('ecu', 'Engine computer', 'Engine bay', 'hood?', use='Runs the fuel injection.'); slot('fuel_pump', 'Electric fuel pump', 'Engine bay', '', '', 'up', use='Fuel injection wants pressure.')
slot('wipers', 'Windshield wipers', 'Body', '', 'cab', opt=True, use='The rubber wears with every wipe.'); slot('skirts', 'Side skirts', 'Body', opt=True); slot('wing', 'Wing', 'Body', '', 'trunk', opt=True); slot('roof', 'Roof rack', 'Body', opt=True); slot('topper', 'Camper shell', 'Body', opt=True); slot('chrome', 'Chrome trim', 'Body', opt=True)
slot('trim', 'Dash trim', 'Cab', '', 'dash', opt=True); slot('gauges', 'Extra gauges', 'Cab', '', 'dash', opt=True); slot('nav', 'Navigation unit', 'Cab', '', 'dash', opt=True); slot('cb', 'CB radio', 'Cab', '', 'dash', opt=True); slot('stickers', 'Stickers', 'Cab', '', 'dash', opt=True)
slot('headliner', 'Headliner', 'Cab', '', 'cab', opt=True); slot('antenna', 'CB antenna', 'Body', '', 'fender_R', opt=True); slot('pa', 'Loudspeaker', 'Engine bay', 'hood?', opt=True)
slot('coupler', 'Coupling box', 'Drivetrain', 'driveshaft', 'trans', 'up', opt=True, use='All-wheel drive starts here: it takes power off the gearbox.'); slot('driveshaft', 'Driveshaft', 'Drivetrain', '', 'coupler diff', 'up', opt=True, use='Carries power to the back.')
slot('diff', 'Rear differential', 'Drivetrain', 'driveshaft rcv_L rcv_R', '', 'up', opt=True, use='Splits the power between the rear wheels.')
for s, n in (('L','left'),('R','right')): slot('rcv_'+s, 'Rear axle shaft, '+n, 'Drivetrain', f'wheel_R{s}', f'diff rhub_{s}', 'up', opt=True, use='Drives the rear wheel.')
slot('subframe', 'Front subframe', 'Suspension', 'hood? coolant fluid battery air_filter exhaust brake_FL brake_FR driveshaft', '', 'up', use='Carries engine, gearbox, rack and arms. All of it comes out of the bottom on this.')
slot('sway_F', 'Front sway bar', 'Suspension', '', '', 'up', opt=True, use='Ties the two front wheels together, so the car leans less in a corner.'); slot('sway_R', 'Rear sway bar', 'Suspension', '', '', 'up', opt=True, use='The same behind. More of it helps the nose turn in, and lets the tail step out sooner.')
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
    if t != 'bench': kind('k_console_'+t, 'Kumo center console, '+('gray' if t == 'cloth' else 'wood trim'), 'console', 6, 80 if t == 'cloth' else 190, f'console_{t} selector_cloth', 'Shifter, cup holders, armrest.')
kind('k_column', 'Kumo steering column', 'steering_column', 7, 90, 'column_cloth', 'Shaft, stalks and pedals.')
for c, n in (('FL','left'),('FR','right')): kind('k_door_'+c, f'Kumo {n} door', 'door_'+c, 27, 230, f'sedan_door_{c}', 'For the sedan and the wagon. Glass included.', FOUR); kind(f'k_door_{c}_c', f'Kumo coupe {n} door', 'door_'+c, 32, 270, f'coupe_door_{c}', 'Longer, for the coupe only.', 'cab_kumo_coupe'); kind(f'k_door_{c}_u', f'Kumo ute {n} door', 'door_'+c, 27, 230, f'ute_door_{c}', 'For the ute only.', 'cab_kumo_ute')
for c, n in (('RL','rear left'),('RR','rear right')): kind('k_door_'+c, f'Kumo {n} door', 'door_'+c, 25, 220, f'sedan_door_{c}', 'For the sedan and the wagon. Glass included.', FOUR)
kind('k_mirror_L', 'Kumo left mirror', 'mirror_L', 1, 45, 'mirror_L', 'In the color of the car, if you paint it.'); kind('k_mirror_R', 'Kumo right mirror', 'mirror_R', 1, 45, 'mirror_R', 'In the color of the car, if you paint it.')
kind('k_hood', 'Kumo hood', 'hood', 16, 190, 'hood', 'One piece.'); kind('k_nose', 'Kumo grille and headlights', 'nose', 12, 260, 'nose', 'Grille, both headlights and the turn signals.')
for s, n in (('L','left'),('R','right')): kind('k_fender_'+s, f'Kumo {n} fender', 'fender_'+s, 9, 130, 'fender_'+s, 'Bolts on behind the bumper.')
for b, t in (('sedan','trunk lid'),('coupe','trunk lid, coupe'),('wagon','tailgate, wagon'),('ute','tailgate, ute')): kind('k_trunk_'+b, 'Kumo '+t, 'trunk', 16 if b != 'wagon' else 30, 200 if b != 'wagon' else 320, b+'_trunk', 'Lamps included.' if b != 'ute' else 'Folds down.', 'cab_kumo_'+b)
kind('k_bumper_front', 'Kumo front bumper', 'bumper_front', 13, 150, 'bumper_front', 'Fog lamps included.'); kind('k_bumper_front_s', 'Kumo sport front bumper', 'bumper_front', 13, 290, 'bumper_front_sport', 'With a lip. Standard on the coupe.')
kind('k_bumper_rear', 'Kumo rear bumper', 'bumper_rear', 12, 140, 'bumper_rear', 'Plain and square.', FOUR+' cab_kumo_ute'); kind('k_bumper_rear_s', 'Kumo coupe rear bumper', 'bumper_rear', 12, 260, 'bumper_rear_sport', 'Rounder. For the coupe only.', 'cab_kumo_coupe')
EKG = {'224p': (92, 16, 5, 7, 690), '256p': (108, 24, 7, 9, 1080), '306p': (116, 25, 8, 9, 1390), '214d': (126, 22, 6, 8, 940)}; EAB = {'224p': 'Twin cam, 16 valves. Happy, light, hard to kill.', '256p': 'Small, smooth, and it likes to rev.', '306p': 'The big one. Quiet until you ask.', '214d': 'Slow to wake up, easy on fuel.'}
for f, n in ENGINES.items():
    e, h, i, m, p = EKG[f]; v = f in ('256p', '306p'); c = f.upper()
    kind('engine_'+f, n, 'engine', e, p, 'engine_'+f, EAB[f]+' Bare block.'); kind('head_'+f, ('Cylinder heads, ' if v else 'Cylinder head, ')+c, 'head', h, round(p*.42), 'head_'+f, 'Camshafts, valves and covers, ready to bolt on.')
    kind('intake_'+f, 'Intake manifold, '+c, 'intake', i, round(p*.20), 'intake_'+f, 'With the fuel rail and the injectors.' if f != '214d' else 'With the injection pump and its lines.'); kind('manifold_'+f, ('Exhaust manifolds, ' if v else 'Exhaust manifold, ')+c, 'manifold', m, round(p*.16), 'manifold_'+f, 'With the pipe down to the exhaust.')
for a in (('k_subframe','Kumo front subframe','subframe',34,280,'subframe','Bare, with the engine mounts.'), ('k_starter','Kumo starter motor','starter',5,95,'starter','Bolts to the bell housing.'), ('k_radiator','Kumo radiator','radiator',9,150,'radiator','With two electric fans.'), ('k_exhaust','Kumo exhaust system','exhaust',16,160,'exhaust','Catalytic converter and muffler included.'), ('k_tank','Kumo fuel tank','fuel_tank',17,170,'fuel_tank','18 gallons, straps included.'),
          ('k_a4','Kumo 4-speed automatic','trans',70,690,'trans_a4','Overdrive, shifts for itself.'), ('k_m5','Kumo 5-speed manual','trans',42,560,'trans_m5','Clutch included. Lighter, and you decide.'), ('k_rack','Kumo steering rack','rack',9,240,'rack tierod_L tierod_R','Power assisted, tie rods included.'),
          ('k_cv','Kumo axle shaft','cv_L cv_R',8,110,'cv_L','Both joints and their boots. Fits either side.'), ('k_hub','Kumo front arm and knuckle','hub_L hub_R',13,180,'arm_L knuckle_L','Control arm, ball joint, knuckle.'), ('k_strut','Kumo front strut','coil_L coil_R',9,130,'strut_L','Spring and shock in one.'), ('k_rhub','Kumo rear links and knuckle','rhub_L rhub_R',12,170,'links_L rhub_L','Three links and the knuckle.'), ('k_rstrut','Kumo rear strut','rstrut_L rstrut_R',8,120,'rstrut_L','Spring and shock in one.'),
          ('k_brake_front','Kumo disc brake','brake_FL brake_FR',9,90,'brake_FL','Disc and caliper for one front wheel. Pads are separate.'), ('k_brake_rear','Kumo drum brake','brake_RL brake_RR',7,75,'brake_RL','Drum for one rear wheel. Pads are separate.')): kind(*a)
for f, n in ENGINES.items():
    e, h, i, m, p = EKG[f]; v = f in ('256p', '306p'); c = f.upper(); d = f == '214d'
    kind('cams_'+f, 'Camshafts, '+c, 'cams', 6 if v else 4, round(p*.20), 'cams_'+f, 'As they left the factory.'); kind(f'cams_{f}_s', 'Sport camshafts, '+c, 'cams', 6 if v else 4, round(p*.62), 'cams_'+f, 'Longer duration, more lift. Wakes up in the upper half, idles rough.' if not d else 'More lift. A little more of everything.')
    kind(f'head_{f}_s', ('Ported heads, ' if v else 'Ported head, ')+c, 'head', h-2, round(p*.95), f'head_{f}_s', 'Bigger valves, smoother ports, higher redline.' if not d else 'Bigger injectors, better breathing.')
    kind(f'intake_{f}_s', ('Individual throttles, ' if f == '224p' else 'Big plenum intake, ')+c, 'intake', i, round(p*.60), f'intake_{f}_s', 'One throttle for each cylinder. Loud, and it answers right away.' if f == '224p' else 'More air, more pull at speed.')
    kind(f'manifold_{f}_s', 'Headers, '+c, 'manifold', m+(2 if v else 0), round(p*.48), 'manifold_'+f+('' if v else '_s'), 'A pipe of its own for every cylinder. A bit more of everything.')
    if not d: kind(f'intake_{f}c', 'Supercharger, '+c, 'intake', i+13, round(p*.55+780), f'intake_{f}c', 'Blower and belt in one kit. Pulls from idle, drinks accordingly.')
kind('manifold_214dt', 'Turbo kit, 214D', 'manifold', 17, 820, 'manifold_214dt', 'Turbo, intercooler and all the pipes. Turns a 214D into a 214DT.'); kind('manifold_214dt_s', 'Big turbo kit, 214D', 'manifold', 20, 1390, 'manifold_214dt_s', 'A lot more pull once it spins, and a longer wait until it does.')
kind('inj_pump_214d', 'Injection pump, 214D', 'inj_pump', 8, 290, 'inj_pump', 'Meters the fuel for every cylinder.'); kind('inj_pump_214d_s', 'Big injection pump, 214D', 'inj_pump', 8, 690, 'inj_pump', 'Turned up. More fuel, more pull, more smoke.')
for a in (('k_skirts','Kumo side skirts','skirts',9,260,'skirts_sedan','A pair, in the color of the car.'), ('k_wing_lip','Kumo lip spoiler','wing',2,150,'wing_lip_sedan','A small one, along the edge of the lid.','cab_kumo_sedan cab_kumo_coupe'), ('k_wing_tall','Kumo wing','wing',5,320,'wing_tall_sedan','On two feet, with its own brake light.','cab_kumo_sedan cab_kumo_coupe'), ('k_wing_roof','Kumo roof spoiler','wing',3,210,'wing_roof','For the wagon, over the rear window.','cab_kumo_wagon'),
          ('k_roofrack','Kumo roof rack','roof',8,180,'roof_rack_sedan','Rails and crossbars.'), ('k_roofbox','Kumo roof rack with box','roof',23,460,'roof_rack_sedan roof_box_sedan','For everything the trunk says no to.'), ('k_topper','Kumo camper shell','topper',38,690,'topper_ute','Turns the ute into a wagon with a wall.','cab_kumo_ute'), ('k_chrome','Kumo chrome trim','chrome',2,130,'chrome_FL_sedan chrome_RL_sedan','Round the windows and along the doors.'),
          ('k_nose_x','Kumo chrome front','nose',12,420,'nose_x','Chrome grille, clear turn signals.'), ('k_nose_s','Kumo blackout front','nose',12,390,'nose_s','Black grille, dark lamp housings.'), ('k_bumper_front_x','Kumo front bumper, chrome line','bumper_front',13,240,'bumper_front_x','Fog lamps included.'), ('k_bumper_rear_x','Kumo rear bumper, chrome line','bumper_rear',12,220,'bumper_rear_x','Goes with the chrome front.', FOUR+' cab_kumo_ute')): kind(*a)
for a in (('k_coupler','Kumo coupling box','coupler',14,430,'coupler','Bolts to the back of any gearbox.'), ('k_shaft','Kumo driveshaft','driveshaft',9,160,'driveshaft','Two tubes and a middle bearing.'), ('k_diff','Kumo rear differential','diff',19,390,'diff','With the coupling on its nose.'), ('k_rcv','Kumo rear axle shaft','rcv_L rcv_R',6,95,'rcv_L','Both joints and their boots. Fits either side.'),
          ('k_strut_s','Kumo sport front strut','coil_L coil_R',9,240,'strut_L','Stiffer, a little lower. Corners flatter.'), ('k_strut_c','Kumo comfort front strut','coil_L coil_R',9,170,'strut_L','Soft. You float.'), ('k_strut_o','Kumo front coilover','coil_L coil_R',9,460,'strut_L','Threaded body: set the height yourself.'),
          ('k_rstrut_s','Kumo sport rear strut','rstrut_L rstrut_R',8,220,'rstrut_L','Stiffer, a little lower. Corners flatter.'), ('k_rstrut_c','Kumo comfort rear strut','rstrut_L rstrut_R',8,150,'rstrut_L','Soft. You float.'), ('k_rstrut_o','Kumo rear coilover','rstrut_L rstrut_R',8,430,'rstrut_L','Threaded body: set the height yourself.'), ('k_rstrut_t','Kumo towing rear strut','rstrut_L rstrut_R',10,210,'rstrut_L','Carries a load without squatting.'),
          ('k_hub_x','Kumo adjustable arm and knuckle','hub_L hub_R',13,360,'arm_L knuckle_L','Camber bolts and a longer ball joint: set the camber.'), ('k_rhub_x','Kumo adjustable rear links','rhub_L rhub_R',12,330,'links_L rhub_L','Links on a thread: set the camber.')): kind(*a)
import sys as _s; _s.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..')); import wheels as WHL      # rims and tires: sizes, prices, what goes on what
def wheel_(w): kind(w, WHL.title(w), 'wheel_FR wheel_FL wheel_RR wheel_RL', WHL.kg(w), WHL.price(w), '', WHL.about(w))
for w_ in ('wheel_kt', 'wheel_ks', 'wheel_k', 'wheel_ka'): wheel_(w_)
# sway bars: thickness in inches. How stiff they are goes with the fourth power of it, see swayOf() in scripts/rigit_tune.as
for e, S_ in (('F', (('f', '0.9', 5, 70, 'Factory size.'), ('f1', '1.06', 7, 160, 'Twice as stiff as the factory one. Leans less, pushes a little wide.'), ('f2', '1.25', 10, 230, 'For the track. Nearly four times as stiff: flat, and every pothole on one side is felt on both.'))),
              ('R', (('r', '0.65', 3, 60, 'Factory size.'), ('r1', '0.87', 5, 150, 'Three times as stiff as the factory one. The nose turns in better.'), ('r2', '1.0', 6, 210, 'For the track. The tail comes around if you ask for it, and sometimes if you do not.')))):
    for q, inch, kg, price, about in S_: kind('k_sway_'+q, f"Kumo {'front' if e == 'F' else 'rear'} sway bar, {inch} in", 'sway_'+e, kg, price, 'sway_'+q, about)
kind('k_exhaust_s', 'Kumo sport exhaust', 'exhaust', 14, 380, 'exhaust_s', 'Wider pipe, small muffler, big tip. Louder, and a bit more power up top.'); kind('k_exhaust_d', 'Kumo dual exhaust', 'exhaust', 19, 460, 'exhaust_d', 'A muffler and a tip on each side. Deep, and a bit more power up top.')
kind('k_exhaust_x', 'Kumo straight pipe', 'exhaust', 9, 290, 'exhaust_x', 'No muffler at all. The most power of the three, and the whole street knows it.')
# turbos for the petrol engines, and a gear more
for f, p, q in (('224p', 980, 1590), ('256p', 1180, 1850), ('306p', 1290, 1990)):
    m = 'manifold_'+('224p' if f == '224p' else 'v6')+'t'; c = f.upper(); six = f != '224p'; kind(f'manifold_{f}t', f'{"Twin turbo" if six else "Turbo"} kit, {c}', 'manifold', 30 if six else 24, p, m, 'One turbo for each bank, intercooler and all the pipes. About 40 percent more power, and it comes early.' if six else 'Turbo, intercooler and all the pipes. About 40 percent more power.'); kind(f'manifold_{f}t_s', f'Big {"twin " if six else ""}turbo kit, {c}', 'manifold', 34 if six else 28, q, m+'_s', 'Two bigger turbos, bigger intercooler. A lot more up top, and a longer wait until they come.' if six else 'Bigger turbo, bigger intercooler. A lot more up top, and a longer wait until it comes.')
kind('k_m6', 'Kumo 6-speed manual', 'trans', 46, 940, 'trans_m6', 'Close gears, and a tall sixth for the highway. Clutch included.')
SHARED = dict(swheel_sport='swheel_sport', swheel_wood='swheel_wood', trim_wood='trim_wood', trim_silver='trim_silver', trim_black='trim_black', headliner_soft='headliner_soft_sedan', headliner_quilt='headliner_quilt_sedan', gauges='gauges', nav='nav', cb='cb', antenna='antenna', pa_horn='pa_horn', stickers='stickers', battery='battery', pads='pads', serp_belt='serp_belt', serp_belt_x='serp_belt_x', oil_filter='oil_filter', air_filter='air_filter', ecu='ecu', fuel_pump='fuel_pump', ecu_x='ecu_x', wipers='wipers')                                              # the truck's fit here too
for w_ in WHL.WHEELS:                        # the newer ones, and every other tire that goes on a rim: at the end, so old numbers hold
    if WHL.RIMS[WHL.WHEELS[w_][0]][0] == 'k' and w_ not in {k['id'] for k in KINDS}: wheel_(w_)
KIND = {k['id']: k for k in KINDS}
def stock(body='sedan', engine='224p', trans='k_a4', trim='cloth', alloy=False, awd=False):
    """slot -> kind for a complete car"""
    d = {'sedan': '', 'wagon': '', 'coupe': '_c', 'ute': '_u'}[body]; four = body in ('sedan', 'wagon'); sport = '_s' if body == 'coupe' else ''
    o = dict(cab='cab_kumo_'+body, seat='k_seat_'+trim if trim != 'bench' else 'k_bench', dash='k_dash_'+trim, steering_column='k_column', steering_wheel='k_swheel_'+trim, hood='k_hood', trunk='k_trunk_'+body, bumper_front='k_bumper_front'+sport, bumper_rear='k_bumper_rear'+sport, nose='k_nose', engine='engine_'+engine, head='head_'+engine, intake='intake_'+engine, manifold='manifold_'+engine, starter='k_starter', subframe='k_subframe', radiator='k_radiator', battery='battery', exhaust='k_exhaust', fuel_tank='k_tank', trans=trans, rack='k_rack', sway_F='k_sway_f', sway_R='k_sway_r')
    o.update(cams='cams_'+engine, oil_filter='oil_filter', serp_belt='serp_belt', air_filter='air_filter', wipers='wipers'); o.update(dict(inj_pump='inj_pump_'+engine) if engine[-1] == 'd' else dict(ecu='ecu', fuel_pump='fuel_pump')); o['seat_pass'] = o['seat']
    if awd: o.update(coupler='k_coupler', driveshaft='k_shaft', diff='k_diff', rcv_L='k_rcv', rcv_R='k_rcv')
    if trim != 'bench': o['console'] = 'k_console_'+trim
    if body != 'ute': o['seat_rear'] = 'k_rear_'+trim
    for s in 'LR': o.update({f'fender_{s}': f'k_fender_{s}', f'mirror_{s}': f'k_mirror_{s}', f'door_F{s}': f'k_door_F{s}{d}', f'panel_F{s}': 'k_panel_'+trim, f'cv_{s}': 'k_cv', f'hub_{s}': 'k_hub', f'coil_{s}': 'k_strut', f'rhub_{s}': 'k_rhub', f'rstrut_{s}': 'k_rstrut'}); four and o.update({f'door_R{s}': f'k_door_R{s}'}); body != 'ute' and o.update({f'panel_R{s}': 'k_panel_'+trim})
    for c, _ in CORNERS: o.update({'brake_'+c: 'k_brake_front' if c[0] == 'F' else 'k_brake_rear', 'pads_'+c: 'pads', 'wheel_'+c: 'wheel_ka' if alloy or body == 'coupe' else 'wheel_k'})
    S = {s['id'] for s in SLOTS}; assert not set(o)-S, set(o)-S
    for a, k in o.items(): assert k in SHARED or a in KIND[k]['slots'], (a, k)
    return {s['id']: o[s['id']] for s in SLOTS if s['id'] in o}
def tokens(f): return ['turbo']*bool(__import__('re').fullmatch(r'manifold_\d+[pd]t(_s)?', f.get('manifold') or ''))+['awd']*all(f.get(s) for s in ('coupler', 'driveshaft', 'diff', 'rcv_L', 'rcv_R'))      # what Rig.config() in the scripts adds too
def config(f): return '+'.join(['f4', 'kumo']+tokens(f)+[t for s, k in f.items() if s[:4] != 'pads' for t in (s, f'{s}.{k}')])
PRESETS = [('Kumo_sedan', {}), ('Kumo_sedan_V6', dict(engine='256p', trim='leather', alloy=True)), ('Kumo_coupe', dict(body='coupe', engine='306p', trans='k_m5', trim='leather')), ('Kumo_wagon', dict(body='wagon', engine='256p')), ('Kumo_ute', dict(body='ute', trans='k_m5')), ('Kumo_sedan_with_bench', dict(trim='bench')), ('Kumo_diesel_wagon', dict(body='wagon', engine='214d', trans='k_m5'))]
if __name__ == '__main__': print(len(SLOTS), 'places,', len(NEW), 'of them new;', len(KINDS), 'parts;', len(stock()), 'on a sedan')
