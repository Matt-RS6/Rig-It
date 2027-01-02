"""Every place on the truck a part can go, and every part that can go there. One list, used by the truck file,
the item pack and the scripts."""
from dims import *

# The one table of what blocks what. slot, title, group, then
#   off    what must be off or out of the way before it can come off, and before it (or another one) can go in. Besides slots:
#          'oil', 'coolant', 'fluid' (the transmission's): drained first, only for taking it off;  'hood?': the hood off or open
#   on     what must be there before it can be fitted
#   reach  '' standing beside it, 'up' truck raised, 'air' that wheel off the ground
#   ride   the slot it stays on when that one comes out: an engine leaves with its head, intake and manifold
#   use    one line for the card: what it does
# check() below makes sure that whatever can be taken apart can be put back together.
CORNERS = [('FR','front right'),('FL','front left'),('RR','rear right'),('RL','rear left')]
SLOTS = []; FLUIDS = ('oil', 'coolant', 'fluid'); HOOD = 'hood?'
def slot(id, title, group, off='', on='', reach='', ride='', use='', opt=False): SLOTS.append(dict(id=id, title=title, group=group, off=off.split(), on=on.split(), reach=reach, ride=ride, use=use, opt=opt))      # opt: extra, nobody misses it
slot('cab',         'Cab',                 'Cab',       'roof skirts wipers dash steering_column steering_wheel headliner antenna trim gauges nav cb stickers mirror_L mirror_R panel_FL panel_FR panel_RL panel_RR door_FL door_FR door_RL door_RR door_BL door_BR hatch seat seat_rear seat_third sleeper')
slot('seat',        'Front seat',          'Cab',       '', 'cab')                       # seats go in and out through an open door, checked in the script
slot('seat_rear',   'Rear seat',           'Cab',       'sleeper', 'cab', opt=True)                # what fits where: ROOM below
slot('seat_third',  'Third row seat',      'Cab',       'sleeper', 'cab', opt=True)
slot('sleeper',     'Fold-down bed',       'Cab',       'seat_rear seat_third', 'cab', opt=True)
slot('door_FL',     'Left door',           'Body',      '', 'cab')
slot('door_FR',     'Right door',          'Body',      '', 'cab')
slot('door_RL',     'Rear left door',      'Body',      '', 'cab')
slot('door_RR',     'Rear right door',     'Body',      '', 'cab')
slot('hatch',       'Hatch',               'Body',      '', 'cab')
slot('door_BL',     'Back left door',      'Body',      '', 'cab')
slot('door_BR',     'Back right door',     'Body',      '', 'cab')
slot('hood',        'Hood',                'Body')
slot('nose',        'Grille and headlights','Body',     'hood?')
slot('fender_L',    'Left fender',         'Body',      'flare_FL')
slot('fender_R',    'Right fender',        'Body',      'flare_FR')
slot('bumper_front','Front bumper',        'Body')
slot('bumper_rear', 'Rear bumper',         'Body')
slot('bed',         'Bed',                 'Beds',      'topper tailgate flare_RL flare_RR')
slot('tailgate',    'Tailgate',            'Body',      '', 'bed')
slot('engine',      'Engine',              'Engines',   'hood? oil coolant starter exhaust', use='Makes the power.')
slot('head',        'Cylinder head',       'Engines',   'hood? coolant intake manifold cams', 'engine', ride='engine', use='Closes the cylinders. The valves are in it.')      # head, intake, manifold: only the ones made for the engine family, see rigit_motor.as
slot('intake',      'Intake manifold',     'Engines',   'hood? air_filter', 'head', ride='engine', use='Feeds the cylinders.')
slot('manifold',    'Exhaust manifold',    'Engines',   'hood? exhaust', 'head', ride='engine', use='Takes the fumes from the cylinders to the exhaust.')
slot('starter',     'Starter motor',       'Engines',   '', 'engine trans', 'up', use='Turns the engine over until it catches.')
slot('radiator',    'Radiator',            'Engine bay','hood? coolant', use="Gets rid of the engine's heat.")
slot('battery',     'Battery',             'Engine bay','hood?', use='Turns the starter and feeds the lights.')
slot('exhaust',     'Exhaust',             'Engine bay','', 'manifold', 'up', use='Takes the fumes to the tail and keeps the noise down.')
slot('fuel_tank',   'Fuel tank',           'Engine bay','', '', 'up', use='Holds 16 gallons. What is in it comes along.')
slot('trans',       'Transmission',        'Drivetrain','fluid starter driveshaft exhaust transfer', '', 'up', use='Passes the power on, one gear at a time.')
slot('driveshaft',  'Driveshaft',          'Drivetrain','', 'trans axle', 'up', use='Carries the power back to the axle.')
slot('diff',        'Differential',        'Drivetrain','driveshaft', 'axle', 'up', use='Splits the power between the rear wheels.')
slot('axle',        'Rear axle housing',   'Drivetrain','wheel_RL wheel_RR brake_RL brake_RR diff driveshaft leaf_L leaf_R shock_L shock_R', '', 'up', use='Carries the rear wheels, the brakes and the differential.')
for c, n in CORNERS: slot('flare_'+c, n.capitalize()+' flare', 'Body', 'wheel_'+c, 'fender_'+c[1] if c[0] == 'F' else '', opt=True, use='Covers a wheel that is wider than the body.')      # wide fenders: bolted on from inside the wheel arch
slot('lift', 'Lift kit', 'Suspension', ' '.join('wheel_'+c for c, _ in CORNERS), '', 'up', opt=True, use='Puts the whole truck higher above its wheels.')
for s, n in (('L','left'),('R','right')):
    slot('hub_'+s,  'Front %s arms and hub' % n, 'Suspension', f'wheel_F{s} pads_F{s} brake_F{s} coil_{s} cv_{s}', '', 'up', use='Holds the front wheel and steers it.')
    slot('coil_'+s, 'Front %s spring and shock' % n, 'Suspension', f'wheel_F{s}', f'hub_{s}', 'up', use='Carries this corner and soaks up the bumps.')
    slot('leaf_'+s, 'Rear %s leaf spring' % n, 'Suspension', f'wheel_R{s}', 'axle', 'up', use='Carries the rear end and the load in the bed.')
    slot('shock_'+s,'Rear %s shock' % n, 'Suspension', '', 'axle', 'up', use='Stops the rear end from bouncing.')
for c, n in CORNERS:
    slot('brake_'+c, n.capitalize()+' brake', 'Brakes', f'wheel_{c} pads_{c}', ('hub_'+c[1]) if c[0] == 'F' else 'axle', 'air', use='Stops this wheel. It needs pads in it.')
for c, n in CORNERS: slot('pads_'+c, n.capitalize()+' brake pads', 'Brakes', f'wheel_{c}', 'brake_'+c, 'air', use='They wear a little with every stop.')
for c, n in CORNERS: slot('wheel_'+c, n.capitalize()+' wheel', 'Wheels', '', 'brake_'+c, 'air')
# 0.6, behind the others: what was saved by number keeps its number
slot('cams',        'Camshaft',            'Engines',   'hood?', 'head', ride='engine', use='Opens the valves. A wilder one breathes better up top.')
slot('serp_belt', 'Serpentine belt', 'Engines', 'hood?', 'engine', ride='engine', use='Turns the water pump, the alternator and the power steering. Snaps when it gets old.')
slot('oil_filter',  'Oil filter',          'Engines',   'oil', 'engine', 'up', ride='engine', use='Keeps the oil clean. A new one with every oil change.')
slot('air_filter',  'Air filter',          'Engines',   'hood?', 'intake', ride='engine', use='Dust stays out. A clogged one costs power.')
slot('inj_pump',    'Injection pump',      'Engines',   'hood?', 'engine', ride='engine', use='Meters the diesel. No pump, no engine.')
slot('ecu',         'Engine computer',     'Engine bay','hood?', opt=True, use='Runs the fuel injection.')
slot('fuel_pump',   'Electric fuel pump',  'Engine bay','', '', 'up', opt=True, use='Fuel injection wants pressure.')
slot('transfer',    'Transfer case',       'Drivetrain','shaft_front', 'trans', 'up', opt=True, use='Sends some of the power to the front wheels.')
slot('shaft_front', 'Front driveshaft',    'Drivetrain','', 'transfer diff_front', 'up', opt=True, use='From the transfer case to the front differential.')
slot('diff_front',  'Front differential',  'Drivetrain','shaft_front cv_L cv_R', '', 'up', opt=True, use='Splits the power between the front wheels.')
for s, n in (('L','left'),('R','right')): slot('cv_'+s, 'Front axle shaft, '+n, 'Drivetrain', f'wheel_F{s}', f'diff_front hub_{s}', 'up', opt=True, use='Drives the front wheel, whichever way it points.')
slot('dash', 'Dashboard', 'Cab', 'steering_wheel trim gauges nav cb stickers', 'cab', use='Gauges, radio, heater controls. The steering wheel comes out first.')
slot('steering_column', 'Steering column', 'Cab', 'steering_wheel', 'cab', use='Between the wheel and the rack. The pedals hang on it.'); slot('steering_wheel', 'Steering wheel', 'Cab', '', 'steering_column')
for c, n in (('FL','Left'),('FR','Right'),('RL','Rear left'),('RR','Rear right')): slot('panel_'+c, n+' door panel', 'Cab', '', 'cab')
for s, n in (('L','Left'),('R','Right')): slot('mirror_'+s, n+' mirror', 'Body', '', 'cab')
slot('rack', 'Steering rack', 'Suspension', '', '', 'up', use='Turns the front wheels. The tie rods are on it.')
slot('trim', 'Dash trim', 'Cab', '', 'dash', opt=True); slot('gauges', 'Extra gauges', 'Cab', '', 'dash', opt=True); slot('nav', 'Navigation unit', 'Cab', '', 'dash', opt=True); slot('cb', 'CB radio', 'Cab', '', 'dash', opt=True); slot('stickers', 'Stickers', 'Cab', '', 'dash', opt=True)
slot('headliner', 'Headliner', 'Cab', '', 'cab', opt=True); slot('antenna', 'CB antenna', 'Body', '', 'cab', opt=True); slot('pa', 'Loudspeaker', 'Engine bay', 'hood?', opt=True)
slot('roof', 'Roof rack', 'Body', '', 'cab', opt=True); slot('topper', 'Bed rack, shell or camper', 'Body', '', 'bed', opt=True, use='A shell, a rack, a roll bar or a camper.'); slot('skirts', 'Side steps', 'Body', '', 'cab', opt=True); slot('wipers', 'Windshield wipers', 'Body', '', 'cab', opt=True, use='The rubber wears with every wipe, and faster on dry glass.')
def check():
    """No dead ends: strip it in any order the table allows and it can always go back together."""
    S = {s['id']: s for s in SLOTS}; after = {i: set() for i in S}      # after[a] = what goes on later than a
    for i, s in S.items():
        for q in s['off']:
            assert q in S or q in FLUIDS or q == HOOD, f'{i}: what is "{q}"?'
            if q in S and i in S[q]['off']: continue                     # one or the other (rear seats, bed): never both there
            if q in S or q == HOOD: after[i].add('hood' if q == HOOD else q)
        for q in s['on']+[s['ride']]*bool(s['ride']): assert q in S, f'{i}: what is "{q}"?'; after[q].add(i)
        for q in s['on']:                                                # what sits on something has to be off before that comes out, or ride along
            hosts = [q]; [hosts.append(S[h]['ride']) for h in hosts if S[h]['ride']]
            for h in hosts: assert i in S[h]['off'] or s['ride'] == h, f'{i} sits on {q}, so it belongs in the "off" list of {h}'
    done = {}
    def walk(i, way):
        assert i not in way, 'a circle nobody gets out of: '+' > '.join(way[way.index(i):]+[i])
        if i not in done:
            for j in after[i]: walk(j, way+[i])
            done[i] = 1
    for i in S: walk(i, [])
check()

# kind (= item name), title, slots it fits, kg, price, meshes; needs: goes with one of these kinds only
KINDS = []
def kind(id, title, slots, kg, price, mesh=None, units=0, needs=''): KINDS.append(dict(id=id, title=title, slots=slots.split(), kg=kg, price=price, mesh=id if mesh is None else mesh, units=units, needs=needs.split()))
FOUR_DOORS = ('cab_crew', 'cab_suv4', 'cab_suvx')
ANY_VAN = ' '.join('cab_'+v for v in VANS); ANY_SUV = ' '.join('cab_'+v for v in SUVS); ANY_CAB = ' '.join('cab_'+v for v in CABS); PLAIN_BED = ' '.join('bed_'+b for b in PICKUP); STEP_BED = ' '.join('bed_'+b for b in STEPSIDE)
kind('cab_single', 'Single cab',   'cab', 300,  900, units=0)
kind('cab_ext',    'Extended cab', 'cab', 360, 1300, units=1)
kind('cab_crew',   'Crew cab',     'cab', 430, 1800, units=2)
kind('cab_suv2',   'SUV body, two doors',       'cab', 430, 2300, units=0)              # closed bodies: they take the whole frame, and only the one they were made for
kind('cab_suv4',   'SUV body, four doors',      'cab', 560, 3100, units=2)
kind('cab_suvx',   'SUV body, long wheelbase',  'cab', 640, 3700, units=3)
kind('cab_van_panel',  'Panel van body',               'cab', 520, 2900, units=2)      # and the vans
kind('cab_van_panelx', 'Panel van body, extended',     'cab', 580, 3400, units=3)
kind('cab_van_pass',   'Passenger van body',           'cab', 570, 3300, units=2)
kind('cab_van_passx',  'Passenger van body, extended', 'cab', 640, 3900, units=3)
kind('seat', 'Bench seat, vinyl', 'seat', 24, 90); kind('seat_cloth', 'Bench seat, cloth', 'seat', 27, 160); kind('seat_bucket', 'Bucket seats, vinyl', 'seat', 34, 240); kind('seat_bucket_cloth', 'Bucket seats, cloth', 'seat', 36, 310); kind('seat_leather', 'Bucket seats, leather', 'seat', 38, 690)
kind('rear_bench', 'Rear bench, vinyl', 'seat_rear', 26, 110); kind('rear_bench_cloth', 'Rear bench, cloth', 'seat_rear', 29, 180); kind('rear_bench_leather', 'Rear bench, leather', 'seat_rear', 31, 420); kind('rear_captain', 'Captain chairs, cloth', 'seat_rear', 38, 340)
kind('bench_narrow', 'Narrow bench, vinyl', 'seat_rear seat_third', 19, 95); kind('bench_narrow_cloth', 'Narrow bench, cloth', 'seat_rear seat_third', 21, 150); kind('seat_jump', 'Jump seat', 'seat_rear', 14, 60)
kind('sleeper', 'Fold-down bed', 'sleeper', 32, 260)
for d, t in (('FL','Left door'),('FR','Right door'),('RL','Rear left door'),('RR','Rear right door')): kind('door_'+d, t, 'door_'+d, 28, 210, needs=ANY_CAB+' '+ANY_SUV if d[0] == 'F' else ' '.join(FOUR_DOORS))
kind('door_FL_van', 'Van left door', 'door_FL', 32, 230, needs=ANY_VAN); kind('door_FR_van', 'Van right door', 'door_FR', 32, 230, needs=ANY_VAN)
kind('door_RR_vanp', 'Van side door, no window', 'door_RR', 38, 260, needs=ANY_VAN); kind('door_RR_van', 'Van side door with window', 'door_RR', 40, 290, needs=ANY_VAN)
kind('door_BL_van', 'Van back door, left', 'door_BL', 26, 220, needs=ANY_VAN); kind('door_BR_van', 'Van back door, right', 'door_BR', 26, 220, needs=ANY_VAN)
kind('hatch', 'Rear hatch', 'hatch', 36, 280, needs=ANY_SUV); kind('hood', 'Hood', 'hood', 22, 180); kind('nose', 'Grille and headlights', 'nose', 20, 190); kind('nose_x', 'Chrome front', 'nose', 21, 340); kind('nose_s', 'Blackout front', 'nose', 20, 310)
kind('nose_r', 'Round headlight front', 'nose', 20, 360); kind('nose_q', 'Quad headlight front', 'nose', 21, 390)
kind('fender_L', 'Left fender', 'fender_L', 14, 120); kind('fender_R', 'Right fender', 'fender_R', 14, 120)
kind('flare_front', 'Wide front fender flare', 'flare_FR flare_FL', 6, 140, 'flare_FL'); kind('flare_rear', 'Wide rear fender flare', 'flare_RR flare_RL', 6, 140, 'flare_RL', needs=PLAIN_BED+' bed_tow '+ANY_SUV+' '+ANY_VAN)
kind('bumper_front', 'Front bumper', 'bumper_front', 20, 110); kind('bumper_rear', 'Rear bumper', 'bumper_rear', 20, 110)
kind('bed_short', 'Short bed',       'bed', 150,  550, units=0)
kind('bed_long',  'Long bed',        'bed', 180,  650, units=1)
kind('bed_xlong', 'Extra long bed',  'bed', 210,  800, units=2)
kind('bed_flat',  'Flatbed',         'bed', 230,  750, units=1)
kind('bed_tow',   'Tow bed with boom','bed', 420, 2400, units=1)
kind('bed_fifth', 'Fifth wheel bed', 'bed', 300, 1600, units=1)
kind('bed_step_short', 'Short step side bed',      'bed', 140,  700, units=0)
kind('bed_step_long',  'Long step side bed',       'bed', 165,  820, units=1)
kind('bed_step_xlong', 'Extra long step side bed', 'bed', 190,  980, units=2)
kind('tailgate', 'Tailgate', 'tailgate', 24, 150, needs=PLAIN_BED); kind('tailgate_step', 'Step side tailgate', 'tailgate', 19, 140, needs=STEP_BED)
# engines are the bare long block; what is bolted to it are parts of their own. d = diesel. A turbo is a kit for the block you have: manifold_<f>t
# Solide's engine codes: cylinders, valves per cylinder, Petrol or Diesel, Small or Large for its number of cylinders, a turbo on it adds a T. Stamped on the block, see engines.py
CODE = dict(i4='42PS', v6s='62PS', v6='62PL', v8='82PS', d4='42DS', d6='62DL'); TURBO = ('i4', 'v6', 'v8', 'd4', 'd6')
kind('engine_i4',  '42PS 2.4 four-cylinder',       'engine',  96,  440)
kind('engine_v6s', '62PS 2.8 V6',                  'engine', 132,  640)      # the small one: same heads and manifolds as the big one
kind('engine_v6',  '62PL 3.6 V6',                  'engine', 138,  880)
kind('engine_v8',  '82PS 5.2 V8',                  'engine', 178, 1420)
kind('engine_d4',  '42DS 2.8 diesel four',         'engine', 160,  860)
kind('engine_d6',  '62DL 4.2 diesel V6',           'engine', 222, 1480)
for f, n, h, i, m in (('i4','four-cylinder',(18,130),(7,70),(8,60)), ('v6','V6',(28,240),(12,120),(11,95)), ('v8','V8',(38,380),(14,190),(14,120)), ('d4','diesel four',(30,220),(9,85),(10,75)), ('d6','diesel V6',(46,360),(14,140),(12,110))):
    v = f[0] == 'v' or f == 'd6'; n = {'v6': '62P V6', 'd4': '42DS diesel four'}.get(f, CODE[f]+' '+n)      # 62P: fits the small and the large one
    kind('head_'+f, ('Cylinder heads, ' if v else 'Cylinder head, ')+n, 'head', *h); kind('intake_'+f, 'Intake manifold, '+n, 'intake', *i); kind('manifold_'+f, ('Exhaust manifolds, ' if v else 'Exhaust manifold, ')+n, 'manifold', *m)
for f, n, kg_, p in (('i4', '42PS four-cylinder', 19, 740), ('v6', '62P V6', 25, 980), ('v8', '82PS V8', 29, 1290), ('d4', '42DS diesel four', 24, 780), ('d6', '62DL diesel V6', 30, 1080)): kind(f'manifold_{f}t', 'Turbo kit, '+n, 'manifold', kg_, p)
# upgrades: <part>_s goes where the plain one goes. What they do to the engine: scripts/rigit_motor.as
for f, n, h, i, m in (('i4','four-cylinder',(15,420),(9,310),(6,240)), ('v6','V6',(23,780),(13,420),(9,330)), ('v8','V8',(31,1150),(15,560),(11,390)), ('d4','diesel four',(28,690),(9,260),(8,230)), ('d6','diesel V6',(43,1050),(13,380),(10,330))):
    v = f[0] == 'v' or f == 'd6'; n = {'v6': '62P V6', 'd4': '42DS diesel four'}.get(f, CODE[f]+' '+n)      # 62P: fits the small and the large one
    kind(f'head_{f}_s', ('Ported heads, ' if v else 'Ported head, ')+n, 'head', *h); kind(f'intake_{f}_s', ('Big plenum intake, ' if f[0] == 'd' else 'Twin carburetors, ')+n, 'intake', *i); kind(f'manifold_{f}_s', 'Headers, '+n, 'manifold', *m)
kind('manifold_d4t_s', 'Big turbo kit, 42DS diesel four', 'manifold', 27, 1480); kind('manifold_d6t_s', 'Big turbo kit, 62DL diesel V6', 'manifold', 34, 1950)
kind('starter', 'Starter motor', 'starter', 6, 85)
FAM_N = {'i4': '42PS four-cylinder', 'v6': '62P V6', 'v8': '82PS V8', 'd4': '42DS diesel four', 'd6': '62DL diesel V6'}
for f, kg_, p, q in (('i4',4,90,320), ('v6',5,140,460), ('v8',6,170,540), ('d4',5,120,380), ('d6',6,180,560)): kind('cams_'+f, 'Camshaft, '+FAM_N[f], 'cams', kg_, p); kind(f'cams_{f}_s', 'Sport camshaft, '+FAM_N[f], 'cams', kg_, q, 'cams_'+f)
for f, n in (('i4',360), ('v6',460), ('v8',540)): kind(f'intake_{f}f', 'Fuel injection, '+FAM_N[f], 'intake', 9, n)
for f, n, kg_ in (('i4',1180,17), ('v6',1450,21), ('v8',1720,24)): kind(f'intake_{f}c', 'Supercharger, '+FAM_N[f], 'intake', kg_, n)
kind('inj_pump_d4', 'Injection pump, 42DS', 'inj_pump', 9, 320, 'inj_d4'); kind('inj_pump_d4_s', 'Big injection pump, 42DS', 'inj_pump', 9, 780, 'inj_d4'); kind('inj_pump_d6', 'Injection pump, 62DL', 'inj_pump', 11, 460, 'inj_d6'); kind('inj_pump_d6_s', 'Big injection pump, 62DL', 'inj_pump', 11, 1050, 'inj_d6')
kind('serp_belt', 'Serpentine belt', 'serp_belt', 1, 32, 'belt_v6'); kind('serp_belt_x', 'Heavy duty serpentine belt', 'serp_belt', 1, 74, 'belt_v6'); kind('oil_filter', 'Oil filter', 'oil_filter', 1, 9, 'oilfilter_i4'); kind('air_filter', 'Air filter', 'air_filter', 1, 14); kind('ecu', 'Engine computer', 'ecu', 2, 240); kind('ecu_x', 'Programmable engine computer', 'ecu', 2, 680, 'ecu'); kind('fuel_pump', 'Electric fuel pump', 'fuel_pump', 2, 95)
kind('transfer', 'Transfer case', 'transfer', 38, 620); kind('shaft_front', 'Front driveshaft', 'shaft_front', 9, 140); kind('diff_front', 'Front differential', 'diff_front', 29, 480); kind('cv', 'Front axle shaft', 'cv_L cv_R', 8, 120, 'cv_L')
kind('radiator', 'Radiator', 'radiator', 14, 130); kind('battery', 'Battery', 'battery', 17, 70)
kind('exhaust', 'Exhaust system', 'exhaust', 20, 110, 'exhaust_1'); kind('exhaust_s', 'Sport exhaust', 'exhaust', 17, 340, 'exhaust_s_1'); kind('fuel_tank', 'Fuel tank', 'fuel_tank', 22, 120)
kind('trans', '4-speed automatic', 'trans', 70, 600); kind('trans_m5', '5-speed manual', 'trans', 48, 520); kind('driveshaft', 'Driveshaft', 'driveshaft', 14, 120, 'driveshaft_1')
kind('diff_273', 'Highway differential, 2.73', 'diff', 32, 350, 'diff'); kind('diff_342', 'Differential, 3.42', 'diff', 32, 260, 'diff'); kind('diff_410', 'Towing differential, 4.10', 'diff', 32, 350, 'diff')
kind('axle', 'Rear axle housing', 'axle', 78, 380)
kind('hub', 'Front arms and hub', 'hub_L hub_R', 24, 160, 'hub'); kind('coil', 'Front spring and shock', 'coil_L coil_R', 9, 95, 'coil_L')
kind('leaf', 'Leaf spring', 'leaf_L leaf_R', 18, 90, 'leaf_L'); kind('shock', 'Rear shock', 'shock_L shock_R', 4, 60, 'shock_L')
kind('coil_s', 'Sport spring and shock', 'coil_L coil_R', 9, 190, 'coil_L'); kind('coil_c', 'Comfort spring and shock', 'coil_L coil_R', 9, 150, 'coil_L'); kind('coil_o', 'Front coilover', 'coil_L coil_R', 9, 420, 'coil_L'); kind('leaf_t', 'Towing leaf spring', 'leaf_L leaf_R', 23, 180, 'leaf_L'); kind('leaf_s', 'Lowered leaf spring', 'leaf_L leaf_R', 17, 170, 'leaf_L'); kind('shock_s', 'Sport shock', 'shock_L shock_R', 4, 130, 'shock_L'); kind('shock_c', 'Comfort shock', 'shock_L shock_R', 4, 95, 'shock_L'); kind('hub_x', 'Adjustable arms and hub', 'hub_L hub_R', 24, 390, 'hub')
kind('lift_2', '2-inch lift kit', 'lift', 24, 420, units=2); kind('lift_4', '4-inch lift kit', 'lift', 38, 780, units=4); kind('lift_6', '6-inch lift kit', 'lift', 52, 1250, units=6)
kind('brake_front', 'Disc brake', 'brake_FR brake_FL', 12, 85, 'brake_FL'); kind('brake_rear', 'Drum brake', 'brake_RR brake_RL', 12, 75, 'brake_RL')
kind('pads', 'Brake pads, one wheel', 'pads_FR pads_FL pads_RR pads_RL', 3, 45)
WHEEL_SLOTS = 'wheel_FR wheel_FL wheel_RR wheel_RL'
for w_ in WHEELS: kind(w_, WHL.title(w_), WHEEL_SLOTS, WHL.kg(w_), WHL.price(w_))
kind('dash_u', 'U1500 dashboard', 'dash', 21, 230); kind('column_u', 'U1500 steering column', 'steering_column', 8, 95); kind('swheel_u', 'U1500 steering wheel', 'steering_wheel', 3, 60)
for sd in 'LR': kind('mirror_u'+sd, 'U1500 mirror, '+dict(L='left', R='right')[sd], 'mirror_'+sd, 2, 45, 'mirror_'+sd, needs=ANY_CAB+' '+ANY_SUV)
kind('panel_u', 'U1500 door panel, front', 'panel_FL panel_FR', 4, 50, 'panel_FL', needs=ANY_CAB+' '+ANY_SUV); kind('panel_ur', 'U1500 door panel, rear', 'panel_RL panel_RR', 4, 50, 'panel_RL', needs=' '.join(FOUR_DOORS)); kind('rack_u', 'U1500 steering rack', 'rack', 11, 210)
kind('swheel_sport', 'Sport steering wheel', 'steering_wheel', 2, 190); kind('swheel_wood', 'Wood steering wheel', 'steering_wheel', 2, 260)
for m, n, p in (('wood','wood',120),('silver','silver',95),('black','piano black',95)): kind('trim_'+m, 'Dash trim, '+n, 'trim', 1, p)
kind('headliner_soft', 'Headliner, plain cloth', 'headliner', 3, 85, 'headliner_soft_single'); kind('headliner_quilt', 'Headliner, diamond stitched', 'headliner', 4, 240, 'headliner_quilt_single')
kind('gauges', 'Three extra gauges', 'gauges', 1, 130); kind('nav', 'Navigation unit', 'nav', 1, 320); kind('cb', 'CB radio, 40 channels', 'cb', 2, 140); kind('antenna', 'CB antenna, 4 feet', 'antenna', 1, 45); kind('pa_horn', 'PA loudspeaker', 'pa', 2, 70); kind('stickers', 'Sticker pack', 'stickers', 0.1, 12)
# gear.py
kind('bumper_front_bull', 'Bull bar', 'bumper_front', 34, 290); kind('bumper_front_bar', 'Steel bumper with lights', 'bumper_front', 46, 520); kind('bumper_rear_step', 'Step bumper', 'bumper_rear', 26, 210); kind('bumper_rear_tube', 'Tube rear bumper', 'bumper_rear', 22, 240)
kind('roofrack', 'Roof rack', 'roof', 17, 230, 'roof_rack_single', needs=ANY_CAB)
kind('shell', 'Camper shell', 'topper', 68, 690, 'shell_long', needs=PLAIN_BED); kind('rack_ladder', 'Ladder rack', 'topper', 41, 380, 'rack_ladder_long', needs=PLAIN_BED); kind('rollbar', 'Roll bar with lamps', 'topper', 29, 340, 'rollbar_long', needs=PLAIN_BED); kind('camper', 'Camper', 'topper', 265, 5400, 'camper_long', needs='bed_long bed_xlong')
kind('steps_tube', 'Side steps, chrome tube', 'skirts', 12, 180, 'steps_tube_single', needs=ANY_CAB+' '+ANY_SUV); kind('steps_board', 'Running boards', 'skirts', 14, 220, 'steps_board_single', needs=ANY_CAB+' '+ANY_SUV)
kind('exhaust_d', 'Dual exhaust', 'exhaust', 25, 390, 'exhaust_d_1'); kind('exhaust_x', 'Side exit exhaust', 'exhaust', 16, 360, 'exhaust_x_1'); kind('exhaust_k', 'Exhaust stacks', 'exhaust', 38, 780, 'exhaust_k_0', needs=PLAIN_BED)
kind('wipers', 'Wiper blades', 'wipers', 1, 24)
SLOT = {s['id']: s for s in SLOTS}; KIND = {k['id']: k for k in KINDS}
# one line for the shop
ABOUT = dict(cab_single='Seats three in a row. Leaves the most frame for the bed.', cab_ext='Room for bags, tools or a jump seat behind the front seat.', cab_crew='Four doors, room for two rows. Rear doors and seats are sold separately.',
    cab_suv2='Closed body for the Short frame. Cargo floor and roof rack. Hatch and seats are sold separately.', cab_suv4='Closed body for the Long frame. Doors, hatch and seats are sold separately.', cab_suvx='Closed body for the Extended frame, room for three rows. Doors, hatch and seats are sold separately.',
    cab_van_panel='Closed body for the Long frame. Flat floor, no windows in the back. Takes van doors.', cab_van_panelx='Closed body for the Extended frame. The most room a U1500 can have.', cab_van_pass='Windows all round, for the Long frame. Takes van doors.', cab_van_passx='Windows all round, for the Extended frame. Takes van doors.',
    door_FL_van='Taller than the pickup door. Glass and mirror included.', door_FR_van='Taller than the pickup door. Glass and mirror included.', door_RR_vanp='Slides back along the right side.', door_RR_van='Slides back along the right side.', door_BL_van='Left half of the back, hinged at the corner.', door_BR_van='Right half of the back, hinged at the corner.',
    flare_front='Covers wide wheels. Bolts to a front fender, that wheel off.', flare_rear='Covers wide wheels. For pickup beds, SUV and van bodies.', bed_step_short='Narrow box, round fenders, a step on each side.', bed_step_long='Narrow box, round fenders, a step on each side.', bed_step_xlong='Narrow box, round fenders. Needs at least the Long frame.', tailgate_step='For step side beds.',
    lift_2='Spacers and blocks. Clears 33-inch tires.', lift_4='Drop brackets, blocks, long springs. Clears 35-inch tires.', lift_6='Drop brackets, new leaf springs, long shocks. A climb to get in.',
    wheel_wide='Deep dish, stock height. Sticks out of the fenders, wide flares or a step side bed cover it.', wheel_33='A bit taller than stock. Without a 2-inch lift it rubs on hard bumps.', wheel_35='The big one. Without a 4-inch lift it rubs on hard bumps, and it sticks out unless wide flares cover it.',
    seat="Wipes clean. You can't drive without a seat.", seat_cloth='Softer, with headrests. Warm in winter.', seat_bucket='Two seats and a console with cup holders.', seat_bucket_cloth='Two seats that hold you in the corners, and a console.', seat_leather='Sewn pleats, side bolsters, headrests, wood on the console. Takes dye like the others.', rear_bench_leather='The back row to match the leather buckets.',
    rear_bench='Second row for crew cabs, four-door SUVs and vans.', rear_bench_cloth='Second row for crew cabs, four-door SUVs and vans, with headrests.', rear_captain='Two armchairs for the second row.',
    bench_narrow='Fits between the wheel wells: two-door SUV, or the third row of a long SUV or a van.', bench_narrow_cloth='Fits between the wheel wells, with headrests: two-door SUV, or a third row.', seat_jump='For the space behind the seat of an extended cab.',
    sleeper='Folds down over the wheel well of an SUV or van. The rear seats have to be out.', hatch='Lifts up under the roof. For SUV bodies.', door_FL='Shell, glass and mirror, ready to hang.', door_FR='Shell, glass and mirror, ready to hang.', door_RL='For crew cabs and four-door SUVs.', door_RR='For crew cabs and four-door SUVs.',
    bumper_front_bull='A steel channel with tubes in front of grille and lights. Deer hate it.', bumper_front_bar='Plate steel, tow hooks, two lamps and a light bar. They come on with the headlights.', bumper_rear_step='A tread along the top and a step in the middle.', bumper_rear_tube='One bent tube, light and simple.',
    roofrack='A basket on four feet, for pickup cabs.', shell='Turns the bed into a trunk. Painted like the truck.', rack_ladder='For ladders, lumber and pipe. Reaches over the cab.', rollbar='Two hoops, braced, with four lamps on top.', camper='A bed over the cab and a door in the back. Park it, get in, sleep until morning. For long beds.',
    steps_tube='A bent tube on each side with a pad below every door.', steps_board='Flat aluminum tread on each side.', exhaust_d='Splits behind the muffler, one tip on each side. Deeper.', exhaust_x='Comes out in front of the right rear wheel. Short, light and loud.', exhaust_k='Two chrome stacks through the front of the bed. Nobody will have to ask what you drive.', wipers='A pair. Change them when they squeak.',
    hood='One piece, no scoops.', nose='Grille, headlights and turn signals in one piece.', nose_x='Bright grille with a frame, clear turn signals.', nose_s='Black grille, headlights set in black.', nose_r='One round lamp on each side, in the color of the truck.', nose_q='Two small round lamps on each side, upright grille.', fender_L='Bolts on beside the hood, inner liner included.', fender_R='Bolts on beside the hood, inner liner included.',
    bumper_front='Chromed steel.', bumper_rear='Chromed steel, bolts to the frame rails.', bed_short='Fits every frame. Handy in town.', bed_long='The stock bed.', bed_xlong='For long loads. Needs at least the Long frame.',
    bed_flat='Open deck with a headboard.', bed_tow='Lifts a dead truck by one end and tows it.', bed_fifth='Kingpin plate for gooseneck trailers.', tailgate='For pickup beds.',
    engine_i4='What it left the factory with. Bare block.', engine_v6s='Six small cylinders. Smooth, light, and happy to rev. Bare block.', engine_v6='Smoother and stronger than the four, lighter than the V8. Bare block.', engine_v8='Much more pull, for towing and heavy loads. Bare block.',
    engine_d4='Slow, steady and easy on fuel. Bare block.', engine_d6='Heavy and patient, strong off idle. Bare block.',
    head_i4='Valves, cam and cover, ready to bolt on.', head_v6='Both sides, valves and covers included.', head_v8='Both sides, valves and covers included.', head_d4='Valves, injectors and fuel lines included.', head_d6='Both sides, with injectors and fuel lines.',
    intake_i4='Log, carburetor and air cleaner.', intake_v6='Sits in the valley, with carburetor and air cleaner.', intake_v8='Sits in the valley, with carburetor and air cleaner.', intake_d4='Plain cast log. The air filter comes with it.', intake_d6='Sits in the valley. The air filter comes with it.',
    manifold_i4='Cast iron, with the pipe down to the exhaust.', manifold_v6='Both sides, with the pipes down to the exhaust.', manifold_v8='Both sides, with the pipes down to the exhaust.', manifold_d4='Cast iron, with the pipe down to the exhaust.', manifold_d6='Both sides, with the pipes down to the exhaust.',
    manifold_d4t='Turbo, manifold and boost pipe. Turns a 42DS into a 42DST: twice the pull from low down.', manifold_d6t='Turbo, manifolds and boost pipe. Turns a 62DL into a 62DLT, the strongest there is.', manifold_i4t='Turbo, manifold and boost pipe. The four pulls like a six, once it spins.', manifold_v6t='Twin turbo: one on each side behind the heads, so they spin up early. Fits the small and the large V6.', manifold_v8t='Turbo behind the engine, fed from both sides. Bring good tires.', starter='One fits every engine.', radiator='Keeps the engine from overheating.', battery='No battery, no start.', exhaust='One pipe, engine to tail. Cut to your frame.',
    fuel_tank='16 gallons, straps included.', trans='Torque converter, overdrive, shifts for itself.', trans_m5='Clutch pedal and floor shifter included. Lighter, and you decide.', driveshaft='Transmission to rear axle. Cut to your frame.', diff_273='Lower revs on the highway, slower off the line.', diff_342='The stock gearing.',
    diff_410='Pulls hard with a trailer, revs high on the highway.', axle='Bare housing. Differential and brakes are separate.', hub='Arms, knuckle and tie rod for one front corner.', coil='Spring over shock for one front corner.',
    leaf='One rear leaf pack.', shock='One rear shock.', brake_front='Disc and caliper for one front wheel. Pads are separate.', brake_rear='Drum for one rear wheel. Pads are separate.', pads="One wheel's worth. Fits front and rear.", wheel='Steel rim with a new tire.')
for f, n in FAM_N.items():
    ABOUT['cams_'+f] = 'As it left the factory.'; ABOUT[f'cams_{f}_s'] = 'Longer duration, more lift. Wakes up in the upper half, idles rough.' if f[0] != 'd' else 'More lift. A little more of everything.'
    if f[0] != 'd': ABOUT[f'intake_{f}f'] = 'Manifold, throttle, rail and injectors. Needs the engine computer and the electric pump too.'; ABOUT[f'intake_{f}c'] = 'Blower, belt and carburetor in one kit. Pulls from idle, drinks accordingly.'
    else: ABOUT['inj_pump_'+f] = 'Meters the fuel for every cylinder.'; ABOUT[f'inj_pump_{f}_s'] = 'Turned up. More fuel, more pull, more smoke.'
ABOUT.update(serp_belt='One belt for everything up front. Fits every engine there is.', serp_belt_x='More ribs, stronger cords. Lasts three times as long.', oil_filter='Screws on. Fits every engine there is.', air_filter='Paper element. Lasts longer on paved roads.', ecu='Sets itself up for whatever is bolted on.', ecu_x='The same, and you can get in: redline, two-step.', fuel_pump='Sits on the frame rail and hums.', transfer='Bolts to the tail of the transmission.', shaft_front='Two joints, one tube.', diff_front='Housing, gears and brackets.', cv='Joints and boots included. Fits either side.',
    coil_s='Stiffer, a little lower. Corners flatter.', coil_c='Soft. Soaks up the washboard.', coil_o='Threaded body: set the height yourself.', leaf_t='Two extra leaves. Carries a load without squatting.', leaf_s='An inch and a half lower at the back.', shock_s='Firm. Keeps the axle on the road.', shock_c='Easy going.', hub_x='Upper arm on a thread: set the camber.')
ABOUT.update(dash_u='Gauges, radio, glove box.', column_u='Shaft, shift lever and pedals.', swheel_u='Three spokes, black. The one it came with.', mirror_uL='Chrome.', mirror_uR='Chrome. Objects are closer than you think.', panel_u='One door. Fits left and right.', panel_ur='One door. For cabs with four.', rack_u='New seals, no play.',
    swheel_sport='Small, thick, three drilled spokes. Fits anything.', swheel_wood='Real wood, riveted. Fits anything.', trim_wood='Real wood. Sticks on in ten minutes.', trim_silver='Brushed, like on the expensive ones.', trim_black='Shiny. Shows every fingerprint.',
    headliner_soft='For a roof that sags. Dye it any color.', headliner_quilt='Sewn in diamonds. Dye it any color.', gauges='Boost, oil pressure, water. For people who worry.', nav='A map on the dash that turns with you. Shows the way you set on the phone.', cb='Listen in on who saw a patrol car, and where. Needs an antenna.',
    antenna='The CB hears nothing without it.', pa_horn='Hangs under the hood, plugs into the CB.', stickers='Four of them, already crooked.')
for f in ('i4','v6','v8','d4','d6'):
    ABOUT[f'head_{f}_s'] = 'Bigger injectors, better breathing. Pulls harder everywhere.' if f[0] == 'd' else 'Bigger valves, smoother ports. More up top, and revs higher.'
    ABOUT[f'intake_{f}_s'] = 'Wider and shorter. More air, more pull at speed.' if f[0] == 'd' else 'Two carburetors under one filter. Strong up top, a little lazier down low.'
    ABOUT[f'manifold_{f}_s'] = 'A pipe of its own for every cylinder. A bit more of everything, and a better sound.'
for f in ('d4t','d6t'): ABOUT[f'manifold_{f}_s'] = 'A lot more pull once it spins, and a longer wait until it does.'
ABOUT['exhaust_s'] = 'Straight through, two tips. A little more power, a lot more noise.'
assert set(ABOUT) == set(KIND)

def FAM(f): return 'v6' if f == 'v6s' else f
def FAMILY(engine):
    """what bolts to an engine: engine_d4 -> head_d4, intake_d4, manifold_d4"""
    f = FAM(engine[7:]); return dict(head='head_'+f, intake='intake_'+f, manifold='manifold_'+f, starter='starter', cams='cams_'+f, **(dict(inj_pump='inj_pump_'+f) if f[0] == 'd' else {}))
STOCK = dict(cab='cab_single', bed='bed_long', engine='engine_i4', diff='diff_342')
# what a body has room for behind the front seat; the first one is what it came with, '-' stands for: empty
ROOM = dict(cab_ext=dict(seat_rear='seat_jump'), cab_crew=dict(seat_rear='rear_bench rear_bench_cloth rear_bench_leather rear_captain'),
    cab_suv2=dict(hatch='hatch', seat_rear='bench_narrow bench_narrow_cloth', sleeper='- sleeper'),
    cab_suv4=dict(hatch='hatch', seat_rear='rear_bench rear_bench_cloth rear_bench_leather rear_captain', sleeper='- sleeper'),
    cab_suvx=dict(hatch='hatch', seat_rear='rear_bench rear_bench_cloth rear_bench_leather rear_captain', seat_third='bench_narrow bench_narrow_cloth', sleeper='- sleeper'),
    **{'cab_'+v: dict(seat_rear=q+'rear_bench rear_bench_cloth rear_bench_leather rear_captain', seat_third=q+'bench_narrow bench_narrow_cloth', sleeper='- sleeper') for v in VANS for q in ('' if 'pass' in v else '- ',)})
INSIDE = ('seat_rear', 'seat_third', 'sleeper', 'hatch')
# where those seats stand in each body: (x, z) added to the model, see interior.py
PLACE = {('cab_suv2','seat_rear'): (AX(0)-.60, .70), ('cab_suvx','seat_third'): (AX(3)-.58, .70),
    **{('cab_'+v, 'seat_rear'): (.10, .23) for v in VANS}, **{('cab_'+v, 'seat_third'): (AX(n)-.45, .70) for v, n in VANS.items()}}
# floors that take cargo: front edge, back edge, height, half width, ceiling; and the axle, for the wheel wells. Truck coordinates
HOLD = dict(cab_ext=([(2.05, XBK(1)-.04, .47, .80, 1.62)], 0), cab_crew=([(2.05, XBK(2)-.05, .47, .80, 1.62)], 0),
    cab_suv2=([(AX(0)-.60, XR(0)-.06, .70, .58, 1.68)], AX(0)),
    cab_suv4=([(2.05, AX(2)-.64, .47, .80, 1.68), (AX(2)-.60, XR(2)-.06, .70, .58, 1.68)], AX(2)),
    cab_suvx=([(2.05, AX(3)-.64, .47, .80, 1.68), (AX(3)-.60, XR(3)-.06, .70, .58, 1.68)], AX(3)), **{'cab_'+v: ([(2.13, XR(n)-.05, .70, .57, 1.92)], AX(n)) for v, n in VANS.items()})
SEAT_END = {('cab_suv2','seat_rear'): AX(0)+.13, ('cab_suvx','seat_third'): AX(3)+.15, **{('cab_'+v, 'seat_rear'): 3.12 for v in VANS}, **{('cab_'+v, 'seat_third'): AX(n)+.32 for v, n in VANS.items()}}      # cargo starts behind the last seat (else at 3.02)
def closed(cab): return (cab or '')[4:] in SUVS or (cab or '')[4:] in VANS      # reaches the tail: no bed behind it
def stock(**over):
    """slot -> kind for a complete truck"""
    out = {}; body = {i: over[i] if i in over else STOCK[i] for i in ('cab', 'bed')}
    if closed(body['cab']): body['bed'] = None
    for s in SLOTS:
        i = s['id']; fits = [k['id'] for k in KINDS if i in k['slots'] and (not k['needs'] or body['cab'] in k['needs'] or body['bed'] in k['needs'])]
        if i == 'bed' and not body['bed'] or i not in over and s['opt'] and i != 'wipers' or not fits: continue
        k = over[i] if i in over else STOCK.get(i) or fits[0]
        if k: out[i] = k
    if 'inj_pump' not in FAMILY(out.get('engine') or 'engine_i4'): out.pop('inj_pump', 0)
    for i, k in FAMILY(out['engine']).items() if 'engine' in out else ():
        if i not in over: out[i] = k
    for i in INSIDE:
        out.pop(i, 0); k = (over[i] or '-') if i in over else ROOM.get(out.get('cab'), {}).get(i, '-').split()[0]
        if k != '-': out[i] = k
    return out
def turbo_on(fitted): return bool(__import__('re').fullmatch(r'manifold_..t(_s)?', fitted.get('manifold') or ''))
FWD = ('transfer', 'shaft_front', 'diff_front', 'cv_L', 'cv_R')
def config(n, fitted): return '+'.join(['f%d' % n]+(['turbo'] if turbo_on(fitted) else [])+['4wd']*all(fitted.get(s) for s in FWD)+sorted(set(fitted) | set(fitted.values()) | {f'{s}.{q}' for s, k in fitted.items() if s[:6] == 'wheel_' for q in (k, WHL.WHEELS[k][1])}))      # which corner has which wheel, and which tire is on that
WIDE = dict(flare_FL='flare_front', flare_FR='flare_front', flare_RL='flare_rear', flare_RR='flare_rear')
# ready-made trucks for the vehicle list and for traffic: name, frame, changes from stock
PRESETS = [('Standard', 1, {}), ('Short_bed', 0, dict(bed='bed_short')), ('Extended_cab', 2, dict(cab='cab_ext', engine='engine_v6')), ('Crew_cab_short_bed', 2, dict(cab='cab_crew', bed='bed_short', engine='engine_v8')),
           ('Crew_cab_long_bed', 3, dict(cab='cab_crew', engine='engine_v8')), ('Extra_long_bed', 2, dict(bed='bed_xlong', engine='engine_d6')), ('Flatbed', 1, dict(bed='bed_flat', engine='engine_d4', manifold='manifold_d4t')),
           ('Tow_truck', 1, dict(bed='bed_tow', engine='engine_v8', diff='diff_410')), ('Fifth_wheel', 3, dict(cab='cab_crew', bed='bed_fifth', engine='engine_d6', manifold='manifold_d6t', diff='diff_410')), ('SUV_two_door', 0, dict(cab='cab_suv2', engine='engine_v6')), ('SUV_four_door', 2, dict(cab='cab_suv4', engine='engine_v8')), ('SUV_long', 3, dict(cab='cab_suvx', engine='engine_v8')), ('Bare_frame', 1, {s['id']: None for s in SLOTS}),
           ('Step_side', 0, dict(bed='bed_step_short', engine='engine_v6s')), ('Step_side_long', 1, dict(bed='bed_step_long', engine='engine_v8')), ('Panel_van', 2, dict(cab='cab_van_panel', engine='engine_d4')), ('Passenger_van', 3, dict(cab='cab_van_passx', engine='engine_v8', door_RR='door_RR_van')),
           ('Lifted', 1, dict(lift='lift_4', engine='engine_v8', diff='diff_410', **dict.fromkeys(WHEEL_SLOTS.split(), 'wheel_33'))), ('Wide_and_tall', 2, dict(cab='cab_crew', bed='bed_short', lift='lift_6', engine='engine_v8', diff='diff_410', **WIDE, **dict.fromkeys(WHEEL_SLOTS.split(), 'wheel_35'))),
           ('Four_wheel_drive', 1, dict(lift='lift_2', engine='engine_v8', transfer='transfer', shaft_front='shaft_front', diff_front='diff_front', cv_L='cv', cv_R='cv', **dict.fromkeys(WHEEL_SLOTS.split(), 'wheel_33')))]
