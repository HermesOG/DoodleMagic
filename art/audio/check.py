"""Ask earshot (local models) what each file reads as. usage: check.py [names...]"""
import os, sys, json, time
os.environ.setdefault('EARSHOT_HOME', r'D:\Claude Code\earshot\.cache'); os.environ.setdefault('EARSHOT_THREADS', '8')
sys.path.insert(0, r'D:\Claude Code\earshot')
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../apps/client/public/audio'))
Q = {
 'fire_cast': 'a short whoosh of a small fireball', 'fireball_cast': 'a fireball whoosh, a burst of flame', 'explosion_small': 'a small explosion', 'explosion_big': 'a huge deep explosion with debris', 'fire_ignite': 'gas igniting, flames bursting into fire',
 'ice_cast': 'a glassy icy magic flick', 'ice_hit': 'ice cracking on impact', 'freeze': 'ice freezing and crackling', 'shatter': 'glass or ice shattering into pieces', 'wave_cast': 'a wave of rushing water splashing', 'heal': 'a gentle magical healing chime', 'blizzard_loop': 'a howling blizzard wind',
 'rock_cast': 'heavy stone grinding and thrown', 'rock_hit': 'a heavy rock smashing on stone', 'spikes': 'rocks erupting from the ground, rubble', 'quake': 'an earthquake rumble with falling rocks', 'shield_up': 'a stone slab sliding and locking into place',
 'zap1': 'a short electric zap', 'zap2': 'a short electric zap', 'zap3': 'a short electric zap', 'thunder': 'a loud thunder crack, lightning strike', 'tornado_loop': 'a roaring tornado wind',
 'dash': 'a fast air whoosh', 'jump': 'a soft cloth and air movement', 'jump2': 'an airy puff, a light whoosh', 'land': 'a body landing on the ground with a thud', 'step1': 'a footstep on stone tile', 'step2': 'a footstep on stone tile', 'step3': 'a footstep on stone tile', 'step4': 'a footstep on stone tile', 'pad': 'a powerful gust of wind launching upward',
 'hit': 'a crisp short tick', 'crit': 'a sharp punchy hit with a metallic ring', 'kill': 'a deep thump with a magical shimmer', 'hurt': 'a dull body punch impact', 'low_hp_loop': 'a heartbeat', 'death': 'a dark ominous low boom', 'orb1': 'a tiny bell pickup chime', 'orb2': 'a tiny bell pickup chime', 'orb3': 'a tiny bell pickup chime',
 'ult_ready': 'a magical power-up chime with a gong', 'ult_cast': 'an epic cinematic impact with a brass braam', 'cards': 'a magical shimmering harp glissando', 'card_pick': 'a positive confirmation chime with plucked strings', 'wave_start': 'a long war horn call with drums', 'wave_clear': 'a bright plucked dulcimer flourish', 'victory': 'a triumphant fanfare with horns and drums', 'defeat': 'a sad slow bowed string melody', 'ui_hover': 'a soft tiny click', 'ui_click': 'a wooden button click',
 'ghoul1': 'a monster snarl', 'ghoul2': 'a monster snarl', 'ghoul3': 'a monster growl', 'ghoul_attack': 'a monster attack snarl with a swipe', 'ghoul_die1': 'a monster dying scream', 'ghoul_die2': 'a monster dying groan', 'djinn_cast': 'a ghostly whispering magic spell', 'djinn_die': 'a ghost shriek fading away', 'div_roar': 'a giant beast roaring', 'div_slam': 'a massive slam on the ground', 'div_step': 'a giant heavy footstep', 'div_die': 'a giant monster dying and collapsing',
 'boss_roar': 'an enormous dragon roar', 'boss_breath_loop': 'a dragon breathing fire, roaring flames', 'boss_hurt': 'a dragon roaring in pain', 'boss_die': 'a dragon dying with an explosion', 'orb_shot': 'a dark magic projectile whoosh', 'steam': 'a burst of steam hissing', 'wind_loop': 'wind blowing at high altitude',
 'music_menu': 'calm Central Asian music with a bowed string melody and plucked lute', 'music_battle_a': 'epic frame drum percussion with bass', 'music_battle_b': 'Middle Eastern bowed string melody with plucked lute', 'music_boss': 'dark epic battle music with horns, drums and choir', 'music_dawn': 'warm triumphant orchestral folk music'}
if __name__ == '__main__':
    from earshot import api
    names = sys.argv[1:] or [k for k in Q if not k.startswith('music')]
    t0 = time.time(); P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wav', 'check.json'); J = json.load(open(P)) if os.path.exists(P) else {}
    for n in names:
        p = os.path.join(OUT, n+'.mp3')
        if not os.path.exists(p): print(n, 'MISSING'); continue
        try:
            m = api.match(p, Q[n]); near = ', '.join(f"{x['term']} {x['z']:.1f}" for x in m['closest_vocab'][:4])
            d = api.describe(p); a = d.get('audioset') or d.get('audioset_top') or []
            au = ', '.join(f"{x.get('label')} {x.get('score', x.get('p', 0)):.2f}" for x in a[:4]) if a and isinstance(a[0], dict) else str(a)[:120]
            q = api.realness(p); pr = q.get('p_real')
            J[n] = dict(z=m['z'], near=near, ast=au, p_real=pr)
            print(f"{n:16s} z {m['z']:5.2f} real {pr:.2f} | {near} | AST {au}", flush=True)
        except Exception as e: print(n, 'ERR', repr(e)[:200], flush=True)
    json.dump(J, open(P, 'w'), indent=1); print('sec', round(time.time()-t0))
