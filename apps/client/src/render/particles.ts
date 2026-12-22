import { AdditiveBlending, BufferAttribute, CanvasTexture, Color, CustomBlending, DynamicDrawUsage, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, NormalBlending, OneFactor, OneMinusSrcAlphaFactor, Scene, ShaderMaterial, Vector3 } from 'three';
import { FOG_GLSL, U } from './uniforms';
import { rand, seeded, srand, TAU } from '../core/math';
void AdditiveBlending; void NormalBlending;
/** Клетки атласа частиц 4×4 */
export const P = { glow: 0, spark: 1, smoke: 2, smoke2: 3, star: 4, ring: 5, flame: 6, flame2: 7, flake: 8, chip: 9, drop: 10, bolt: 11, rune: 12, streak: 13, bubble: 14, leaf: 15 } as const;
function atlas() {
  const S = 128, c = document.createElement('canvas'); c.width = c.height = S * 4; const x = c.getContext('2d')!; const r = seeded(9);
  const cell = (i: number, f: () => void) => { x.save(); x.beginPath(); x.rect((i % 4) * S, ((i / 4) | 0) * S, S, S); x.clip(); x.translate((i % 4) * S + S / 2, ((i / 4) | 0) * S + S / 2); f(); x.restore(); };
  const rad = (R: number, st: [number, number][], X = 0, Y = 0) => { const g = x.createRadialGradient(X, Y, 0, X, Y, R); for (const [o, a] of st) g.addColorStop(o, `rgba(255,255,255,${a})`); x.fillStyle = g; x.beginPath(); x.arc(X, Y, R, 0, TAU); x.fill(); };
  cell(0, () => rad(62, [[0, 1], [0.18, 0.75], [0.45, 0.22], [1, 0]]));
  cell(1, () => { x.scale(1, 0.22); rad(60, [[0, 1], [0.3, 0.8], [1, 0]]); });
  const smoke = (n: number) => { for (let i = 0; i < n; i++) { const a = r() * TAU, d = r() * 30, R = 14 + r() * 22; rad(R, [[0, 0.24], [0.6, 0.13], [1, 0]], Math.cos(a) * d, Math.sin(a) * d); } };
  cell(2, () => smoke(34)); cell(3, () => smoke(22));
  cell(4, () => { rad(20, [[0, 1], [1, 0]]); for (const a of [0, Math.PI / 2]) { x.save(); x.rotate(a); x.scale(1, 0.07); rad(62, [[0, 1], [1, 0]]); x.restore(); } });
  cell(5, () => { const g = x.createRadialGradient(0, 0, 38, 0, 0, 62); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.7, 'rgba(255,255,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(-64, -64, 128, 128); });
  const flame = (k: number) => { for (let i = 0; i < 26; i++) { const t = i / 26, w = 30 * Math.sin(Math.PI * Math.min(1, t * 1.15 + 0.12)) * (1 - t * 0.55); rad(10 + w * 0.6, [[0, 0.3], [0.7, 0.12], [1, 0]], Math.sin(t * 5 + k) * 9 * t + (r() - 0.5) * w, 44 - t * 92); } };
  cell(6, () => flame(0)); cell(7, () => flame(2.4));
  cell(8, () => { x.strokeStyle = '#fff'; x.lineWidth = 5; for (let i = 0; i < 6; i++) { x.rotate(TAU / 6); x.beginPath(); x.moveTo(0, 0); x.lineTo(0, -50); x.moveTo(0, -28); x.lineTo(14, -42); x.moveTo(0, -28); x.lineTo(-14, -42); x.stroke(); } });
  cell(9, () => { x.fillStyle = '#fff'; x.beginPath(); for (const [a, b] of [[-34, 10], [-14, -34], [22, -28], [40, 6], [10, 34]] as const) x.lineTo(a, b); x.fill(); x.fillStyle = 'rgba(0,0,0,.35)'; x.beginPath(); for (const [a, b] of [[-34, 10], [4, 4], [40, 6], [10, 34]] as const) x.lineTo(a, b); x.fill(); });
  cell(10, () => { x.scale(0.5, 1); rad(56, [[0, 1], [0.5, 0.75], [0.8, 0.3], [1, 0]]); });
  cell(11, () => { x.strokeStyle = '#fff'; x.lineCap = 'round'; for (const w of [12, 5]) { x.globalAlpha = w > 9 ? 0.3 : 1; x.lineWidth = w; x.beginPath(); x.moveTo(-54, 6); x.lineTo(-24, -14); x.lineTo(-8, 12); x.lineTo(16, -10); x.lineTo(28, 10); x.lineTo(54, -4); x.stroke(); } });
  cell(12, () => { x.strokeStyle = '#fff'; x.lineWidth = 4; for (let k = 0; k < 2; k++) { x.save(); x.rotate((k * Math.PI) / 4); x.strokeRect(-34, -34, 68, 68); x.restore(); } x.beginPath(); x.arc(0, 0, 54, 0, TAU); x.stroke(); });
  cell(13, () => { x.scale(1, 0.1); rad(62, [[0, 1], [0.5, 0.7], [1, 0]]); });
  cell(14, () => { rad(40, [[0, 0.05], [0.8, 0.25], [0.93, 0.9], [1, 0]]); rad(8, [[0, 1], [1, 0]], -14, -16); });
  cell(15, () => { x.fillStyle = '#fff'; x.beginPath(); for (let k = 0; k <= 60; k++) { const t = (k / 60) * TAU, rr = 46 * (0.55 + 0.45 * Math.abs(Math.cos(t * 2.5))); x.lineTo(Math.cos(t) * rr, Math.sin(t) * rr); } x.fill(); });
  const t = new CanvasTexture(c); t.anisotropy = 2; t.flipY = false; return t;
}
export interface Emit { n?: number; p: Vector3; r?: number; v?: Vector3; dir?: Vector3; cone?: number; speed?: [number, number]; life?: [number, number]; size?: [number, number]; grow?: number; c: Color | string; c2?: Color | string; k?: number; t?: number | number[]; drag?: number; grav?: number; turb?: number; mode?: 'add' | 'mix'; stretch?: number; alpha?: number; delay?: number; line?: Vector3; ringR?: number; spin?: number; flat?: boolean; }
class Pool {
  geo = new InstancedBufferGeometry(); a: InstancedBufferAttribute[] = []; head = 0; from = 1e9; to = -1; mesh: Mesh; wrap = false;
  constructor(public cap: number, mat: ShaderMaterial, order: number) {
    this.geo.setAttribute('position', new BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3)); this.geo.setIndex([0, 1, 2, 0, 2, 3]);
    ['iP', 'iV', 'iC', 'iD', 'iE', 'iF'].forEach((n) => { const b = new InstancedBufferAttribute(new Float32Array(cap * 4), 4); b.setUsage(DynamicDrawUsage); this.geo.setAttribute(n, b); this.a.push(b); }); this.a[0]!.array.fill(-1e3); this.geo.instanceCount = cap; this.mesh = new Mesh(this.geo, mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = order;
  }
  flush() { if (this.to < 0) return; for (const b of this.a) { b.clearUpdateRanges(); if (this.wrap) b.addUpdateRange(0, this.cap * 4); else b.addUpdateRange(this.from * 4, (this.to - this.from + 1) * 4); b.needsUpdate = true; } this.from = 1e9; this.to = -1; this.wrap = false; }
}
/** Частицы считает видеокарта: процессор только записывает начальные данные. */
export class Particles {
  add: Pool; mix: Pool; density = 1; private c = new Color(); private c2 = new Color(); private d = new Vector3();
  constructor(scene: Scene) {
    const tex = atlas(); const mk = (add: boolean) => new ShaderMaterial({
      transparent: true, depthWrite: false, blending: CustomBlending, blendEquation: 100, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor, uniforms: { uTime: U.uTime, uNoise: U.uNoise, uT: { value: tex }, uFogA: U.uFogA, uFogB: U.uFogB, uSun: U.uSun, uAmbTop: U.uAmbTop },
      vertexShader: /* glsl */ `attribute vec4 iP, iV, iC, iD, iE, iF; varying vec4 vC; varying vec2 vU; varying vec3 vW; varying float vK; uniform float uTime; uniform sampler2D uNoise;
      // iP: xyz,t0  iV: xyz,life  iC: rgb,alpha  iD: size, grow, cell, rot   iE: drag, grav, turb, stretch   iF: rgb2, spin
      void main(){ float t = uTime - iP.w; float k = t/iV.w; if(t<0.||k>=1.){ gl_Position = vec4(2.,2.,2.,1.); return; }
        float dr = iE.x; float s = dr>.001 ? (1.-exp(-dr*t))/dr : t; vec3 p = iP.xyz + iV.xyz*s + vec3(0.,-iE.y*t*t*.5,0.);
        if(iE.z>.001){ vec3 q = iP.xyz*.7+iD.w; p += (vec3(sin(t*3.1+q.x*5.+q.z),sin(t*2.3+q.y*4.),cos(t*2.7+q.z*5.+q.x)))*iE.z*min(t,1.); }
        float sz = iD.x*mix(1.,iD.y,1.-(1.-k)*(1.-k)); vec4 mv = viewMatrix*vec4(p,1.); vec2 c = position.xy; float r = iD.w+iF.w*t; vec2 o;
        if(iE.w>.001){ vec3 vel = iV.xyz*exp(-dr*t)+vec3(0.,-iE.y*t,0.); vec2 dv = (viewMatrix*vec4(vel,0.)).xy; float l = length(dv); vec2 a = l>1e-4 ? dv/l : vec2(1.,0.); float L = sz*(1.+min(l*iE.w,14.)); o = a*c.x*L + vec2(-a.y,a.x)*c.y*sz; }
        else { float cs = cos(r), sn = sin(r); o = vec2(c.x*cs-c.y*sn, c.x*sn+c.y*cs)*sz; }
        mv.xy += o; gl_Position = projectionMatrix*mv; vW = p; vK = k;
        float a = iC.a*smoothstep(0.,.08,k)*(1.-smoothstep(.55,1.,k)); vC = vec4(mix(iC.rgb,iF.rgb,smoothstep(0.,.8,k)),a); a *= smoothstep(.1+sz*.35,.45+sz*1.25,-mv.z); vC.a = a;
        vec2 cell = vec2(mod(iD.z,4.),floor(iD.z/4.)); vU = (cell+vec2(c.x+.5,.5-c.y)*.96+.02)/4.; }`,
      fragmentShader: /* glsl */ `varying vec4 vC; varying vec2 vU; varying vec3 vW; varying float vK; uniform sampler2D uT; uniform vec3 uAmbTop; ${FOG_GLSL}
      void main(){ vec4 t = texture2D(uT,vU); float a = t.a*vC.a; if(a<.003) discard; vec3 c = vC.rgb*t.rgb; ${add ? 'gl_FragColor = vec4(c*a, 0.);' : 'c = worldFog(c*(uAmbTop*1.5+vec3(.35,.24,.2)), vW, cameraPosition); gl_FragColor = vec4(c*a, a);'} }`,
    });
    this.add = new Pool(7000, mk(true), 20); this.mix = new Pool(1600, mk(false), 19); scene.add(this.mix.mesh, this.add.mesh);
  }
  emit(e: Emit) {
    const pool = e.mode === 'mix' ? this.mix : this.add; let n = e.n ?? 1; if (n > 3) n = Math.max(2, Math.round(n * this.density)); this.c.set(e.c as Color); this.c2.set((e.c2 ?? e.c) as Color); const k = e.k ?? 1; const [s0, s1] = e.speed ?? [0, 0], [l0, l1] = e.life ?? [0.4, 0.8], [z0, z1] = e.size ?? [0.2, 0.4]; const [A, V, C, D, E, F] = pool.a.map((b) => b.array as Float32Array) as [Float32Array, Float32Array, Float32Array, Float32Array, Float32Array, Float32Array]; const d = this.d;
    for (let i = 0; i < n; i++) {
      const j = pool.head * 4; if (pool.head < pool.from) pool.from = pool.head; if (pool.head > pool.to) pool.to = pool.head; pool.head++; if (pool.head >= pool.cap) { pool.head = 0; pool.wrap = true; }
      const z = srand(), a = rand(TAU), q = Math.sqrt(1 - z * z); d.set(q * Math.cos(a), z, q * Math.sin(a)); if (e.flat) { d.y = 0; d.normalize(); }
      let px = e.p.x, py = e.p.y, pz = e.p.z; if (e.line) { const t = rand(); px += e.line.x * t; py += e.line.y * t; pz += e.line.z * t; } if (e.ringR) { const b = rand(TAU); px += Math.cos(b) * e.ringR; pz += Math.sin(b) * e.ringR; } if (e.r) { const m = e.r * Math.cbrt(rand()); px += d.x * m; py += d.y * m * (e.flat ? 0 : 1); pz += d.z * m; }
      const sp = rand(s0, s1); if (e.dir) { const cn = e.cone ?? 0.3; d.multiplyScalar(cn).add(e.dir).normalize(); }
      A[j] = px; A[j + 1] = py; A[j + 2] = pz; A[j + 3] = U.uTime.value + (e.delay ?? 0); V[j] = d.x * sp + (e.v?.x ?? 0); V[j + 1] = d.y * sp + (e.v?.y ?? 0); V[j + 2] = d.z * sp + (e.v?.z ?? 0); V[j + 3] = rand(l0, l1);
      C[j] = this.c.r * k; C[j + 1] = this.c.g * k; C[j + 2] = this.c.b * k; C[j + 3] = e.alpha ?? 1; D[j] = rand(z0, z1); D[j + 1] = e.grow ?? 1; const t = e.t ?? 0; D[j + 2] = typeof t === 'number' ? t : t[(rand() * t.length) | 0]!; D[j + 3] = e.t === P.flame || Array.isArray(e.t) && e.t[0] === P.flame ? srand(0.4) : rand(TAU);
      E[j] = e.drag ?? 0; E[j + 1] = e.grav ?? 0; E[j + 2] = e.turb ?? 0; E[j + 3] = e.stretch ?? 0; F[j] = this.c2.r * k; F[j + 1] = this.c2.g * k; F[j + 2] = this.c2.b * k; F[j + 3] = srand(e.spin ?? 0);
    }
  }
  flush() { this.add.flush(); this.mix.flush(); }
}
