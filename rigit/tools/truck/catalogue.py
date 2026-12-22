"""Every place on the truck a part can go, and every part that can go there. One list, used by the truck file,
the item pack and the scripts."""
from dims import *

# slot, title, group, what must be off before you can get at it, what must be on before it can be fitted, how it is reached
#   reach: '' standing beside it, 'up' truck raised, 'air' that wheel off the ground
CORNERS = [('FR','front right'),('FL','front left'),('RR','rear right'),('RL','rear left')]
SLOTS = []
def slot(id, title, group, off='', on='', reach=''): SLOTS.append(dict(id=id, title=title, group=group, off=off.split(), on=on.split(), reach=reach))
slot('cab',         'Cab',                 'Cab',       'door_FL door_FR door_RL door_RR hatch seat seat_rear seat_third sleeper')
slot('seat',        'Front seat',          'Cab',       '', 'cab')                       # seats go in and out through an open door, checked in the script
slot('seat_rear',   'Rear seat',           'Cab',       'sleeper', 'cab')                # what fits where: ROOM below
slot('seat_third',  'Third row seat',      'Cab',       'sleeper', 'cab')
slot('sleeper',     'Fold-down bed',       'Cab',       'seat_rear seat_third', 'cab')
slot('door_FL',     'Left door',           'Body',      '', 'cab')
slot('door_FR',     'Right door',          'Body',      '', 'cab')
slot('door_RL',     'Rear left door',      'Body',      '', 'cab')
slot('door_RR',     'Rear right door',     'Body',      '', 'cab')
slot('hatch',       'Hatch',               'Body',      '', 'cab')
slot('hood',        'Hood',                'Body')
slot('nose',        'Grille and headlights','Body',     'hood')
slot('fender_L',    'Left fender',         'Body')
slot('fender_R',    'Right fender',        'Body')
slot('bumper_front','Front bumper',        'Body')
slot('bumper_rear', 'Rear bumper',         'Body')
slot('bed',         'Bed',                 'Beds',      'tailgate')
slot('tailgate',    'Tailgate',            'Body',      '', 'bed')
slot('engine',      'Engine',              'Engine bay','hood radiator')
slot('radiator',    'Radiator',            'Engine bay','hood')
slot('battery',     'Battery',             'Engine bay','hood')
slot('exhaust',     'Exhaust',             'Engine bay','', '', 'up')
slot('fuel_tank',   'Fuel tank',           'Engine bay','', '', 'up')
slot('trans',       'Transmission',        'Drivetrain','driveshaft', '', 'up')
slot('driveshaft',  'Driveshaft',          'Drivetrain','', 'trans axle', 'up')
slot('diff',        'Differential',        'Drivetrain','driveshaft', 'axle', 'up')
slot('axle',        'Rear axle housing',   'Drivetrain','wheel_RL wheel_RR brake_RL brake_RR diff driveshaft leaf_L leaf_R shock_L shock_R', '', 'up')
for s, n in (('L','left'),('R','right')):
    slot('hub_'+s,  'Front %s arms and hub' % n, 'Suspension', f'wheel_F{s} pads_F{s} brake_F{s} coil_{s}', '', 'up')
    slot('coil_'+s, 'Front %s spring and shock' % n, 'Suspension', f'wheel_F{s}', f'hub_{s}', 'up')
    slot('leaf_'+s, 'Rear %s leaf spring' % n, 'Suspension', f'wheel_R{s}', 'axle', 'up')
    slot('shock_'+s,'Rear %s shock' % n, 'Suspension', '', 'axle', 'up')
for c, n in CORNERS:
    slot('brake_'+c, n.capitalize()+' brake', 'Brakes', f'wheel_{c} pads_{c}', ('hub_'+c[1]) if c[0] == 'F' else 'axle', 'air')
for c, n in CORNERS: slot('pads_'+c, n.capitalize()+' brake pads', 'Brakes', f'wheel_{c}', 'brake_'+c, 'air')
for c, n in CORNERS: slot('wheel_'+c, n.capitalize()+' wheel', 'Wheels', '', 'brake_'+c, 'air')

# kind (= item name), title, slots it fits, kg, price, meshes
KINDS = []
def kind(id, title, slots, kg, price, mesh=None, units=0, power=0): KINDS.append(dict(id=id, title=title, slots=slots.split(), kg=kg, price=price, mesh=id if mesh is None else mesh, units=units, power=power))
kind('cab_single', 'Single cab',   'cab', 300,  900, units=0)
kind('cab_ext',    'Extended cab', 'cab', 360, 1300, units=1)
kind('cab_crew',   'Crew cab',     'cab', 430, 1800, units=2)
kind('cab_suv2',   'SUV body, two doors',       'cab', 430, 2300, units=0)              # closed bodies: they take the whole frame, and only the one they were made for
kind('cab_suv4',   'SUV body, four doors',      'cab', 560, 3100, units=2)
kind('cab_suvx',   'SUV body, long wheelbase',  'cab', 640, 3700, units=3)
kind('seat', 'Bench seat, vinyl', 'seat', 24, 90); kind('seat_cloth', 'Bench seat, cloth', 'seat', 27, 160); kind('seat_bucket', 'Bucket seats, vinyl', 'seat', 34, 240); kind('seat_bucket_cloth', 'Bucket seats, cloth', 'seat', 36, 310)
kind('rear_bench', 'Rear bench, vinyl', 'seat_rear', 26, 110); kind('rear_bench_cloth', 'Rear bench, cloth', 'seat_rear', 29, 180); kind('rear_captain', 'Captain chairs, cloth', 'seat_rear', 38, 340)
kind('bench_narrow', 'Narrow bench, vinyl', 'seat_rear seat_third', 19, 95); kind('bench_narrow_cloth', 'Narrow bench, cloth', 'seat_rear seat_third', 21, 150); kind('seat_jump', 'Jump seat', 'seat_rear', 14, 60)
kind('sleeper', 'Fold-down bed', 'sleeper', 32, 260)
for d, t in (('FL','Left door'),('FR','Right door'),('RL','Rear left door'),('RR','Rear right door')): kind('door_'+d, t, 'door_'+d, 28, 210)
kind('hatch', 'Rear hatch', 'hatch', 36, 280); kind('hood', 'Hood', 'hood', 22, 180); kind('nose', 'Grille and headlights', 'nose', 20, 190)
kind('fender_L', 'Left fender', 'fender_L', 14, 120); kind('fender_R', 'Right fender', 'fender_R', 14, 120)
kind('bumper_front', 'Front bumper', 'bumper_front', 20, 110); kind('bumper_rear', 'Rear bumper', 'bumper_rear', 20, 110)
kind('bed_short', 'Short bed',       'bed', 150,  550, units=0)
kind('bed_long',  'Long bed',        'bed', 180,  650, units=1)
kind('bed_xlong', 'Extra long bed',  'bed', 210,  800, units=2)
kind('bed_flat',  'Flatbed',         'bed', 230,  750, units=1)
kind('bed_tow',   'Tow bed with boom','bed', 420, 2400, units=1)
kind('bed_fifth', 'Fifth wheel bed', 'bed', 300, 1600, units=1)
kind('tailgate', 'Tailgate', 'tailgate', 24, 150)
kind('engine_i4', '2.4 four-cylinder', 'engine', 135,  700, power=1)
kind('engine_v8', '5.2 V8',            'engine', 250, 2200, power=2)
kind('radiator', 'Radiator', 'radiator', 14, 130); kind('battery', 'Battery', 'battery', 17, 70)
kind('exhaust', 'Exhaust system', 'exhaust', 20, 110, 'exhaust_1'); kind('fuel_tank', 'Fuel tank', 'fuel_tank', 22, 120)
kind('trans', '4-speed automatic', 'trans', 70, 600); kind('trans_m5', '5-speed manual', 'trans', 48, 520); kind('driveshaft', 'Driveshaft', 'driveshaft', 14, 120, 'driveshaft_1')
kind('diff_273', 'Highway differential, 2.73', 'diff', 32, 350, 'diff'); kind('diff_342', 'Differential, 3.42', 'diff', 32, 260, 'diff'); kind('diff_410', 'Towing differential, 4.10', 'diff', 32, 350, 'diff')
kind('axle', 'Rear axle housing', 'axle', 78, 380)
kind('hub', 'Front arms and hub', 'hub_L hub_R', 24, 160, 'hub'); kind('coil', 'Front spring and shock', 'coil_L coil_R', 9, 95, 'coil_L')
kind('leaf', 'Leaf spring', 'leaf_L leaf_R', 18, 90, 'leaf_L'); kind('shock', 'Rear shock', 'shock_L shock_R', 4, 60, 'shock_L')
kind('brake_front', 'Disc brake', 'brake_FR brake_FL', 12, 85, 'brake_FL'); kind('brake_rear', 'Drum brake', 'brake_RR brake_RL', 12, 75, 'brake_RL')
kind('pads', 'Brake pads, one wheel', 'pads_FR pads_FL pads_RR pads_RL', 3, 45)
kind('wheel', 'Wheel with new tyre', 'wheel_FR wheel_FL wheel_RR wheel_RL', 26, 140)
SLOT = {s['id']: s for s in SLOTS}; KIND = {k['id']: k for k in KINDS}
# one line for the shop
ABOUT = dict(cab_single='Seats three in a row. Leaves the most frame for the bed.', cab_ext='Room for bags, tools or a jump seat behind the front seat.', cab_crew='Four doors, room for two rows. Rear doors and seats are sold separately.',
    cab_suv2='Closed body for the Short frame. Cargo floor and roof rack. Hatch and seats are sold separately.', cab_suv4='Closed body for the Long frame. Doors, hatch and seats are sold separately.', cab_suvx='Closed body for the Extended frame, room for three rows. Doors, hatch and seats are sold separately.',
    seat="Wipes clean. You can't drive without a seat.", seat_cloth='Softer, with headrests. Warm in winter.', seat_bucket='Two seats and a console with cup holders.', seat_bucket_cloth='Two seats that hold you in the corners, and a console.',
    rear_bench='Second row for crew cabs and four-door SUVs.', rear_bench_cloth='Second row for crew cabs and four-door SUVs, with headrests.', rear_captain='Two armchairs for the second row.',
    bench_narrow='Fits between the wheel wells: the two-door SUV, or the third row of the long one.', bench_narrow_cloth='Fits between the wheel wells, with headrests. Two-door SUV or third row.', seat_jump='For the space behind the seat of an extended cab.',
    sleeper='Folds down over the wheel well of an SUV. The rear seats have to be out.', hatch='Lifts up under the roof. For SUV bodies.', door_FL='Shell, glass and mirror, ready to hang.', door_FR='Shell, glass and mirror, ready to hang.', door_RL='For crew cabs and four-door SUVs.', door_RR='For crew cabs and four-door SUVs.',
    hood='One piece, no scoops.', nose='Grille, headlights and turn signals in one piece.', fender_L='Bolts on beside the hood, inner liner included.', fender_R='Bolts on beside the hood, inner liner included.',
    bumper_front='Chromed steel.', bumper_rear='Chromed steel, bolts to the frame rails.', bed_short='Fits every frame. Handy in town.', bed_long='The stock bed.', bed_xlong='For long loads. Needs at least the Long frame.',
    bed_flat='Open deck with a headboard.', bed_tow='Lifts a dead truck by one end and tows it.', bed_fifth='Kingpin plate for gooseneck trailers.', tailgate='For pickup beds.',
    engine_i4='What it left the factory with.', engine_v8='Much more pull, for towing and heavy loads.', radiator='Keeps the engine from overheating.', battery='No battery, no start.', exhaust='One pipe, engine to tail. Cut to your frame.',
    fuel_tank='60 liters, straps included.', trans='Torque converter, overdrive, shifts for itself.', trans_m5='Clutch pedal and floor shifter included. Lighter, and you decide.', driveshaft='Transmission to rear axle. Cut to your frame.', diff_273='Lower revs on the highway, slower off the line.', diff_342='The stock gearing.',
    diff_410='Pulls hard with a trailer, revs high on the highway.', axle='Bare housing. Differential and brakes are separate.', hub='Arms, knuckle and tie rod for one front corner.', coil='Spring over shock for one front corner.',
    leaf='One rear leaf pack.', shock='One rear shock.', brake_front='Disc and caliper for one front wheel. Pads are separate.', brake_rear='Drum for one rear wheel. Pads are separate.', pads="One wheel's worth. Fits front and rear.", wheel='Steel rim with a new tyre.')
assert set(ABOUT) == set(KIND)

FOUR_DOORS = ('cab_crew', 'cab_suv4', 'cab_suvx')
STOCK = dict(cab='cab_single', bed='bed_long', engine='engine_i4', diff='diff_342')
# what a body has room for behind the front seat; the first one is what it came with, '-' stands for: empty
ROOM = dict(cab_ext=dict(seat_rear='seat_jump'), cab_crew=dict(seat_rear='rear_bench rear_bench_cloth rear_captain'),
    cab_suv2=dict(hatch='hatch', seat_rear='bench_narrow bench_narrow_cloth', sleeper='- sleeper'),
    cab_suv4=dict(hatch='hatch', seat_rear='rear_bench rear_bench_cloth rear_captain', sleeper='- sleeper'),
    cab_suvx=dict(hatch='hatch', seat_rear='rear_bench rear_bench_cloth rear_captain', seat_third='bench_narrow bench_narrow_cloth', sleeper='- sleeper'))
INSIDE = ('seat_rear', 'seat_third', 'sleeper', 'hatch')
# where those seats stand in each body: (x, z) added to the model, see interior.py
PLACE = {('cab_suv2','seat_rear'): (AX(0)-.60, .70), ('cab_suvx','seat_third'): (AX(3)-.58, .70)}
# floors that take cargo: front edge, back edge, height, half width, ceiling; and the axle, for the wheel wells. Truck coordinates
HOLD = dict(cab_ext=([(2.05, XBK(1)-.04, .47, .80, 1.62)], 0), cab_crew=([(2.05, XBK(2)-.05, .47, .80, 1.62)], 0),
    cab_suv2=([(AX(0)-.60, XR(0)-.06, .70, .58, 1.68)], AX(0)),
    cab_suv4=([(2.05, AX(2)-.64, .47, .80, 1.68), (AX(2)-.60, XR(2)-.06, .70, .58, 1.68)], AX(2)),
    cab_suvx=([(2.05, AX(3)-.64, .47, .80, 1.68), (AX(3)-.60, XR(3)-.06, .70, .58, 1.68)], AX(3)))
SEAT_END = {('cab_suv2','seat_rear'): AX(0)+.13, ('cab_suvx','seat_third'): AX(3)+.15}      # cargo starts behind the last seat (else at 3.02)
def stock(**over):
    """slot -> kind for a complete truck"""
    out = {}
    for s in SLOTS:
        i = s['id']; k = over[i] if i in over else STOCK.get(i) or next(k['id'] for k in KINDS if i in k['slots'])
        if k: out[i] = k
    for i in INSIDE:
        out.pop(i, 0); k = (over[i] or '-') if i in over else ROOM.get(out.get('cab'), {}).get(i, '-').split()[0]
        if k != '-': out[i] = k
    if out.get('cab', '').startswith('cab_suv'): out.pop('bed', 0)
    if out.get('cab') not in FOUR_DOORS: out.pop('door_RL', 0); out.pop('door_RR', 0)
    if out.get('bed') not in ('bed_short','bed_long','bed_xlong'): out.pop('tailgate', 0)
    return out
def config(n, fitted): return '+'.join(['f%d' % n]+sorted(set(fitted) | set(fitted.values())))
# ready-made trucks for the vehicle list and for traffic: name, frame, changes from stock
PRESETS = [('Standard', 1, {}), ('Short_bed', 0, dict(bed='bed_short')), ('Extended_cab', 2, dict(cab='cab_ext')), ('Crew_cab_short_bed', 2, dict(cab='cab_crew', bed='bed_short', engine='engine_v8')),
           ('Crew_cab_long_bed', 3, dict(cab='cab_crew', engine='engine_v8')), ('Extra_long_bed', 2, dict(bed='bed_xlong')), ('Flatbed', 1, dict(bed='bed_flat')),
           ('Tow_truck', 1, dict(bed='bed_tow', engine='engine_v8', diff='diff_410')), ('Fifth_wheel', 3, dict(cab='cab_crew', bed='bed_fifth', engine='engine_v8', diff='diff_410')), ('SUV_two_door', 0, dict(cab='cab_suv2')), ('SUV_four_door', 2, dict(cab='cab_suv4', engine='engine_v8')), ('SUV_long', 3, dict(cab='cab_suvx', engine='engine_v8')), ('Bare_frame', 1, {s['id']: None for s in SLOTS})]
