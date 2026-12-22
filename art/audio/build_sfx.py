"""Render SFX in parallel, master, encode to mp3, verify after decoding. usage: build_sfx.py [name ...]"""
import sys, os, json, subprocess, zlib, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '../../apps/client/public/audio')); META = os.path.join(HERE, 'wav', 'sfx_meta.json')
# loudness targets (max 100 ms K-weighted level, dB) reached through the manifest gain
ROLE = dict(cast=-17, cast_big=-14.5, impact_small=-15, impact=-12, impact_big=-9.5, move=-19, step=-25, tick=-17, tick_big=-14.5, feedback=-13.5, magic=-17, jingle=-12.5, pickup=-20,
            ui=-22, creature=-16.5, creature_big=-12, boss=-9, enemy_cast=-16.5, heavy_step=-16, loop=-20, loop_big=-14.5, loop_soft=-20, ambience=-26)
def kweight(x):
    import numpy as np
    from scipy.signal import lfilter
    b, a = [1.5308412300, -2.6509799952, 1.1690790799], [1.0, -1.6636551132, 0.7125954281]
    y = lfilter(b, a, x, axis=0); return lfilter([1, -2, 1], [1.0, -1.9891696736, 0.9891990357], y, axis=0)
def level(x, win=.1):
    import numpy as np
    y = kweight(x); e = (y**2) if y.ndim == 1 else (y**2).mean(1); k = int(win*44100); e = np.concatenate([e, np.zeros(k)]); c = np.concatenate([[0], np.cumsum(e)])
    return 10*np.log10(np.max(c[k:]-c[:-k])/k+1e-12)
def decode(p, ch):
    import numpy as np
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', str(ch), '-ar', '44100', '-'], capture_output=True, check=True).stdout
    y = np.frombuffer(b, np.float32).astype(float); return y if ch == 1 else y.reshape(-1, ch)
def encode(x, p, kbps):
    import numpy as np
    ch = 1 if x.ndim == 1 else 2
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '44100', '-ac', str(ch), '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-compression_level', '0', '-map_metadata', '-1', '-id3v2_version', '0', p], input=x.astype(np.float32).tobytes(), check=True)
def tpk(x):
    import numpy as np
    from scipy.signal import resample_poly
    return np.abs(resample_poly(x, 4, 1, axis=0)).max()
def one(name):
    import numpy as np, sfx_creatures as S
    from dsp import R, hp, norm, sat, limit, fade, N, SR, db
    t0 = time.time(); m = S.REG[name]; r = R(zlib.crc32(name.encode())+SEED.get(name, 0))
    x = np.nan_to_num(m['fn'](r)); PK = 10**(-3/20)
    if m['loop']:
        n = len(x); X = np.concatenate([x, x, x]); X = hp(X, 28); X = X/np.abs(X[n:2*n]).max(); X = limit(X*m['drive'], 1.0, .003, .15); x = X[n-SR:2*n+SR] if n >= SR else None
        ls, le = 1.0, 1.0+n/SR
    else:
        x0 = hp(np.concatenate([np.zeros(200), x, np.zeros(200)]), 26); x0 = x0/np.abs(x0).max(); tgt = ROLE[m['role']]
        for dr in m['drive']*np.array([1, 1.3, 1.7, 2.2, 2.8, 3.6]):      # drive transients into soft clip + limiter until the role loudness is reachable at -3 dBTP
            x = limit(sat(x0*dr/1.6, 1.0, 0, 2)*1.3 if dr > 1.35 else x0*dr, 1.0, .0015, .07)
            if level(x/np.abs(x).max()*PK) > tgt-1.0: break
        a = np.abs(x); on = np.argmax(a > .02); s = max(0, on-N(.002)); x = x[s:]; a = a[s:]
        e = np.sqrt(np.convolve(a**2, np.ones(N(.01))/N(.01), 'same')); last = len(e)-np.argmax(e[::-1] > db(m['tail'])*e.max()); x = x[:min(len(x), last+N(.02))]
        x = fade(x, .0008, min(.12, len(x)/SR*.25)); ls = le = 0
    g = PK/tpk(x); p = os.path.join(OUT, name+'.mp3'); ch = x.ndim
    for _ in range(3):
        encode(x*g, p, m['kbps']); y = decode(p, ch); k = tpk(y)
        if abs(20*np.log10(k/PK)) < .25: break
        g *= PK/k
    a = np.abs(y if ch == 1 else y.max(1)); onset = np.argmax(a > .1*a.max())/SR*1000; pkms = np.argmax(a)/SR*1000
    lv = level(y); gain = float(np.clip(db(ROLE[m['role']]-lv), .15, 1.6))
    return name, dict(role=m['role'], loop=m['loop'], loopStart=round(ls, 6), loopEnd=round(le, 6), gain=round(gain, 3), dur=round(len(y)/SR, 3), peak=round(20*np.log10(k), 2), lvl=round(lv, 1), onset_ms=round(float(onset), 1), peak_ms=round(float(pkms), 1), kb=round(os.path.getsize(p)/1024, 1), t=round(time.time()-t0, 1))
SEED = {}
if __name__ == '__main__':
    import sfx_creatures as S
    names = sys.argv[1:] or list(S.REG)
    os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.dirname(META), exist_ok=True)
    meta = json.load(open(META)) if os.path.exists(META) else {}
    with ProcessPoolExecutor(1) as ex:
        for nme, d in ex.map(one, names): meta[nme] = d; print(f"{nme:16s} {d['dur']:6.2f}s pk {d['peak']:6.2f} lvl {d['lvl']:6.1f} gain {d['gain']:.2f} on {d['onset_ms']:6.1f} pkat {d['peak_ms']:7.1f} {d['kb']:6.1f}KB {d['t']}s")
    json.dump(meta, open(META, 'w'), indent=1); print('total KB', sum(v['kb'] for v in meta.values()), 'count', len(meta))
    import manifest; manifest.write()
