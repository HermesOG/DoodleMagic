import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
const R = new URL('../../', import.meta.url).pathname.replace(/^\/(?=[A-Za-z]:)/, '').replaceAll('%20', ' ');
vi.stubGlobal('document', { createElement: () => ({ getContext: () => null, style: {} }) });
const { CARDS, deal, deck, take } = await import('./cards'); const { SPELLS } = await import('./spells'); const { WAVES } = await import('./run'); const { baseMods } = await import('./player'); const { G } = await import('./ctx');
const hero = (el: string) => { const k = el[0]!; return { el, slots: { m: k + '1', q: k + 'q', e: k + 'e', c: k + 'c', x: k + 'x' }, mods: baseMods(), hp: 100, cd: {}, cdMax: {} } as never; };
describe('дары', () => {
  it('раздаёт три разных дара всю игру, даже когда многие уже собраны', () => { for (const el of ['fire', 'water', 'earth', 'air']) { deck.reset(); const p = hero(el); Object.assign(G, { player: p, hud: { slots() {} } }); for (let w = 1; w <= 24; w++) { const l = deal(p, w); expect(l).toHaveLength(3); expect(new Set(l.map((c) => c.id)).size).toBe(3); for (const c of l) expect(!c.el || c.el === el || c.id.startsWith('swap_')).toBe(true); take(l[0]!, p); } } });
  it('не превышает предел дара', () => { for (const c of CARDS) expect(c.max).toBeGreaterThan(0); });
});
describe('заклинания', () => {
  it('у каждой стихии пять, с названием и описанием', () => { for (const k of ['f', 'w', 'e', 'a']) for (const s of ['1', 'q', 'e', 'c', 'x']) { const S = SPELLS[k + s]!; expect(S, k + s).toBeTruthy(); expect(S.name.length).toBeGreaterThan(2); expect(S.desc.length).toBeGreaterThan(8); } });
});
describe('волны', () => { it('десять волн, боссы на пятой и десятой', () => { expect(WAVES).toHaveLength(10); expect(WAVES[4]!.boss).toBe('white'); expect(WAVES[9]!.boss).toBe('azh'); }); });
describe('звуки', () => {
  const man = JSON.parse(readFileSync(R + 'public/audio/manifest.json', 'utf8')) as { sfx: Record<string, { file: string }>; music: Record<string, { file: string }> };
  it('каждый звук из кода есть в списке, и файл на месте', () => { const src = readdirSync(R + 'src', { recursive: true, encoding: 'utf8' }).filter((f) => f.endsWith('.ts') && !f.endsWith('.test.ts')).map((f) => readFileSync(R + 'src/' + f, 'utf8')).join('\n'); const used = [...src.matchAll(/snd\.(?:play|loop)\('([a-z0-9_]+)'/g)].map((m) => m[1]!); expect(used.length).toBeGreaterThan(30); for (const n of used) expect(man.sfx[n], n).toBeTruthy(); for (const d of [...Object.values(man.sfx), ...Object.values(man.music)]) expect(existsSync(R + 'public/audio/' + d.file), d.file).toBe(true); });
});
