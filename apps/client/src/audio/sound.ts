import { Vector3, type Camera } from 'three';
import { clamp, damp, rand } from '../core/math';
declare const __V__: string;
interface Def { file: string; gain?: number; loop?: boolean; loopStart?: number; loopEnd?: number; bpm?: number }
interface Loop { src: AudioBufferSourceNode; g: GainNode; stop: (t?: number) => void }
/** Звук: эффекты с положением в мире и музыка слоями. */
export class Sound {
  ctx: AudioContext | null = null; private man: { sfx: Record<string, Def>; music: Record<string, Def> } | null = null; private raw = new Map<string, ArrayBuffer>(); private buf = new Map<string, AudioBuffer>(); private master!: GainNode; private sfxG!: GainNode; private musG!: GainNode; private comp!: DynamicsCompressorNode; private last = new Map<string, number>(); private voices = 0;
  vol = { master: 0.8, music: 0.6, sfx: 0.9 }; private mus = new Map<string, Loop>(); private want: Record<string, number> = {}; private lvl: Record<string, number> = {}; private lp!: BiquadFilterNode; private duck = 1;
  async preload() { try { this.man = await (await fetch('/audio/manifest.json?v=' + __V__)).json(); const all = [...Object.entries(this.man!.sfx), ...Object.entries(this.man!.music)]; await Promise.all(all.map(async ([k, d]) => { try { const r = await fetch('/audio/' + d.file + '?v=' + __V__); if (r.ok) this.raw.set(k, await r.arrayBuffer()); } catch { /* файла нет — тишина */ } })); if (this.ctx) await this.decode(); } catch { /* звук необязателен */ } }
  /** вызывать из клика */
  start() {
    if (this.ctx) { void this.ctx.resume(); return; } const c = (this.ctx = new AudioContext({ latencyHint: 'interactive' })); this.master = c.createGain(); this.sfxG = c.createGain(); this.musG = c.createGain(); this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 20000; this.comp = c.createDynamicsCompressor(); this.comp.threshold.value = -14; this.comp.ratio.value = 5; this.comp.attack.value = 0.003; this.comp.release.value = 0.2; this.sfxG.connect(this.lp); this.musG.connect(this.lp); this.lp.connect(this.master); this.master.connect(this.comp); this.comp.connect(c.destination); this.apply(); void this.decode();
  }
  apply() { if (!this.ctx) return; const t = this.ctx.currentTime; this.master.gain.setTargetAtTime(this.vol.master, t, 0.05); this.sfxG.gain.setTargetAtTime(this.vol.sfx, t, 0.05); this.musG.gain.setTargetAtTime(this.vol.music * 0.85, t, 0.05); }
  private async decode() { for (const [k, a] of [...this.raw]) { this.raw.delete(k); try { this.buf.set(k, await this.ctx!.decodeAudioData(a)); } catch { /* пропуск */ } } }
  private L = new Vector3(); private R = new Vector3(1, 0, 0);
  listener(cam: Camera) { this.L.copy(cam.position); this.R.set(1, 0, 0).applyQuaternion(cam.quaternion); }
  play(name: string | string[], o: { p?: Vector3; g?: number; rate?: number; vary?: number; gap?: number; far?: number } = {}) {
    const n = typeof name === 'string' ? name : name[(Math.random() * name.length) | 0]!; const c = this.ctx, b = this.buf.get(n); if (!c || !b || c.state !== 'running') return; const now = c.currentTime; if (now - (this.last.get(n) ?? -9) < (o.gap ?? 0.03) || this.voices > 42) return; this.last.set(n, now);
    let g = (this.man?.sfx[n]?.gain ?? 1) * (o.g ?? 1), pan = 0, cut = 20000; if (o.p) { const d = this.L.distanceTo(o.p); const f = o.far ?? 60; if (d > f * 1.6) return; g *= 1 / (1 + Math.pow(d / (f * 0.22), 1.6)); const v = o.p.clone().sub(this.L).normalize(); pan = clamp(v.dot(this.R) * 0.75, -1, 1) * clamp(d / 3); cut = 18000 / (1 + d * 0.05); } if (g < 0.004) return;
    const s = c.createBufferSource(); s.buffer = b; const vr = o.vary ?? 0.06; s.playbackRate.value = (o.rate ?? 1) * (1 + rand(-vr, vr)); const gn = c.createGain(); gn.gain.value = g; let out: AudioNode = gn; s.connect(gn); if (cut < 15000) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = cut; out.connect(f); out = f; } if (pan) { const p = c.createStereoPanner(); p.pan.value = pan; out.connect(p); out = p; } out.connect(this.sfxG); s.start(); this.voices++; s.onended = () => { this.voices--; };
  }
  private mk(n: string, d: Def | undefined, to: AudioNode, g0: number): Loop | null { const c = this.ctx, b = this.buf.get(n); if (!c || !b) return null; const s = c.createBufferSource(); s.buffer = b; const g = c.createGain(); g.gain.value = g0; s.connect(g); g.connect(to); const a = d?.loopStart ?? 0; if (d?.loop !== false) { s.loop = true; s.loopStart = a; s.loopEnd = d?.loopEnd || b.duration; } s.start(0, a); return { src: s, g, stop: (t = 0.3) => { g.gain.setTargetAtTime(0, c.currentTime, t / 3); s.stop(c.currentTime + t + 0.1); } }; }
  loop(n: string, gain = 1, rate = 1): { set: (g: number) => void; stop: () => void } { const d = this.man?.sfx[n]; const l = this.mk(n, d, this.sfxG, 0); if (!l) return { set: () => {}, stop: () => {} }; l.src.playbackRate.value = rate; const base = (d?.gain ?? 1) * gain; l.g.gain.setTargetAtTime(base, this.ctx!.currentTime, 0.08); return { set: (g) => l.g.gain.setTargetAtTime(base * g, this.ctx!.currentTime, 0.08), stop: () => l.stop(0.35) }; }
  /** целевые громкости дорожек: остальное затихает */
  music(w: Record<string, number>) { this.want = w; }
  muffle(k: number) { if (this.ctx) this.lp.frequency.setTargetAtTime(20000 * Math.pow(1 - clamp(k) * 0.96, 2) + 300, this.ctx.currentTime, 0.1); }
  private wind = false;
  update(dt: number) {
    if (!this.ctx || !this.man) return; if (!this.wind && this.buf.has('wind_loop')) { this.wind = true; this.loop('wind_loop', 0.55); } const names = new Set([...Object.keys(this.want), ...this.mus.keys()]);
    if (this.want['music_battle_a'] !== undefined && !this.mus.has('music_battle_a') && this.buf.has('music_battle_a') && this.buf.has('music_battle_b')) { for (const n of ['music_battle_a', 'music_battle_b']) { this.mus.get(n)?.stop(0.1); const l = this.mk(n, this.man.music[n], this.musG, 0); if (l) { this.mus.set(n, l); this.lvl[n] = 0; } } }
    for (const n of names) { const w = this.want[n] ?? 0; let l = this.mus.get(n); if (!l && w > 0 && !n.startsWith('music_battle')) { l = this.mk(n, this.man.music[n], this.musG, 0) ?? undefined; if (l) { this.mus.set(n, l); this.lvl[n] = 0; } } if (!l) continue; const v = (this.lvl[n] = damp(this.lvl[n] ?? 0, w, w > (this.lvl[n] ?? 0) ? 1.6 : 0.9, dt)); l.g.gain.value = v * (this.man.music[n]?.gain ?? 1); if (w === 0 && v < 0.01 && !(n === 'music_battle_b' && (this.want['music_battle_a'] ?? 0) > 0)) { l.stop(0.1); this.mus.delete(n); } }
  }
}
