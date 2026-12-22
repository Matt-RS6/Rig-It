"""Every place on the truck a part can go, and every part that can go there. One list, used by the truck file,
the item pack and the scripts."""
from dims import *

# slot, title, group, what must be off before you can get at it, what must be on before it can be fitted, how it is reached
#   reach: '' standing beside it, 'up' truck raised, 'air' that wheel off the ground
CORNERS = [('FR','front right'),('FL','front left'),('RR','rear right'),('RL','rear left')]
SLOTS = []
def slot(id, title, group, off='', on='', reach=''): SLOTS.append(dict(id=id, title=title, group=group, off=off.split(), on=on.split(), reach=reach))
slot('cab',         'Cab',                 'Cab',       'door_FL door_FR door_RL door_RR seat')
slot('seat',        'Bench seat',          'Cab',       '', 'cab')                       # one front door has to be off, checked in the script
slot('door_FL',     'Left door',           'Body',      '', 'cab')
slot('door_FR',     'Right door',          'Body',      '', 'cab')
slot('door_RL',     'Rear left door',      'Body',      '', 'cab')
slot('door_RR',     'Rear right door',     'Body',      '', 'cab')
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
kind('seat', 'Bench seat', 'seat', 24, 90)
for d, t in (('FL','Left door'),('FR','Right door'),('RL','Rear left door'),('RR','Rear right door')): kind('door_'+d, t, 'door_'+d, 28, 210)
kind('hood', 'Hood', 'hood', 22, 180); kind('nose', 'Grille and headlights', 'nose', 20, 190)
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
kind('trans', '4-speed transmission', 'trans', 70, 600); kind('driveshaft', 'Driveshaft', 'driveshaft', 14, 120, 'driveshaft_1')
kind('diff_273', 'Highway differential, 2.73', 'diff', 32, 350, 'diff'); kind('diff_342', 'Differential, 3.42', 'diff', 32, 260, 'diff'); kind('diff_410', 'Towing differential, 4.10', 'diff', 32, 350, 'diff')
kind('axle', 'Rear axle housing', 'axle', 78, 380)
kind('hub', 'Front arms and hub', 'hub_L hub_R', 24, 160, 'hub'); kind('coil', 'Front spring and shock', 'coil_L coil_R', 9, 95, 'coil_L')
kind('leaf', 'Leaf spring', 'leaf_L leaf_R', 18, 90, 'leaf_L'); kind('shock', 'Rear shock', 'shock_L shock_R', 4, 60, 'shock_L')
kind('brake_front', 'Disc brake', 'brake_FR brake_FL', 12, 85, 'brake_FL'); kind('brake_rear', 'Drum brake', 'brake_RR brake_RL', 12, 75, 'brake_RL')
kind('pads', 'Brake pads, one wheel', 'pads_FR pads_FL pads_RR pads_RL', 3, 45)
kind('wheel', 'Wheel with new tyre', 'wheel_FR wheel_FL wheel_RR wheel_RL', 26, 140)
SLOT = {s['id']: s for s in SLOTS}; KIND = {k['id']: k for k in KINDS}

STOCK = dict(cab='cab_single', bed='bed_long', engine='engine_i4', diff='diff_342')
def stock(**over):
    """slot -> kind for a complete truck"""
    out = {}
    for s in SLOTS:
        i = s['id']; k = over[i] if i in over else STOCK.get(i) or next(k['id'] for k in KINDS if i in k['slots'])
        if k: out[i] = k
    if out.get('cab') != 'cab_crew': out.pop('door_RL', 0); out.pop('door_RR', 0)
    if out.get('bed') not in ('bed_short','bed_long','bed_xlong'): out.pop('tailgate', 0)
    return out
def config(n, fitted): return '+'.join(['f%d' % n]+sorted(set(fitted) | set(fitted.values())))
# ready-made trucks for the vehicle list and for traffic: name, frame, changes from stock
PRESETS = [('Standard', 1, {}), ('Short_bed', 0, dict(bed='bed_short')), ('Extended_cab', 2, dict(cab='cab_ext')), ('Crew_cab_short_bed', 2, dict(cab='cab_crew', bed='bed_short', engine='engine_v8')),
           ('Crew_cab_long_bed', 3, dict(cab='cab_crew', engine='engine_v8')), ('Extra_long_bed', 2, dict(bed='bed_xlong')), ('Flatbed', 1, dict(bed='bed_flat')),
           ('Tow_truck', 1, dict(bed='bed_tow', engine='engine_v8', diff='diff_410')), ('Fifth_wheel', 3, dict(cab='cab_crew', bed='bed_fifth', engine='engine_v8', diff='diff_410')), ('Bare_frame', 1, {s['id']: None for s in SLOTS})]
