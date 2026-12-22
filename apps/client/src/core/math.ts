import { Vector3 } from 'three';
export const TAU = Math.PI * 2;
export const clamp = (x: number, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
/** экспоненциальное приближение, не зависящее от частоты кадров */
export const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));
export const rand = (a = 1, b?: number) => (b === undefined ? Math.random() * a : a + Math.random() * (b - a));
export const srand = (a = 1) => (Math.random() * 2 - 1) * a;
export const pick = <T,>(a: readonly T[]): T => a[(Math.random() * a.length) | 0]!;
export const angDiff = (a: number, b: number) => { let d = (b - a) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; };
export function shuffle<T>(a: T[]) { for (let i = a.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [a[i], a[j]] = [a[j]!, a[i]!]; } return a; }
export function seeded(seed: number) { let s = seed >>> 0 || 1; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const v3 = (x = 0, y = 0, z = 0) => new Vector3(x, y, z);
export const UP = new Vector3(0, 1, 0);
export function randDir(out = new Vector3()) { const z = srand(1), a = rand(TAU), r = Math.sqrt(1 - z * z); return out.set(r * Math.cos(a), z, r * Math.sin(a)); }
/** ближайшее расстояние от точки до отрезка */
export function segDist(p: Vector3, a: Vector3, b: Vector3) { const abx = b.x - a.x, aby = b.y - a.y, abz = b.z - a.z; const l = abx * abx + aby * aby + abz * abz || 1e-9; const t = clamp(((p.x - a.x) * abx + (p.y - a.y) * aby + (p.z - a.z) * abz) / l); return Math.hypot(p.x - a.x - abx * t, p.y - a.y - aby * t, p.z - a.z - abz * t); }
