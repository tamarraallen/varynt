"""Original score + sound design for the film, synthesised from scratch. Usage: make_audio.py out.wav"""
import numpy as np, wave, sys
SR, T = 48000, 11.0; n = int(SR*T); t = np.arange(n)/SR; rng = np.random.default_rng(4); mix = np.zeros((n, 2))
def add(x, at, g=1, pan=0):
    i = int(at*SR); x = x[:max(0, n-i)]; mix[i:i+len(x), 0] += x*g*np.sqrt((1-pan)/2); mix[i:i+len(x), 1] += x*g*np.sqrt((1+pan)/2)
def noise(lo, hi, m=n):
    F = np.fft.rfft(rng.standard_normal(m)); f = np.fft.rfftfreq(m, 1/SR); F *= np.exp(-(np.log(np.maximum(f, 1)/np.sqrt(lo*hi))/np.log(hi/lo)*2)**2); x = np.fft.irfft(F, m); return x/np.abs(x).max()
def bell(f, d=2.5):
    s = np.arange(int(d*SR))/SR; return sum(a*np.sin(2*np.pi*f*r*s)*np.exp(-s*k) for r, a, k in [(1, 1, 1.8), (2.76, .35, 3.5), (5.4, .15, 7)])*np.minimum(1, s*400)
def pad(f, a, b, att, rel):
    e = np.clip((t-a)/att, 0, 1)*np.clip((b-t)/rel, 0, 1); return sum(np.sin(2*np.pi*f*d*t+p)/h**1.5 for h in (1, 2, 3) for d, p in ((h*.998, 0), (h*1.002, 1)))*e*e
IGN = 188/24; LAND = 152/24
add(noise(150, 700)*(.55+.45*np.sin(t*.9)), 0, .14, -.3); add(noise(300, 1500)*np.exp(-((t-3.6)/.55)**2), 0, .30, -.2); add(noise(250, 1200)*np.exp(-((t-5.3)/.5)**2), 0, .24, .3)
for f in (73.4, 110, 146.8, 174.6): add(pad(f, 0, IGN+.4, 2.5, 1.2), 0, .035)                 # D minor, night
for f in (73.4, 110, 146.8, 185, 220, 293.7, 370): add(pad(f, IGN, T, .7, 1.6), 0, .045, .2*np.sin(f))  # opens to D major
for i, f in enumerate([587, 698, 880, 1047, 880, 1175, 880, 698]): add(bell(f), .5+i*.68, .055, (-1)**i*.4)
s = np.arange(int(.5*SR))/SR; add(np.sin(2*np.pi*(55*s+1.5*(1-np.exp(-s*25))))*np.exp(-s*11), LAND, .55); add(noise(300, 2500, len(s))*np.exp(-s*18), LAND, .25)
r = np.clip((t-(IGN-1))/1.1, 0, 1); add(noise(500, 4000)*r**3*(t < IGN+.15), 0, .22)
s = np.arange(int(2.6*SR))/SR; add(np.sin(2*np.pi*(41*s+3*(1-np.exp(-s*9))))*np.exp(-s*1.9), IGN+.12, .6); add(noise(120, 1800, len(s))*np.exp(-s*3.5), IGN+.12, .3)
for i, f in enumerate([587, 740, 880, 1175, 1480, 1760, 1175, 1480]): add(bell(f, 3), IGN+.2+i*.17, .075, (-1)**i*.5)
for k in np.arange(LAND-6, IGN, .5): add(bell(2400, .06), k, .02, .5)                         # clockwork tick
for k in np.arange(IGN+.4, T-.5, .25): add(bell(2100, .06), k, .03, .4)
wet = mix.copy()                                                                                # small hall
for d, g in ((.031, .5), (.047, .42), (.071, .35), (.113, .28), (.171, .2), (.263, .14)): k = int(d*SR); wet[k:] += mix[:-k, ::-1]*g
wet *= np.minimum(1, t/.4)[:, None]*np.clip((T-t)/.9, 0, 1)[:, None]; wet = np.tanh(wet*1.3); wet *= .85/np.abs(wet).max()
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((wet*32767).astype("<i2").tobytes()); w.close()
