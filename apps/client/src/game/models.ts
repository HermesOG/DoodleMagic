import { AnimationClip, AnimationMixer, Color, Group, LoopOnce, Mesh, MeshStandardMaterial, Object3D, SkinnedMesh, type AnimationAction, type IUniform } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js'; import { loadGlb } from '../core/glb';
import { clone as skClone } from 'three/addons/utils/SkeletonUtils.js';
import { patch } from '../render/uniforms';
export const MODELS = ['ghoul', 'djinn', 'div', 'azhdaha_head', 'azhdaha_seg', 'azhdaha_tail', 'mage', 'hands', 'scorpion'] as const;
export type ModelId = (typeof MODELS)[number];
export interface Skin { [mat: string]: { color?: string; emissive?: string; ei?: number; rough?: number; metal?: number } }
const RED = '#ff1230';
const BASE: Skin = { body: { color: '#2a2530', rough: 0.55 }, glow: { color: '#180006', emissive: RED, ei: 4.5 }, trim: { color: '#d8a044', metal: 0.8, rough: 0.35 }, horn: { color: '#5a4a44', rough: 0.45 }, scale: { color: '#2b2a3c', rough: 0.38, metal: 0.25 }, belly: { color: '#6e5a56', rough: 0.5 }, fin: { color: '#5c1730', rough: 0.5 }, smoke: { color: '#241d33', rough: 0.9 }, cloth: { color: '#6d2a30', rough: 0.85 } };
export interface Actor { root: Group; mixer: AnimationMixer; acts: Record<string, AnimationAction>; dis: IUniform<number>; flash: IUniform<number>; frost: IUniform<number>; mats: MeshStandardMaterial[]; bones: Record<string, Object3D>; cur: string; play(n: string, o?: { fade?: number; once?: boolean; rate?: number }): void; glow(k: number): void; /** вернуть видеокарте память скелетов; материалы не трогаем, чтобы шейдеры не собирались заново */ free(): void; }
/** Загрузка моделей; если файла нет — простая замена, игра не ломается. */
export class Models {
  private g = new Map<string, GLTF>(); async load(onP: (k: number) => void) { let n = 0; await Promise.all(MODELS.map(async (m) => { try { this.g.set(m, await loadGlb(m)); } catch { console.info('нет модели', m); } onP(++n / MODELS.length); })); }
  has(m: ModelId) { return this.g.has(m); }
  make(id: ModelId, skin: Skin = {}, o: { rim?: number; shadow?: boolean } = {}): Actor {
    const g = this.g.get(id); const root = new Group(); const mats: MeshStandardMaterial[] = [], bones: Record<string, Object3D> = {}; const dis = { value: 0 }, flash = { value: 0 }, frost = { value: 0 }; let clips: AnimationClip[] = []; const cache = new Map<string, MeshStandardMaterial>();
    if (g) { const s = skClone(g.scene); clips = g.animations; s.traverse((c) => { bones[c.name] = c; if (!(c instanceof Mesh)) return; c.castShadow = o.shadow !== false; c.receiveShadow = true; c.frustumCulled = false; const conv = (m0: MeshStandardMaterial) => { const nm = m0.name.replace(/\.\d+$/, ''); let m = cache.get(nm); if (m) return m; m = m0.clone(); const d = { ...BASE[nm], ...skin[nm] }; if (d.color) m.color.set(d.color); if (d.emissive) { m.emissive = new Color(d.emissive); m.emissiveIntensity = d.ei ?? 1; } if (d.rough !== undefined) m.roughness = d.rough; if (d.metal !== undefined) m.metalness = d.metal; m.userData['ei'] = m.emissiveIntensity; m.name = nm; patch(m, { dissolve: dis, flash, frost, rim: o.rim ?? 1.5 }); cache.set(nm, m); mats.push(m); return m; }; c.material = Array.isArray(c.material) ? c.material.map((m) => conv(m as MeshStandardMaterial)) : conv(c.material as MeshStandardMaterial); void SkinnedMesh; }); root.add(s); }
    const mixer = new AnimationMixer(root), acts: Record<string, AnimationAction> = {}; for (const c of clips) acts[c.name] = mixer.clipAction(c);
    const a: Actor = { root, mixer, acts, dis, flash, frost, mats, bones, cur: '', play(n, q = {}) { const x = acts[n]; if (!x) return; if (a.cur === n && !q.once) { x.timeScale = q.rate ?? 1; return; } const p = acts[a.cur]; const f = q.fade ?? 0.14; x.reset(); x.timeScale = q.rate ?? 1; if (q.once) { x.setLoop(LoopOnce, 1); x.clampWhenFinished = true; } x.enabled = true; x.setEffectiveWeight(1); x.fadeIn(f); x.play(); if (p && p !== x) p.fadeOut(f); a.cur = n; }, glow(k) { for (const m of mats) if (m.emissiveIntensity || m.userData['ei']) m.emissiveIntensity = (m.userData['ei'] as number) * k; }, free() { mixer.stopAllAction(); root.traverse((c) => { if (c instanceof SkinnedMesh) c.skeleton.dispose(); }); } };
    return a;
  }
}
