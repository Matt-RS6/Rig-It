"""Parts modelled from the tail of the frame (x = 0 there); model.py fills the same set while it builds."""
TAIL = {'bed_short','bed_long','bed_xlong','bed_flat','bed_tow','bed_fifth','tailgate','axle','diff','bumper_rear','fuel_tank','leaf_L','leaf_R','shock_L','shock_R','brake_RL','brake_RR'}
TAIL |= {'tow_bar'}
TAIL |= {'hatch', 'sleeper', 'sleeper_legs'}

for _ in ('_l2','_l4','_l6'): TAIL |= {'leaf_L'+_, 'leaf_R'+_, 'shock_L'+_, 'shock_R'+_, 'lift'+_.replace('l','')+'_r'}
TAIL |= {'flare_RL','flare_RR','bed_step_short','bed_step_long','bed_step_xlong','tailgate_step','door_BL_van','door_BR_van','fifth_plate'}
