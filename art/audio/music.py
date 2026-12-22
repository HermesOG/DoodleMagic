"""Score and render: menu, battle a/b (layerable), boss, dawn. usage: music.py piece"""
import sys, os, json, time, zlib
import warnings; warnings.filterwarnings('ignore')
from instruments import *
from build_sfx import encode, decode, tpk, OUT, HERE, level, kweight
from dsp import _limit

# ---------------- main theme: "the swallowed sun" ----------------  (beat, length, pitch, velocity) over 8 bars of 4/4, Hijaz on D
THEME = [(0,1,'D4',.85),(1,2,'A4',1),(3,.5,'Bb4',.9),(3.5,.5,'A4',.85),
         (4,1,'G4',.9),(5,.5,'F#4',.85),(5.5,.5,'G4',.9),(6,2,'A4',1),
         (8,1,'D4',.85),(9,1.5,'A4',1),(10.5,.5,'C5',.95),(11,.5,'Bb4',.9),(11.5,.5,'A4',.85),
         (12,.5,'G4',.9),(12.5,.5,'F#4',.85),(13,1,'Eb4',.9),(14,2,'D4',.85),
         (16,1.5,'D5',1.05),(17.5,.5,'C5',.95),(18,1,'Bb4',.95),(19,1,'A4',.9),
         (20,.5,'Bb4',.95),(20.5,.5,'A4',.9),(21,1,'G4',.9),(22,2,'A4',1),
         (24,.5,'A4',.95),(24.5,.5,'G4',.9),(25,1,'F#4',.95),(26,.5,'G4',.9),(26.5,.5,'F#4',.9),(27,1,'Eb4',.95),
         (28,3.8,'D4',.95)]
def remap(th, m, octv=0, vel=1.0, t0=0):
    o = []
    for b, L, p, v in th:
        nm, oc = p[:-1], p[-1]; o.append((b+t0, L, hz(m.get(nm, nm)+oc)*2.0**octv, v*vel))
    return o
MAJOR = {'Eb': 'E', 'Bb': 'B', 'C': 'C#'}
# darkened for the serpent: minor third, flat fifth, 7/8 (3+2+2); units = eighths
BOSS_TH = [(0,3,'D3',.9),(3,2,'A3',1),(5,1,'Bb3',.95),(6,1,'A3',.9), (7,1,'G3',.9),(8,1,'F3',.85),(9,1,'G3',.9),(10,4,'A3',1),
           (14,3,'D3',.9),(17,2,'A3',1),(19,1,'C4',1),(20,1,'Bb3',.95), (21,1,'A3',.9),(22,1,'G3',.9),(23,1,'F3',.9),(24,2,'Eb3',1),(26,2,'D3',.95),
           (28,3,'D4',1.05),(31,2,'C4',1),(33,1,'Bb3',.95),(34,1,'A3',.9), (35,1,'Bb3',.95),(36,1,'A3',.9),(37,1,'G3',.9),(38,4,'A3',1),
           (42,3,'Ab3',1.05),(45,2,'G3',.95),(47,1,'F3',.95),(48,1,'Eb3',1), (49,6.7,'D3',1.05)]

LV = {  # mix balance: gated loudness of each stem before the bus, dB
 'music_battle_a': dict(doira=-15.5, doira2=-21.5, nagora=-19.5, bass=-22.5, dutar=-21, metal=-24, drone=-31, fx=-28),
 'music_battle_b': dict(sato=-19, ghijak=-20, rubab=-22, chang=-25, karnay=-19, choir=-23.5, doira=-27, fx=-30),
 'music_menu': dict(drone=-29, sato=-21, dutar=-22, chang=-29, choir=-29, doira=-30, wind=-40),
 'music_boss': dict(nagora=-18, doira=-16, doira2=-22, bass=-22.5, karnay=-20, choir=-25.5, sato=-23, rubab=-21.5, metal=-25, fx=-28, drone=-32),
 'music_dawn': dict(sato=-19, ghijak=-22, dutar=-23, chang=-23, karnay=-20.5, choir=-21, nagora=-22, doira=-24, metal=-29, bass=-26)}
TILT = {'music_menu': 1.5, 'music_dawn': 2.0, 'music_battle_a': 3.5, 'music_boss': 3.0}
class Song:
    def __init__(s, name, step, steps, loop=True, tail=4.0):
        s.name, s.step, s.L, s.loop = name, step, step*steps, loop; s.tail = N(tail); s.tr = {}; s.r = R(zlib.crc32(name.encode())); s.bpm = 60*SR/(step*4)
    def t(s, step): return step*s.step/SR
    def track(s, name, wet=.2, room='court', gain=1.0, low=None, duck=0):
        if name not in s.tr: c = Canvas(1, 2); c.y = np.zeros((s.L+s.tail, 2), np.float32); s.tr[name] = dict(c=c, wet=wet, room=room, gain=gain, low=low, duck=duck)
        return s.tr[name]['c']
    def fold(s, y):
        if not s.loop: return y
        o = y[:s.L].copy(); k = s.L
        while k < len(y): m = min(s.L, len(y)-k); o[:m] += y[k:k+m]; k += s.L
        return o
    def mix(s, lufs, drive_glue=2.0, peak=-3.0):
        dk = None; out = None; st = {}
        for nme, T in s.tr.items():
            y = T['c'].y; T['c'].y = None
            if T['low']: y = hp(y, T['low'])
            w = verb(y, T['room'], T['wet'], None, True) if T['wet'] else y
            st[nme] = (s.fold(w)*T['gain'] if s.loop else w*T['gain']).astype(np.float32); T['c'].y = None; y = w = None
        for nme in st:      # level each track to its target loudness (LV, K-weighted, relative)
            v = st[nme]; k = kweight(v); e = np.mean(k**2, 1); blk = N(.4); q = e[:len(e)//blk*blk].reshape(-1, blk).mean(1); act = q[q > q.max()*.003]
            st[nme] = v*db(LV[s.name][nme]-(-.691+10*np.log10(2*act.mean()+1e-12)))
        n = s.L if s.loop else max(len(v) for v in st.values())
        if 'nagora' in st:
            e = np.abs(st['nagora']).max(1); e = lp(np.concatenate([e, e]), 9, 1)[-len(e):]; dk = 1-np.clip(e/(e.max()+1e-9)*1.3, 0, 1)
        out = np.zeros((n, 2))
        for nme, v in st.items():
            g = 1 if (dk is None or not s.tr[nme]['duck']) else (1-s.tr[nme]['duck']+s.tr[nme]['duck']*dk)[:, None]
            v = v*g; out[:len(v)] += v
            rms = 10*np.log10(np.mean(v**2)+1e-12); print(f'   {s.name}:{nme:10s} rms {rms:6.1f}')
        P = N(8); st.clear(); X = np.concatenate([out[-P:], out, out[:P]]) if s.loop else out; out = None
        X = hp(X, 27); X = shelf(shelf(X, 3000, TILT.get(s.name, 2.5)), 8000, TILT.get(s.name, 2.5)); X = peq(X, 260, -1.5, .8)
        k = kweight(X[P:P+n] if s.loop else X); L0 = -.691+10*np.log10(np.sum(np.mean(k**2, 0))+1e-12); X *= db(lufs+1.0-L0)
        X = comp(X, -16, 2.0, .02, .18); X = sat(X*1.0, .55, 0, 2)*np.tanh(.55)/.55
        for _ in range(4):      # iterate to integrated loudness under a fixed ceiling
            k = kweight(X[P:P+n] if s.loop else X); L0 = -.691+10*np.log10(np.sum(np.mean(k**2, 0))+1e-12); X = limit(X*db(np.clip(lufs-L0, -12, 8)), db(peak-.6), .004, .12)
        return X[P:P+n] if s.loop else X
    def export(s, lufs, gain, kbps=128, peak=-3.0):
        x = s.mix(lufs, peak=peak); p = os.path.join(OUT, s.name+'.mp3')
        if s.loop: b = np.concatenate([x[-SR:], x, x[:SR]]); ls, le = 1.0, 1.0+s.L/SR
        else: b = fade(x[:N(s.endcut)], .002, 3.0); ls = le = 0
        g = 1.0
        for _ in range(2):
            encode(b*g, p, kbps); y = decode(p, 2); k = tpk(y); 
            if 20*np.log10(k) < peak+.3: break
            g *= db(peak)/k
        kk = kweight(y); I = -.691+10*np.log10(np.sum(np.mean(kk**2, 0)))
        seam = None
        if s.loop: a0, a1 = N(ls), N(le); seam = float(np.sqrt(np.mean((y[a0:a0+4410]-y[a1:a1+4410])**2))/np.sqrt(np.mean(y[a0:a0+4410]**2)))
        d = dict(loop=bool(s.loop), loopStart=round(ls, 6), loopEnd=round(le, 6), gain=gain, bpm=round(float(s.bpm), 3), dur=round(len(y)/SR, 3), peak=round(float(20*np.log10(k)), 2), lufs=round(float(I), 1), seam_err=seam, kb=round(os.path.getsize(p)/1024, 1))
        print(s.name, d, flush=True); json.dump(d, open(os.path.join(HERE, 'wav', s.name+'.json'), 'w'))
        return d
    # ---- parts ----
    def drums(s, bar, pat, g=1.0, tr='doira', per=16, tune=92, pan=0, hum=.004):
        K = {'D':('dum',1),'d':('dum',.62),'T':('tak',.95),'t':('tak',.6),'S':('slap',1),'s':('slap',.62),'k':('ka',.7),'K':('ka',1)}
        pat = pat.replace(' ', ''); assert len(pat) == per, (pat, len(pat)); c = s.track(tr)
        for i, ch in enumerate(pat):
            if ch == '.': continue
            k, v = K[ch]; v *= s.r.uniform(.88, 1.04); c.add(doira(k, min(v, 1.05), s.r, tune), max(0, s.t(bar*per+i)+(s.r.normal(0, hum) if i else 0)), g, pan+(.18 if k in ('ka', 'slap') else -.08))
    def big(s, bar, pat, g=1.0, per=16, f0=52, tr='nagora'):
        pat = pat.replace(' ', ''); assert len(pat) == per, (pat, len(pat)); c = s.track(tr)
        for i, ch in enumerate(pat):
            if ch in 'Xxo': c.add(nagora({'X': 1.0, 'x': .7, 'o': .45}[ch]*s.r.uniform(.94, 1.03), s.r, f0*(1 if ch != 'o' else 1.35)), max(0, s.t(bar*per+i)+(s.r.uniform(0, .004) if i else 0)), g, s.r.uniform(-.25, .25))
    def roll(s, st0, st1, g0, g1, tr='doira', kind='ka', div=2):
        k = int((st1-st0)*div)
        for i in range(k): x = i/max(1, k-1); s.track(tr).add(doira(kind if i % 2 else 'tak', .5+.5*x, s.r), s.t(st0+i/div)+s.r.normal(0, .003), g0+(g1-g0)*x, s.r.uniform(-.3, .3))
    def line(s, inst, st0, steps, notes, unit, tr, g=1.0, pan=0.0, **kw):
        """notes in units of `unit` steps, rendered as one phrase."""
        spb = unit*s.step/SR; d = steps*s.step/SR+.6; y = {'sato': sato, 'karnay': karnay}[inst](notes, spb, d, **kw)
        s.track(tr).add(fade(y, .001, .3), s.t(st0), g, pan)
    def pl(s, tr, kind, st, nt, d, v=.8, g=1.0, pan=0.0, slide=None): s.track(tr).add(pluck(kind, nt, d, v, s.r, slide), max(0, s.t(st)+s.r.normal(0, .0025)), g, pan)
    def strum(s, tr, kind, st, nts, d, v=.8, g=1.0, pan=0.0, sp=.012, up=False):
        for i, nt in enumerate(nts[::-1] if up else nts): s.track(tr).add(pluck(kind, nt, d, v*(1-.05*i), s.r), max(0, s.t(st)+i*sp), g, pan)
    def pad(s, st, steps, chord, vowel='a', g=1.0, tr='choir', voices=4, a=.35, rel=.9, dark=0):
        s.track(tr).add(choir(chord, steps*s.step/SR+rel*.7, vowel, int(s.r.integers(1e6)), voices, a, rel, dark), s.t(st), g)
    def swell(s, st0, st1, g=.5, tr='fx', lo=400, hi=7000):
        d = (st1-st0)*s.step/SR; n = N(d); x = np.stack([whoosh(d, s.r, bpts([(0, lo), (d, hi)], n, True), np.linspace(0, 1, n)**2.6, .9, -2, .2, 16) for _ in range(2)], 1); s.track(tr).add(fade(x, .01, .02), s.t(st0), g)

def subbass(f, d, vel=1.0, drive=2.4, cut=420):
    """Driven synth-bass layer that gives the modern weight under the plucked bass."""
    n = N(d); f = np.full(n, hz(f)); t = np.arange(n)/SR; y = pulse(f, 7)*.8+pulse(f*1.004, 5)*.5+.9*np.sin(phase(f))
    y = svf(y, cut*(.35+1.2*np.exp(-t/.09))*(.6+.4*vel), 1.1); y = sat(y*1.2, drive, .1, 2); return y*bpts([(0, 0), (.004, 1), (d*.6, .7), (max(d-.02, d*.61), .4), (d, 0)], n)*vel

# ================= BATTLE =================
ST = 5011; T8 = [('D','D')]*4+[('Bb','Bb'),('G','G'),('D','C'),('D','D')]
PROG = T8+[('D','D'),('Eb','Eb'),('D','D'),('C','C'),('D','D'),('Eb','Eb'),('C','C'),('D','D')]+T8+[('Bb','Bb'),('C','C'),('D','D'),('D','D'),('Bb','Bb'),('C','C'),('Eb','Eb'),('D','D')]
LOW = {'D':'D2','Bb':'Bb1','G':'G1','C':'C2','Eb':'Eb2'}
CH = {'D':['D3','A3','D4','F#4'],'Bb':['Bb2','D3','Bb3','D4'],'G':['G2','D3','G3','Bb3'],'C':['C3','G3','C4','Eb4'],'Eb':['Eb3','Bb3','Eb4','G4']}
def battle_a():
    s = Song('music_battle_a', ST, 512); s.track('doira', .17, 'court', .62, 60); s.track('doira2', .22, 'court', .42, 120); s.track('nagora', .2, 'court', .72); s.track('bass', .04, 'small', .52, None, .45); s.track('dutar', .14, 'court', .34, 90); s.track('metal', .25, 'court', .5, 400); s.track('drone', 0, 'court', .16, 40, .3); s.track('fx', .2, 'court', .30, 200)
    A = ["D.kkT.kDk.DkS.kk", "D.kkT.kDk.DkSktk", "D.kkT.kDk.DkS.kk", "D.kkTkkDkkDkSkSS"]; B = ["DkkTkkDkkTkkDkSk", "DkkTkkDkkTkkSkSk", "DkkTkkDkkTkkDkSk", "DkTkSkkDkkSkDSSS"]; H = ["D.......S...k.kk", "D.....d.S...kkkk", "D.......S...k.kk", "D..k..d.S.kkTkSS"]
    fill = "DkTkSkTkDDSSTkSS"
    na = ["X.....x.....x...", "X.....x...x.....", "X.....x.....x...", "X.....x...X.x.x."]; nb_ = ["X..x..x...X.x...", "X..x..X...x.x.o.", "X..x..x...X.x...", "X..X..X.X.X.xxXX"]; nh = ["X...............", "X.........x.....", "X...............", "X.......x..xX.XX"]
    ost = [(0,0,1),(3,0,.8),(6,0,.9),(8,1,.95),(10,0,.8),(12,-2,.95),(14,0,.85)]
    for b in range(32):
        sec, i = b//8, b % 4; last = b % 8 == 7
        s.drums(b, fill if last else [A, B, H, B][sec][i], [.85, 1, .8, 1.05][sec])
        if sec in (1, 3): s.drums(b, ["k.t.k.tkk.t.k.tk", "k.tkk.t.k.tkktkt"][b % 2], .8, 'doira2', tune=128, pan=.45)
        if sec == 2: s.drums(b, "k...k...k...k.k.", .7, 'doira2', tune=128, pan=-.4)
        s.big(b, [na, nb_, nh, nb_][sec][i] if not last else "X..X..X.X.X.XXXX", [.85, 1, 1.05, 1.08][sec])
        for h in range(2):
            rt = PROG[b][h]; f = hz(LOW[rt])
            for st, iv, v in ost:
                if st//8 != h: continue
                if sec == 2 and st not in (0, 6, 8, 14): continue
                fr = f*2**((iv if rt == 'D' else 0)/12); L = {0:3,3:3,6:2,8:2,10:2,12:2,14:2}[st]*s.step/SR
                c = s.track('bass'); c.add(subbass(fr, L*.95, v), s.t(b*16+st), .62); c.add(pluck('bass', fr*2, .5, v, s.r), s.t(b*16+st), .20, .0)
                if sec != 2: s.pl('dutar', 'dutar', b*16+st, fr*2, .4, v, .6, -.3); s.pl('dutar', 'dutar', b*16+st, fr*3 if rt != 'D' or iv == 0 else fr*4, .35, v*.8, .45, -.25)
            if sec in (1, 3):    # damped strums on the off-beats: the dutar's right-hand rattle
                for st in (2, 5, 7) : s.strum('dutar', 'dutar', b*16+h*8+st, [f*2, f*3, f*4], .16, .62, .42, .35, .006, st == 5)
        if b % 8 == 0: s.track('metal').add(tabl_metal(s.r, 1, 2.6), s.t(b*16), 1.0, -.2); s.track('metal').add(tabl_metal(s.r, 1, 2.6), s.t(b*16), .8, .4)
        if b % 2 and sec in (1, 3): s.track('metal').add(tabl_metal(s.r, .5, .5, 4000), s.t(b*16+8), .7, .3)
        if last: s.swell(b*16+4, b*16+16, .8)
    s.track('drone').y[:s.L] += drone([('D2', 1), ('A2', .5), ('D3', .4)], s.L/SR, 3, .9)
    return s.export(-15.5, 1.0)

def battle_b():
    s = Song('music_battle_b', ST, 512); s.track('sato', .26, 'court', .60, 140); s.track('ghijak', .3, 'court', .42, 240); s.track('rubab', .16, 'court', .40, 110); s.track('chang', .26, 'court', .34, 200); s.track('karnay', .26, 'court', .46, 60); s.track('choir', .3, 'hall', 2.6, 110); s.track('doira', .2, 'court', .42, 100); s.track('fx', .2, 'court', .22, 300)
    # S1 theme
    s.line('sato', 0, 128, THEME, 4, 'sato', 1, -.1, seed=1, players=2); s.line('sato', 0, 128, remap(THEME, {}, 1, .8), 4, 'ghijak', .55, .3, seed=9, players=1, bright=.6)
    arp = {k: [CH[k][j] for j in (0, 2, 1, 3, 2, 1, 2, 3)] for k in CH}
    def rub(b, g=.55, kind='rubab', oc=1, tr='rubab', pan=.35):
        for h in range(2):
            for j, nt in enumerate(arp[PROG[b][h]]): s.pl(tr, kind, b*16+h*8+j, hz(nt)*oc, .35, .9 if j in (0, 3, 6) else .6, g, pan)
    for b in range(0, 8): rub(b); (s.pad(b*16, 16, CH[PROG[b][0]][:3], 'o', .75) if PROG[b][0] == PROG[b][1] else [s.pad(b*16+8*h, 8, CH[PROG[b][h]][:3], 'o', .75, a=.15, rel=.4) for h in (0, 1)])
    # S2 riff: rubab + dutar in octaves, horns answering, long sato line above
    RF = {'D': ['D4','D4','Eb4','D4','F#4','Eb4','D4','A3','G4','F#4','Eb4','F#4','D4','C4','Eb4','D4'], 'Eb': ['Eb4','Eb4','G4','Eb4','Bb4','G4','Eb4','Bb3','A4','G4','F#4','G4','Eb4','D4','F#4','Eb4'],
          'C': ['C4','C4','Eb4','C4','G4','Eb4','C4','G3','Bb4','A4','G4','F#4','Eb4','F#4','G4','Eb4']}
    end = ['A4','G4','F#4','G4','F#4','Eb4','F#4','Eb4','D4','A3','D4','Eb4','F#4','G4','A4','C5']
    for b in range(8, 16):
        nts = end if b == 15 else RF[PROG[b][0]]
        for j, nt in enumerate(nts):
            v = 1 if j in (0, 3, 6, 8, 11, 14) else .68; s.pl('rubab', 'rubab', b*16+j, nt, .38, v, .85, .25, 2**(-1/12) if j in (4, 8) else None); s.pl('rubab', 'dutar', b*16+j, hz(nt)/2, .32, v, .6, -.3)
        rt = PROG[b][0]; rv = {'D':'D3','Eb':'Eb3','C':'C3'}[rt]
        s.line('karnay', b*16, 16, [(0,2.6,rv,1),(3,1.6,rv,.85),(6,1.6,hz(rv)*1.5,1)] if b % 2 == 0 else [(0,2.6,rv,1),(3,1.6,rv,.85),(6,6,hz(rv)*2,1.02)], 1, 'karnay', .62, 0, seed=b, players=2, grit=.4)
    s.line('sato', 128, 128, [(0,4,'A4',.9),(4,3,'Bb4',.95),(7,1,'A4',.8),(8,3,'A4',.9),(11,1,'F#4',.8),(12,4,'G4',.9),(16,3,'A4',.95),(19,1,'C5',.9),(20,4,'Bb4',1),(24,2,'G4',.9),(26,2,'Eb5',1.05),(28,3.6,'D5',1.05)], 4, 'sato', .85, -.15, seed=5, players=2)
    for b in range(8, 16): s.pad(b*16, 16, CH[PROG[b][0]][:3], 'u', .6)
    # S3 theme, octave up, full
    s.line('sato', 256, 128, remap(THEME, {}, 1, 1), 4, 'ghijak', 1.0, .15, seed=21, players=2, bright=.7); s.line('sato', 256, 128, THEME, 4, 'sato', .8, -.2, seed=23, players=2)
    s.line('karnay', 256, 128, [(b, L, hz(p)/2, v*.8) for b, L, p, v in THEME if L >= 1], 4, 'karnay', .40, 0, seed=31, players=2, grit=.2, bright=.75)
    for b in range(16, 24):
        for h in range(2):
            nt = CH[PROG[b][h]]
            for j in range(8): s.pl('chang', 'chang', b*16+h*8+j, hz(nt[[3, 2, 3, 1, 3, 2, 3, 2][j]])*2, .7, .85 if j % 4 == 0 else .5, .42, -.4 if j % 2 else .4)
        if PROG[b][0] == PROG[b][1]: s.pad(b*16, 16, CH[PROG[b][0]], 'a', 1.05)
        else: [s.pad(b*16+8*h, 8, CH[PROG[b][h]], 'a', 1.05, a=.12, rel=.4) for h in (0, 1)]
    # S4 horns carry the call, strings run
    K = [(0,2,'D4',1),(2,1,'C4',.95),(3,1,'Bb3',.95),(4,1.5,'C4',1),(5.5,.5,'Eb4',.95),(6,2,'G4',1.05),(8,1,'F#4',1),(9,3,'A4',1.1),(12,1,'G4',.95),(13,1,'F#4',.95),(14,1.8,'D4',1),
         (16,2,'D4',1),(18,1,'Bb3',.95),(19,1,'D4',1),(20,1.5,'Eb4',1),(21.5,.5,'D4',.95),(22,2,'C4',1),(24,1,'Eb4',1),(25,1,'G4',1.05),(26,.5,'A4',1.05),(26.5,.5,'G4',1),(27,1,'Eb4',1),(28,3.6,'D4',1.1)]
    s.line('karnay', 384, 128, K, 4, 'karnay', .85, 0, seed=41, players=3, grit=.25, bright=1.1); s.line('sato', 384, 128, remap(K, {}, 1, .85), 4, 'ghijak', .75, .2, seed=43, players=2, bright=.6)
    up = ['D4','Eb4','F#4','G4','A4','Bb4','C5','D5','Eb5','F#5','G5','A5','Bb5','A5','G5','F#5']
    for b in range(24, 32):
        if b in (27, 31):
            for j, nt in enumerate(up): s.pl('chang', 'chang', b*16+j, nt, .8, .6+.025*j, .55, -.3+.04*j); s.pl('rubab', 'rubab', b*16+j, nt, .3, .8, .8, .3)
        else: rub(b, .75); rub(b, .38, 'chang', 2, 'chang', -.35)
        s.pad(b*16, 16, CH[PROG[b][0]], 'a', 1.15, a=.2)
    for b in range(32):
        if b//8 in (1, 3): s.drums(b, ["..kk..tk..kk.stk", "..kk..tk.kkk.sts"][b % 2], .9, 'doira', tune=140, pan=-.35)
        if b % 8 == 7: s.swell(b*16+6, b*16+16, .7, 'fx', 900, 9000)
    return s.export(-17.0, .9)

# ================= MENU =================
def menu():
    s = Song('music_menu', 9188, 256, tail=5.0); D = s.L/SR
    s.track('drone', .15, 'hall', .30, 35).y[:s.L] += drone([('D2', 1), ('A2', .6), ('D3', .45), ('A3', .12)], D, 5, .7)
    s.track('sato', .42, 'huge', .50, 130); s.track('dutar', .3, 'hall', .62, 80); s.track('chang', .45, 'huge', .30, 200); s.track('choir', .35, 'huge', 2.0, 100); s.track('doira', .4, 'huge', .30, 50); s.track('wind', .1, 'hall', .055, 120)
    s.line('sato', 64, 128, remap(THEME, {}, 0, .85), 4, 'sato', 1.0, .1, seed=2, players=1, bright=.45, vib=.013, glide=.07)
    s.line('sato', 200, 48, [(0,2,'A3',.6),(2,1,'Bb3',.62),(3,1,'A3',.6),(4,1,'G3',.6),(5,1,'F#3',.6),(6,1,'Eb3',.6),(7,4,'D3',.6)], 4, 'sato', .75, -.2, seed=4, players=1, bright=.3, glide=.09)
    P = [[(0,'D3'),(3,'A3'),(6,'D4'),(8,'Eb4'),(10,'D4'),(12,'A3')], [(0,'D3'),(4,'A3'),(6,'G3'),(8,'F#3'),(11,'G3'),(12,'A3')], [(0,'D3'),(3,'A3'),(6,'D4'),(8,'F#4'),(10,'Eb4'),(12,'D4')], [(0,'D3'),(4,'C4'),(6,'Bb3'),(8,'A3'),(12,'D3')]]
    Q = {'Bb': [(0,'Bb2'),(3,'D3'),(6,'Bb3'),(8,'D4'),(12,'Bb3')], 'G': [(0,'G2'),(3,'D3'),(6,'G3'),(8,'Bb3'),(12,'D4')], 'DC': [(0,'D3'),(3,'A3'),(6,'D4'),(8,'C3'),(11,'G3'),(14,'C4')]}
    PR = ['P0','P1','P2','P3', 'P0','P1','P2','P3','Bb','G','DC','P0', 'P0','P1','P2','P3']
    for b, k in enumerate(PR):
        nn = P[int(k[1])] if k[0] == 'P' else Q[k]; soft = .8 if 4 <= b < 12 else 1
        for st, nt in nn:
            s.pl('dutar', 'dutar', b*16+st, nt, 2.2, s.r.uniform(.5, .75)*(1.15 if st == 0 else 1), .8*soft, -.15+.06*(st % 5), 2**(-1/12) if st == 8 and s.r.random() < .5 else None)
        if b % 4 == 3: s.strum('dutar', 'dutar', b*16+14, ['D3', 'A3', 'D4'], 1.6, .5, .6, .1, .035)
        if b % 2 == 0: s.track('doira').add(doira('dum', .55, s.r), s.t(b*16), 1.0)
        if b % 4 == 2: s.track('doira').add(doira('tak', .35, s.r), s.t(b*16+10), .7, .3)
    for st, nt in [(2,'D5'),(6,'A5'),(12,'Bb5'),(14,'A5'),(34,'G5'),(36,'F#5'),(38,'G5'),(40,'A5'), (210,'D6'),(214,'A5'),(226,'F#5'),(230,'Eb5'),(234,'D5')]: s.pl('chang', 'chang', st, nt, 2.6, .55, .8, .4 if st % 4 else -.4)
    for b, ch, g in [(0,['D3','A3'],.6),(4,['D3','A3'],.7),(6,['D3','A3','D4'],.7),(8,['Bb2','D3','Bb3'],.8),(9,['G2','D3','G3'],.8),(10,['D3','A3'],.7),(11,['D3','A3','D4'],.7),(13,['D3','A3'],.6)]: s.pad(b*16, 32 if b in (0, 4, 6, 11, 13) else 16, ch, 'u', g, a=1.2, rel=1.6)
    r = s.r; w = np.stack([.9*np.roll(noise(s.L, r, -4, 120, 5000), 0)*slow(s.L, r, .15, .2, 1), .9*noise(s.L, r, -4, 120, 5000)*slow(s.L, r, .15, .2, 1)], 1); s.track('wind').y[:s.L] += w
    return s.export(-19.0, .85, peak=-3.0)

# ================= BOSS =================
def boss():
    U = 4300; s = Song('music_boss', U, 40*14); s.bpm = 60*SR/(U*4)
    s.track('nagora', .2, 'court', .85); s.track('doira', .16, 'court', .58, 60); s.track('doira2', .2, 'court', .40, 130); s.track('bass', .04, 'small', .55, None, .45); s.track('karnay', .22, 'court', .52, 38, .35); s.track('choir', .25, 'huge', 3.2, 90, .45); s.track('sato', .28, 'court', .40, 160); s.track('rubab', .15, 'court', .42, 100); s.track('metal', .28, 'huge', .55, 350); s.track('fx', .22, 'huge', .35, 100); s.track('drone', 0, 'court', .2, 35, .4)
    p1 = ["D.kkTk D.k. S.kk", "D.kkTk DkT. S.kk", "D.kkTk D.k. S.kk", "DkTkDk SkTk SSTk"]; p1 = [x.replace(' ', '')[:14] for x in p1]; p2 = ["DkkDkkTkDkSkkk", "DkkDkkTkDkSkSk", "DkkDkkTkDkSkkk", "DSkDSkTTDDSSSS"]
    n1 = ["X.....X...x...", "X.....x...X...", "X.....X...x...", "X..x..X.x.X.X."]; n2 = ["X..x..X..xX.x.", "X..x..X..xX.xx", "X..x..X..xX.x.", "X.XX.XX.XXXXXX"]; nh = ["X.............", "......x...X...", "X.............", "X.....X...X.XX"]
    root = ['D','D','D','D','D','D','Eb','D'] + ['D','D','D','Eb','Bb','G','Ab','D'] + ['D','Eb','D','F','D','Eb','Ab','D'] + ['D','D','D','Eb','Bb','G','Ab','D'] + ['D','D','C','C','Bb','Bb','Ab','A']
    RF = {'D':'D2','Eb':'Eb2','Bb':'Bb1','G':'G1','Ab':'Ab1','F':'F2','C':'C2','A':'A1'}; CB = {'D':['D3','A3','D4','F4'],'Eb':['Eb3','Bb3','Eb4','G4'],'Bb':['Bb2','F3','Bb3','D4'],'G':['G2','D3','G3','Bb3'],'Ab':['Ab2','Eb3','Ab3','C4'],'F':['F2','C3','F3','Ab3'],'C':['C3','G3','C4','Eb4'],'A':['A2','Eb3','A3','C4']}
    for b in range(40):
        sec, i = b//8, b % 4; last = b % 8 == 7; rt = root[b]; f = hz(RF[rt])
        s.drums(b, p2[i] if sec in (2, 3) else (p1[i] if sec < 4 else "D.....d...S..."), [.85, 1, 1, 1.05, .9][sec], per=14, tune=84)
        if sec in (1, 2, 3): s.drums(b, ["k.tkk.k.tkk.tk", "k.tkktk.tkk.tt"][b % 2], .8, 'doira2', per=14, tune=122, pan=.4)
        s.big(b, [n1, n1, n2, n2, nh][sec][i], [.9, .95, 1, 1.08, 1.15][sec], per=14, f0=46)
        ost = [(0,0,1),(2,0,.75),(4,1 if rt == 'D' else 0,.9),(6,0,1),(8,3 if rt == 'D' else 0,.85),(10,1 if rt == 'D' else 0,.95),(12,0,.85)] if sec < 4 else [(0,0,1),(6,0,.8),(10,0,.9)]
        for st, iv, v in ost:
            fr = f*2**(iv/12); L = (2 if sec < 4 else {0:6, 6:4, 10:4}[st])*U/SR; s.track('bass').add(subbass(fr, L*.95, v, 3.2, 520), s.t(b*14+st), .66); s.track('bass').add(pluck('bass', fr*2, .4, v, s.r), s.t(b*14+st), .2)
        if b % 4 == 0: s.track('metal').add(tabl_metal(s.r, 1, 3.0, 1800, 9000), s.t(b*14), 1, s.r.uniform(-.4, .4))
        vow = 'uoaao'[sec]; s.pad(b*14, 14, CB[rt][:3 if sec < 3 else 4], vow, [.7, .75, .6, 1.15, 1.1][sec], a=.18, rel=.45, dark=.6)
        if last: s.swell(b*14+2, b*14+14, .8, 'fx', 250, 5000)
    # braams
    for b, nt in [(0,'D2'),(4,'D2'),(6,'Eb2'),(16,'D2'),(20,'D2'),(32,'D2'),(34,'C2'),(36,'Bb1'),(38,'Ab1'),(39,'A1')]:
        L = 14 if b in (6, 38, 39) else 26; s.line('karnay', b*14, L, [(0, L*.9, nt, 1.05)], 1, 'karnay', 1.0, 0, seed=b+3, players=3, grit=.7, bright=1.25); s.line('karnay', b*14, L, [(0, L*.85, hz(nt)*1.498, .9)], 1, 'karnay', .5, .1, seed=b+5, players=2, grit=.4)
    # theme, darkened
    s.line('karnay', 8*14, 8*14, BOSS_TH, 2, 'karnay', .95, 0, seed=51, players=3, grit=.45, bright=1.05); s.line('sato', 8*14, 8*14, remap(BOSS_TH, {}, 0, .8), 2, 'sato', .8, -.2, seed=52, players=2, bright=.4)
    s.line('karnay', 24*14, 8*14, BOSS_TH, 2, 'karnay', 1.05, 0, seed=61, players=3, grit=.45, bright=1.2); s.line('sato', 24*14, 8*14, remap(BOSS_TH, {}, 1, 1), 2, 'sato', 1.0, .2, seed=62, players=2, bright=.8); s.line('sato', 24*14, 8*14, remap(BOSS_TH, {}, 2, .85), 2, 'sato', .5, -.3, seed=63, players=1, bright=.6)
    rf = {'D':['D4','D4','F4','D4','Eb4','D4','A3','D4','G4','F4','Eb4','F4','D4','C4'],'Eb':['Eb4','Eb4','G4','Eb4','F4','Eb4','Bb3','Eb4','Ab4','G4','F4','G4','Eb4','D4'],'F':['F4','F4','Ab4','F4','G4','F4','C4','F4','Bb4','Ab4','G4','Ab4','F4','Eb4'],'Ab':['Ab4','Ab4','C5','Ab4','Bb4','Ab4','Eb4','Ab4','C5','Bb4','Ab4','G4','F4','Eb4']}
    for b in range(16, 24):
        for j, nt in enumerate(rf[root[b]]): v = 1 if j in (0, 6, 10) else .7; s.pl('rubab', 'rubab', b*14+j, nt, .32, v, .9, .25); s.pl('rubab', 'dutar', b*14+j, hz(nt)/2, .3, v, .7, -.3)
    s.line('sato', 16*14, 8*14, [(0,7,'A4',.8),(7,7,'Bb4',.9),(14,7,'A4',.9),(21,7,'C5',.95),(28,5,'D5',1),(33,2,'C5',.9),(35,7,'Eb5',1.05),(42,4,'D5',1),(46,3,'C5',.95),(49,6.5,'A4',.95)], 2, 'sato', .8, .1, seed=71, players=2, bright=.7, vib=.018)
    for b in list(range(0, 8))+list(range(24, 32)):
        for st in (0, 6, 10): s.strum('rubab', 'dutar', b*14+st, [RF[root[b]], hz(RF[root[b]])*1.5, hz(RF[root[b]])*2, hz(RF[root[b]])*4], .5, .9, .6, -.2, .007)
    s.roll(38*14, 40*14, .15, .8, 'doira', 'ka', 1)
    s.track('drone').y[:s.L] += drone([('D1', .8), ('D2', 1), ('A2', .4), ('Eb3', .14)], s.L/SR, 8, 1.0)
    return s.export(-15.5, 1.0)

# ================= DAWN =================
def dawn():
    s = Song('music_dawn', 7875, 12*16, loop=False, tail=4.6); s.endcut = 39.0
    s.track('sato', .32, 'hall', .50, 130); s.track('ghijak', .36, 'hall', .36, 240); s.track('dutar', .22, 'hall', .50, 80); s.track('chang', .34, 'hall', .36, 180); s.track('karnay', .3, 'hall', .44, 60); s.track('choir', .36, 'hall', 2.7, 90); s.track('nagora', .28, 'hall', .50); s.track('doira', .24, 'court', .42, 60); s.track('metal', .4, 'hall', .5, 500); s.track('bass', .08, 'small', .40)
    TH = remap(THEME, MAJOR); C = {'D':['D3','A3','D4','F#4'],'G':['G2','D3','B3','G4'],'Bm':['B2','F#3','D4','F#4'],'A':['A2','E3','C#4','E4'],'Em':['E3','B3','E4','G4']}
    pr = [('D','D'),('G','D'),('D','Bm'),('Em','D'),('Bm','G'),('G','A'),('D','A'),('D','D'),('G','A'),('G','A'),('D','D'),('D','D')]
    s.line('sato', 0, 128, TH, 4, 'sato', 1.0, -.1, seed=3, players=2, bright=.6)
    s.line('sato', 64, 64, [(b-16, L, p*2, v) for b, L, p, v in TH if b >= 16], 4, 'ghijak', .9, .2, seed=8, players=2, bright=.7)
    s.line('karnay', 64, 64, [(b-16, L, p/2, v*.85) for b, L, p, v in TH if b >= 16], 4, 'karnay', .7, 0, seed=12, players=3, grit=.15, bright=.8)
    F = [(0,1.5,'D5',1),(1.5,.5,'C#5',.9),(2,1,'B4',.95),(3,1,'A4',.9),(4,.5,'B4',.95),(4.5,.5,'C#5',1),(5,1,'D5',1),(6,2,'E5',1.05),(8,7.5,'D5',1.05)]
    s.line('sato', 128, 72, F, 4, 'sato', 1.0, -.1, seed=15, players=2, bright=.7); s.line('sato', 128, 72, remap(F, {}, 1, .9), 4, 'ghijak', .8, .2, seed=16, players=2, bright=.6); s.line('karnay', 128, 72, remap(F, {}, -1, 1), 4, 'karnay', 1.0, 0, seed=17, players=3, grit=.15, bright=.95)
    for b, (x, y) in enumerate(pr):
        for h, k in enumerate((x, y)):
            ch = C[k]; g = .8 if b < 4 else 1.0; st0 = b*16+h*8
            if b < 10 or (b == 10):
                for j, q in enumerate((0, 1, 2, 3, 2, 1, 2, 3)): s.pl('chang', 'chang', st0+j, hz(ch[q])*2, 1.6, .75 if j == 0 else .5, .55*g, .4 if j % 2 else -.4)
                for j, q in [(0, 0), (3, 1), (6, 2)]: s.pl('dutar', 'dutar', st0+j, ch[q], 1.2, .8, .9, -.2)
            if b < 11: s.track('bass').add(subbass(hz(ch[0])/(1 if hz(ch[0]) < 100 else 2), 8*s.step/SR*.98, .8, 1.4, 300), s.t(st0), .5 if b >= 2 else .25)
            if x == y and h: continue
            s.pad(st0, 16 if x == y else 8, ch, 'o' if b < 4 else 'a', (.7 if b < 4 else 1.05), a=.3, rel=.8, voices=5)
        if b >= 2 and b < 10: s.drums(b, ["D..kt.k.d.kkt.k.", "D..kt.k.d.kkt.kk"][b % 2] if b != 9 else "D.kkT.kkD.TkSkSS", .7 if b < 4 else 1)
        if b >= 4 and b < 10: s.big(b, "X.......x...x..." if b != 9 else "X...x...X.x.XxXX", .85, f0=50)
    s.big(10, "X...............", 1.1, f0=48); s.track('doira').add(doira('dum', 1, s.r), s.t(160), 1); s.track('metal').add(tabl_metal(s.r, 1, 4.2), s.t(160), 1.0, -.3); s.track('metal').add(tabl_metal(s.r, 1, 4.2), s.t(160), 1.0, .3); s.track('metal').add(tabl_metal(s.r, .8, 3), s.t(64), .9)
    s.pad(160, 40, ['D3','A3','D4','F#4','A4'], 'a', 1.2, a=.1, rel=3.2, voices=6); s.track('bass').add(subbass('D2', 4.5, .8, 1.4, 260)*np.linspace(1, 0, N(4.5)), s.t(160), .5)
    for i, nt in enumerate(['D3','A3','D4','F#4','A4','D5','F#5','A5','D6','F#6','A6','D7']): s.pl('chang', 'chang', 160+i*.8, nt, 4.5, .85, .8, -.5+.09*i)
    for i, nt in enumerate(['A5','D6','F#6']): s.track('chang').add(bell(nt, 3, 2.6, .7, s.r, .8), s.t(176+2*i), .5, .2)
    return s.export(-16.0, 1.0)

if __name__ == '__main__':
    t0 = time.time(); {'menu': menu, 'battle_a': battle_a, 'battle_b': battle_b, 'boss': boss, 'dawn': dawn}[sys.argv[1]](); print('sec', round(time.time()-t0))
