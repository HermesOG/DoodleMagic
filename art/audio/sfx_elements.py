"""Element spells, player movement, combat feedback, UI."""
from instruments import *
REG = {}
def sfx(name, role, loop=False, loop_d=0.0, stereo=False, kbps=112, drive=1.5, rev=None, tail=-52):
    """role -> loudness target group. loop functions return exactly loop_d seconds of periodic audio."""
    def deco(fn):
        REG[name] = dict(fn=fn, role=role, loop=loop, loop_d=loop_d, stereo=stereo, kbps=kbps, drive=drive, rev=rev, tail=tail)
        return fn
    return deco

# ================= building blocks =================
def thump(d, f0, f1, t60, sweep=.05, drive=2.0, click=.15, r=None):
    n = N(d); t = np.arange(n)/SR
    f = f1+(f0-f1)*np.exp(-t/sweep)
    y = np.sin(phase(f))*dec(n, t60, .0012)
    y = sat(y*1.1, drive, .12, 2)
    if click and r is not None:
        k = noise(N(.012), r, -3, 200, 7000)*dec(N(.012), .009, .0002); y[:len(k)] += click*k
    return y

def explosion(d, size, r, rev=.22, debris=1.0, fire=.5):
    n = N(d); c = Canvas(d); s = size
    # 1 crack
    k = N(.05); c.add(noise(k, r, 1, 900, 16000)*dec(k, .03, .0002), 0, .55)
    c.add(modal(.12, r.uniform(300, 2400, 12), r.uniform(.02, .07, 12), r.uniform(.3, 1, 12), .0004, r), 0, .16)
    # 2 fireball body: saturated noise with the lid closing, in overlapping billows
    for i, (at, g) in enumerate([(0, 1), (.035*s, .7), (.085*s, .6), (.16*s, .42), (.27*s, .3)]):
        L = d-at; m = N(L); x = noise(m, r, -4.5, 25, 14000)
        fc = bpts([(0, 7500/(1+.6*i)), (.05*s, 2600/(1+.35*i)), (.25*s, 700), (.8*s, 230), (d, 120)], m, True)
        x = svf(x, fc*(1+.3*slow(m, r, 22, -1, 1)), .8)*dec(m, .55*s/(1+.2*i), .002+.012*i)
        c.add(sat(x*1.4, 3.2, .1, 2), at, .62*g)
    # 3 low end
    c.add(thump(d, 130/s**.5, 34/s**.25, .55*s, .055*s, 2.6), 0, .95)
    c.add(thump(d, 75/s**.5, 28, .7*s, .1*s, 1.8), .05*s, .5)
    # 4 rubble and burning
    if debris: c.add(stones(d*.8, lambda t: 90*np.exp(-t/(.3*s)), r, 300, 3200), .07*s, .30*debris)
    if fire:
        c.add(crackle(d*.85, lambda t: 110*np.exp(-t/(.35*s)), r), .05*s, .35*fire)
        m = N(d*.9); f = whoosh(d*.9, r, bpts([(0, 900), (.4*s, 420), (d, 250)], m, True), dec(m, .75*s, .05*s), .7, -3, .7, 14); c.add(f, .04*s, .5*fire)
    return verb(sat(c.y*.75, 1.6, .05, 2), 'court', rev*s**.3, min(2.0, 1.1*s))

# ================= FIRE =================
@sfx('fire_cast', 'cast', drive=1.3)
def _(r):
    d = .5; n = N(d); c = Canvas(d); a = bpts([(0, 0), (.035, 1), (.1, .8), (.26, .25), (d, 0)], n)
    c.add(whoosh(d, r, bpts([(0, 260), (.06, 820), (.2, 460), (d, 230)], n, True), a, .75, -4, .8, 40), 0, 1.5)       # flame body
    c.add(whoosh(d, r, bpts([(0, 1200), (.05, 3200), (.2, 1700), (d, 900)], n, True), a**1.5, .8, -2, .5, 30), 0, .45)   # air it eats
    c.add(crackle(d-.05, lambda t: 85*np.exp(-t/.2), r, 1100, 5200, 1.3), .03, .5); c.add(thump(.25, 120, 66, .16, .05, 1.2, 0), .01, .3)
    return lp(verb(c.y, 'small', .1, .1), 9500, 1)

@sfx('fireball_cast', 'cast_big')
def _(r):
    d = 1.05; n = N(d); c = Canvas(d); a = bpts([(0, 0), (.06, .9), (.12, 1), (.4, .5), (d, 0)], n)
    c.add(whoosh(d, r, bpts([(0, 170), (.1, 760), (.4, 420), (d, 170)], n, True), a, .75, -4.5, .9, 40), 0, 1.6)
    c.add(whoosh(d, r, bpts([(0, 900), (.1, 2900), (.4, 1500), (d, 700)], n, True), a**1.4, .8, -2.5, .6, 30), 0, .6)
    fl = noise(n, r, -5, 40, 1500)*slow(n, r, 13, .1, 1, 1.4); c.add(sat(fl*a*1.2, 1.8, .1), 0, .6)
    c.add(thump(.6, 105, 46, .42, .08, 1.7, 0), .02, .65); c.add(crackle(d-.1, lambda t: 110*np.exp(-t/.4), r, 800, 5200, 1.4), .05, .75)
    return verb(c.y, 'court', .13, .5)

@sfx('explosion_small', 'impact')
def _(r): return explosion(.95, .62, r, .2, .7, .6)
@sfx('explosion_big', 'impact_big', drive=1.9)
def _(r): return explosion(2.2, 1.5, r, .26, 1.0, .7)

@sfx('fire_ignite', 'cast_big')
def _(r):
    d = 1.25; n = N(d); c = Canvas(d); a = bpts([(0, .03), (.05, .25), (.14, 1), (.3, .7), (.7, .4), (d, 0)], n)
    c.add(whoosh(d, r, bpts([(0, 140), (.14, 620), (.35, 380), (d, 260)], n, True), a, .75, -4.5, 1.1, 45), 0, 1.6)
    c.add(whoosh(d, r, bpts([(0, 700), (.13, 2600), (.4, 1700), (d, 1200)], n, True), a, .8, -2.5, .9, 40), 0, .55)
    fl = noise(n, r, -5, 40, 1300)*slow(n, r, 11, .05, 1, 1.6); c.add(sat(fl*a*1.2, 1.6, .1), 0, .75)
    c.add(crackle(d-.1, lambda t: 95, r, 700, 5200, 1.7), .05, 1.5); c.add(thump(.5, 52, 78, .32, .1, 1.3, 0), .05, .5)
    return verb(c.y, 'court', .1, .4)

# ================= WATER / ICE =================
def glass(d, base, r, k=8, t60=.3, spread=3.2, hit=.0002):
    f = base*np.sort(np.concatenate([[1], r.uniform(1.15, spread, k-1)]))
    return modal(d, f, t60*(base/f)**.6*r.uniform(.6, 1.2, k), (base/f)**.5*r.uniform(.5, 1, k), hit, r)

@sfx('ice_cast', 'cast', drive=1.2)
def _(r):
    d = .45; n = N(d); c = Canvas(d)
    for at, f, g in [(0, 2150, .42), (.022, 2900, .34), (.05, 3900, .26)]: c.add(glass(d-at, f, r, 6, .3, 2.6, .0003), at, g)
    c.add(whoosh(d, r, bpts([(0, 1500), (.06, 3800), (.2, 5200), (d, 5200)], n, True), bpts([(0, 0), (.03, 1), (.09, .5), (.25, .05), (d, 0)], n), 1.3, -2, .2, 20), 0, .42)
    c.add(shards(d-.05, lambda t: 60*np.exp(-t/.12), r, 3000, 8500, (.06, .2)), .015, .22)
    return lp(verb(c.y, 'small', .2, .2), 12000, 1)

@sfx('ice_hit', 'impact_small')
def _(r):
    d = .6; c = Canvas(d); k = N(.025); c.add(noise(k, r, 0, 900, 14000)*dec(k, .012, .0002), 0, .4)
    for i in range(6): c.add(glass(.4, r.uniform(1400, 4200), r, 8, r.uniform(.08, .22), 3.4), abs(r.normal(0, .009)), .24)
    c.add(shards(d-.02, lambda t: 210*np.exp(-t/.09)+20*np.exp(-t/.3), r, 1900, 8500, (.04, .22)), .004, .75); c.add(thump(.16, 250, 110, .08, .02, 1.5, 0), 0, .42)
    return verb(c.y, 'small', .16, .2)

@sfx('freeze', 'cast_big')
def _(r):
    d = 1.3; n = N(d); c = Canvas(d)
    ts = np.cumsum(r.exponential(1, 90)*np.linspace(.022, .004, 90)+.0015); ts = np.concatenate([ts[ts < .33], .33+np.cumsum(r.exponential(.045, 14))])
    for t in ts:                      # ice sheet cracking outward: dry little snaps with a glassy ring
        f = np.exp(r.uniform(np.log(1100), np.log(4200))); c.add(modal(.2, f*np.array([1, 1.53, 2.31, 3.17]), np.array([.07, .05, .035, .02])*r.uniform(.5, 1.8), [1, .7, .5, .3], .0002, r), t, r.uniform(.12, .5)*(1 if t < .33 else .5))
        m = N(.006); c.add(noise(m, r, 1, 2000, 15000)*dec(m, .003, .0001), t, r.uniform(.05, .22))
    for f, g in [(1318, .16), (1976, .14), (2637, .11), (3951, .07)]: c.add(bell(f, 1.0, .8, 1, r, .3), .30, g)       # the spell sets
    c.add(whoosh(d, r, bpts([(0, 2200), (.3, 6500), (d, 5000)], n, True), bpts([(0, .1), (.28, 1), (.45, .35), (d, 0)], n), 1.4, -1.5, .1, 5), 0, .28); c.add(thump(.3, 140, 66, .16, .035, 1.4, 0), .3, .38)
    return verb(c.y, 'court', .18, .5)

@sfx('shatter', 'impact')
def _(r):
    d = 1.3; c = Canvas(d); k = N(.04); c.add(noise(k, r, 0, 900, 15000)*dec(k, .02, .0002), 0, .45)
    for i in range(9): c.add(glass(.7, r.uniform(1100, 3600), r, 8, r.uniform(.2, .5), 3.6), abs(r.normal(0, .012)), .22)
    c.add(shards(d-.02, lambda t: 170*np.exp(-t/.16)+32*np.exp(-t/.5), r, 1700, 8500, (.1, .45)), .006, .75); c.add(thump(.25, 230, 90, .12, .025, 1.6, 0), 0, .5)
    return verb(c.y, 'court', .15, .5)

@sfx('wave_cast', 'cast_big')
def _(r):
    d = 1.35; n = N(d); c = Canvas(d); a = bpts([(0, .02), (.1, .55), (.24, 1), (.55, .7), (.95, .25), (d, 0)], n)
    for f0, f1, f2, sl, g in [(260, 520, 300, -4, .6), (800, 1500, 700, -3, .85), (2200, 4800, 2300, -1.5, .7)]: c.add(whoosh(d, r, bpts([(0, f0), (.26, f1), (d, f2)], n, True), a, .55, sl, .35, 10), 0, g)
    c.add(bubbles(d-.1, lambda t: 260 if t < .8 else 110, r, .0022, .013, .2)*bpts([(0, .2), (.2, 1), (d, .4)], N(d-.1)), .04, 1.3)
    c.add(hp(noise(n, r, 0, 2500, 14000), 3000)*bpts([(0, 0), (.3, .5), (.45, 1), (1.0, .3), (d, 0)], n), 0, .2)     # foam
    return verb(c.y, 'court', .13, .5)

@sfx('heal', 'magic')
def _(r):
    d = 2.0; n = N(d); c = Canvas(d)
    for i, nt in enumerate(['D5', 'F#5', 'A5', 'D6', 'F#6']): c.add(bell(nt, 1.5, 1.3, .8, r, 1.0), .03+.11*i, .30*(1-.08*i)); c.add(bell(hz(nt)/2, 1.4, 1.1, .6, r, 1.0), .03+.11*i, .14)
    c.add(choir(['D4', 'A4', 'D5'], d, 'u', 5, 4, .35, 1.1).mean(1), 0, 2.2); c.add(bubbles(1.0, 14, r, .0014, .004), .05, .3)
    c.add(pluck('chang', 'D4', 1.6, .6, r), .03, .16)
    return lp(verb(c.y, 'hall', .22, .9), 9000, 1)

def wind(n, r, f, depth, rate, q, slope=-4):
    x = noise(n, r, slope, 40, 14000); m = slow(n, r, rate, -1, 1)
    return svf(np.tile(x, 2), np.tile(f*2**(m*depth), 2), q, 'bp')[n:]*np.tile(.35+.65*(m*.5+.5)**1.3, 1)

@sfx('blizzard_loop', 'loop', True, 6.0)
def _(r):
    n = N(6.0); y = 1.2*wind(n, r, 380, .5, .6, 1.2)+.5*wind(n, r, 900, .45, .6, 3, -3)+.22*wind(n, r, 1500, .35, .7, 4, -3)
    hiss = noise(n, r, -1.5, 1800, 12000)*slow(n, r, 1.2, .3, 1, 1.3); y = y+.22*hiss
    g = shards(6.2, 95, r, 2600, 9000, (.01, .06)); y += .4*loopify(g, n, N(.2))
    y += .8*wind(n, r, 130, .5, .8, .8, -6)
    return y

# ================= EARTH =================
STONE = np.array([1, 1.38, 1.83, 2.41, 2.92, 3.7, 4.9])
def slab(d, f, r, t60=.09, hit=.0007):
    return modal(d, f*STONE*r.uniform(.95, 1.05, 7), t60*np.array([1, .8, .7, .5, .4, .3, .2])*r.uniform(.8, 1.2, 7), [1, .8, .75, .5, .4, .3, .2], hit, r)
def grind(d, r, rate0, rate1, f=310, amp=None):
    """Stick-slip stone scrape exciting slab resonances."""
    n = N(d); ex = np.zeros(n); t = 0
    while t < d:
        x = t/d; rt = rate0*(rate1/rate0)**x; t += r.exponential(1/rt)*.6+.4/rt; k = N(t)
        if k < n-40: m = r.integers(6, 40); ex[k:k+m] += r.uniform(.3, 1)*r.uniform(-1, 1, m)*np.linspace(1, 0, m)
    y = res(ex, f*np.concatenate([STONE, STONE*1.21]), r.uniform(.012, .04, 14), r.uniform(.4, 1, 14))*2.2+.25*bp(ex, 900, 6000)
    return y*(1 if amp is None else amp)

@sfx('rock_cast', 'cast_big', drive=1.8)
def _(r):
    d = .5; n = N(d); c = Canvas(d)
    c.add(slab(.3, 260, r, .07), 0, .5); c.add(thump(.3, 160, 62, .17, .03, 2.2, .3, r), 0, .85)
    c.add(grind(.2, r, 130, 420, 330, bpts([(0, .6), (.13, 1), (.2, 0)], N(.2))), .012, .85)
    c.add(svf(noise(n, r, -5, 40, 2500), 260, 1)*bpts([(0, .5), (.17, 1), (.24, .5), (d, 0)], n), 0, .5)
    c.add(whoosh(.32, r, bpts([(0, 380), (.1, 1000), (.32, 420)], N(.32), True), bpts([(0, 0), (.09, 1), (.32, 0)], N(.32)), .9, -4, .4, 30), .13, .9)
    c.add(stones(.3, 60, r, 500, 3000), .15, .35)
    return verb(c.y, 'small', .15, .2)

@sfx('rock_hit', 'impact')
def _(r):
    d = .85; c = Canvas(d)
    k = N(.03); c.add(noise(k, r, -2, 400, 11000)*dec(k, .02, .0002), 0, .65)
    c.add(slab(.4, 185, r, .15), 0, .8); c.add(slab(.4, 420, r, .08), .003, .5); c.add(slab(.4, 300, r, .1), .021, .35)
    c.add(thump(.5, 140, 44, .3, .035, 2.4), 0, 1.0)
    m = N(.4); c.add(svf(noise(m, r, -4, 60, 7000), bpts([(0, 3500), (.1, 700), (.4, 200)], m, True), .8)*dec(m, .22, .001), 0, .7)
    c.add(stones(.7, lambda t: 95*np.exp(-t/.16), r, 350, 3200), .03, .6)
    return verb(c.y, 'court', .16, .5)

@sfx('spikes', 'impact')
def _(r):
    d = 1.15; n = N(d); c = Canvas(d)
    for i, at in enumerate([0, .055, .115, .185, .25]):
        g = [1, .75, .8, .85, 1][i]
        c.add(thump(.5, 150+15*i, 50+5*i, .22, .03, 2.4, .35, r), at, .7*g); c.add(slab(.35, 210*1.17**i, r, .11), at, .55*g)
        k = N(.05); c.add(noise(k, r, -2, 300, 10000)*dec(k, .035, .0004), at, .4*g)
        c.add(grind(.1, r, 300, 700, 300*1.15**i, np.linspace(.3, 1, N(.1))), at-.0, .45*g)
    c.add(svf(noise(n, r, -6, 25, 1500), bpts([(0, 500), (.4, 300), (d, 90)], n, True), .8)*bpts([(0, .7), (.28, 1), (.5, .4), (d, 0)], n), 0, .9)
    c.add(stones(d-.1, lambda t: 40+130*np.exp(-((t-.25)/.2)**2) if t < .6 else 60*np.exp(-(t-.6)/.15), r, 300, 3000), .03, .55)
    return verb(c.y, 'court', .15, .5)

@sfx('quake', 'impact_big', drive=1.9)
def _(r):
    d = 2.1; n = N(d); c = Canvas(d); t = np.arange(n)/SR
    env = bpts([(0, .9), (.1, 1), (.9, .8), (1.5, .4), (d, 0)], n)
    rum = noise(n, r, -7, 22, 400)*(.45+.9*slow(n, r, 11, 0, 1, 1.4)); c.add(sat(rum*env, 2.2, .1), 0, 1.0)
    c.add(thump(1.2, 120, 36, .75, .07, 2.6, .4, r), 0, 1.1)
    for at in (.16, .38, .55, .83, 1.1): c.add(thump(.6, r.uniform(80, 120), r.uniform(34, 46), .35, .05, 2.2), at, r.uniform(.4, .75)); c.add(slab(.4, r.uniform(110, 230), r, .15), at, r.uniform(.4, .7))
    c.add(grind(1.5, r, 60, 130, 170, bpts([(0, .4), (.3, 1), (1.5, 0)], N(1.5))), .05, 1.0)
    m = N(1.4); c.add(svf(noise(m, r, -4, 100, 6000), bpts([(0, 2500), (.3, 900), (1.4, 260)], m, True), .7)*dec(m, 1.1, .003)*(.5+slow(m, r, 16)), 0, .5)
    c.add(stones(1.8, lambda t: 75*np.exp(-t/.7), r, 260, 2800), .08, .6)
    return verb(c.y, 'court', .2, .8)

@sfx('shield_up', 'cast_big')
def _(r):
    d = 1.0; n = N(d); c = Canvas(d)
    for i, at in enumerate([0, .075, .15, .235]):
        c.add(slab(.35, [250, 300, 270, 200][i], r, .1), at, [.4, .4, .5, .8][i]); k = N(.02); c.add(noise(k, r, -2, 500, 9000)*dec(k, .014), at, .22)
    c.add(thump(.6, 120, 55, .4, .04, 2.0), .235, .9)
    c.add(grind(.23, r, 200, 380, 260, np.linspace(.4, .9, N(.23))), 0, .5)
    f = np.array([146.8, 220, 293.7, 440, 587.3, 880]); t = np.arange(n)/SR
    hum = sum(np.sin(TAU*x*t+i)*a for i, (x, a) in enumerate(zip(f, [1, .8, .7, .4, .25, .12])))*bpts([(0, 0), (.25, .8), (.33, 1), (.6, .35), (d, 0)], n)
    c.add(sat(hum*.5, 1.4, .1), 0, .32); c.add(bell('D5', .7, .6, .6, r, 1), .235, .16)
    return verb(c.y, 'court', .17, .6)

# ================= AIR / STORM =================
def snaps(d, r, k, bright=1.0):
    """Separate re-strikes of an arc: each a sub-millisecond crack with a few ringing air modes."""
    c = Canvas(d); t = 0.0
    for i in range(k):
        m = N(.012); y = noise(m, r, 1, 1500, 17000)*dec(m, .004+.004*r.random(), .0001)+.8*modal(.012, r.uniform(1800, 7500, 5)*bright, r.uniform(.003, .012, 5), r.uniform(.4, 1, 5), .0001, r)[:m]
        c.add(y, t, (1 if i == 0 else r.uniform(.35, .95))*np.exp(-t/.16)); t += r.exponential(d/k*.55)+d/k*.3
    return hp(c.y, 900)
def fizz(d, r, f0=1.0, bright=1.0):
    """Ionised hiss: noise gated by a fast, very unsteady discharge."""
    n = N(d); f = bpts([(0, 620*f0), (.04, 380*f0), (d, 240*f0)], n, True)*(1+.35*slow(n, r, 70, -1, 1)); ph = phase(f); g = np.exp(-5*((ph/TAU) % 1))
    y = noise(n, r, 1, 1500, 16000)*g+1.2*pulse(f, 200); env = bpts([(0, 1), (.05, .6), (.08, .9), (.14, .4), (d, 0)], n)
    return hp(svf(y, bpts([(0, 7000*bright), (d, 3000*bright)], n, True), 2, 'bp')+.5*hp(y, 3500), 1200, 4)*env*(.35+.65*(slow(n, r, 55) > .4))
def zap(d, r, f0=130, bright=1.0):
    n = N(d); c = Canvas(d); c.add(snaps(d, r, 13, bright), 0, 1.0); c.add(fizz(d, r, f0/130, bright), 0, .95)
    for at, g in [(0, 1), (.03, .6), (.065, .8), (.11, .5)]:       # plasma chirps
        k = N(.05); f = bpts([(0, r.uniform(5000, 8000)), (.012, r.uniform(1500, 2600)), (.05, r.uniform(700, 1200))], k, True)*(1+.3*slow(k, r, 300, -1, 1)); c.add(hp(np.sin(phase(f)+3*np.sin(phase(f*1.37)))*dec(k, .04, .0003), 700), at, .32*g)
    c.add(thump(.09, 420, 150, .05, .012, 1.3, 0), 0, .4)
    return c.y
@sfx('zap1', 'cast', drive=1.8, kbps=128)
def _(r): return verb(zap(.24, r, 130, 1.0), 'small', .14, .1)
@sfx('zap2', 'cast', drive=1.8, kbps=128)
def _(r): return verb(zap(.22, r, 160, 1.15), 'small', .14, .1)
@sfx('zap3', 'cast', drive=1.8, kbps=128)
def _(r): return verb(zap(.26, r, 105, .88), 'small', .14, .1)

def thunder_channel(d, r, h=900, dist=60, seg=700, w=.004):
    """Few's string-of-pearls model: N-waves from a tortuous channel, arriving by distance."""
    n = N(d); y = np.zeros(n+4000); p = np.array([dist, 0., 0.]); dirn = np.array([0., 0., 1.]); arr = []
    for i in range(seg):
        dirn = dirn*.72+r.normal(0, .55, 3)+np.array([0, 0, .22]); u = dirn/np.linalg.norm(dirn); p = p+u*h/seg
        q = np.linalg.norm(p); arr.append((q, abs(np.dot(u, p/q))))
    q0 = min(a[0] for a in arr)
    for q, cs in arr:
        k = N((q-q0)/340); L = N(w*(1+q/500)); A = (dist/q)*(1-.85*cs)*r.uniform(.4, 1)
        if k < n: m = np.linspace(1, -1, L); y[k:k+L] += A*m
    return y[:n]
@sfx('thunder', 'impact_big', drive=2.0)
def _(r):
    d = 2.3; n = N(d); c = Canvas(d); nr = lambda x: x/np.abs(x).max()
    ts = np.concatenate([[0], np.cumsum(r.exponential(1, 45)*np.linspace(.006, .03, 45))]); g = np.exp(-ts/.3)*r.uniform(.2, 1, 46); g[0] = 1
    for t, a in zip(ts, g):          # ripping crack: N-waves with sharp fronts, each a different size
        L = N(np.exp(r.uniform(np.log(.0008), np.log(.006)))); w = np.linspace(1, -1, L); c.add(w, t, 1.0*a); m = N(.02); c.add(noise(m, r, -1, 1200, 14000)*dec(m, .012, .0001), t, .30*a)
    # rolling rumble: many distant strokes of the same channel arriving one after another, darker and darker
    roll = Canvas(d)
    for t in np.sort(np.concatenate([[0.01], .05+1.5*r.random(16)**1.2])):
        L = r.uniform(.25, .7); m = N(L); w = noise(m, r, -5, 30, 900*np.exp(-t*.9)+120)*np.sin(np.pi*np.linspace(0, 1, m)**.45)**1.5; roll.add(w, t, r.uniform(.45, 1)*np.exp(-t/1.6))
    far = nr(lp(thunder_channel(d, r, 1000, 40, 700, .012), 240)); c.add(sat(nr(roll.y)*1.5+.5*far, 1.4, .06), 0, .85)
    return fade(verb(c.y, 'huge', .3, .6), .0001, 1.0)

@sfx('tornado_loop', 'loop', True, 5.0)
def _(r):
    n = N(5.0); t = np.arange(n)/SR; w = 1.6
    rot = .5+.5*np.sin(TAU*w*t); rot2 = .5+.5*np.sin(TAU*w*2*t+1.1)
    y = 1.4*wind(n, r, 170, .4, 1.2, .8, -6)*(.5+.6*rot)+.9*wind(n, r, 460, .5, 1.5, 1.6)*(.35+.8*rot)+.35*wind(n, r, 1500, .6, 2, 1.8, -2)*(.2+rot2)
    y += .8*svf(np.tile(noise(n, r, -4, 60, 4000), 2), np.tile(300+240*rot, 2), 3.5, 'bp')[n:]*(.4+.6*rot2)
    y += sat(noise(n, r, -7, 25, 180)*(.6+.5*rot), 1.8)*.7
    s = stones(5.2, 26, r, 500, 2600); y += .3*loopify(s, n, N(.2))
    return y

@sfx('dash', 'move')
def _(r):
    d = .5; n = N(d); c = Canvas(d)
    c.add(whoosh(d, r, bpts([(0, 420), (.09, 1700), (.24, 900), (d, 350)], n, True), bpts([(0, .02), (.03, .35), (.085, 1), (.18, .5), (.34, .1), (d, 0)], n), 1.3, -3, .15, 10), 0, 1.3)
    c.add(whoosh(d, r, bpts([(0, 2500), (.09, 6000), (d, 2500)], n, True), bpts([(0, 0), (.09, 1), (.2, .3), (d, 0)], n), 1.0, -1.5, .15, 10), 0, .3)
    return verb(c.y, 'small', .12, .12)

@sfx('jump', 'move')
def _(r):
    d = .36; n = N(d); c = Canvas(d)
    c.add(whoosh(d, r, bpts([(0, 420), (.1, 1050), (d, 560)], n, True), bpts([(0, .02), (.04, .4), (.095, 1), (.19, .35), (d, 0)], n), 1.7, -3.5, .15, 8), 0, 1.0)
    c.add(modal(.1, [118, 190], [.05, .03], [1, .4], .006, r), .002, .22)
    return lp(verb(c.y, 'small', .1, .1), 6500, 1)

@sfx('jump2', 'move')
def _(r):
    d = .55; n = N(d); c = Canvas(d)
    for at, g, m in [(0, .75, 1), (.085, 1, 1.4)]:
        L = d-at; k = N(L); c.add(whoosh(L, r, bpts([(0, 700*m), (.07, 1900*m), (L, 1300*m)], k, True), bpts([(0, 0), (.045, 1), (.11, .45), (.26, .06), (L, 0)], k), 1.6, -3, .15, 10), at, 1.1*g)
    f = bpts([(0, 520), (.16, 880), (d, 940)], n, True); a = bpts([(0, 0), (.08, 1), (.22, .35), (d, 0)], n); c.add((np.sin(phase(f))*.5+.2*np.sin(phase(f*2)))*a, 0, .12)
    return verb(c.y, 'small', .16, .18)

def step(r, heel=1.0, f=150, tile=900):
    c = Canvas(.24)     # heel, then sole rolling onto the tile 55 ms later, with grit in between
    for at, g, m in [(0, 1, 1), (.055, .5, 1.35)]:
        c.add(modal(.14, np.array([f, f*1.9, f*3.1, f*4.6])*m, [.055, .035, .022, .014], [1, .6, .35, .18], .0028, r, .15, .012), at, .6*g*heel); c.add(slab(.1, tile*m, r, .02, .0012), at, .10*g)
        k = N(.012); c.add(noise(k, r, -4, 300, 4500)*dec(k, .009, .002), at, .10*g)
    m = N(.1); c.add(bp(noise(m, r, -2, 900, 8000), 1500, 6000)*np.hanning(m)*slow(m, r, 60, .1, 1, 1.5), .02, .055); c.add(stones(.09, 45, r, 1600, 5000, (.004, .01)), .03, .08)
    return lp(verb(c.y, 'small', .2, .14), 6500, 1)
@sfx('step1', 'step', drive=1.1)
def _(r): return step(r, 1, 150, 880)
@sfx('step2', 'step', drive=1.1)
def _(r): return step(r, .9, 165, 1010)
@sfx('step3', 'step', drive=1.1)
def _(r): return step(r, 1.05, 140, 790)
@sfx('step4', 'step', drive=1.1)
def _(r): return step(r, .95, 158, 950)
@sfx('land', 'move', drive=1.6)
def _(r):
    d = .38; c = Canvas(d); c.add(thump(.3, 135, 58, .15, .02, 1.9, .3, r), 0, 1.0); c.add(slab(.2, 330, r, .05), 0, .3); c.add(thump(.2, 170, 85, .08, .015, 1.5, .2, r), .028, .5)
    m = N(.16); c.add(bp(noise(m, r, -2, 400, 8000), 700, 5000)*dec(m, .1, .004)*slow(m, r, 90, .2, 1), .008, .3); c.add(stones(.2, 70, r, 900, 3800, (.006, .02)), .02, .25)
    return verb(c.y, 'small', .15, .15)

@sfx('pad', 'cast_big')
def _(r):
    d = .95; n = N(d); c = Canvas(d); t = np.arange(n)/SR
    c.add(thump(.45, 70, 170, .28, .1, 1.8, .25, r), 0, .9)
    c.add(whoosh(d, r, bpts([(0, 300), (.25, 2100), (.5, 2900), (d, 1800)], n, True), bpts([(0, .3), (.05, 1), (.3, .7), (.6, .2), (d, 0)], n), 1.2, -3, .35, 28), 0, 1.2)
    f = bpts([(0, 293.7), (.3, 880), (d, 1000)], n, True); c.add(svf(noise(n, r, -2, 150, 9000), f, 18, 'bp')*bpts([(0, .4), (.1, 1), (.5, .3), (d, 0)], n), 0, 1.6)
    for i, nt in enumerate(['A5', 'D6', 'A6']): c.add(bell(nt, .7, .5, .6, r, .8), .03+.05*i, .1)
    return verb(c.y, 'court', .13, .5)

# ================= FEEDBACK =================
@sfx('hit', 'tick', drive=1.3)
def _(r):
    c = Canvas(.1); c.add(modal(.09, [1480, 2630, 3910, 5600], [.045, .035, .025, .015], [1, .85, .55, .3], .0002, r), 0, .5)
    k = N(.008); c.add(noise(k, r, 0, 1500, 14000)*dec(k, .005, .0001), 0, .6); c.add(thump(.05, 420, 210, .03, .006, 1.4), 0, .5)
    return c.y
@sfx('crit', 'tick_big', drive=1.5)
def _(r):
    d = .6; c = Canvas(d); k = N(.02); c.add(noise(k, r, 0, 900, 15000)*dec(k, .013, .0001), 0, .75)
    c.add(modal(.2, [1180, 2090, 3300, 4700], [.09, .07, .05, .03], [1, .8, .6, .3], .0002, r), 0, .5); c.add(thump(.25, 210, 72, .14, .022, 2.2), 0, .85)
    c.add(bell('A6', .55, .4, .8, r, .1), .006, .28); c.add(bell('E7', .45, .3, .7, r, .1), .03, .16)
    m = N(.12); c.add(whoosh(.12, r, bpts([(0, 7000), (.12, 2500)], m, True), dec(m, .08, .001), 1, 0, .2, 40), 0, .3)
    return verb(c.y, 'small', .15, .2)
@sfx('kill', 'feedback', drive=1.7)
def _(r):
    d = 1.1; n = N(d); c = Canvas(d); c.add(thump(.7, 125, 43, .42, .045, 2.2, .3, r), 0, 1.15); c.add(modal(.2, [240, 390, 610], [.09, .06, .04], [1, .7, .4], .0008, r), 0, .4)
    m = N(.5); c.add(svf(noise(m, r, -3, 100, 9000), bpts([(0, 5000), (.12, 1400), (.5, 500)], m, True), .8)*dec(m, .24, .002), 0, .38)     # ash burst
    for i, nt in enumerate(['D6', 'A6', 'D7', 'F#7']): c.add(bell(nt, .9, .75, .7, r, .5), .035+.032*i, .15*(1-.12*i))
    c.add(shards(.7, lambda t: 60*np.exp(-t/.2), r, 4000, 10000, (.05, .25)), .05, .12)
    return verb(c.y, 'court', .17, .7)
@sfx('hurt', 'feedback', drive=1.8)
def _(r):
    d = .5; n = N(d); c = Canvas(d); c.add(thump(.4, 165, 58, .22, .028, 2.4, .35, r), 0, 1.0); c.add(modal(.2, [185, 270, 410, 640], [.1, .08, .06, .03], [1, .8, .6, .35], .0018, r), 0, .55)
    m = N(.2); c.add(lp(noise(m, r, -3, 80, 3000), 1300)*dec(m, .11, .001), 0, .7)
    t = np.arange(n)/SR; f = 118*(1-.25*np.clip(t/.2, 0, 1)); v = formants(pulse(f, 14*np.exp(-t/.1)+1)+.2*noise(n, r, -3, 200, 4000), [520, 980, 2300], [120, 160, 300], [0, -5, -16])*bpts([(0, 0), (.02, 1), (.09, .7), (.2, 0)], n)   # winded breath
    c.add(v, .01, .8)
    return lp(verb(c.y, 'small', .15, .2), 4500, 1)
@sfx('low_hp_loop', 'loop_soft', True, 3.4)
def _(r):
    n = N(3.4); c = Canvas(4.2)
    for b in range(4):
        for at, g, f in [(0, 1, 58), (.31, .7, 72)]:
            m = N(.45); x = np.sin(phase(f*(.75+.45*np.exp(-np.arange(m)/SR/.05))))*dec(m, .2, .018)*g; x += .35*np.sin(phase(np.full(m, f*2.1)))*dec(m, .09, .012)*g; k = lp(noise(N(.1), r, -5, 60, 500), 260)*np.hanning(N(.1)); x[:len(k)] += .22*g*k
            c.add(x, b*.85+at+.01+r.normal(0, .002)*(b > 0), r.uniform(.93, 1))
    y = lp(verb(c.y, 'small', .2, .1), 900)[:N(4.2)]; o = y[:n].copy(); o[:N(4.2)-n] += y[n:N(4.2)]
    return lp(o, 320)+.02*noise(n, r, -6, 30, 250)
@sfx('death', 'jingle')
def _(r):
    d = 2.2; n = N(d); c = Canvas(d); t = np.arange(n)/SR
    c.add(thump(1.4, 110, 32, .9, .09, 2.4, .4, r), 0, 1.0); c.add(nagora(.9, r, 47), .0, .5)
    s = sato([(0, 1.0, 'A3', .9), (1.0, .8, 'Eb3', .8), (1.8, 2.4, 'D3', .7)], .42, d, 5, .5, 2, .02, .12); c.add(s, .02, .4)
    c.add(whoosh(d, r, bpts([(0, 2200), (.8, 500), (d, 180)], n, True), bpts([(0, .3), (.12, 1), (.9, .45), (d, 0)], n), .9, -4, .4, 8), 0, .55)
    c.add(choir(['D3', 'Eb4'], d, 'u', 4, 4, .25, 1.4, .6).mean(1), 0, 2.0)
    return verb(c.y, 'huge', .16, 1.0)

def orb(r, nt, up):
    c = Canvas(.65); c.add(bell(nt, .6, .5, .9, r, .75), 0, .5); c.add(bell(hz(nt)*1.5, .5, .32, .7, r, .8), .038, .24)
    c.add(pluck('chang', hz(nt)/2, .4, .5, r), 0, .06); c.add(shards(.18, 45, r, 5200, 10500, (.02, .08)), .01, .1)
    k = N(.006); c.add(noise(k, r, 0, 2000, 9000)*dec(k, .005, .0004), 0, .06)
    return lp(verb(c.y, 'small', .18, .2), 11000, 1)
@sfx('orb1', 'pickup', drive=1.0)
def _(r): return orb(r, 'A5', 0)
@sfx('orb2', 'pickup', drive=1.0)
def _(r): return orb(r, 'B5', 1)
@sfx('orb3', 'pickup', drive=1.0)
def _(r): return orb(r, 'D6', 2)

@sfx('ult_ready', 'jingle')
def _(r):
    d = 1.9; n = N(d); c = Canvas(d)
    c.add(whoosh(.5, r, bpts([(0, 500), (.45, 5000), (.5, 5000)], N(.5), True), bpts([(0, .05), (.42, 1), (.5, 0)], N(.5))**1.4, 1.2, -2, .25, 14), 0, .55)
    for i, nt in enumerate(['D5', 'A5', 'D6', 'F#6', 'A6']): c.add(pluck('chang', nt, 1.3, .9, r), .10+.07*i, .15); c.add(bell(nt, 1.3, 1.1, .8, r, .5), .10+.07*i, .13)
    c.add(thump(.8, 100, 49, .6, .05, 2.0, .2, r), .40, .9); c.add(tabl_metal(r, 1, 1.3), .4, .8); c.add(choir(['D4', 'A4', 'D5'], 1.5, 'a', 8, 4, .12, 1.0).mean(1), .38, 3.0)
    return verb(c.y, 'court', .24, .9)
@sfx('ult_cast', 'impact_big', drive=1.9)
def _(r):
    d = 2.2; n = N(d); c = Canvas(d)
    c.add(explosion(1.8, 1.1, r, .1, .3, .3), 0, .75)
    c.add(karnay([(0, 2.6, 'D2', 1.0)], .5, d, 6, 3, .6, 1.3)*bpts([(0, 1), (.8, .8), (1.6, 0), (d, 0)], n), .0, .75); c.add(karnay([(0, 2.2, 'A2', .9)], .5, d, 9, 2, .4)*bpts([(0, 1), (.7, .7), (1.4, 0), (d, 0)], n), .02, .4)
    c.add(whoosh(1.2, r, bpts([(0, 6000), (.3, 1800), (1.2, 500)], N(1.2), True), dec(N(1.2), 1.0, .01), 1, -2, .35, 20), 0, .8)
    for i, nt in enumerate(['D6', 'F#6', 'A6', 'D7']): c.add(bell(nt, 1.4, 1.2, .8, r, .4), .05+.045*i, .13)
    return verb(c.y, 'court', .2, .9)

@sfx('cards', 'magic')
def _(r):
    d = 2.0; n = N(d); c = Canvas(d); sc = ['D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6', 'A6', 'B6', 'D7']
    for i, nt in enumerate(sc): c.add(pluck('chang', nt, 1.3, .55+.03*i, r), .045*i+r.uniform(0, .008), .2); c.add(bell(nt, 1.1, .9, .6, r, .5), .045*i+.01, .09)
    for i, at in enumerate((0, .16, .32)): m = N(.2); c.add(whoosh(.2, r, bpts([(0, 1500), (.06, 4500), (.2, 2500)], m, True), bpts([(0, 0), (.04, 1), (.2, 0)], m), 1, -2, .3, 40), at, .35)   # three cards turning
    c.add(shards(1.4, lambda t: 70*np.exp(-t/.5), r, 4500, 11000, (.08, .4)), .1, .14); c.add(choir(['D4', 'A4'], 1.7, 'o', 3, 3, .3, 1.1).mean(1), .1, 1.8)
    return verb(c.y, 'court', .26, .9)
@sfx('card_pick', 'jingle')
def _(r):
    d = 1.1; c = Canvas(d); c.add(thump(.35, 165, 73, .22, .03, 1.7, .25, r), 0, .7); c.add(slab(.15, 620, r, .035), 0, .25)
    for i, nt in enumerate(['A4', 'D5', 'F#5', 'D6']): c.add(pluck('chang', nt, .95, .9, r), .0+.055*i, .24)
    c.add(bell('A6', .8, .7, .7, r, .5), .165, .14); c.add(shards(.5, 50, r, 5000, 10500, (.05, .2)), .15, .1)
    return verb(c.y, 'court', .2, .7)

@sfx('wave_start', 'jingle', kbps=128)
def _(r):
    d = 2.7; c = Canvas(d)
    c.add(nagora(1.0, r, 50), 0, .8); c.add(doira('dum', 1, r), 0, .6); c.add(doira('slap', 1, r), .0, .35)
    c.add(karnay([(0, .55, 'D3', .95), (.6, 3.4, 'A3', 1.05)], .5, 2.5, 3, 3, .35, 1.15)*bpts([(0, 1), (1.8, 1), (2.4, 0), (2.5, 0)], N(2.5)), .03, .8)
    c.add(karnay([(0, .55, 'D2', .9), (.6, 3.4, 'D2', 1.0)], .5, 2.5, 7, 2, .6, 1.0)*bpts([(0, 1), (1.6, 1), (2.3, 0), (2.5, 0)], N(2.5)), .03, .55)
    for at, k, v in [(.75, 'dum', .9), (.9, 'ka', .6), (1.0, 'tak', .8), (1.125, 'ka', .6), (1.25, 'dum', 1), (1.25, 'slap', .8)]: c.add(doira(k, v, r), at, .6)
    c.add(nagora(.9, r, 50), 1.25, .55)
    return verb(c.y, 'court', .28, 1.0)
@sfx('wave_clear', 'jingle', kbps=128)
def _(r):
    d = 2.9; c = Canvas(d); run = [('A4', 0), ('B4', .09), ('D5', .18), ('E5', .27), ('F#5', .36), ('A5', .45), ('B5', .54), ('D6', .66)]
    for nt, at in run: c.add(pluck('chang', nt, 2.0, .85, r), at, .30); c.add(pluck('dutar', hz(nt)/2, .5, .9, r), at, .20)
    for at in (.66, .69): 
        for nt in ('D3', 'A3', 'D4', 'F#4', 'A4'): c.add(pluck('dutar' if at < .68 else 'rubab', nt, 1.8, .95, r), at+r.uniform(0, .02), .16)
    for nt in ('F#5', 'A5', 'D6'): c.add(pluck('chang', nt, 2.0, .8, r), .95, .14)
    c.add(pluck('chang', 'F#6', 1.6, .7, r), 1.15, .14)
    for at, k in [(0, 'ka'), (.18, 'tak'), (.36, 'ka'), (.45, 'ka'), (.54, 'tak'), (.66, 'dum'), (.66, 'slap')]: c.add(doira(k, .8, r), at, .35)
    c.add(choir(['D4', 'F#4', 'A4'], 2.1, 'a', 8, 4, .15, 1.2).mean(1), .62, 2.2); c.add(thump(.6, 110, 55, .45, .04, 1.7), .66, .55)
    return verb(c.y, 'court', .25, 1.0)
@sfx('victory', 'jingle', kbps=128)
def _(r):
    d = 7.6; c = Canvas(d); q = .5      # theme head in D major: D A B A | G F# G A | D' C# B A | D'
    th = [(0, 1, 'D4', .9), (1, 2, 'A4', 1), (3, .5, 'B4', .9), (3.5, .5, 'A4', .9), (4, 1, 'G4', .9), (5, .5, 'F#4', .9), (5.5, .5, 'G4', .95), (6, 2, 'A4', 1), (8, 4, 'D5', 1.05)]
    c.add(karnay([(a, b, hz(p)/2, v) for a, b, p, v in th], q, d, 4, 3, .22, 1.0), .02, .62); c.add(sato(th, q, d, 6, 1, 2), .02, .28)
    c.add(karnay([(0, 3.8, 'D2', .8), (4, 1.9, 'G2', .8), (6, 1.9, 'A2', .85), (8, 4, 'D2', 1)], q, d, 12, 2, .4, .8), .02, .42)
    for b, ch in [(0, ['D3', 'A3', 'F#4']), (4, ['G3', 'B3', 'D4']), (6, ['A3', 'C#4', 'E4']), (8, ['D3', 'A3', 'D4', 'F#4', 'A4'])]: c.add(choir(ch, 1.0*(2.2 if b in (0,) else 1.2 if b < 8 else 3.2), 'a', b+2, 4, .12, .5 if b < 8 else 2.2).mean(1), b*q, 2.4)
    for i in range(0, 16): c.add(pluck('chang', ['D5', 'A5', 'F#5', 'A5'][i % 4] if i < 8 else ['G5', 'B5', 'D6', 'B5', 'A5', 'C#6', 'E6', 'A6'][i-8], 1.2, .6, r), i*q/2, .13)
    for i, nt in enumerate(['D5', 'F#5', 'A5', 'D6', 'F#6', 'A6', 'D7']): c.add(pluck('chang', nt, 2.6, .7, r), 8*q+.05*i, .17); c.add(bell(nt, 2.4, 2, .6, r, .6), 8*q+.05*i, .06)
    pat = [(0, 'dum', 1), (.75, 'ka', .5), (1, 'tak', .7), (1.5, 'dum', .8), (2, 'slap', .8), (2.5, 'ka', .5), (2.75, 'ka', .6), (3, 'dum', .8), (3.5, 'tak', .8)]
    for bar in (0, 4):
        for b, k, v in pat: c.add(doira(k, v, r), (bar+b)*q, .5)
    for b, v in [(0, 1), (4, .9), (6, .8), (7, .7), (7.5, .85), (8, 1.1)]: c.add(nagora(v, r, 50), b*q, .55)
    c.add(tabl_metal(r, 1, 3.0), 8*q, .9)
    return verb(c.y, 'court', .28, 1.2)
@sfx('defeat', 'jingle', kbps=128)
def _(r):
    d = 4.3; n = N(d); c = Canvas(d); q = .52
    c.add(sato([(0, 1, 'D4', .9), (1, 1.4, 'A3', 1), (2.4, .5, 'Bb3', .8), (2.9, .5, 'A3', .8), (3.4, .6, 'F3', .8), (4, .8, 'Eb3', .85), (4.8, 2.9, 'D3', .8)], q, d, 3, .45, 3, .007, .045), 0, .5)
    c.add(karnay([(0, 2.2, 'D2', .7), (4.8, 2.6, 'D2', .65)], q, d, 5, 2, .08, .35), 0, .22)
    c.add(choir(['D3', 'F3', 'A3'], 2.4, 'u', 5, 4, .3, .8, .5).mean(1), 0, 2.2); c.add(choir(['D3', 'Eb3', 'A3'], 1.0, 'u', 6, 4, .2, .5, .5).mean(1), 1.9, 2.0); c.add(choir(['D2', 'D3', 'A3'], 1.8, 'u', 7, 4, .2, 1.3, .5).mean(1), 2.45, 2.4)
    for b, v in [(0, 1), (2.4, .6), (4.8, .9)]: c.add(nagora(v, r, 46), b*q, .65)
    for b, nt in [(0, 'D3'), (.06, 'A3'), (4.8, 'D3'), (4.86, 'A3'), (4.92, 'D4')]: c.add(pluck('dutar', nt, 2.2, .8, r), b*q, .26)
    return verb(c.y, 'huge', .17, 1.1)

@sfx('ui_hover', 'ui', drive=1.0)
def _(r):
    c = Canvas(.12); c.add(modal(.1, [1175, 1890, 3100], [.05, .03, .02], [1, .4, .2], .0011, r), 0, .5); k = N(.01); c.add(noise(k, r, -3, 500, 5000)*dec(k, .008, .001), 0, .1)
    return verb(c.y, 'small', .1, .05)
@sfx('ui_click', 'ui', drive=1.2)
def _(r):
    c = Canvas(.2); c.add(slab(.12, 540, r, .045, .0009), 0, .5); c.add(thump(.1, 260, 140, .06, .01, 1.4), 0, .5); k = N(.01); c.add(noise(k, r, -2, 700, 9000)*dec(k, .007, .0002), 0, .3)
    c.add(pluck('dutar', 'D5', .18, .7, r), .0, .2)
    return verb(c.y, 'small', .12, .1)
