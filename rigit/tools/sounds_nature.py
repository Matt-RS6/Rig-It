#!/usr/bin/env python3
"""Birds, crows, a rooster and the crickets of the night, cut from public domain (CC0) recordings.
The sirens of the police, ambulances and fire trucks too. All come from the ESC-50 collection (github.com/karolpiczak/ESC-50); only clips whose own license is CC0 are used, their makers are named in CLIPS.
Usage: sounds_nature.py            (fetches the clips into /tmp/rigit_nature, writes rigit/sounds/rigit_bird_*.wav and rigit_nature_crickets.wav)"""
import os, sys, urllib.request, numpy as np
from scipy.signal import stft, istft, butter, sosfiltfilt
import soundfile as sf
from sounds import SR, seed
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sounds', ''); TMP = '/tmp/rigit_nature/'; WEB = 'https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/'
CLIPS = {'thrush': ('2-122616-A-14', 'urupin'), 'chirp': ('3-181132-A-14', 'keweldog'), 'song': ('4-182795-A-14', 'keweldog'), 'garden': ('4-187769-B-14', 'dwareing'), 'mixed': ('4-223127-A-14', 'keweldog'), 'crow': ('4-188287-A-9', 'pepv'), 'crows': ('3-117293-A-9', 'Bansemer'),
         'rooster': ('4-208021-A-1', 'cocoricosound'), 'night': ('4-202749-A-13', 'rayjensen'), 'trill': ('3-146033-A-13', 'thedogryan420')}
# name: clip, from, to, lowest frequency, how hard the hiss is taken out
CUTS = {'thrush_1': ('thrush', .40, 1.75, 1500, 1.), 'thrush_2': ('thrush', 2.42, 4.80, 1500, 1.), 'chirp_1': ('chirp', .33, 1.75, 1700, 2.), 'chirp_2': ('chirp', 3.10, 4.95, 1700, 2.), 'song_1': ('song', 1.90, 2.85, 1500, 2.2), 'song_2': ('song', 2.95, 4.10, 1500, 2.2),
        'garden_1': ('garden', .75, 1.62, 1400, 1.8), 'garden_3': ('garden', 2.66, 4.90, 1400, 1.8), 'mixed_1': ('mixed', 1.98, 3.40, 1500, 2.2), 'crow_1': ('crow', .0, 1.62, 450, 1.), 'crow_2': ('crow', 1.70, 3.75, 450, 1.), 'crow_3': ('crows', .50, 1.35, 450, 1.5), 'rooster': ('rooster', .0, 2.15, 350, 1.)}
def clip(k):
    n = CLIPS[k][0]+'.wav'; os.makedirs(TMP, exist_ok=True)
    if not os.path.exists(TMP+n): urllib.request.urlretrieve(WEB+n, TMP+n)
    a, sr = sf.read(TMP+n); a = a if a.ndim == 1 else a.mean(1); assert sr == SR; return a
def high(a, f): return sosfiltfilt(butter(4, f, 'high', fs=SR, output='sos'), a)
def hush(a, k):
    """Takes out what is always there: every band is turned down while it isn't clearly louder than its own quiet moments."""
    f, t, Z = stft(a, SR, nperseg=1024, noverlap=768); M = abs(Z); quiet = np.percentile(M, 25, axis=1, keepdims=True)*1.6*k; g = np.clip((M/np.maximum(quiet, 1e-9)-1)/2, 0, 1)
    ker = np.array([1, 2, 3, 2, 1.]); ker /= ker.sum(); g = np.apply_along_axis(lambda v: np.convolve(v, ker, 'same'), 1, g); g = np.apply_along_axis(lambda v: np.convolve(v, ker, 'same'), 0, g); return istft(Z*(.02+.98*g), SR, nperseg=1024, noverlap=768)[1][:len(a)]
def fade(x, i=.03, o=.18): n, m = int(i*SR), int(o*SR); x = x.copy(); x[:n] *= np.sin(np.linspace(0, np.pi/2, n))**2; x[-m:] *= np.cos(np.linspace(0, np.pi/2, m))**2; return x
def save(name, a, rms, top): a = a*rms/np.sqrt((a**2).mean()); a = a*min(1, top/abs(a).max()); sf.write(OUT+'rigit_'+name+'.wav', np.clip(a, -1, 1), SR, subtype='PCM_16')
def loop(a, over=.8):
    n = int(over*SR); w = np.linspace(0, np.pi/2, n); b = a[n:].copy(); b[-n:] = b[-n:]*np.cos(w)+a[:n]*np.sin(w); return b
# sirens: the clip, and between which seconds one round of it is looked for (the end goes back to the beginning at the same pitch)
SIRENS = {'wail': ('2-70936-A-42', 'guitarguy1985', .25, 4.2, 5.0), 'yelp': ('2-70939-A-42', 'guitarguy1985', .50, 4.2, 4.6), 'hilo': ('2-70938-A-42', 'guitarguy1985', .03, 2.2, 2.44), 'fire': ('5-117122-A-42', 'UncleSigmund', 1.5, 4.7, 4.97)}
def sirens():
    for name, (f, _, t0, t1, t2) in SIRENS.items():
        CLIPS[name] = (f, _); a = clip(name); a = sosfiltfilt(butter(2, (180, 7000), 'band', fs=SR, output='sos'), a); n = int(.060*SR); w = np.hanning(n); best = (-9,)
        starts = range(int(t0*SR), int((t0+(1.6 if name == 'fire' else .34))*SR), int(.004*SR))           # every beginning against every end: the pair that fits best, in pitch and in phase
        E = a[int(t1*SR):int(t2*SR)]; L = len(E)-n; e2 = np.sqrt(np.maximum(np.convolve(E**2, w[::-1]**2, 'valid')[:L], 1e-9))
        for i in starts:
            x = a[i:i+n]*w*w; c = np.correlate(E, x, 'valid')[:L]/(e2*np.sqrt((a[i:i+n]**2*w**2).sum())+1e-9); k = int(c.argmax())
            if c[k] > best[0]: best = (c[k], i, int(t1*SR)+k)
        _, i, j = best; h = np.linspace(0, np.pi/2, n); b = a[i:j].copy(); b = np.r_[a[j:j+n]*np.cos(h)**2+a[i:i+n]*np.sin(h)**2, a[i+n:j]]
        r = np.random.default_rng(3); m = int(.22*SR); tail = r.normal(0, 1, m)*np.exp(-np.arange(m)/(.05*SR)); tail /= np.sqrt((tail**2).sum()); q = np.fft.irfft(np.fft.rfft(b)*np.fft.rfft(np.r_[tail, np.zeros(len(b)-m)]), len(b))       # the street answers a little
        g = np.sqrt(np.convolve(np.r_[b, b, b]**2, np.ones(4001)/4001, 'same')[len(b):2*len(b)]); b = b/np.maximum(g, .25*g.max())**.6; print('siren_%-5s %.2f s, fits %.2f' % (name, len(b)/SR, best[0])); save('siren_'+name, b+.16*q, .17, .85)
if __name__ == '__main__':
    sirens()
    if sys.argv[1:] == ['sirens']: sys.exit()
    for f in os.listdir(OUT):
        if f.startswith('rigit_bird_'): os.remove(OUT+f)
    for n, (k, a, b, lo, h) in CUTS.items(): x = hush(high(clip(k), lo), h); save('bird_'+n, fade(x[int(a*SR):int(b*SR)]), .11, .7)
    a = loop(hush(high(clip('night'), 2600), .55)); b = loop(hush(high(clip('trill'), 3500), 1.2)); a /= np.sqrt((a**2).mean()); b /= np.sqrt((b**2).mean()); b = np.roll(b, int(1.7*SR)); save('nature_crickets', a+.35*b, .05, .6)
