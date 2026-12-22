import type { Vector3 } from 'three';
import type { Gfx } from '../render/gfx'; import type { Sky } from '../render/sky'; import type { Level } from '../world/level'; import type { Particles } from '../render/particles'; import type { Vfx } from '../render/vfx';
import type { Sound } from '../audio/sound'; import type { Player } from './player'; import type { Enemies } from './enemies'; import type { Run } from './run'; import type { Net } from '../net/net'; import type { Hud } from '../ui/hud'; import type { Spells } from './spells'; import type { Models } from './models'; import type { Remotes } from './remotes'; import type { Rivals } from './rival'; import type { Input } from '../core/input';
export type El = 'fire' | 'water' | 'earth' | 'air';
export const ELS: El[] = ['fire', 'water', 'earth', 'air'];
export const EL: Record<El, { name: string; c: string; c2: string; dark: string; tag: string }> = {
  fire: { name: 'Огонь', c: '#ff9a2e', c2: '#ff4a12', dark: '#7a2408', tag: 'Жги, взрывай, не останавливайся' },
  water: { name: 'Вода', c: '#46c8ff', c2: '#1b6fff', dark: '#0c3a78', tag: 'Морозь толпу, смывай, лечи своих' },
  earth: { name: 'Земля', c: '#7de08a', c2: '#2f9c5a', dark: '#1d4f33', tag: 'Бей тяжело, стой крепко' },
  air: { name: 'Воздух', c: '#b9a5ff', c2: '#6a4bff', dark: '#352a80', tag: 'Молнии, рывки, смерчи' },
};
/** Всё, во что можно попасть заклинанием */
export interface Target { id: number; kind: 'e' | 'p' | 'b'; c: Vector3; r: number; hh: number; mul: number; root: number; }
export interface HitOpt { el: El; dmg: number; k?: Vector3 | null; up?: number; burn?: number; chill?: number; freeze?: number; wet?: number; shock?: number; stun?: number; crit?: boolean; heavy?: boolean; dot?: boolean; mul?: number; }
export const G = {} as { gfx: Gfx; sky: Sky; level: Level; fx: Particles; vfx: Vfx; snd: Sound; input: Input; player: Player; enemies: Enemies; run: Run; net: Net; hud: Hud; spells: Spells; models: Models; remotes: Remotes; rivals: Rivals; scene3: () => import("three").Scene; time: number; rdt: number; playing: boolean; mode: 'coop' | 'pvp'; slow: number };
// отложенные дела в игровом времени
const q: { t: number; f: () => void }[] = [];
export function after(dt: number, f: () => void) { q.push({ t: G.time + dt, f }); }
export function runTimers() { for (let i = q.length - 1; i >= 0; i--) if (q[i]!.t <= G.time) { const f = q[i]!.f; q.splice(i, 1); f(); } }
export function clearTimers() { q.length = 0; }
