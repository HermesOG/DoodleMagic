"""Central Asian instruments by physical / modal models: dutar, rubab, chang, sato/ghijak, karnay, doira, nagora, choir."""
from dsp import *
from functools import lru_cache

@lru_cache(None)
def body(kind):
    r = R({'dutar':21,'rubab':22,'chang':23,'sato':24}[kind])
    spec = {'dutar': ([190, 265, 390, 520, 710, 980, 1350, 1900, 2700], .07, [1, .9, .9, .7, .55, .4, .3, .2, .12]),
            'rubab': ([150, 240, 330, 460, 640, 900, 1250, 1750, 2500, 3400], .045, [.8, 1, 1, .8, .8, .7, .55, .45, .3, .2]),
            'chang': ([120, 210, 340, 500, 760, 1150, 1700, 2600, 3900], .12, [.5, .6, .7, .6, .5, .45, .4, .3, .2]),
            'sato':  ([210, 295, 440, 580, 830, 1180, 1700, 2450, 3300], .06, [.7, .9, 1, .8, .7, .6, .5, .5, .25])}[kind]
    f = np.array(spec[0])
    ff = np.concatenate([f, f*r.uniform(1.05, 1.18, len(f))]); a = np.concatenate([spec[2], .6*np.array(spec[2])])*r.choice([-1, 1], 2*len(f))
    y = modal(.25, ff, spec[1]*r.uniform(.6, 1.3, len(ff)), a, 0)
    y = y/np.sqrt((y**2).sum()); y *= .75
    y[0] += 1.25
    return y
def thru(x, kind): return oaconvolve(x, body(kind))[:len(x)]

def pluck(kind, f, d, vel=.8, r=None, slide=None, trem=0):
    """One plucked note. slide: start ratio that glides into pitch (ornament)."""
    f = hz(f); r = r or R(int(f*7)); n = N(d); t = np.arange(n)/SR
    bend = np.ones(n)*2**(r.normal(0, 1.5)/1200)
    if slide: bend *= 1+(slide-1)*np.exp(-t/.03)
    bend *= 1+.0035*vel*np.exp(-t/.05)
    if kind == 'dutar':
        y = string(f, d, 1.5*(220/f)**.35, .74, .14, vel, 7500, r, bend, .3)
        y2 = string(f*2**(r.normal(3, 1)/1200), d, 1.3*(220/f)**.35, .68, .18, vel, 6000, r, bend, .3)
        y = y+.5*np.roll(y2, N(.0012))
        k = noise(N(.012), r, -2, 900, 9000)*dec(N(.012), .008); y[:len(k)] += .10*vel*k
        y = thru(y, 'dutar')
    elif kind == 'rubab':
        y = string(f, d, .9*(220/f)**.4, .84, .09, vel, 9500, r, bend, .35)
        k = noise(N(.01), r, -2, 900, 7000)*dec(N(.01), .008); y[:len(k)] += .1*vel*k
        k = modal(.08, [170, 310, 520], [.05, .04, .03], [1, .7, .4], .001); y[:len(k)] += .22*vel*k
        y = thru(y, 'rubab')
    elif kind == 'chang':
        y = np.zeros(n)
        for c in (-4, 0, 3.5):
            y += string(f*2**(c/1200), d, 3.4*(300/f)**.4, .94, .10, vel, 13000, r, None, .18)
        k = modal(.03, [2300, 3900], [.012, .008], [1, .6], .0004); y[:len(k)] += .1*vel*k
        y = thru(y, 'chang')*.5
    elif kind == 'bass':
        y = string(f, d, 1.6, .4, .2, vel, 1800, r, bend, .2)+.6*string(f*1.003, d, 1.3, .3, .3, vel, 1200, r, bend, .1)
        y = sat(y*1.6, 1.6, .15, 2); y = thru(y, 'dutar')
    return fade(y, .0005, min(.05, d*.3))

def contour(notes, spb, d, glide=.045, vib=.011, vrate=5.4, r=None, orn=True):
    """notes: [(start_beat, dur_beats, pitch, vel)] -> f0 and level arrays for a sustained instrument."""
    r = r or R(3); n = N(d); lf = np.zeros(n); lev = np.zeros(n); t = np.arange(n)/SR
    ns = sorted(notes); cur = np.log2(hz(ns[0][2])); lf[:] = cur
    for i, (b, L, p, v) in enumerate(ns):
        a = N(b*spb); z = N(ns[i+1][0]*spb) if i+1 < len(ns) else n
        tgt = np.log2(hz(p)); seg = t[a:z]-t[min(a, n-1)] if a < n else np.array([])
        if len(seg) == 0: continue
        prev = lf[a-1] if a > 0 else tgt
        c = tgt+(prev-tgt)*np.exp(-seg/glide*2.2)
        if orn and L*spb > .55:   # upper mordent, the "nola" shake of maqom singing
            c += (1.05/12)*np.exp(-((seg-.085)/.028)**2)
        dl = np.clip((seg-.18)/.35, 0, 1); rate = vrate*(1+.05*r.normal())
        c += vib*dl*np.sin(TAU*rate*seg+r.uniform(0, 1))
        lf[a:z] = c
        e = min(N((b+L)*spb), n)
        s = t[a:e]-t[a]; Ld = max(L*spb, .05)
        sh = v*(.75+.25*np.sin(np.pi*np.clip(s/Ld, 0, 1)))*np.clip(s/.03, .25 if a > 0 and lev[a-1] > 0 else 0, 1)
        lev[a:e] = np.maximum(sh, lev[a:e])
    f = 2**lf*(1+.0015*slow(n, r, 7, -1, 1))
    k = N(.03); w = np.hanning(k); lev = np.convolve(lev, w/w.sum(), 'same')
    return f, lev

def sato(notes, spb, d, seed=1, bright=1.0, players=1, vib=.011, glide=.045):
    """Bowed tanbur / ghijak lead from the friction model."""
    out = np.zeros(N(d))
    for p in range(players):
        r = R(seed+31*p); f, lev = contour(notes, spb, d, glide*(1+.3*p), vib, 5.4+.35*p, r)
        f = f*2**([0, 6, -5, 3][p]/1200)
        y = bowed(f, .02+.2*lev, .5+.12*slow(len(f), r, 3), .05, .127, r)
        g = np.clip(lev*2.2, 0, 1)**.8
        y = y*g
        y = .55*thru(y, 'sato')+.45*formants(y, [480, 950, 1750, 3100], [160, 260, 420, 700], [0, 0, -2, -4])
        y = shelf(y, 2200, 3+5*bright); y += .012*bright*hp(noise(len(f), r, -1, 1500, 11000), 2500)*g*(.5+.5*np.sign(np.sin(phase(f))))*(.5+lev)
        out += y*(1 if p == 0 else .75)
    return out*1.6

def karnay(notes, spb, d, seed=1, players=2, grit=.35, bright=1.0):
    """Long brass horn: pressure-dependent brightness, lip buzz, bell radiation."""
    out = np.zeros(N(d))
    for p in range(players):
        r = R(seed+17*p); f, lev = contour(notes, spb, d, .05+.02*p, .004, 4.6, r, orn=False)
        n = len(f); f = f*2**([0, 7, -8, 4][p]/1200)*(1+.004*slow(n, r, 12, -1, 1)*(1+2*np.exp(-np.arange(n)/SR/.1)))
        att = np.convolve(np.abs(np.diff(lev, prepend=0)), np.ones(N(.05)), 'same'); att = np.clip(att*2, 0, 1)
        k = (1.6+36*bright*np.clip(lev, 0, 1.3)**1.8)*(1+.35*att)*(1+.12*slow(n, r, 18, -1, 1))
        y = pulse(f, k)*np.clip(lev, 0, 1.2)**.9
        y += grit*pulse(f*.5, k*.6)*lev*.4*slow(n, r, 6)
        y *= 1-.22*slow(n, r, 28, 0, 1, 2)*(.4+.6*att); y += .055*noise(n, r, -3, 300, 7000)*lev*(.4+.6*(np.cos(phase(f))>.3))
        y = formants(y, [f.mean()*1.02, 420, 780, 1350, 2400], [120, 220, 300, 500, 1100], [0, 2, 3, 3, 1])+.4*y
        y = sat(hp(y, 45, 1)*1.8, 1.7, .12, 2)
        out += shelf(y, 1800, 2.5)*(1 if p == 0 else .8)
    return out/players**.6

def choir(chord, d, vowel='a', seed=1, voices=5, a=.6, rel=.8, dark=0.0):
    """Choir-like pad: many detuned drifting voices through a shared vowel."""
    V = {'a': ([650, 1080, 2650, 3300], [90, 110, 180, 260], [0, -4, -16, -20]),
         'o': ([420, 780, 2500, 3100], [80, 100, 180, 260], [0, -7, -22, -26]),
         'u': ([320, 640, 2300, 3000], [70, 90, 180, 260], [0, -12, -28, -32])}[vowel]
    r = R(seed); n = N(d); t = np.arange(n)/SR; out = np.zeros((n, 2))
    for nt in chord:
        f0 = hz(nt)
        for v in range(voices):
            f = f0*2**(r.normal(0, 7)/1200)*(1+.004*slow(n, r, 1.5, -1, 1)+.006*np.sin(TAU*r.uniform(4.6, 5.8)*t+r.uniform(0, 6))*np.clip((t-.3)/.8, 0, 1))
            y = pulse(f, 7)+.05*noise(n, r, -3, 200, 7000)
            sc = r.uniform(.93, 1.09)*(1-.12*dark)
            y = formants(y, [x*sc for x in V[0]], V[1], V[2])+.03*y
            y *= np.clip((t-r.uniform(0, .08))/a, 0, 1)**1.3*np.clip((d-t)/rel, 0, 1)**1.2*(.8+.2*slow(n, r, 1.2))
            p = r.uniform(-.8, .8); an = (p+1)*np.pi/4
            out[:, 0] += y*np.cos(an); out[:, 1] += y*np.sin(an)
    return out*1.2/np.sqrt(len(chord)*voices)

def drone(notes, d, seed=1, bright=1.0, periodic=True):
    """Deep tanbur-like drone: slowly beating strings and sub. Periodic over d when asked."""
    r = R(seed); n = N(d); t = np.arange(n)/SR; out = np.zeros((n, 2))
    q = (lambda f: np.round(f*d)/d) if periodic else (lambda f: f)
    for nt, g in notes:
        f0 = hz(nt)
        for v in range(5):
            f = q(f0*2**(r.normal(0, 5)/1200)); ph = r.uniform(0, 6); p = r.uniform(-.7, .7); an = (p+1)*np.pi/4
            y = np.zeros(n)
            for h in range(1, 22):
                fh = q(f*h)
                if fh > 6000: break
                rate = q(r.uniform(.05, .3)) or 1/d
                y += np.sin(TAU*fh*t+ph*h+r.uniform(0, 1))*h**-1.35*(.55+.45*np.sin(TAU*rate*t+r.uniform(0, 6)))*np.exp(-fh/(1400*bright))
            out[:, 0] += g*y*np.cos(an); out[:, 1] += g*y*np.sin(an)
    return out*.25

RATIO = np.array([1, 1.59, 2.14, 2.30, 2.65, 2.92, 3.16, 3.50, 3.60, 4.06])
def rings(r, d=.22, g=1.0):
    """The little iron rings inside a doira's frame."""
    c = Canvas(d)
    for i in range(r.integers(4, 8)):
        k = 7; f = r.uniform(3600, 11500, k)
        c.add(modal(.16, f, r.uniform(.025, .12, k), r.uniform(.2, 1, k), .0002, r), abs(r.normal(.006, .012)), r.uniform(.3, 1))
    return c.y*g*.16
def doira(kind, vel=.8, r=None, tune=92.0):
    r = r or R(int(vel*1000)); f0 = tune*(1+r.normal(0, .008))
    if kind == 'dum':
        y = modal(.6, f0*RATIO[:8]*r.normal(1, .01, 8), np.array([.42, .3, .2, .18, .13, .12, .1, .08])*(.7+.5*vel), [1, .5, .42, .25, .22, .14, .12, .08], .0016, r, .28*vel, .022)
        k = noise(N(.02), r, -2.5, 300, 8000)*dec(N(.02), .012); y[:len(k)] += .30*vel*k
        g = .20
    elif kind == 'tak':
        ff = np.array([238, 372, 505, 640, 815, 1010, 1330, 1710, 2300])*(1+r.normal(0, .015))
        y = modal(.3, ff*r.normal(1, .01, 9), np.array([.14, .16, .13, .11, .09, .07, .05, .04, .03]), [.7, 1, .9, .7, .6, .5, .4, .3, .2], .0005, r, .06, .01)*.55
        k = noise(N(.012), r, -.5, 1200, 12000)*dec(N(.012), .009); y[:len(k)] += .34*vel*k
        g = .42
    elif kind == 'slap':
        ff = np.array([310, 470, 690, 930, 1280, 1750, 2400, 3200])*(1+r.normal(0, .02))
        y = modal(.2, ff, np.array([.06, .06, .05, .045, .04, .035, .03, .02]), [.8, 1, 1, .9, .8, .7, .5, .35], .0003, r)*.6
        k = bp(noise(N(.05), r, -1, 700, 9000), 900, 5200)*dec(N(.05), .035); y[:len(k)] += .75*k
        g = .5
    else:  # 'ka' finger tick
        y = modal(.12, np.array([520, 760, 1120, 1600, 2300])*(1+r.normal(0, .03)), np.array([.05, .05, .04, .03, .02]), [1, .9, .7, .5, .3], .0004, r)*.4
        k = noise(N(.006), r, 0, 1500, 9000)*dec(N(.006), .005); y[:len(k)] += .15*k
        g = .3
    c = Canvas(max(.35, len(y)/SR)); c.add(y).add(rings(r), 0, g*(.5+vel)/.16*.16*2)
    return c.y*vel

def nagora(vel=1.0, r=None, f0=52, size=1.0):
    """Huge skin drum ensemble (3 players): the epic low end."""
    r = r or R(int(vel*777)); c = Canvas(1.5*size)
    for p in range(3):
        f = f0*[1, 1.12, .93][p]*(1+r.normal(0, .006))
        y = modal(1.4*size, f*RATIO, np.array([.95, .6, .45, .4, .3, .26, .22, .2, .18, .15])*size*(.6+.5*vel), [1, .6, .45, .3, .3, .22, .18, .14, .12, .1], .0022, r, .55*vel, .028)
        k = noise(N(.05), r, -5, 120, 3800)*dec(N(.05), .04); y[:len(k)] += .4*vel*k
        k = modal(.03, [900, 1500, 2300], [.012, .01, .008], [1, .7, .4], .0004, r); y[:len(k)] += .15*vel*k
        c.add(y, [0, r.uniform(.002, .011), r.uniform(.004, .016)][p], [1, .7, .6][p])
    return sat(c.y*.8, 1.5, .08, 2)*vel

def tabl_metal(r, vel=1.0, d=1.2, lo=2500, hi=12000):
    """Metal wash (cymbal-like, bronze bowls) from dense inharmonic modes."""
    k = 90; f = np.exp(r.uniform(np.log(lo*.25), np.log(hi), k))
    y = modal(d, f, d*r.uniform(.3, 1, k)*(2500/np.maximum(f, 2500))**.5, r.uniform(.2, 1, k)*(f/hi)**.3, .0006, r)
    return hp(y, lo*.5)*.05*vel

def bell(f, d=1.2, t60=.9, vel=1.0, r=None, warm=.5):
    """Tiny warm bell."""
    f = hz(f); r = r or R(int(f))
    rat = np.array([.5, 1, 1.003, 2.0, 2.76, 4.07, 5.4, 6.8]); a = np.array([.12*warm, 1, .5, .35, .28*(1-warm*.5), .14*(1-warm*.5), .1*(1-warm*.6), .05*(1-warm)])
    t6 = t60*np.array([1.1, 1, 1.1, .6, .42, .25, .16, .1])
    return modal(d, f*rat, t6, a, .0009, r)*vel
