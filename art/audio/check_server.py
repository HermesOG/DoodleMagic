"""Keeps the earshot models warm: put names in wav/queue.txt, read wav/answers.log. Extra query: name|text"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check
from check import OUT, Q
from earshot import api
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wav'); QF = os.path.join(W, 'queue.txt'); idle = time.time()
def say(s): open(os.path.join(W, 'answers.log'), 'a', encoding='utf8').write(s+'\n')
while time.time()-idle < 2400:
    if not os.path.exists(QF): time.sleep(.5); continue
    time.sleep(.2); L = open(QF).read().split('\n'); os.remove(QF)
    for l in L:
        l = l.strip()
        if not l: continue
        if l == 'quit': say('bye'); sys.exit()
        n, _, q = l.partition('|'); p = os.path.join(OUT, n+'.mp3')
        try:
            m = api.match(p, q or Q[n]); near = ', '.join(f"{x['term']} {x['z']:.1f}" for x in m['closest_vocab'][:4]); d = api.describe(p); a = d.get('audioset') or []
            au = ', '.join(f"{x.get('label')} {x.get('score', x.get('p', 0)):.2f}" for x in a[:4]) if a and isinstance(a[0], dict) else str(a)[:100]
            say(f"{n:16s} z {m['z']:5.2f} real {api.realness(p).get('p_real'):.2f} | {near} | AST {au}")
        except Exception as e: say(f'{n} ERR {e!r}'[:200])
    say('--done--'); idle = time.time()
