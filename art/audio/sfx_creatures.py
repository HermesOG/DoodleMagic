"""Ghouls, djinns, divs, the serpent, and ambience."""
from sfx_elements import *

def beast(d, r, f0, amp, rough=.6, rough_f=38, sub=.5, breath=.5, tract=1.0, vowel=None, drive=3.0, bright=16, jit=.06, shift=None):
    """Creature voice: irregular folds with subharmonics + false-fold growl + breath, through a moving vocal tract, overdriven."""
    n = N(d); f = bpts(f0, n, True)*(1+jit*slow(n, r, 24, -1, 1)+jit*.6*slow(n, r, 90, -1, 1)); a = bpts(amp, n); t = np.arange(n)/SR
    g = rough_f*(1+.35*slow(n, r, 9, -1, 1)); growl = 1-rough*(.5+.5*np.sin(phase(g)+2.5*slow(n, r, 20)))**1.5
    k = bright*(.35+.65*a)
    src = pulse(f, k)+sub*pulse(f*.5, k*.8)*slow(n, r, 8, .3, 1)+.35*sub*pulse(f*1.007*.334, k*.5)
    src *= (1+.5*slow(n, r, 60, -1, 1))*growl
    br = noise(n, r, -2.5, 90, 11000)*breath*(.35+.65*np.clip(np.cos(phase(f)), 0, 1))*(.5+.5*growl)
    vw = vowel or [(0, (380, 900, 2200)), (d*.35, (680, 1250, 2500)), (d, (330, 760, 2000))]
    fs = [bpts([(p[0], p[1][j]/tract) for p in vw], n, True)*(1+.05*slow(n, r, 12, -1, 1)) for j in range(3)]+[3300/tract, 4400/tract]
    y = formants((src+br)*a, fs, [110/tract**.5, 150/tract**.5, 240, 380, 500], [2, 1, -3, -7, -11])+.16*(src+br)*a
    y = sat(y*1.1, drive, .22, 4)
    return y

def ash(d, r, rate=160):
    n = N(d); y = bp(noise(n, r, -2, 500, 11000), 900, 9000)*slow(n, r, 70, 0, 1, 2.5)*dec(n, d*.9, .02)*.35
    return y+.5*stones(d, lambda t: rate*np.exp(-t/(d*.35)), r, 1200, 5200, (.004, .02))

@sfx('ghoul1', 'creature')
def _(r): return verb(beast(.75, r, [(0, 95), (.15, 135), (.75, 78)], [(0, 0), (.05, .8), (.25, 1), (.55, .5), (.75, 0)], .75, 31, .6, .6, .95, None, 3.0, 18), 'court', .1, .4)
@sfx('ghoul2', 'creature')
def _(r): return verb(beast(.6, r, [(0, 150), (.1, 185), (.6, 105)], [(0, 0), (.03, 1), (.18, .6), (.3, .9), (.6, 0)], .7, 43, .5, .8, .85, [(0, (500, 1500, 2700)), (.25, (760, 1700, 2900)), (.6, (400, 1000, 2300))], 3.4, 20), 'court', .1, .4)
@sfx('ghoul3', 'creature')
def _(r): return verb(beast(.95, r, [(0, 70), (.4, 98), (.95, 62)], [(0, 0), (.12, .55), (.5, 1), (.8, .4), (.95, 0)], .85, 24, .8, .5, 1.05, [(0, (300, 800, 2100)), (.5, (560, 1050, 2350)), (.95, (290, 700, 1900))], 2.8, 16), 'court', .1, .4)
@sfx('ghoul_attack', 'creature')
def _(r):
    c = Canvas(.6); c.add(beast(.5, r, [(0, 190), (.08, 260), (.5, 120)], [(0, .2), (.03, 1), (.2, .8), (.5, 0)], .6, 52, .5, .9, .85, [(0, (600, 1500, 2700)), (.12, (850, 1700, 2900)), (.5, (450, 1100, 2300))], 3.8, 22), 0, .85)
    m = N(.28); c.add(whoosh(.28, r, bpts([(0, 700), (.1, 2600), (.28, 900)], m, True), bpts([(0, 0), (.08, 1), (.28, 0)], m), 1.1, -2.5, .3, 40), .06, .75)
    for at in (.11, .125, .14): k = N(.03); c.add(bp(noise(k, r, 0, 1500, 12000), 2200, 9000)*dec(k, .02), at, .22)
    return verb(c.y, 'court', .1, .35)
@sfx('ghoul_die1', 'creature')
def _(r):
    c = Canvas(1.1); c.add(beast(.75, r, [(0, 240), (.12, 280), (.75, 62)], [(0, .3), (.03, 1), (.3, .7), (.75, 0)], .7, 36, .7, .8, .9, [(0, (750, 1600, 2800)), (.75, (280, 700, 1900))], 3.4, 22), 0, .85)
    c.add(ash(.75, r), .28, .8); c.add(thump(.35, 130, 52, .2, .03, 2.0, .3, r), .0, .55)
    return verb(c.y, 'court', .13, .45)
@sfx('ghoul_die2', 'creature')
def _(r):
    c = Canvas(1.1); c.add(beast(.6, r, [(0, 170), (.08, 215), (.3, 120), (.6, 50)], [(0, .3), (.025, 1), (.16, .5), (.26, .8), (.6, 0)], .85, 27, .9, .7, 1.0, [(0, (620, 1300, 2600)), (.6, (300, 650, 1800))], 3.6, 20), 0, .85)
    c.add(ash(.85, r, 220), .2, .85); c.add(thump(.35, 150, 48, .22, .03, 2.2, .3, r), .0, .55)
    return verb(c.y, 'court', .13, .45)

@sfx('djinn_cast', 'enemy_cast')
def _(r):
    d = 1.0; n = N(d); c = Canvas(d); a = bpts([(0, .04), (.1, .35), (.36, 1), (.5, .4), (d, 0)], n)
    w = formants(noise(n, r, -2.5, 150, 9000), [bpts([(0, 420), (.36, 820), (d, 420)], n), bpts([(0, 1900), (.36, 1150), (d, 850)], n), 2900], [80, 110, 260], [3, 2, -6]); c.add(w*a, 0, .8)
    for m, g in [(1, 1), (1.498, .7), (.5, .8), (1.06, .45)]:      # three hollow voices sliding up into the cast
        f = bpts([(0, 150), (.36, 311), (d, 208)], n, True)*m*(1+.012*slow(n, r, 6, -1, 1)); c.add(formants(pulse(f, 5*a+.5), [430, 900, 2400], [90, 140, 400], [0, -4, -14])*a, 0, .75*g)
    c.add(whoosh(.6, r, bpts([(0, 900), (.1, 1500), (.6, 420)], N(.6), True), bpts([(0, 0), (.05, 1), (.6, 0)], N(.6)), 1.2, -3.5, .3, 16), .32, 1.0); c.add(thump(.4, 130, 58, .26, .05, 1.6, 0), .35, .5); c.add(crackle(.5, 45, r), .36, .35)
    return verb(c.y, 'hall', .2, .6)

@sfx('djinn_die', 'creature')
def _(r):
    d = 1.4; n = N(d); c = Canvas(d); t = np.arange(n)/SR; a = bpts([(0, .3), (.04, 1), (.35, .7), (.9, .2), (d, 0)], n)
    c.add(beast(d, r, [(0, 420), (.12, 620), (.5, 330), (d, 150)], [(0, .3), (.03, 1), (.35, .6), (1.0, .12), (d, 0)], .35, 28, .3, 1.0, .8, [(0, (800, 1900, 3000)), (.5, (600, 1300, 2700)), (d, (400, 900, 2300))], 2.4, 12, .04), 0, .6)
    c.add(formants(noise(n, r, -2, 150, 12000), [bpts([(0, 1000), (d, 350)], n, True), bpts([(0, 2600), (d, 900)], n, True)], [90, 160], [3, 1])*a*(.6+.4*np.sin(phase(bpts([(0, 24), (d, 6)], n, True)))), 0, 1.1)
    c.add(crackle(1.0, lambda t: 120*np.exp(-t/.35), r), .05, .4); c.add(thump(.35, 190, 60, .2, .03, 2, .3, r), 0, .55)
    return verb(c.y, 'court', .22, .8)

def giant(d, r, f0, amp, tract=1.75, vowel=None, drive=3.6, g2=.7):
    """Huge throat: two beasts an octave apart with long tract, chest resonance and sub."""
    n = N(d); y = beast(d, r, f0, amp, .75, 23, .8, .55, tract, vowel, drive, 24, .05)
    y += g2*beast(d, r, [(t, f*1.52) for t, f in f0], amp, .8, 34, .6, .8, tract*.82, vowel, drive, 20, .07)
    a = bpts(amp, n); f = bpts(f0, n, True)
    y += .9*sat(res(y*.4, [62, 88, 131], .12, [1, 1, .7]), 1.6)+.45*np.sin(phase(f*.5))*a
    return y
@sfx('div_roar', 'creature_big', drive=1.8)
def _(r): return verb(giant(1.7, r, [(0, 58), (.3, 92), (.9, 84), (1.7, 44)], [(0, 0), (.1, .7), (.35, 1), (1.0, .85), (1.7, 0)], 1.6, [(0, (420, 900, 2200)), (.4, (850, 1500, 2700)), (1.7, (380, 800, 2100))]), 'court', .2, .8)
@sfx('div_slam', 'impact_big', drive=1.9)
def _(r):
    c = Canvas(1.5); c.add(thump(1.0, 135, 36, .6, .05, 2.8, .5, r), 0, 1.2); c.add(slab(.5, 130, r, .22), 0, .9); c.add(slab(.4, 310, r, .12), .004, .6); c.add(nagora(1.0, r, 44), 0, .6)
    k = N(.06); c.add(noise(k, r, -1.5, 250, 12000)*dec(k, .045, .0002), 0, .75)
    m = N(1.0); c.add(sat(svf(noise(m, r, -5, 30, 6000), bpts([(0, 3500), (.1, 900), (.5, 260), (1, 120)], m, True), .8)*dec(m, .6, .002), 2.2, .1), 0, .8)
    c.add(stones(1.2, lambda t: 110*np.exp(-t/.28), r, 260, 2800), .04, .7); c.add(beast(.35, r, [(0, 95), (.35, 60)], [(0, .6), (.05, 1), (.35, 0)], .7, 25, .7, .5, 1.6), 0, .35)
    return verb(c.y, 'court', .2, .7)
@sfx('div_step', 'heavy_step', drive=1.7)
def _(r):
    c = Canvas(.6); c.add(thump(.5, 100, 40, .28, .035, 2.2, .35, r), 0, 1.0); c.add(slab(.3, 175, r, .1), 0, .5); k = N(.04); c.add(noise(k, r, -4, 150, 5000)*dec(k, .03, .0008), 0, .45)
    c.add(stones(.4, lambda t: 70*np.exp(-t/.1), r, 500, 3200), .02, .4)
    return verb(c.y, 'court', .13, .4)
@sfx('div_die', 'creature_big', drive=1.8)
def _(r):
    c = Canvas(2.2); c.add(giant(1.35, r, [(0, 98), (.12, 118), (.5, 80), (1.35, 32)], [(0, .3), (.05, 1), (.5, .75), (1.35, 0)], 1.5, [(0, (820, 1500, 2700)), (1.35, (300, 650, 1800))]), 0, .9)
    c.add(thump(.9, 110, 34, .55, .05, 2.6, .5, r), 1.0, 1.1); c.add(slab(.5, 120, r, .2), 1.0, .8); c.add(stones(1.0, lambda t: 120*np.exp(-t/.3), r, 260, 3000), .98, .75); c.add(ash(1.0, r, 200), 1.05, .7); c.add(thump(.5, 95, 40, .3, .04, 2.2, .3, r), 1.19, .6)
    return verb(c.y, 'court', .2, .8)

@sfx('boss_roar', 'boss', kbps=128, drive=2.0)
def _(r):
    d = 4.0; n = N(d); c = Canvas(d); a = [(0, 0), (.08, .4), (.45, .55), (.85, 1), (2.0, .95), (3.0, .55), (d, 0)]; m = bpts(a, n)
    vw = [(0, (300, 700, 2000)), (.9, (950, 1650, 3000)), (2.0, (820, 1450, 2800)), (d, (300, 650, 1900))]
    c.add(giant(d, r, [(0, 48), (.4, 72), (.9, 118), (1.9, 104), (3.0, 66), (d, 38)], a, 1.75, vw, 3.2, .8), 0, 1.0)
    c.add(beast(d, r, [(0, 92), (.9, 236), (1.9, 205), (3.0, 125), (d, 70)], a, .6, 29, .7, .5, 1.35, vw, 2.6, 15, .05), 0, .6)       # elephantine middle voice
    c.add(beast(d, r, [(0, 260), (.85, 690), (1.8, 560), (3.0, 320), (d, 180)], [(0, 0), (.5, .25), (.95, 1), (2.0, .7), (3.1, .15), (d, 0)], .6, 41, .8, .8, 1.0, [(0, (700, 1500, 2700)), (1.0, (1200, 2300, 3400)), (d, (600, 1200, 2400))], 3.0, 11, .06), 0, .34)
    c.add(noise(n, r, -6, 26, 200)*m*slow(n, r, 6, .3, 1), 0, .42); c.add(whoosh(d, r, bpts([(0, 300), (.9, 1500), (2.2, 900), (d, 300)], n, True), m**1.5, .8, -3.5, .3, 16), 0, .5)
    return verb(c.y, 'huge', .2, 1.2)

@sfx('boss_breath_loop', 'loop_big', True, 4.0)
def _(r):
    D = 4.0; X = .5; n = N(D); m = N(D+X)
    b = beast(D+X, r, [(0, 66), (1.1, 80), (2.4, 62), (3.6, 74), (D+X, 66)], [(0, .9), (D+X, .9)], .35, 13, .5, .9, 1.7, [(0, (700, 1300, 2500)), (1.5, (850, 1500, 2700)), (3, (640, 1200, 2400)), (D+X, (700, 1300, 2500))], 2.2, 14, .09)
    fl = noise(m, r, -4.5, 40, 9000); y = 1.3*svf(fl, 420*(1+.35*slow(m, r, 6, -1, 1)), .8, 'bp')*slow(m, r, 8, .45, 1)+.75*svf(noise(m, r, -3, 200, 12000), 1700*(1+.35*slow(m, r, 5, -1, 1)), .7, 'bp')*slow(m, r, 7, .4, 1)
    y = sat(y*.9, 1.6, .05)+.26*b+.9*crackle(D+X, 80, r, 700, 5000, 1.5)+.6*noise(m, r, -6.5, 28, 160)*slow(m, r, 5, .5, 1)
    return loopify(y, n, N(X))

@sfx('boss_hurt', 'creature_big', drive=1.9)
def _(r):
    c = Canvas(1.4); c.add(giant(1.2, r, [(0, 130), (.1, 185), (.5, 118), (1.2, 60)], [(0, .15), (.06, 1), (.4, .7), (1.2, 0)], 1.5, [(0, (900, 1700, 2900)), (.3, (780, 1500, 2700)), (1.2, (350, 800, 2000))], 4.0), 0, .9)
    c.add(beast(.9, r, [(0, 560), (.08, 760), (.9, 300)], [(0, .5), (.03, 1), (.3, .5), (.9, 0)], .7, 47, .7, .8, .9, [(0, (1300, 2400, 3500)), (.9, (700, 1400, 2600))], 3.8, 12, .08), 0, .35)
    c.add(slab(.4, 240, r, .14), 0, .35); c.add(thump(.6, 140, 42, .35, .04, 1.6, 0), 0, .4)
    return verb(c.y, 'huge', .16, .9)
@sfx('boss_die', 'boss', kbps=128, drive=2.0)
def _(r):
    d = 6.0; n = N(d); c = Canvas(d)
    c.add(giant(3.2, r, [(0, 80), (.25, 128), (.9, 96), (1.7, 110), (3.2, 30)], [(0, .3), (.08, 1), (.8, .8), (1.0, .55), (1.6, .95), (3.2, 0)], 1.9, [(0, (900, 1700, 3000)), (1.6, (1000, 1800, 3000)), (3.2, (280, 600, 1700))], 4.2), 0, .9)
    c.add(beast(2.6, r, [(0, 480), (.3, 820), (1.2, 520), (1.7, 640), (2.6, 170)], [(0, .3), (.1, 1), (.9, .5), (1.6, .8), (2.6, 0)], .8, 39, .8, .9, .95, [(0, (1200, 2300, 3400)), (2.6, (500, 1100, 2300))], 4.0, 13, .1), 0, .34)
    c.add(explosion(2.6, 1.7, r, .1, 1.2, .5), 2.75, 1.0); c.add(explosion(1.2, .8, r, .1, 1, .3), 1.9, .4); c.add(explosion(1.2, .8, r, .1, 1, .3), 2.35, .5)
    # the sun is released: light opens above the wreckage
    for i, nt in enumerate(['D4', 'A4', 'D5', 'F#5', 'A5', 'D6']): c.add(bell(nt, 2.6, 2.4, .8, r, .7), 3.2+.06*i, .14)
    c.add(choir(['D3', 'A3', 'D4', 'F#4', 'A4'], 2.9, 'a', 9, 4, .5, 1.8).mean(1), 3.05, 4.0); c.add(ash(2.2, r, 120), 3.1, .4)
    return verb(c.y, 'huge', .2, 1.2)

@sfx('orb_shot', 'enemy_cast')
def _(r):
    d = .6; n = N(d); c = Canvas(d); a = bpts([(0, .03), (.055, 1), (.18, .5), (d, 0)], n)
    f = bpts([(0, 360), (.06, 270), (d, 96)], n, True); s = pulse(f, 7*a+1)+pulse(f*1.013, 7*a+1)+.6*pulse(f*1.42, 5*a+1); c.add(svf(s, bpts([(0, 1700), (.1, 1200), (d, 380)], n, True), 2.2)*a, 0, .6)
    c.add(whoosh(d, r, bpts([(0, 600), (.06, 1500), (.25, 800), (d, 320)], n, True), a, 1.4, -3.5, .2, 14), 0, 1.4)
    return verb(c.y, 'court', .1, .35)

@sfx('steam', 'cast_big')
def _(r):
    d = 1.5; n = N(d); c = Canvas(d); a = bpts([(0, 0), (.035, 1), (.2, .75), (.7, .35), (d, 0)], n)
    c.add(hp(noise(n, r, -.5, 1500, 14000), 2200)*a*slow(n, r, 6, .8, 1), 0, .6); c.add(whoosh(d, r, bpts([(0, 4200), (.1, 3300), (d, 1500)], n, True), a, 1.0, -1.5, .15, 10), 0, .9); c.add(whoosh(d, r, bpts([(0, 600), (.15, 450), (d, 250)], n, True), a, .8, -4, .3, 14), 0, .7)
    c.add(bubbles(.6, lambda t: 120*np.exp(-t/.25), r, .0012, .005), .02, .4)
    return verb(c.y, 'court', .12, .45)

@sfx('wind_loop', 'ambience', True, 12.0, True, kbps=112)
def _(r):
    n = N(12.0); o = np.zeros((n, 2)); g = slow(n, r, .22)
    for ch in range(2):
        y = .9*wind(n, r, 170, .4, .5, .8, -6)+1.0*wind(n, r, 430, .55, .5, 2.2)+.35*wind(n, r, 760, .45, .6, 4.5, -3)+.16*wind(n, r, 1250, .35, .6, 6, -3)+.03*noise(n, r, -3, 1500, 9000)
        o[:, ch] = y*(.7+.4*g)
    return .82*o+.18*o[:, ::-1]
