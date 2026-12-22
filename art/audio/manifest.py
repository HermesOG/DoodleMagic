import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.normpath(os.path.join(HERE, '../../apps/client/public/audio'))
def write():
    o = {'sfx': {}, 'music': {}}
    p = os.path.join(HERE, 'wav', 'sfx_meta.json')
    if os.path.exists(p):
        for k, v in json.load(open(p)).items(): o['sfx'][k] = {'file': k+'.mp3', 'gain': v['gain'], 'loop': v['loop'], 'loopStart': v['loopStart'], 'loopEnd': v['loopEnd']}
    for k in ('music_menu', 'music_battle_a', 'music_battle_b', 'music_boss', 'music_dawn'):
        p = os.path.join(HERE, 'wav', k+'.json')
        if not os.path.exists(p): continue
        for v in [json.load(open(p))]: o['music'][k] = {'file': k+'.mp3', 'gain': v['gain'], 'loop': v['loop'], 'loopStart': v['loopStart'], 'loopEnd': v['loopEnd'], 'bpm': v['bpm']}
    json.dump(o, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
if __name__ == '__main__': write()
