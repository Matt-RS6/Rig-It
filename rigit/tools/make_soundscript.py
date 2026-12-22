#!/usr/bin/env python3
"""Writes rigit/sounds/rigit.soundscript: which wav plays when. The wavs come from sounds.py"""
import os
from sounds import I4, V8, V6, D4, D6, CLATTER, OUT
o = ['// Written by rigit/tools/make_soundscript.py']
def t(name, *lines): o.extend(['', name, '{']+['\t'+l for l in lines]+['}'])
for k, pts in (('i4', I4), ('v8', V8), ('v6', V6), ('d4', D4), ('d4t', D4), ('d6', D6), ('d6t', D6)):
    b = k.rstrip('t')                                      # a turbo sounds the same with your foot off or the exhaust off
    eng = ('trigger_source engine', 'pitch_source engine_rpm', 'gain_source injector_ratio')
    t(f'rigit/{k}_on', *eng, 'gain_factors 0.10 0.80', *(f'sound {r}.0 rigit_{k}_on_{r}.wav' for r in pts))
    t(f'rigit/{k}_off', *eng, 'gain_factors 0.50 -0.35', *(f'sound {r}.0 rigit_{b}_off_{r}.wav' for r in pts))
    t(f'rigit/{k}_open', *eng, 'gain_factors 0.75 0.60', *(f'sound {r}.0 rigit_{b}_open_{r}.wav' for r in pts))
    t(f'rigit/starter_{k}', 'trigger_source starter', f'start_sound unpitched rigit_starter_{b}_in.wav', f'sound unpitched rigit_starter_{b}.wav', f'stop_sound unpitched rigit_starter_{b}_out.wav')
    t(f'rigit/{k}_turn', 'trigger_source engine', 'gain_source none', f'start_sound unpitched rigit_{k}_catch.wav', f'stop_sound unpitched rigit_{k}_stop.wav')
for k in ('d4', 'd6'): t(f'rigit/{k}_clatter', 'trigger_source engine', 'pitch_source engine_rpm', 'gain_source injector_ratio', 'gain_factors 0.34 0.26', *(f'sound {r}.0 rigit_{k}_clatter_{r}.wav' for r in CLATTER))
for k in ('d4t', 'd6t'): t(f'rigit/{k}_whistle', 'trigger_source engine', 'pitch_source turbo_rpm', 'gain_source turbo_rpm', 'gain_factors 0 0 0.000042', *(f'sound {v}.0 rigit_{k}_whistle_{v}.wav' for v in (45, 90)))
t('rigit/key', 'trigger_source ignition', 'start_sound unpitched rigit_key_on.wav', 'stop_sound unpitched rigit_key_off.wav')
t('rigit/tyres', 'trigger_source always_on', 'pitch_source wheel_speed_kmph', 'pitch_factors 34 0.42', 'gain_source wheel_speed_kmph', 'gain_factors 0 0.0036', 'sound 60 rigit_tyres.wav')
t('rigit/wind', 'trigger_source always_on', 'pitch_source air_speed_knots', 'pitch_factors 36 0.45', 'gain_source air_speed_knots', 'gain_factors 0 0 0.000085', 'sound 60 rigit_wind.wav')
t('rigit/skid', 'trigger_source screetch', 'gain_source screetch', 'gain_factors 0 0.55', 'sound unpitched rigit_skid.wav')
t('rigit/crash', 'trigger_source break', 'gain_source break', 'gain_factors 0.35 0.002', 'start_sound unpitched rigit_crash.wav')
t('rigit/horn', 'trigger_source horn', 'sound unpitched rigit_horn.wav')
t('rigit/shift', 'trigger_source shift', 'gain_source none', 'start_sound unpitched rigit_shift.wav')
t('rigit/grind', 'trigger_source gear_slide', 'gain_source none', 'start_sound unpitched rigit_grind.wav')
one = [f'step_{g}_{v}' for g in ('hard','dirt','grass','metal') for v in range(4)]+'jump land pick drop_light drop_can drop_metal drop_heavy drop_tyre part_off part_on can_shake door_open door_shut hood_open hood_shut gate_open gate_shut hatch_open hatch_shut bed_down bed_up slide_open slide_shut cash click switch keys_up'.split()
for n in one: t(f'rigit/{n}', 'trigger_source repair', f'start_sound unpitched rigit_{n}.wav')      # started by the scripts
for n in 'ratchet spray scrub lift_down fuel glug'.split(): t(f'rigit/{n}', 'trigger_source repair', f'sound unpitched rigit_{n}.wav')
t('rigit/lift_up', 'trigger_source repair', 'start_sound unpitched rigit_lift_on.wav', 'sound unpitched rigit_lift_up.wav', 'stop_sound unpitched rigit_lift_off.wav')
open(os.path.join(OUT, 'rigit.soundscript'), 'w').write('\n'.join(o)+'\n'); print(sum(l == '{' for l in o), 'sounds')
