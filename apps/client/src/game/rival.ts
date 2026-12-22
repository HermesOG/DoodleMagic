import { Vector3 } from 'three';
import { angDiff, clamp, pick, rand, shuffle, UP, v3 } from '../core/math'; import { P } from '../render/particles';
import { EL, ELS, G, type El, type HitOpt, type Target } from './ctx'; import { meTarget, rouse, SPELLS, type Caster, type Slot } from './spells';
/** Сила соперника. err: промах прицела, lag: реакция, duty: как плотно стреляет, wit: как охотно колдует, dodge: шанс уйти рывком. */
export interface Skill { name: string; text: string; err: number; lag: number; dmg: number; duty: number; wit: number; dodge: number; turn: number; hp: number }
export const LEVELS: Skill[] = [
  { name: 'Ученик', text: 'Мажет и зевает', err: 0.085, lag: 0.6, dmg: 0.6, duty: 0.42, wit: 0.45, dodge: 0.12, turn: 4.5, hp: 90 },
  { name: 'Мастер', text: 'Уходит от ударов', err: 0.045, lag: 0.34, dmg: 0.8, duty: 0.6, wit: 0.85, dodge: 0.45, turn: 7, hp: 100 },
  { name: 'Легенда', text: 'Пощады не будет', err: 0.02, lag: 0.19, dmg: 1, duty: 0.8, wit: 1.4, dodge: 0.8, turn: 11, hp: 110 },
];
const NAMES = ['Улугбек', 'Фархад', 'Зухра', 'Симург', 'Рустам', 'Тахмина', 'Алпамыш', 'Гульнора', 'Искандер', 'Барчин', 'Шахзода', 'Темирхан'];
const PFX: Record<El, string> = { fire: 'f', water: 'w', earth: 'e', air: 'a' };
/** скорость обычного снаряда и любимая дистанция */
const WAY: Record<El, { sp: number; far: number; err: number; duty: number }> = { fire: { sp: 46, far: 13, err: 1, duty: 1 }, water: { sp: 78, far: 12, err: 1, duty: 0.95 }, earth: { sp: 42, far: 9, err: 0.85, duty: 1 }, air: { sp: 999, far: 15, err: 1.9, duty: 0.66 } };
/** до скольких побед дуэль: один, два, три соперника */ export const GOALS = [5, 8, 10]; export const BOT0 = 50; const H = 1.8, R = 0.4, SL: Slot[] = ['m', 'q', 'e', 'c', 'x'];
/** Маг, за которого думает компьютер. Тело двигается по тем же правилам, что и у игрока. */
export class Rival implements Caster {
  pos = v3(); vel = v3(); yaw = 0; pitch = 0; ground = false; inv = 0; shield = 0; alive = false; fov = 0; stormT = 0; hp: number; ult = 0; el: El; back = 0.1;
  private cd: Record<Slot, number> = { m: 0, q: 0, e: 0, c: 0, x: 0 }; private slow = 0; private burnS = 0; private burnT = 0; private lastBy = -1; private lastT = -99; private tgt = -1; private see = 0; private seeT = 0; private hid = 0; private side = 1; private sideT = 0; private jumpT = 1; private jumps = 0; private air = 0; private dashCd = 0; private dashT = 0; private dashV = v3(); private burst = 0; private rest = 0.6; private think = 1; private n1 = rand(9); private n2 = rand(9); private hand = 1; private sendT = 0; private flow = new Uint16Array(104 * 104); private flowT = -9; private wish = v3(); private safe = v3(); private dodgeT = -1; private dodgeD = v3(); private goal = v3(); private goalT = 0; private res = { ground: false, wall: null as Vector3 | null }; private f: Target[] = []; private fT = -1; private sunny = false; private sunWas = false;
  constructor(public id: number, public name: string, el: El, public k: Skill) { this.el = el; this.hp = k.hp; }
  // ---------- тело для заклинаний
  eye() { return v3(this.pos.x, this.pos.y + 1.62, this.pos.z); }
  dir(o = v3()) { const c = Math.cos(this.pitch); return o.set(-Math.sin(this.yaw) * c, Math.sin(this.pitch), -Math.cos(this.yaw) * c); }
  aim(max = 80) { const e = this.eye(), d = this.dir(); const w = G.level.cast(e, d, max); let k = w ? w.distance : max; for (const t of this.foes()) { const q = t.c.clone().sub(e).dot(d); if (q > 1 && q < k && e.clone().addScaledVector(d, q).distanceTo(t.c) < t.r + t.hh) k = q; } return e.addScaledVector(d, Math.max(1.5, k)); }
  /** пробуждённые заклинания */ wake = new Map<string, number>(); ids() { return SL.map((s) => PFX[this.el] + (s === 'm' ? '1' : s)); } rouse() { return rouse(this.ids(), this.wake); }
  heal(n: number) { if (this.alive) this.hp = Math.min(this.k.hp, this.hp + n); }
  gesture(n: string) { G.remotes.gesture(this.id, n === 'castR' || n === 'castL' ? 'm' : 'q'); }
  foes() { if (this.fT !== G.time) { this.fT = G.time; const l = (this.f = [] as Target[]); if (G.player.alive && !G.player.free) l.push(meTarget()); for (const r of G.remotes.list()) if (r.alive && r.id !== this.id) l.push({ id: r.id, root: r.id, kind: 'p', c: r.pos.clone().setY(r.pos.y + 0.95), r: 0.48, hh: 0.45, mul: 1 }); } return this.f; }
  strike(t: Target, o: HitOpt) { let d = o.dmg * 0.5; if (!o.dot && Math.random() < 0.08) d *= 1.8; d = Math.max(1, Math.round(d)); this.ult = Math.min(100, this.ult + d * 0.12); G.net.route(['p', t.root, this.id, d, o.k ? [o.k.x * 0.75, o.k.y * 0.75, o.k.z * 0.75].map((x) => Math.round(x * 100) / 100) : 0, (o.up ?? 0) * 0.75, o.burn ?? 0, (o.chill ?? 0) + (o.freeze ?? 0) * 3 + (o.stun ?? 0) * 2]); }
  // ---------- урон по мне
  struck(by: number, d: number, k: Vector3, up: number, burn: number, chill: number) {
    if (!this.alive || this.inv > 0) return; if (this.shield > 0) { const s = Math.min(this.shield, d); this.shield -= s; d -= s; } this.hp -= d; this.lastBy = by; this.lastT = G.time; if (by >= 0 && Math.random() < 0.5) this.tgt = by; this.vel.add(k); if (up) this.vel.y = Math.max(this.vel.y, up); if (up || k.lengthSq() > 9) this.ground = false; if (burn) this.burnS = Math.max(this.burnS, Math.min(burn, 3)); if (chill) this.slow = clamp(this.slow + chill * 0.12, 0, 0.65);
    if (this.hp <= 0) this.die(by); else if (this.dodgeT < 0 && Math.random() < this.k.dodge * 0.5) this.plan(null, rand(0.05, 0.2));
  }
  private die(by: number) { this.alive = false; this.back = 3; this.push(); G.run.frag(by, this.id); }
  /** видел, что в меня колдуют: увернуться, если успею */
  saw(by: number, slot: Slot, o: Vector3, d: Vector3) { if (!this.alive || by === this.id || this.dodgeT >= 0) return; const v = v3(this.pos.x - o.x, this.pos.y + 1 - o.y, this.pos.z - o.z), L = v.length(), k = v.dot(d); if (k < 0 || L > 34) return; const off = Math.sqrt(Math.max(0, L * L - k * k)); if (off > (slot === 'm' ? 1.2 : 3.4)) return; if (Math.random() < this.k.dodge * (slot === 'm' ? 0.07 : 0.95)) this.plan(d, this.k.lag * rand(0.5, 1)); }
  private plan(d: Vector3 | null, t: number) { this.dodgeT = t; const a = d ?? this.dir(); const s = Math.random() < 0.5 ? 1 : -1; this.dodgeD.set(-a.z * s, 0, a.x * s).normalize(); if (!this.floor(this.dodgeD, 4.5)) this.dodgeD.negate(); }
  // ---------- жизнь
  spawn() { const f = this.foes().map((t) => t.c); this.pos.copy(G.run.field(f)); this.pos.y += 0.05; this.safe.copy(this.pos); this.vel.set(0, 0, 0); this.hp = this.k.hp; this.shield = 0; this.alive = true; this.inv = 1.5; this.slow = this.burnS = 0; this.see = 0; this.tgt = -1; this.rest = rand(0.4, 1); this.dodgeT = -1; this.yaw = Math.atan2(this.pos.x, this.pos.z); G.vfx.sphere(this.pos.clone().setY(this.pos.y + 1), 0.3, 2.4, 0.5, EL[this.el].c, 1.8); this.push(); }
  private push() { const p = this.pos, r = (x: number) => Math.round(x * 100) / 100; G.remotes.state(this.id, [r(p.x), r(p.y), r(p.z), r(this.yaw), r(this.pitch), Math.round(this.hp), this.k.hp, this.alive ? 1 : 0, !this.ground ? 2 : Math.hypot(this.vel.x, this.vel.z) > 1 ? 1 : 0]); }
  private floor(d: Vector3, L: number) { const x = this.pos.x + d.x * L, z = this.pos.z + d.z * L; const y = G.level.floorY(x, this.pos.y + 1.4, z, 7); return y !== null; }
  update(dt: number) {
    if (!this.alive) { this.back -= dt; if (this.back <= 0 && G.run.phase === 'pvp') this.spawn(); return; }
    for (const s of SL) this.cd[s] = Math.max(0, this.cd[s] - dt); this.inv -= dt; this.stormT -= dt; this.dashCd -= dt; this.slow = Math.max(0, this.slow - dt * 0.35); this.ult = Math.min(100, this.ult + dt * 0.7); if (this.burnS > 0) { this.burnS -= dt; this.burnT -= dt; if (this.burnT <= 0) { this.burnT = 0.5; const i = this.inv; this.inv = 0; this.struck(this.lastBy, 3, v3(), 0, 0, 0); this.inv = i; if (!this.alive) return; } }
    const S = !!G.run.sun; if (S !== this.sunWas) { this.sunWas = S; this.sunny = S && Math.random() < 0.3 + this.k.dodge * 0.6; } const T = this.choose(dt); this.look(T, dt); this.walk(T, dt); this.body(dt); if (!this.alive) return; if (T) this.fight(T, dt);
    this.sendT -= dt; if (this.sendT <= 0) { this.sendT = 0.05; this.push(); }
  }
  private choose(dt: number) {
    const l = this.foes(); let T = l.find((t) => t.root === this.tgt); if (!T || Math.random() < dt * 0.35) { let b = 1e9; for (const t of l) { const d = t.c.distanceTo(this.pos) * (t.root === this.tgt ? 0.8 : 1) * (t.root === this.lastBy && G.time - this.lastT < 4 ? 0.7 : 1); if (d < b) { b = d; T = t; } } this.tgt = T?.root ?? -1; }
    this.seeT -= dt; if (T && this.seeT <= 0) { this.seeT = 0.1; const v = G.level.los(this.eye(), T.c); if (v) { this.see += 0.1; this.hid = 0; } else { this.hid += 0.1; if (this.hid > 0.35) this.see = 0; } } if (!T) this.see = 0; return T;
  }
  private velOf(t: Target) { return t.root === G.net.me ? G.player.vel : G.remotes.get(t.root)?.vel ?? v3(); }
  /** прицел: догоняет цель с упреждением и живой дрожью */
  private look(T: Target | undefined, dt: number) {
    this.n1 += dt * 1.7; this.n2 += dt * 2.3; let y = this.yaw, p = 0; if (T && this.hid < 1.2) { const e = this.eye(), w = WAY[this.el], V = this.velOf(T); const L = T.c.distanceTo(e), t = Math.min(0.9, L / w.sp) * clamp(1.15 - this.k.err * 6, 0.4, 1); const a = T.c.clone().addScaledVector(v3(V.x, V.y * 0.4, V.z), t); if (this.el === 'earth') a.y += 4.5 * (L / w.sp) * (L / w.sp); a.sub(e); const er = this.k.err * w.err * (1 + Math.min(1, Math.hypot(V.x, V.z) / 14)); y = Math.atan2(-a.x, -a.z) + (Math.sin(this.n1) + 0.6 * Math.sin(this.n1 * 2.7 + 1)) * er; p = Math.atan2(a.y, Math.hypot(a.x, a.z)) + (Math.sin(this.n2) + 0.5 * Math.sin(this.n2 * 2.1)) * er * 0.7; }
    else if (this.wish.lengthSq() > 0.1) y = Math.atan2(-this.wish.x, -this.wish.z);
    const m = this.k.turn * dt, d = angDiff(this.yaw, y); this.yaw += clamp(d * Math.min(1, 14 * dt), -m, m); this.pitch += clamp((p - this.pitch) * Math.min(1, 14 * dt), -m, m); this.pitch = clamp(this.pitch, -1.4, 1.4);
  }
  private walk(T: Target | undefined, dt: number) {
    const w = this.wish, S = G.run.sun; this.sideT -= dt; if (this.sideT <= 0) { this.sideT = rand(0.45, 1.5); this.side = Math.random() < 0.5 ? -1 : 1; } const onGround = this.ground;
    if (S && this.sunny) { if (G.time - this.flowT > 0.3) { this.flowT = G.time + rand(0.1); G.level.flow(S, this.flow); } const L = Math.hypot(S.x - this.pos.x, S.z - this.pos.z); if (L < 4) w.set(S.x - this.pos.x, 0, S.z - this.pos.z).normalize(); else G.level.dir(this.flow, this.pos.x, this.pos.z, w); }
    else if (T) { const dx = T.c.x - this.pos.x, dz = T.c.z - this.pos.z, L = Math.hypot(dx, dz) || 1; if (this.see > 0 || this.hid < 0.5) { const low = this.hp < this.k.hp * 0.35 ? 6 : 0, k = clamp((L - WAY[this.el].far - low) / 5, -1, 1); w.set((dx / L) * k - (dz / L) * this.side, 0, (dz / L) * k + (dx / L) * this.side).normalize(); } else { if (G.time - this.flowT > 0.3) { this.flowT = G.time + rand(0.1); G.level.flow(v3(T.c.x, T.c.y - 0.95, T.c.z), this.flow); } G.level.dir(this.flow, this.pos.x, this.pos.z, w); if (w.lengthSq() < 0.01) w.set(dx / L, 0, dz / L); } }
    else { this.goalT -= dt; if (this.goalT <= 0 || this.goal.distanceTo(this.pos) < 2) { this.goalT = 4; this.goal.copy(G.level.randomFree(0, 0, 4, 20)); } w.set(this.goal.x - this.pos.x, 0, this.goal.z - this.pos.z).normalize(); }
    // край площади: не шагать в пустоту
    if (onGround && !this.floor(w, 1.7)) { this.side = -this.side; this.sideT = rand(0.5, 1.2); w.set(-this.pos.x, 0, -this.pos.z).normalize(); }
    // рывок в сторону от удара
    if (this.dodgeT >= 0) { this.dodgeT -= dt; if (this.dodgeT < 0) { if (this.dashCd <= 0 && this.dashT <= 0) this.dash(this.dodgeD); else this.jump(); } }
    this.jumpT -= dt; if (this.jumpT <= 0) { this.jumpT = rand(0.7, 2.6) / (0.6 + this.k.wit * 0.5); this.jump(); }
  }
  private jump() { if (this.ground || this.air < 0.1) { this.vel.y = 9.2; this.jumps = 1; this.ground = false; G.snd.play('jump', { p: this.pos, g: 0.5 }); } else if (this.jumps < 2) { this.vel.y = 9.4; this.jumps++; const m = 8.4; this.vel.x += this.wish.x * m * 0.4; this.vel.z += this.wish.z * m * 0.4; G.vfx.ring(this.pos.clone(), 0.3, 1.8, 0.35, EL[this.el].c, 1.1); G.snd.play('jump2', { p: this.pos, g: 0.6 }); } }
  private dash(d: Vector3) { if (this.ground && !this.floor(d, 5)) d.set(-this.pos.x, 0, -this.pos.z).normalize(); this.dashV.copy(d).multiplyScalar(29); this.dashT = 0.17; this.dashCd = 1.55; this.inv = Math.max(this.inv, 0.26); G.snd.play('dash', { p: this.pos }); const c = EL[this.el]; G.fx.emit({ n: 18, p: this.pos.clone().setY(this.pos.y + 0.9), r: 0.5, c: c.c, c2: c.c2, k: 1.3, t: P.streak, v: d.clone().multiplyScalar(14), life: [0.15, 0.35], size: [0.07, 0.15], stretch: 0.1 }); }
  private body(dt: number) {
    const v = this.vel, w = this.wish, max = 8.2 * (this.stormT > 0 ? 1.3 : 1) * (1 - this.slow); this.air = this.ground ? 0 : this.air + dt; if (this.ground) this.jumps = 0;
    if (this.dashT > 0) { this.dashT -= dt; v.x = this.dashV.x; v.z = this.dashV.z; v.y = Math.max(v.y, 0); if (this.dashT <= 0) { v.x *= 0.42; v.z *= 0.42; } }
    else { const h = Math.hypot(v.x, v.z), fr = this.ground ? 11 : 0.6, drop = this.ground ? Math.max(h, 2) * fr * dt * (h <= max + 0.5 ? 0.35 : 1) : h > max ? h * fr * dt : 0, k = h > 0 ? Math.max(0, h - drop) / h : 0; v.x *= k; v.z *= k; const add = max - (v.x * w.x + v.z * w.z); if (add > 0) { const a = Math.min(add, (this.ground ? 80 : 30) * dt); v.x += w.x * a; v.z += w.z * a; } const h2 = Math.hypot(v.x, v.z); if (this.ground && h2 > max && h <= max + 0.1) { v.x *= max / h2; v.z *= max / h2; } }
    const n = Math.max(1, Math.ceil(dt / 0.012)), s = dt / n, was = this.ground; let g = false; for (let i = 0; i < n; i++) { v.y = Math.max(-42, v.y - 25 * s * (this.dashT > 0 ? 0.1 : 1)); this.pos.addScaledVector(v, s); G.level.resolve(this.pos, R, H, this.res); if (this.res.ground && v.y <= 0.5) { g = true; v.y = 0; } const q = this.res.wall; if (q) { const d = v.x * q.x + v.z * q.z; if (d < 0) { v.x -= q.x * d; v.z -= q.z * d; } } }
    if (!g && was && v.y <= 0 && this.dashT <= 0) { const y = G.level.floorY(this.pos.x, this.pos.y + 0.5, this.pos.z, 0.95); if (y !== null && this.pos.y - y < 0.42) { this.pos.y = y; g = true; v.y = 0; } } this.ground = g;
    if (g) { if (Math.abs(this.pos.x) < 26 && Math.abs(this.pos.z) < 26) this.safe.copy(this.pos); for (const p of G.level.padPts) if (Math.hypot(p.p.x - this.pos.x, p.p.z - this.pos.z) < 1.3 && Math.abs(this.pos.y - p.p.y) < 1) { v.copy(p.v); this.ground = false; this.jumps = 1; G.snd.play('pad', { p: this.pos }); } }
    // под ногами пусто: спасаться прыжком, рывком и заклинанием
    else if (v.y < -1 && this.pos.y < this.safe.y + 1 && G.level.floorY(this.pos.x, this.pos.y + 0.5, this.pos.z, 9) === null) { const d = this.safe.clone().sub(this.pos).setY(0).normalize(); w.copy(d); if (this.jumps < 2) this.jump(); else if (this.dashCd <= 0 && Math.random() < dt * 14 * this.k.dodge) this.dash(d); else if (this.cd.e <= 0 && (this.el === 'fire' || this.el === 'air') && Math.random() < dt * 12 * this.k.dodge) { this.yaw = Math.atan2(-d.x, -d.z); this.pitch = 0.5; this.cast('e'); } }
    if (this.pos.y < -16) { this.hp = 0; this.die(G.time - this.lastT < 6 ? this.lastBy : -1); }
  }
  // ---------- колдовство
  private fight(T: Target, dt: number) {
    const L = T.c.distanceTo(this.eye()), dy = T.c.y - 0.95 - this.pos.y, ok = this.see > this.k.lag, on = this.dir().dot(T.c.clone().sub(this.eye()).normalize()) > 0.955;
    if (this.burst > 0) { this.burst -= dt; if (ok && on && this.cd.m <= 0 && L < 42 && this.inv < 0.9) this.cast('m'); if (this.burst <= 0) this.rest = rand(0.35, 1.1) * (1.15 - this.k.duty * WAY[this.el].duty) * 1.6; } else { this.rest -= dt; if (this.rest <= 0) this.burst = rand(0.7, 2) * (0.5 + this.k.duty); }
    this.think -= dt * this.k.wit; if (this.think > 0 || !ok) return; this.think = rand(0.5, 1.3); const c = this.cd, flat = Math.abs(dy) < 2, low = this.hp < this.k.hp * 0.55, l: Slot[] = [];
    if (this.ult >= 100 && L < (this.el === 'earth' ? 13 : 28) && on) { this.ult = 0; this.cast('x'); return; }
    if (this.el === 'fire') { if (on && L > 5 && L < 30) l.push('q'); if (L < 7 && flat) l.push('c'); if (L > 12 && L < 24 || low && L < 7) l.push('e'); } else if (this.el === 'water') { if (L < 17 && flat && on) l.push('q'); if (low && this.ground) l.push('e'); if (L < 7 && flat) l.push('c'); } else if (this.el === 'earth') { if (L < 16 && flat && this.ground && on) l.push('q'); if (L < 15) l.push('e'); if (L < 12) l.push('c'); } else { if (L < 17 && flat && on) l.push('q'); if (L < 40) l.push('c'); if (L > 9 && L < 20 && on) l.push('e'); }
    const r = l.filter((s) => c[s] <= 0); if (r.length) { const s = pick(r); if (s === 'e' && low && this.el === 'fire') this.yaw += Math.PI; this.cast(s); }
  }
  private cast(s: Slot) {
    const id = PFX[this.el] + (s === 'm' ? '1' : s), S = SPELLS[id]!; this.cd[s] = S.cd * (s === 'm' ? 1 : 1.1); this.hand = -this.hand; const e = this.eye(), d = this.dir(), rt = d.clone().cross(UP).normalize(); const o = e.clone().addScaledVector(d, 0.55).addScaledVector(rt, 0.3 * this.hand).setY(e.y - 0.28); G.remotes.gesture(this.id, s);
    if (id === 'fe' || id === 'ae') { const k = d.clone().setY(0).normalize(); if (!this.floor(k, 9) && this.ground) return; } G.spells.castBy(this, this.id, id, o, d, this.aim(), this.k.dmg, this.wake.get(id) ?? 0); G.rivals.saw(this.id, s, e, d);
  }
}
/** Все боты комнаты. */
export class Rivals {
  list: Rival[] = [];
  /** собрать соперников: имена и стихии видны всем через список комнаты */
  make(n: number, lvl: number) { const k = LEVELS[lvl] ?? LEVELS[1]!, nm = shuffle([...NAMES]), el = shuffle([...ELS]); this.list = Array.from({ length: n }, (_, i) => new Rival(BOT0 + i, nm[i]!, el[i % 4]!, k)); return this.list.map((r) => ({ id: r.id, name: r.name, el: r.el, bot: true })); }
  start() { for (const r of this.list) { r.alive = false; r.ult = 0; r.back = 0.05; r.wake.clear(); } }
  get(id: number) { return this.list.find((r) => r.id === id); }
  saw(by: number, s: Slot, o: Vector3, d: Vector3) { for (const r of this.list) r.saw(by, s, o, d); }
  clear() { this.list = []; }
  update(dt: number) { if (G.net.host && G.mode === 'pvp') for (const r of this.list) r.update(dt); }
}
