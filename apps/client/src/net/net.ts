import { Peer, type DataConnection } from 'peerjs';
import { Vector3 } from 'three';
import { G, type El, type HitOpt } from '../game/ctx'; import type { Cast } from '../game/spells'; import type { Atk } from '../game/enemies';
import { clamp, rand, srand, v3 } from '../core/math'; import { SPELLS } from '../game/spells';
type Msg = [string, ...unknown[]];
const PRE = 'azhdaha-1-', ABC = 'ABCDEFGHKLMNPRSTUVXYZ23456789'; const r2 = (x: number) => Math.round(x * 100) / 100; const a3 = (v: Vector3) => [r2(v.x), r2(v.y), r2(v.z)]; const V = (a: unknown) => new Vector3(...(a as [number, number, number]));
export interface Mate { id: number; name: string; el: El }
/** Комната по ссылке: хозяин ведёт врагов, остальные подключаются к нему напрямую. */
export class Net {
  me = 0; host = true; code = ''; mates: Mate[] = []; name = 'Маг'; private peer: Peer | null = null; private cons = new Map<number, DataConnection>(); private up: DataConnection | null = null; private nid = 1; private tm = 0; private te = 0; mode: 'coop' | 'pvp' = 'coop'; onRoom: () => void = () => {}; onFail: (why: string) => void = () => {}; ping = 0;
  get online() { return !!this.code; }
  // ---------- вход
  create(): Promise<string> { this.close(); return new Promise((ok, no) => { let tries = 0; const go = () => { const code = Array.from({ length: 4 }, () => ABC[(Math.random() * ABC.length) | 0]).join(''); const p = (this.peer = new Peer(PRE + code)); p.on('open', () => { this.code = code; this.host = true; this.me = 0; this.mates = [{ id: 0, name: this.name, el: G.player.el }]; this.onRoom(); ok(code); }); p.on('error', (e) => { if (e.type === 'unavailable-id' && tries++ < 4) { p.destroy(); go(); } else if (!this.code) no(new Error(this.why(e.type))); }); p.on('connection', (c) => this.accept(c)); p.on('disconnected', () => { if (this.peer === p && !p.destroyed) setTimeout(() => { if (!p.destroyed) p.reconnect(); }, 1500); }); }; go(); }); }
  private why(t: string) { return t === 'peer-unavailable' ? 'Комнаты с таким кодом нет. Попроси друга прислать новую ссылку.' : t === 'browser-incompatible' ? 'Этот браузер не умеет соединяться напрямую. Открой в Chrome.' : 'Не получилось связаться. Проверь интернет и попробуй ещё раз.'; }
  join(code: string): Promise<void> { this.close(); return new Promise((ok, no) => { const p = (this.peer = new Peer()); let done = false; const fail = (w: string) => { if (!done) { done = true; this.close(); no(new Error(w)); } }; const to = setTimeout(() => fail('Друг не отвечает. Пусть проверит, что комната открыта.'), 16000); p.on('error', (e) => fail(this.why(e.type))); p.on('open', () => { const c = (this.up = p.connect(PRE + code.toUpperCase(), { reliable: true, serialization: 'json' })); c.on('open', () => c.send(['hi', this.name, G.player.el])); c.on('data', (d) => { const m = d as Msg; if (m[0] === 'wel') { clearTimeout(to); done = true; this.host = false; this.code = code.toUpperCase(); this.me = m[1] as number; ok(); } this.fromHost(m); }); c.on('close', () => { if (this.code) { this.close(); this.onFail('Хозяин комнаты вышел. Можно собрать новую.'); } }); }); }); }
  private accept(c: DataConnection) { let id = -1; c.on('data', (d) => { const m = d as Msg; if (m[0] === 'hi') { if (this.mates.length >= 6) { c.close(); return; } id = this.nid++; this.cons.set(id, c); this.mates.push({ id, name: String(m[1]).slice(0, 14) || 'Маг', el: this.el(m[2]) }); c.send(['wel', id, this.mates, this.mode, G.playing && ['wave', 'break', 'pvp'].includes(G.run.phase) ? [G.run.wave, G.run.phase, G.run.dawn] : 0]); this.roster(); } else if (id >= 0) this.fromMate(id, m); }); const bye = () => { if (id < 0) return; this.cons.delete(id); this.mates = this.mates.filter((x) => x.id !== id); G.remotes.drop(id); id = -1; this.roster(); }; c.on('close', bye); c.on('error', bye); }
  private el(x: unknown): El { return x === 'water' || x === 'earth' || x === 'air' ? x : 'fire'; }
  private roster() { this.all(['pl', this.mates, this.mode]); this.sync(); }
  private sync() { for (const m of this.mates) if (m.id !== this.me) G.remotes.ensure(m); this.onRoom(); }
  setEl(el: El) { const m = this.mates.find((x) => x.id === this.me); if (m) m.el = el; if (!this.online) return; if (this.host) this.roster(); else this.up?.send(['el', el]); }
  setMode(m: 'coop' | 'pvp') { this.mode = m; if (this.online && this.host) this.roster(); }
  close() { this.code = ''; for (const c of this.cons.values()) c.close(); this.cons.clear(); this.up?.close(); this.up = null; this.peer?.destroy(); this.peer = null; this.me = 0; this.host = true; this.nid = 1; this.mates = []; G.remotes?.clear(); }
  nameOf(id: number) { return id < 0 ? 'Бездна' : this.mates.find((m) => m.id === id)?.name ?? (id === this.me ? this.name : 'Маг'); }
  // ---------- отправка
  private all(m: Msg, but = -1) { for (const [id, c] of this.cons) if (id !== but && c.open) c.send(m); }
  toHost(m: Msg) { if (this.up?.open) this.up.send(m); }
  private spread(m: Msg) { if (!this.online) return; if (this.host) this.all(m); else this.toHost(m); }
  atk(a: Atk) { if (this.host) this.all(['a', a]); }
  run(e: unknown[]) { this.spread(['r', e]); }
  start() { this.all(['go', this.mode]); }
  cast(c: Cast) { if (this.online && c.id !== 'a1') this.spread(['c', this.me, c.id, a3(c.o), a3(c.e), a3(c.d), a3(c.p), r2(c.a), c.n]); }
  fx(k: string, p: Vector3, r: number, a?: Vector3) { if (this.online) this.spread(['x', this.me, k, a3(p), r2(r), a ? a3(a) : 0]); }
  died(by: number) { if (G.mode === 'pvp') { if (this.host) G.run.frag(by, this.me); else this.toHost(['fr', by]); } }
  pvpHit(to: number, o: HitOpt) { const m = G.player.mods; let d = o.dmg * 0.5; const crit = !o.dot && Math.random() < m.crit; if (crit) d *= m.critMul; d = Math.max(1, Math.round(d)); const r = G.remotes.get(to); if (!r) return; G.vfx.number(r.pos.clone().add(v3(srand(0.4), rand(1.6, 2.1), srand(0.4))), d + (crit ? '!' : ''), crit ? '#ffe27a' : '#fff4e0', crit ? 1.3 : 1); G.hud.hit(crit, false); G.snd.play(crit ? 'crit' : 'hit', { g: 0.6, gap: 0.04 }); r.flash = 0.8; G.player.gainUlt(d * 0.12); if (m.vamp) G.player.heal(d * m.vamp, true); const k = o.k ? a3(o.k.clone().multiplyScalar(m.knock * 0.75)) : 0; const msg: Msg = ['p', to, this.me, d, k, (o.up ?? 0) * 0.75, o.burn ?? 0, (o.chill ?? 0) + (o.freeze ?? 0) * 3 + (o.stun ?? 0) * 2]; if (this.host) this.cons.get(to)?.send(msg); else this.toHost(msg); }
  private struck(m: Msg) { const [, , by, d, k, up, burn, chill] = m as [string, number, number, number, number[] | 0, number, number, number]; const r = G.remotes.get(by); const kv = k ? V(k) : v3(); if (up) kv.y = Math.max(kv.y, up); const p = G.player; p.lastBy = by; p.lastByT = G.time; p.hurt(d, r?.pos ?? null, { k: kv, by }); if (burn) p.burnS = Math.max(p.burnS, Math.min(burn, 3)); if (chill) p.slow = clamp(p.slow + chill * 0.12, 0, 0.65); }
  // ---------- приём
  private fromMate(id: number, m: Msg) {
    const t = m[0]; if (t === 'me') G.remotes.state(id, m.slice(1) as number[]); else if (t === 'h') G.enemies.take(m.slice(1), id); else if (t === 'c' || t === 'x') { m[1] = id; this.all(m, id); this.show(m); } else if (t === 'p') { m[2] = id; if (m[1] === 0) this.struck(m); else this.cons.get(m[1] as number)?.send(m); } else if (t === 'fr') G.run.frag(m[1] as number, id); else if (t === 'el') { const x = this.mates.find((q) => q.id === id); if (x) x.el = this.el(m[1]); this.roster(); } else if (t === 'r') { const e = m[1] as unknown[]; if (e[0] === 'picked') { G.run.on(['picked', id]); this.all(['r', ['picked', id]], id); } }
  }
  private fromHost(m: Msg) {
    const t = m[0]; if (t === 'wel') { this.mates = m[2] as Mate[]; this.mode = m[3] as 'coop'; this.sync(); const g = m[4] as [number, string, number] | 0; if (g) setTimeout(() => { this.onGo(this.mode); if (g[0] > 0 && g[1] === 'wave') { G.run.wave = g[0]; G.run.phase = 'wave'; } }, 50); }
    else if (t === 'pl') { this.mates = m[1] as Mate[]; this.mode = m[2] as 'coop'; const s = new Set(this.mates.map((x) => x.id)); for (const r of G.remotes.list()) if (!s.has(r.id)) G.remotes.drop(r.id); this.sync(); } else if (t === 'go') this.onGo(m[1] as 'coop'); else if (!G.playing && t !== 'r') return; else if (t === 'ps') { for (const s of m[1] as number[][]) if (s[0] !== this.me) G.remotes.state(s[0]!, s.slice(1)); } else if (t === 'es') G.enemies.apply(m[1] as number[][]); else if (t === 'a') G.enemies.onAtk(m[1] as Atk); else if (t === 'r') { if (G.playing || (m[1] as unknown[])[0] === 'endless') G.run.on(m[1] as unknown[]); } else if (t === 'c' || t === 'x') this.show(m); else if (t === 'p') this.struck(m);
  }
  onGo: (m: 'coop' | 'pvp') => void = () => {};
  private show(m: Msg) { if (!G.playing) return; const id = m[1] as number; if (m[0] === 'c') { const S = SPELLS[m[2] as string]; if (!S) return; G.remotes.gesture(id, S.slot); G.spells.remote({ id: m[2] as string, el: S.el, own: false, pid: id, o: V(m[3]), e: V(m[4]), d: V(m[5]), p: V(m[6]), a: m[7] as number, n: m[8] as number, m: 0 }); } else { if (m[2] === 'zap') G.remotes.gesture(id, 'm'); G.spells.fx(m[2] as string, V(m[3]), m[4] as number, m[5] ? V(m[5]) : undefined); } }
  update(dt: number) {
    if (!this.online || !G.playing) return; this.tm -= dt; this.te -= dt; if (this.tm <= 0) { this.tm = 0.05; const p = G.player; const s = [...a3(p.pos), r2(p.yaw), r2(p.pitch), Math.round(p.hp), p.mods.hp, p.alive ? 1 : 0, !p.ground ? 2 : Math.hypot(p.vel.x, p.vel.z) > 1 ? 1 : 0]; if (this.host) this.all(['ps', [[0, ...s], ...G.remotes.list().map((r) => r.raw)]]); else this.toHost(['me', ...s]); } if (this.host && this.te <= 0 && G.mode === 'coop' && this.cons.size) { this.te = 0.066; this.all(['es', G.enemies.snap()]); }
  }
}
