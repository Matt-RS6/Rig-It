#!/usr/bin/env python3
"""Writes rigit/sounds/rigit.soundscript: which wav plays when. The wavs come from sounds.py"""
import os
from sounds import I4, V8, V6, D4, D6, CLATTER, OUT, VOICE, voice, Z50
o = ['// Written by rigit/tools/make_soundscript.py']
def t(name, *lines): o.extend(['', name, '{']+['\t'+l for l in lines]+['}'])
for k, pts in (('i4', I4), ('v8', V8), ('v6', V6), ('d4', D4), ('d4t', D4), ('d6', D6), ('d6t', D6), *((k, v['pts']) for k, v in VOICE.items()), ('k214t', VOICE['k214']['pts'])):
    b = k.rstrip('t'); q = voice(k)[0]                                      # a turbo sounds the same with your foot off or the exhaust off
    eng = ('trigger_source engine', 'pitch_source engine_rpm', 'gain_source injector_ratio'); d = .58 if q[0] == 'd' else 1.   # diesels: all block, little bark
    t(f'rigit/{k}_on', *eng, f'gain_factors {.12*d:.3f} {.88*d:.3f}', 'near 3.2', *(f'sound {r}.0 rigit_{k}_on_{r}.wav' for r in pts))             # at the end of the tailpipe
    t(f'rigit/{k}_off', *eng, f'gain_factors {.55*d:.3f} {-.38*d:.3f}', 'near 3.2', *(f'sound {r}.0 rigit_{b}_off_{r}.wav' for r in pts))
    t(f'rigit/{k}_open', *eng, f'gain_factors {.75*d:.3f} {.60*d:.3f}', 'near 4', *(f'sound {r}.0 rigit_{b}_open_{r}.wav' for r in pts))
    t(f'rigit/{k}_in', *eng, 'gain_factors '+('0.06 0.80' if q[0] != 'd' else '0.07 0.34'), 'near 1.4', *(f'sound {r}.0 rigit_{k}_in_{r}.wav' for r in pts))   # at the intake
    ku = k[0] == 'k'                                       # the Kumo's are made to be heard: 3 to 5 dB more than the plain one. More than 1 in all is cut off by the sound system, so the straight pipe plays two
    t(f'rigit/{k}_sport', *eng, f'gain_factors {(.48 if ku else .30)*d:.3f} {(.52 if ku else .42)*d:.3f}', 'near 3.6', *(f'sound {r}.0 rigit_{b}_open_{r}.wav' for r in pts))        # on top of the other one, with the sport exhaust
    # the other exhausts, on top of the plain one: dual = deeper, side = sharp and close (on the Kumo: no muffler at all), stack = the open pipe, low
    t(f'rigit/{k}_dual', *eng, f'gain_factors {(.45 if ku else .20)*d:.3f} {(.55 if ku else .26)*d:.3f}', 'near 3.6', *(f'sound {round(r*1.16)}.0 rigit_{b}_on_{r}.wav' for r in pts))
    t(f'rigit/{k}_side', *eng, f'gain_factors {(.55 if ku else .34)*d:.3f} {(.45 if ku else .50)*d:.3f}', 'near 3.4', *(f'sound {round(r*.97)}.0 rigit_{b}_open_{r}.wav' for r in pts))
    if not ku: t(f'rigit/{k}_stack', *eng, f'gain_factors {.34*d:.3f} {.46*d:.3f}', 'near 5', *(f'sound {round(r*1.10)}.0 rigit_{b}_open_{r}.wav' for r in pts))
    t(f'rigit/{k}_in2', *eng, 'gain_factors '+('0.05 0.62' if q[0] != 'd' else '0.05 0.30'), 'near 1.6', *(f'sound {r}.0 rigit_{k}_in_{r}.wav' for r in pts))
    if q[0] != 'd': t(f'rigit/{k}_mech', *eng, 'gain_factors 0.34 0.10', 'near 1.2', *(f'sound {r}.0 rigit_{k}_mech_{r}.wav' for r in pts))
    if k[0] == 'k' and q[0] != 'd': q = b                   # a gear starter, whines
    t(f'rigit/starter_{k}', 'trigger_source starter', f'start_sound unpitched rigit_starter_{q}_in.wav', f'sound unpitched rigit_starter_{q}.wav', f'stop_sound unpitched rigit_starter_{q}_out.wav')
    t(f'rigit/{k}_turn', 'trigger_source engine', 'gain_source none', f'start_sound unpitched rigit_{k}_catch.wav', f'stop_sound unpitched rigit_{k}_stop.wav')
for k in ('d4', 'd6', 'k214'): t(f'rigit/{k}_clatter', 'trigger_source engine', 'pitch_source engine_rpm', 'gain_source injector_ratio', 'gain_factors 0.19 0.13', 'near 1.8', *(f'sound {r}.0 rigit_{k}_clatter_{r}.wav' for r in CLATTER))
for k in ('d4t', 'd6t', 'k214t'): t(f'rigit/{k}_whistle', 'trigger_source engine', 'pitch_source turbo_rpm', 'gain_source turbo_rpm', 'gain_factors 0 0 0.000042', 'near 1.8', *(f'sound {v}.0 rigit_{k}_whistle_{v}.wav' for v in (45, 90)))
t('rigit/kt_whistle', 'trigger_source engine', 'pitch_source turbo_rpm', 'gain_source turbo_rpm', 'gain_factors 0 0 0.000052', 'near 1.8', *(f'sound {v}.0 rigit_kt_whistle_{v}.wav' for v in (45, 90)))
t('rigit/blowoff', 'trigger_source turbo_BOV', 'gain_source none', 'near 2.6', 'start_sound unpitched rigit_blowoff.wav')       # foot off with boost in the pipes
t('rigit/blower', 'trigger_source engine', 'pitch_source engine_rpm', 'gain_source injector_ratio', 'gain_factors 0.05 0.46', 'near 1.8', *(f'sound {r}.0 rigit_blower_{r}.wav' for r in (1200, 2600, 4800)))      # supercharger
# two-strokes, in rigit/content/bikes
z = ('trigger_source engine', 'pitch_source engine_rpm', 'gain_source injector_ratio'); zs = lambda q, k=1.: [f'sound {round(r*k)}.0 rigit_z50_{q}_{r}.wav' for r in Z50]
t('rigit/z50_on', *z, 'gain_factors 0.08 0.52', 'near 2.4', *zs('on')); t('rigit/z50_off', *z, 'gain_factors 0.40 -0.30', 'near 2.4', *zs('off')); t('rigit/z50_near', *z, 'gain_factors 0.16 0.20', 'near 1.0', *zs('near')); t('rigit/z50_pod', *z, 'gain_factors 0.10 0.42', 'near 1.5', *zs('near'))
t('rigit/z50_sport', *z, 'gain_factors 0.22 0.44', 'near 3', *zs('sport')); t('rigit/z50_race', *z, 'gain_factors 0.34 0.62', 'near 3.6', *zs('sport', 1.08)); t('rigit/z50_bare', *z, 'gain_factors 0.40 0.55', 'near 4', *zs('bare'))
t('rigit/z50_starter', 'trigger_source starter', 'near 1.4', 'start_sound unpitched rigit_z50_starter_in.wav', 'sound unpitched rigit_z50_starter.wav', 'stop_sound unpitched rigit_z50_starter_out.wav'); t('rigit/z50_turn', 'trigger_source engine', 'gain_source none', 'near 1.8', 'start_sound unpitched rigit_z50_catch.wav', 'stop_sound unpitched rigit_z50_stop.wav')
t('rigit/kick', 'trigger_source repair', 'near 2', 'start_sound unpitched rigit_kick.wav'); t('rigit/horn_small', 'trigger_source horn', 'near 3', 'sound unpitched rigit_horn_small.wav')
t('rigit/key', 'trigger_source ignition', 'start_sound unpitched rigit_key_on.wav', 'stop_sound unpitched rigit_key_off.wav')
t('rigit/tyres', 'trigger_source always_on', 'pitch_source wheel_speed_kmph', 'pitch_factors 34 0.42', 'gain_source wheel_speed_kmph', 'gain_factors 0 0.0036', 'sound 60 rigit_tyres.wav')
t('rigit/wind', 'trigger_source always_on', 'pitch_source air_speed_knots', 'pitch_factors 36 0.45', 'gain_source air_speed_knots', 'gain_factors 0 0 0.000016', 'sound 60 rigit_wind.wav')
t('rigit/skid', 'trigger_source screetch', 'gain_source screetch', 'gain_factors 0 0.55', 'sound unpitched rigit_skid.wav')
t('rigit/crash', 'trigger_source break', 'gain_source break', 'gain_factors 0.35 0.002', 'start_sound unpitched rigit_crash.wav')
t('rigit/horn', 'trigger_source horn', 'sound unpitched rigit_horn.wav')
for n in 'air rig ahooga cucaracha'.split(): t(f'rigit/horn_{n}', 'trigger_source horn', f'sound unpitched rigit_horn_{n}.wav')        # from the shop, one takes the place of rigit/horn; heard while choosing: tryhorn_
for n in 'stock air rig ahooga cucaracha'.split(): t(f'rigit/tryhorn_{n}', 'trigger_source repair', 'near 8', f'start_sound unpitched rigit_horn{"" if n == "stock" else "_"+n}.wav')
t('rigit/shift', 'trigger_source shift', 'gain_source none', 'start_sound unpitched rigit_shift.wav')
t('rigit/grind', 'trigger_source gear_slide', 'gain_source none', 'start_sound unpitched rigit_grind.wav')
one = [f'step_{g}_{v}' for g in ('hard','dirt','grass','metal') for v in range(4)]+'wiper wiper_worn pull_cord phone_buzz splash_small bear coyotes phone_shutter phone_ring jack fw_launch fw_crackle beep_low beep_high jump land pick drop_light drop_can drop_metal drop_heavy drop_tyre part_off part_on hiss tire_pop can_shake door_open door_shut hood_open hood_shut gate_open gate_shut hatch_open hatch_shut bed_down bed_up slide_open slide_shut cash click switch keys_up lift_on lift_off gun shotgun gun_click gun_pump gun_load cuffs swing thump clang lift_bell lift_door knock'.split()
for n in one: t(f'rigit/{n}', 'trigger_source repair', f'start_sound unpitched rigit_{n}.wav')      # started by the scripts
for n in 'ratchet spray scrub lift_up lift_down fuel glug stream garage_door air compressor generator campfire'.split(): t(f'rigit/{n}', 'trigger_source repair', f'sound unpitched rigit_{n}.wav')
for n in 'thrush_1 thrush_2 chirp_1 chirp_2 song_1 song_2 garden_1 garden_3 mixed_1 crow_1 crow_2 crow_3 rooster'.split(): t(f'rigit/bird_{n}', 'trigger_source repair', 'near 7', f'start_sound unpitched rigit_bird_{n}.wav')
t('rigit/nature_crickets', 'trigger_source repair', 'near 8', 'sound unpitched rigit_nature_crickets.wav')
t('rigit/traffic', 'trigger_source repair', 'near 3.2', 'sound 60 rigit_car_by.wav')
for n in ('wail', 'yelp', 'hilo', 'fire'): t(f'rigit/siren_{n}', 'trigger_source repair', 'near 9', f'sound unpitched rigit_siren_{n}.wav')
t('rigit/fw_boom', 'trigger_source repair', 'near 60', 'start_sound unpitched rigit_fw_boom.wav')
t('rigit/crowd', 'trigger_source repair', 'near 9', 'sound unpitched rigit_crowd.wav')
for n in 'horn_1 horn_2 horn_3 dog_1 dog_2 dog_3 alarm pops train ship'.split(): t(f'rigit/city_{n}', 'trigger_source repair', 'near 8', f'start_sound unpitched rigit_city_{n}.wav')
t('rigit/city_hum', 'trigger_source repair', 'near 8', 'sound unpitched rigit_city_hum.wav')
t('rigit/city_music', 'trigger_source repair', 'near 5', 'sound unpitched rigit_city_music.wav')
t('rigit/carhorn', 'trigger_source repair', 'near 6', 'sound 60 rigit_horn.wav')
t('rigit/detector', 'trigger_source repair', 'near 3', 'start_sound 1 rigit_detector.wav')                       # its pitch comes from the script
for n in 'dig_1 dig_2 dig_3 shoe_ring shoe_land'.split(): t(f'rigit/{n}', 'trigger_source repair', 'near 4', f'start_sound unpitched rigit_{n}.wav')
open(os.path.join(OUT, 'rigit.soundscript'), 'w').write('\n'.join(o)+'\n'); print(sum(l == '{' for l in o), 'sounds')
