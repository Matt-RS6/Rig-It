#!/usr/bin/env python3
"""The voice of the navigation unit -> rigit/sounds/rigit_nav_*.wav, and how long each one takes -> rigit/scripts/rigit_nav_voice.as
Spoken by espeak-ng, a free speech synthesizer (pip download espeakng-loader; its output belongs to whoever makes it), then put through the little loudspeaker of the unit. Nobody was recorded.
python3 nav_voice.py /path/to/espeakng_loader"""
import ctypes, os, sys, wave
import numpy as np
LIB = sys.argv[1] if len(sys.argv) > 1 else '/tmp/esp/x/espeakng_loader'; HERE = os.path.dirname(os.path.abspath(__file__)); SR = 22050
SAY = dict(in_2mi='In two miles,', in_1mi='In one mile,', in_half='In half a mile,', in_quarter='In a quarter mile,', in_800='In eight hundred feet,', in_400='In four hundred feet,', then='Then,',
    left='turn left.', right='turn right.', bear_left='bear left.', bear_right='bear right.', exit_left='take the exit on the left.', exit_right='take the exit on the right.', ramp_left='take the ramp on the left.', ramp_right='take the ramp on the right.',
    merge='merge onto the highway.', uturn='make a U turn.', straight='continue straight.', arrive='you will reach your destination.', here='You have arrived.', here_left='Your destination is on the left.', here_right='Your destination is on the right.',
    recalc='Recalculating.', go='Drive to the highlighted route.', wrong='When possible, make a legal U turn.')
def main():
    e = ctypes.CDLL(os.path.join(LIB, 'libespeak-ng.so')); rate = e.espeak_Initialize(1, 0, os.path.join(LIB, 'espeak-ng-data').encode(), 0); got = []; CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
    cb = CB(lambda w, n, ev: (got.append(np.ctypeslib.as_array(w, (n,)).copy()) if w and n else None, 0)[1]); e.espeak_SetSynthCallback(cb); assert e.espeak_SetVoiceByName(b'en-us+f3') == 0
    for k, v in ((1, 158), (3, 46), (4, 42), (2, 100)): e.espeak_SetParameter(k, v, 0)          # speed, pitch, range, loudness
    L = []
    for k, t in SAY.items():
        got.clear(); b = t.encode()+b'\0'; e.espeak_Synth(b, len(b), 0, 1, 0, 1, None, None); e.espeak_Synchronize(); a = np.concatenate(got).astype(float)/32768; n = int(len(a)*SR/rate); a = np.interp(np.arange(n)*rate/SR, np.arange(len(a)), a)
        on = np.where(abs(a) > .008)[0]; a = a[max(0, on[0]-200):on[-1]+900]; a = np.concatenate([a, np.zeros(1200)]); f = np.fft.rfftfreq(len(a), 1/SR); A = np.fft.rfft(a)
        A *= 1/np.sqrt(1+(240/np.maximum(f, 1))**4)/np.sqrt(1+(f/6500)**6)*(1+.9/(1+((f-2300)/900)**2)); a = np.fft.irfft(A, len(a)); a = np.tanh(a/np.sqrt((a**2).mean())*.17*1.6)/1.25; a[-400:] *= np.linspace(1, 0, 400)       # a small speaker, a bit loud for its size
        w = wave.open(os.path.join(HERE, '..', 'sounds', f'rigit_nav_{k}.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1)*32767).astype('<i2').tobytes()); w.close(); L.append((k, len(a)/SR))
    open(os.path.join(HERE, '..', 'scripts', 'rigit_nav_voice.as'), 'w').write('// Written by tools/nav_voice.py: what the navigation unit can say, and for how long (seconds)\nconst array<string> NV_ID = {'+', '.join(f'"{k}"' for k, _ in L)+'};\nconst array<float> NV_LEN = {'+', '.join(f'{s:.2f}f' for _, s in L)+'};\n'); print(L)
if __name__ == '__main__': main()
