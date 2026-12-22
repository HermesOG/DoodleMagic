import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat } from 'three';
import { seeded } from '../core/math';
/** Бесшовный шум: R — крупный fbm, G — мелкий fbm, B — «ячейки», A — белый. */
export function makeNoise(n = 256) {
  const layer = (seed: number, f0: number, oct: number) => {
    const out = new Float32Array(n * n); let amp = 1, tot = 0, f = f0;
    for (let o = 0; o < oct; o++, f *= 2, amp *= 0.52) {
      const r = seeded(seed + o * 91), g = Float32Array.from({ length: f * f }, r); tot += amp;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const u = (x / n) * f, v = (y / n) * f, i = u | 0, j = v | 0; let a = u - i, b = v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b);
        const i1 = (i + 1) % f, j1 = (j + 1) % f; out[y * n + x]! += amp * ((g[j * f + i]! * (1 - a) + g[j * f + i1]! * a) * (1 - b) + (g[j1 * f + i]! * (1 - a) + g[j1 * f + i1]! * a) * b);
      }
    }
    let lo = 1e9, hi = -1e9; for (const v of out) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    return out.map((v) => (v - lo) / (hi - lo));
  };
  const A = layer(3, 4, 6), B = layer(17, 12, 4), d = new Uint8Array(n * n * 4), r = seeded(5);
  const pts = Array.from({ length: 48 }, () => [r(), r()] as const);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let m = 9; const u = x / n, v = y / n;
    for (const [px, py] of pts) { let dx = Math.abs(px - u), dy = Math.abs(py - v); dx = Math.min(dx, 1 - dx); dy = Math.min(dy, 1 - dy); m = Math.min(m, dx * dx + dy * dy); }
    const i = y * n + x; d[i * 4] = A[i]! * 255; d[i * 4 + 1] = B[i]! * 255; d[i * 4 + 2] = Math.min(255, Math.sqrt(m) * 7 * 255); d[i * 4 + 3] = r() * 255;
  }
  const t = new DataTexture(d, n, n, RGBAFormat); t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
