"""Core offline DSP for the Azhdaha soundtrack. Everything is computed; no recorded audio is used."""
import numpy as np, numba as nb
from scipy import signal
from scipy.signal import oaconvolve, sosfilt, sosfiltfilt, butter, resample_poly
SR = 44100
TAU = 2*np.pi

def N(d): return int(round(d*SR))
def tt(d): return np.arange(N(d))/SR
def db(x): return 10**(x/20)
def R(seed): return np.random.default_rng(seed)

NAMES = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
def hz(n):
    if not isinstance(n, str): return float(n)
    return 440*2**((NAMES[n[:-1]] + 12*(int(n[-1])+1) - 69)/12)

def bpts(points, n, log=False):
    """Breakpoint curve: [(t, v), ...]; log=True interpolates geometrically."""
    t = np.arange(n)/SR
    xs = [p[0] for p in points]; ys = np.array([p[1] for p in points], float)
    if log: return np.exp(np.interp(t, xs, np.log(np.maximum(ys, 1e-6))))
    return np.interp(t, xs, ys)

def dec(n, t60, a=0.0005, hold=0.0):
    t = np.arange(n)/SR
    e = np.exp(-6.908*np.maximum(t-a-hold, 0)/t60)
    if a > 0: e *= np.clip(t/a, 0, 1)
    return e

def fade(x, a=0.001, b=0.01):
    x = x.copy(); na, nz = min(N(a), len(x)), min(N(b), len(x))
    ra = np.sin(np.linspace(0, np.pi/2, na))**2; rz = np.cos(np.linspace(0, np.pi/2, nz))**2
    if x.ndim == 2: ra, rz = ra[:,None], rz[:,None]
    if na: x[:na] *= ra
    if nz: x[-nz:] *= rz
    return x

# ---------- noise (all FFT-shaped, therefore periodic: loops for free) ----------
def noise(n, r, slope=0.0, lo=20, hi=20000):
    """Gaussian noise with slope dB/oct, band limited, periodic over n, unit RMS."""
    f = np.fft.rfftfreq(n, 1/SR); f[0] = f[1] if n > 1 else 1
    X = r.standard_normal(len(f)) + 1j*r.standard_normal(len(f))
    X *= (f/1000)**(slope/6.02)
    X *= 1/np.sqrt(1+(lo/f)**6)/np.sqrt(1+(f/hi)**6)
    X[0] = 0
    x = np.fft.irfft(X, n)
    return x/(np.sqrt(np.mean(x**2))+1e-12)

def slow(n, r, rate, lo=0.0, hi=1.0, p=1.0):
    """Smooth random control signal in [lo, hi] moving at about `rate` Hz (periodic)."""
    x = noise(max(n, 4), r, 0, 0.01, rate)
    x = 0.5+0.5*np.tanh(x*0.9)
    return lo+(hi-lo)*x[:n]**p

# ---------- filters ----------
def lp(x, f, o=2): return sosfilt(butter(o, min(f, SR*.49), 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, min(b, SR*.49)], 'band', fs=SR, output='sos'), x, axis=0)

def peq(x, f, g, q=1.0):
    A = 10**(g/40); w = TAU*f/SR; al = np.sin(w)/(2*q); c = np.cos(w)
    b = np.array([1+al*A, -2*c, 1-al*A]); a = np.array([1+al/A, -2*c, 1-al/A])
    return signal.lfilter(b/a[0], a/a[0], x, axis=0)

def shelf(x, f, g, hi=True):
    A = 10**(g/40); w = TAU*f/SR; c = np.cos(w); s = np.sin(w); al = s/2*np.sqrt(2); k = 2*np.sqrt(A)*al
    if hi:
        b = [A*((A+1)+(A-1)*c+k), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-k)]
        a = [(A+1)-(A-1)*c+k, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-k]
    else:
        b = [A*((A+1)-(A-1)*c+k), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-k)]
        a = [(A+1)+(A-1)*c+k, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-k]
    return signal.lfilter(np.array(b)/a[0], np.array(a)/a[0], x, axis=0)

@nb.njit(cache=True, fastmath=True)
def _svf(x, fc, q, mode):
    y = np.empty_like(x); s1 = 0.0; s2 = 0.0
    for i in range(len(x)):
        g = np.tan(np.pi*min(fc[i], 20000.0)/44100.0); k = 1/q[i]
        a1 = 1/(1+g*(g+k)); a2 = g*a1; a3 = g*a2
        v3 = x[i]-s2; v1 = a1*s1+a2*v3; v2 = s2+a2*s1+a3*v3
        s1 = 2*v1-s1; s2 = 2*v2-s2
        if mode == 0: y[i] = v2
        elif mode == 1: y[i] = k*v1
        else: y[i] = x[i]-k*v1-v2
    return y
def svf(x, fc, q=0.7, mode='lp'):
    n = len(x)
    fc = np.broadcast_to(np.asarray(fc, float), n).copy(); q = np.broadcast_to(np.asarray(q, float), n).copy()
    return _svf(np.asarray(x, float).copy(), fc, q, {'lp':0,'bp':1,'hp':2}[mode])

def sat(x, drive=2.0, asym=0.0, os=4):
    """Oversampled tanh saturation, unity peak-ish output."""
    y = resample_poly(x, os, 1, axis=0) if os > 1 else x
    y = np.tanh(y*drive+asym)-np.tanh(asym)
    y = resample_poly(y, 1, os, axis=0)[:len(x)] if os > 1 else y
    return y/np.tanh(drive)

# ---------- modal ----------
@nb.njit(cache=True, fastmath=True)
def _modal(n, f, t60, a, ph, glide, gt):
    y = np.zeros(n)
    for m in range(len(f)):
        if f[m] > 20000 or f[m] < 5: continue
        d = np.exp(-6.908/(t60[m]*44100.0)); e = a[m]; p = ph[m]; w = 2*np.pi*f[m]/44100.0
        nn = min(n, int(t60[m]*44100*1.4)); g = glide; gd = np.exp(-1.0/(gt*44100.0))
        for i in range(nn):
            y[i] += e*np.sin(p); p += w*(1+g); g *= gd; e *= d
    return y
def modal(d, f, t60, a, hit=0.0004, r=None, glide=0.0, gt=0.02):
    """Struck body: sum of damped modes, softened by a contact pulse of `hit` seconds."""
    f = np.asarray(f, float); t60 = np.broadcast_to(np.asarray(t60, float), len(f)).copy()
    a = np.broadcast_to(np.asarray(a, float), len(f)).copy()
    ph = r.uniform(0, .6, len(f)) if r is not None else np.zeros(len(f))
    y = _modal(N(d), f, t60, a, ph, glide, gt)
    k = N(hit)
    if k > 2:
        w = np.sin(np.linspace(0, np.pi, k)); y = oaconvolve(y, w/w.sum())[:len(y)]
    return y

@nb.njit(cache=True, fastmath=True)
def _res(x, f, t60, a):
    y = np.zeros(len(x))
    for m in range(len(f)):
        rr = np.exp(-6.908/(t60[m]*44100.0)); w = 2*np.pi*f[m]/44100.0
        b1 = 2*rr*np.cos(w); b2 = -rr*rr; g = a[m]*(1-rr)*2; y1 = 0.0; y2 = 0.0
        for i in range(len(x)):
            v = g*x[i]+b1*y1+b2*y2; y2 = y1; y1 = v; y[i] += v
    return y
def res(x, f, t60, a):
    """Drive a bank of resonators with any signal (scrapes, rattles, crackle in a body)."""
    f = np.asarray(f, float)
    return _res(np.asarray(x, float).copy(), f, np.broadcast_to(np.asarray(t60, float), len(f)).copy(), np.broadcast_to(np.asarray(a, float), len(f)).copy())

# ---------- strings ----------
@nb.njit(cache=True, fastmath=True)
def _ks(exc, delay, loss, bright, n):
    M = 4096; buf = np.zeros(M); y = np.empty(n); lpv = 0.0; ne = len(exc)
    for i in range(n):
        D = delay[i]; p = i-D; k = int(np.floor(p)); fr = p-k
        a = buf[(k-1)%M]; b = buf[k%M]; c = buf[(k+1)%M]; d = buf[(k+2)%M]
        v = b+0.5*fr*(c-a+fr*(2*a-5*b+4*c-d+fr*(3*(b-c)+d-a)))
        lpv = bright*v+(1-bright)*lpv
        o = loss*lpv
        if i < ne: o += exc[i]
        buf[i%M] = o; y[i] = o
    return y
def string(f, d, t60, bright=0.7, pick=0.13, vel=1.0, tone=5000, r=None, bend=None, noisy=0.35):
    """Karplus-Strong string with pick position, brightness by velocity, optional pitch-curve `bend` (ratio)."""
    r = r or R(0); n = N(d); P = SR/f
    bright = float(np.clip(bright, .05, 1))
    dl = np.full(n, P) if bend is None else P/bend[:n]
    dl = dl-(1-bright)/bright*np.cos(TAU*f/SR)
    dl = np.maximum(dl, 3.0)
    ne = int(P); e = np.zeros(ne)
    pk = max(2, int(P*pick))
    e[:pk] = np.linspace(0, 1, pk); e[pk:] = np.linspace(1, 0, ne-pk)
    e = np.diff(e, prepend=0); e = e/np.abs(e).max()*(1-noisy)+noisy*r.uniform(-1, 1, ne)
    e -= e.mean(); e = lp(np.concatenate([e, np.zeros(64)]), tone*(0.45+0.55*vel), 1)
    w = TAU*f/SR
    lf = 1/np.sqrt((1+(1-bright)**2-2*(1-bright)*np.cos(w)))*bright
    loss = min(10**(-3*P/SR/t60)/lf, 0.99999)
    y = _ks(e, dl, loss, bright, n)
    return y*vel

@nb.njit(cache=True, fastmath=True)
def _bowed(per, vb, press, nz, n, beta):
    M = 8192; nk = np.zeros(M); br = np.zeros(M); y = np.empty(n); s = 0.0
    def rd(buf, i, D):
        p = i-D; k = int(np.floor(p)); fr = p-k
        return buf[k%M]*(1-fr)+buf[(k+1)%M]*fr
    for i in range(n):
        D = per[i]-1.67
        bo = rd(br, i, max(1.01, D*beta)); no = rd(nk, i, max(1.01, D*(1-beta)))
        s = 0.35*0.95*bo+0.65*s
        br_r = -s; nu_r = -no
        dv = vb[i]*(1+nz[i])-(br_r+nu_r)
        t = abs(dv*(5-4*press[i]))+0.75; t = t**-4.0
        if t > 0.98: t = 0.98
        if t < 0.01: t = 0.01
        nv = dv*t
        nk[i%M] = br_r+nv; br[i%M] = nu_r+nv; y[i] = bo
    return y
def bowed(f, vel, press=0.55, noise_amt=0.06, beta=0.127, r=None):
    """Friction-model bowed string. f, vel: arrays."""
    n = len(f); r = r or R(1)
    nz = noise(n, r, -2, 200, 9000)*noise_amt
    y = _bowed(SR/f, vel, np.broadcast_to(np.asarray(press, float), n).copy(), nz, n, beta)
    return y-lp(y, 25, 1)

# ---------- pulses / voices ----------
def phase(f): return TAU*np.cumsum(f)/SR
def pulse(f, k):
    """Band-limited-ish pulse train whose brightness follows k (brass, vocal folds)."""
    ph = phase(np.asarray(f, float)); k = np.broadcast_to(np.asarray(k, float), len(ph))
    y = np.exp(k*(np.cos(ph)-1))
    return y-lp(y, 12, 1)

def formants(x, fs, bws, gs):
    """Parallel band-pass vocal tract. Each of fs may be a scalar or curve."""
    y = np.zeros(len(x))
    for f, b, g in zip(fs, bws, gs):
        if np.ndim(f) == 0:      # static formant: plain biquad (fast)
            w = TAU*min(f, 18000)/SR; al = np.sin(w)/(2*max(f/b, .4)); y += db(g)*signal.lfilter(np.array([al, 0, -al])/(1+al), np.array([1, -2*np.cos(w)/(1+al), (1-al)/(1+al)]), x); continue
        f = np.broadcast_to(np.asarray(f, float), len(x))
        y += db(g)*svf(x, f, np.maximum(f/b, .4), 'bp')
    return y

# ---------- space ----------
def make_ir(seed=7, rt=(2.0, 1.5, 0.7), d=2.2, early=1.0, late=0.5, size=1.0):
    """Large stone courtyard: discrete facade reflections + diffuse tail with frequency dependent decay. Stereo."""
    r = R(seed); n = N(d); t = np.arange(n)/SR; out = np.zeros((n, 2))
    for ch in range(2):
        l = noise(n, r, 0, 60, 350)*np.exp(-6.908*t/rt[0])*0.9
        m = noise(n, r, 0, 350, 2800)*np.exp(-6.908*t/rt[1])
        h = noise(n, r, -2, 2800, 14000)*np.exp(-6.908*t/rt[2])*0.7
        build = 1-np.exp(-t/(0.045*size))
        out[:, ch] = (l+m+h)*build*late*0.06
        for i in range(26):
            dt = (0.007+0.012*i**1.12*r.uniform(.8, 1.2))*size
            if dt+0.01 >= d: break
            k = N(dt); g = early*0.5*r.choice([-1, 1])*0.86**i*r.uniform(.6, 1)
            w = np.exp(-np.arange(N(.006))/SR/(0.0002+0.00006*i)); w /= np.sqrt((w**2).sum())
            m2 = min(len(w), n-k); out[k:k+m2, ch] += g*w[:m2]
    return out/np.sqrt((out**2).sum()/2)
_irs = {}
def ir(kind):
    if kind not in _irs:
        _irs[kind] = {
            'court': lambda: make_ir(7, (2.0, 1.6, .75), 2.2, 1.0, .5),
            'small': lambda: make_ir(11, (.5, .4, .25), .6, 1.0, .35, .45),
            'huge':  lambda: make_ir(5, (3.6, 2.9, 1.2), 3.8, .7, .8, 1.6),
            'hall':  lambda: make_ir(9, (2.8, 2.4, 1.3), 3.0, .35, .8, 1.2),
        }[kind]()
    return _irs[kind]
def verb(x, kind='court', wet=0.25, d=None, stereo=False, pre=0.0):
    """Return dry + wet (tail extended by d seconds)."""
    I = ir(kind); d = len(I)/SR if d is None else d
    x2 = x if x.ndim == 2 else np.stack([x, x], 1)
    n = len(x)+N(d); y = np.zeros((n, 2)); y[:len(x)] = x2
    for c in range(2):
        w = oaconvolve(x2[:, c], I[:, c])[:n-N(pre)]
        y[N(pre):N(pre)+len(w), c] += wet*w
    return y if stereo else y.mean(1)

# ---------- assembly ----------
class Canvas:
    def __init__(s, d, ch=1): s.y = np.zeros(N(d)) if ch == 1 else np.zeros((N(d), 2)); s.ch = ch
    def add(s, x, t=0.0, g=1.0, pan=0.0):
        k = N(t)
        if k >= len(s.y): return s
        if k < 0: x = x[-k:]; k = 0
        m = min(len(x), len(s.y)-k)
        if s.ch == 1: s.y[k:k+m] += g*x[:m]
        elif x.ndim == 2: s.y[k:k+m] += g*x[:m]
        else:
            a = (pan+1)*np.pi/4
            s.y[k:k+m, 0] += g*np.cos(a)*1.414*x[:m]; s.y[k:k+m, 1] += g*np.sin(a)*1.414*x[:m]
        return s

@nb.njit(cache=True)
def _limit(env, look, rel, ceil):
    n = len(env); g = np.ones(n); cur = 1.0; a = np.exp(-1.0/rel)
    # sliding minimum of required gain over the lookahead window
    need = np.minimum(1.0, ceil/np.maximum(env, 1e-9)); q = np.empty(n, np.int64); h = 0; t = 0; mn = np.empty(n)
    for i in range(n+look):
        if i < n:
            while t > h and need[q[t-1]] >= need[i]: t -= 1
            q[t] = i; t += 1
        j = i-look
        if j >= 0:
            while q[h] < j: h += 1
            mn[j] = need[q[h]]
    for i in range(n):
        cur = min(mn[i], 1-(1-cur)*a); g[i] = cur
    return g
def limit(x, ceil=0.7, look=0.002, rel=0.06):
    e = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    L = N(look); g = _limit(e, L, rel*SR, ceil)
    k = np.hanning(L+2)[1:-1]; g = np.convolve(np.concatenate([np.full(L, g[0]), g]), k/k.sum())[L:L+len(e)] if L > 3 else g
    y = x*(g if x.ndim == 1 else g[:, None])
    return np.clip(y, -ceil, ceil)

def comp(x, thr=-18, ratio=3, att=0.005, rel=0.1, makeup=0):
    e = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    g = _comp(e, thr, ratio, np.exp(-1/(att*SR)), np.exp(-1/(rel*SR)))
    return x*(g if x.ndim == 1 else g[:, None])*db(makeup)
@nb.njit(cache=True)
def _comp(e, thr, ratio, a, r):
    g = np.empty(len(e)); s = 0.0
    for i in range(len(e)):
        c = a if e[i] > s else r; s = c*s+(1-c)*e[i]
        l = 20*np.log10(s+1e-9); o = max(0.0, l-thr); g[i] = 10**(-o*(1-1/ratio)/20)
    return g

def norm(x, p=1.0): return x*p/(np.abs(x).max()+1e-12)

# ---------- granular materials ----------
def scatter(d, times, amps, maker):
    c = Canvas(d)
    for t, a in zip(times, amps): c.add(maker(t), t, a)
    return c.y
def poisson(d, rate, r):
    """Event times; rate may be a function of t."""
    ts = []; t = 0; rm = rate if not callable(rate) else max(rate(x) for x in np.linspace(0, d, 60))
    while True:
        t += r.exponential(1/rm)
        if t >= d: return np.array(ts)
        if not callable(rate) or r.random() < rate(t)/rm: ts.append(t)
def crackle(d, rate, r, lo=900, hi=6500, size=1.0):
    """Fire crackle: tiny broken-wood snaps, heavy-tailed amplitudes."""
    def mk(t):
        f = np.exp(r.uniform(np.log(lo), np.log(hi))); k = 3
        return modal(.03, f*r.uniform(.6, 1.7, k), r.uniform(.003, .014, k)*size, r.uniform(.3, 1, k), 0.0002, r)
    ts = poisson(d, rate, r); return scatter(d, ts, np.minimum(r.pareto(1.6, len(ts))*.25+.05, 1.3), mk)
def stones(d, rate, r, lo=350, hi=3500, t60=(.015, .06)):
    """Pebbles and rubble: short low-Q modal clacks with a gritty contact."""
    def mk(t):
        f = np.exp(r.uniform(np.log(lo), np.log(hi))); k = 5
        y = modal(.09, f*np.array([1, 1.47, 2.09, 2.56, 3.4])*r.uniform(.95, 1.05, k), r.uniform(*t60, k), [1, .7, .5, .35, .2], .0005, r)
        y[:N(.004)] += .5*noise(N(.004), r, 0, 800, 9000)*np.linspace(1, 0, N(.004))
        return y*(900/f)**.35
    ts = poisson(d, rate, r); return scatter(d, ts, np.minimum(r.pareto(1.8, len(ts))*.35+.08, 1.4), mk)
def shards(d, rate, r, lo=2200, hi=9000, t60=(.05, .35)):
    """Glass / ice fragments."""
    def mk(t):
        f = np.exp(r.uniform(np.log(lo), np.log(hi))); k = 4
        return modal(.4, f*np.array([1, 1.61, 2.27, 2.9])*r.uniform(.96, 1.04, k), r.uniform(*t60, k)*np.array([1, .7, .5, .4]), [1, .6, .4, .25], .00025, r)
    ts = poisson(d, rate, r); return scatter(d, ts, np.minimum(r.pareto(1.7, len(ts))*.3+.06, 1.2), mk)
def bubbles(d, rate, r, rmin=.0009, rmax=.006, rise=.12):
    """Minnaert bubbles: decaying, slightly rising sines."""
    def mk(t):
        rad = np.exp(r.uniform(np.log(rmin), np.log(rmax))); f = 3.0/rad; dm = .13/rad+.0072*rad**-1.5
        n = N(min(.25, 7/dm)); s = np.arange(n)/SR; x = r.random()**3*rise*dm
        return (rad/rmax)**.8*np.sin(TAU*f*s*(1+x*s*.5))*np.exp(-dm*s)*np.clip(s/.0008, 0, 1)
    ts = poisson(d, rate, r); return scatter(d, ts, r.uniform(.15, 1, len(ts))**1.5, mk)

def whoosh(d, r, f, amp, q=1.0, slope=-3, turb=.45, rate=30):
    """Air in motion: noise through a moving two-stage resonance. Turbulence is slow and shallow (fast deep AM reads as a drum roll)."""
    n = N(d); rate = 3+rate*.3; turb *= .5; x = noise(n, r, slope, 40, 16000)
    fc = f*(1+.18*(slow(n, r, rate, -1, 1)))
    y = 1.5*svf(svf(x, fc, q*1.1, 'bp'), fc*1.12, q*.9, 'bp')+.22*svf(svf(x, fc*2.4, q*1.3, 'bp'), fc*2.4, q, 'bp')
    return y*amp*(1-turb+turb*2*slow(n, r, rate))

def loopify(x, n, xf):
    """Make a sustained texture of length n+xf loop by equal-power crossfading its tail into its head."""
    y = x[:n].copy(); w = np.linspace(0, 1, xf); a, b = np.sin(w*np.pi/2), np.cos(w*np.pi/2)
    if x.ndim == 2: a, b = a[:, None], b[:, None]
    y[:xf] = x[:xf]*a+x[n:n+xf]*b
    return y
