import { AddEquation, BufferAttribute, BufferGeometry, CanvasTexture, Color, DirectionalLight, DoubleSide, DynamicDrawUsage, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, NoColorSpace, Object3D, PlaneGeometry, Quaternion, Ray, RepeatWrapping, Scene, SRGBColorSpace, Texture, TextureLoader, Vector3, Box3, Triangle, Sphere, type IUniform } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshBVH } from 'three-mesh-bvh';
import { LIGHT, patch, U } from '../render/uniforms';
import { clamp, rand, seeded, srand, TAU } from '../core/math';
void AddEquation; void DynamicDrawUsage;
export interface LevelInfo { lanterns: number[][]; trees: number[][][]; pads: { p: number[]; to: number[]; up?: number }[]; spawns: number[][]; starts: number[][]; braziers: number[][]; farLamps: number[][]; }
const TILE: Record<string, number> = { brick: 2, bannai: 2, girih: 1, band: 1, dome: 1, floor: 4, rock: 4, ground: 4, wood: 1, medal: 1, stone: 4, bark: 1.5 };
const SRC: Record<string, string> = { stone: 'floor', bark: 'rock' };
const NAV = 104, HALF = NAV / 2;
export class Level {
  info!: LevelInfo; bvh!: MeshBVH; sun = new DirectionalLight(0xffffff, 3); floats: Mesh[] = []; group = new Group(); swayT: IUniform<number> = U.uTime;
  /** сетка проходимости: высота пола или NaN */
  nav = new Float32Array(NAV * NAV).fill(NaN); padPts: { p: Vector3; v: Vector3 }[] = [];
  private tl = new TextureLoader();
  tex(name: string, srgb: boolean, rep: number) { const t = this.tl.load(`/tex/${name}.webp`); t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = 8; t.colorSpace = srgb ? SRGBColorSpace : NoColorSpace; t.repeat.set(1 / rep, 1 / rep); return t; }
  private mats = new Map<string, MeshStandardMaterial>();
  mat(name: string, lm: boolean) {
    const key = name + (lm ? '1' : '0'); const c = this.mats.get(key); if (c) return c; let m: MeshStandardMaterial;
    if (name === 'gold') m = patch(new MeshStandardMaterial({ color: '#ffbe5c', metalness: 0.85, roughness: 0.32 }), { lm });
    else if (name === 'lamp') m = patch(new MeshStandardMaterial({ color: '#201004', emissive: new Color('#ff9c3c'), emissiveIntensity: 5.5 }), {});
    else if (name === 'water') m = patch(new MeshStandardMaterial({ color: '#0a4a55', metalness: 0.1, roughness: 0.04 }), { lm });
    else {
      const s = SRC[name] ?? name, k = TILE[name] ?? 1; const n = this.tex(s + '_n', false, k); const rm = this.tex(s + '_r', false, k);
      m = new MeshStandardMaterial({ map: this.tex(s + '_a', true, k), normalMap: n, roughnessMap: rm, roughness: 1, metalness: 0, envMapIntensity: ['girih', 'band', 'dome', 'bannai', 'medal'].includes(name) ? 1.5 : 0.7 });
      if (name === 'dome') m.color.setRGB(1.0, 0.98, 1.12); if (name === 'medal') { m.roughness = 1.35; m.envMapIntensity = 0.8; } if (name === 'stone') m.color.set('#cbbfae'); if (name === 'bark') m.color.set('#7c6656'); if (name === 'rock') m.color.set('#b9a693'); m.normalScale.setScalar(name === 'rock' ? 1.4 : 1); patch(m, { lm, weather: name !== 'medal' && name !== 'dome' });
    }
    this.mats.set(key, m); return m;
  }
  async load(scene: Scene, onP: (k: number) => void) {
    const [g, info] = await Promise.all([new GLTFLoader().loadAsync('/models/level.glb', (e) => onP(clamp(e.loaded / 7e6))), fetch('/models/level.json').then((r) => r.json() as Promise<LevelInfo>)]);
    this.info = info; const lm = this.tex('lightmap', false, 1); lm.anisotropy = 4; lm.flipY = false; U.uLM.value = lm; scene.add(this.group);
    let colG: BufferGeometry | null = null; const meshes: Mesh[] = []; g.scene.updateMatrixWorld(true); g.scene.traverse((o) => { if (o instanceof Mesh) meshes.push(o); });
    for (const m of meshes) {
      let root: Object3D = m; while (root.parent && root.parent !== g.scene) root = root.parent; const nm = root.name;
      if (nm.startsWith('collision')) { colG = m.geometry as BufferGeometry; continue; }
      const st = nm.startsWith('static'); m.material = this.mat((m.material as MeshStandardMaterial).name, st); m.castShadow = st && !['ground', 'floor', 'medal', 'water'].includes((m.material as MeshStandardMaterial).name); m.receiveShadow = !nm.startsWith('far'); this.group.attach(m);
      if (nm.startsWith('float')) { m.userData['p'] = m.position.clone(); m.userData['s'] = rand(TAU); this.floats.push(m); m.castShadow = false; }
      if (!nm.startsWith('float')) { m.matrixAutoUpdate = false; m.updateMatrix(); }
    }
    if (!colG) throw new Error('нет сетки столкновений'); const cg = new BufferGeometry(); cg.setAttribute('position', new BufferAttribute(new Float32Array(colG.attributes['position']!.array), 3)); if (colG.index) cg.setIndex(Array.from(colG.index.array)); this.bvh = new MeshBVH(cg);
    this.sun.position.copy(LIGHT).multiplyScalar(90); this.sun.castShadow = true; const c = this.sun.shadow.camera; c.left = -40; c.right = 40; c.top = 34; c.bottom = -26; c.near = 10; c.far = 190; this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.bias = -0.0006; this.sun.shadow.normalBias = 0.06; this.sun.shadow.radius = 2.2; scene.add(this.sun, this.sun.target);
    this.buildNav(); this.foliage(scene); this.grass(scene); this.makePads();
  }
  // ---------- столкновения
  private ray = new Ray();
  /** расстояние до пола вниз; возвращает y пола или null */
  floorY(x: number, y: number, z: number, max = 60): number | null { this.ray.origin.set(x, y, z); this.ray.direction.set(0, -1, 0); const h = this.bvh.raycastFirst(this.ray, DoubleSide); return h && h.distance < max ? h.point.y : null; }
  cast(o: Vector3, d: Vector3, max: number) { this.ray.origin.copy(o); this.ray.direction.copy(d); const h = this.bvh.raycastFirst(this.ray, DoubleSide); return h && h.distance <= max ? h : null; }
  los(a: Vector3, b: Vector3) { const d = b.clone().sub(a), l = d.length(); return !this.cast(a, d.multiplyScalar(1 / (l || 1)), l - 0.1); }
  private tb = new Box3(); private tp = new Vector3(); private tc = new Vector3(); private seg = { a: new Vector3(), b: new Vector3() };
  /** выталкивает капсулу (низ pos.y, высота h, радиус r) из стен. Возвращает нормаль-сумму. */
  resolve(pos: Vector3, r: number, h: number, out: { ground: boolean; wall: Vector3 | null }) {
    const s = this.seg; s.a.set(pos.x, pos.y + r, pos.z); s.b.set(pos.x, pos.y + h - r, pos.z); this.tb.makeEmpty().expandByPoint(s.a).expandByPoint(s.b); this.tb.min.addScalar(-r); this.tb.max.addScalar(r); out.ground = false; out.wall = null; const line = { a: s.a, b: s.b };
    this.bvh.shapecast({ intersectsBounds: (b) => b.intersectsBox(this.tb), intersectsTriangle: (t: Triangle) => { const d = closest(t, line.a, line.b, this.tp, this.tc); if (d < r) { const depth = r - d; const n = this.tc.sub(this.tp); if (n.lengthSq() < 1e-10) { t.getNormal(n); } else n.normalize(); s.a.addScaledVector(n, depth); s.b.addScaledVector(n, depth); if (n.y > 0.55) out.ground = true; else if (Math.abs(n.y) < 0.4) out.wall = (out.wall ?? new Vector3()).copy(n); } } });
    pos.set(s.a.x, s.a.y - r, s.a.z);
  }
  private sp = new Sphere();
  blocked(x: number, y: number, z: number, r: number) { this.sp.center.set(x, y, z); this.sp.radius = r; return this.bvh.intersectsSphere(this.sp); }
  // ---------- навигация
  idx(x: number, z: number) { const i = Math.floor(x + HALF), j = Math.floor(z + HALF); return i < 0 || j < 0 || i >= NAV || j >= NAV ? -1 : j * NAV + i; }
  private buildNav() {
    for (let j = 0; j < NAV; j++) for (let i = 0; i < NAV; i++) { const x = i - HALF + 0.5, z = j - HALF + 0.5; const y = this.floorY(x, 2.6, z, 5); if (y === null || y > 1.0 || y < -2) continue; if (this.blocked(x, y + 0.95, z, 0.48)) continue; this.nav[j * NAV + i] = y; }
    // выкинуть островки, недостижимые от центра
    const d = this.flow(new Vector3(0, 0, 9)); for (let i = 0; i < d.length; i++) if (d[i] === 65535) this.nav[i] = NaN;
  }
  /** поле расстояний до точки (поиск в ширину по 8 направлениям) */
  flow(to: Vector3, out = new Uint16Array(NAV * NAV)) {
    out.fill(65535); let s = this.near(to.x, to.z); if (s < 0) return out; const q = this.q; let a = 0, b = 0; q[b++] = s; out[s] = 0;
    while (a < b) { const c = q[a++]!, d = out[c]! + 2, i = c % NAV, j = (c / NAV) | 0, h = this.nav[c]!; for (let k = 0; k < 4; k++) { const ii = i + DX[k]!, jj = j + DZ[k]!; if (ii < 0 || jj < 0 || ii >= NAV || jj >= NAV) continue; const n = jj * NAV + ii, y = this.nav[n]!; if (y !== y || Math.abs(y - h) > 0.75 || out[n]! <= d) continue; if (out[n] === 65535) q[b++] = n; out[n] = d; } }
    return out;
  }
  private q = new Int32Array(NAV * NAV * 2);
  near(x: number, z: number) { let s = this.idx(x, z); if (s >= 0 && this.nav[s] === this.nav[s]) return s; const i0 = Math.floor(x + HALF), j0 = Math.floor(z + HALF); let best = -1, bd = 1e9; for (let r = 1; r < 9 && best < 0; r++) for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { const ii = i0 + i, jj = j0 + j; if (ii < 0 || jj < 0 || ii >= NAV || jj >= NAV) continue; const n = jj * NAV + ii; if (this.nav[n] === this.nav[n]) { const d = i * i + j * j; if (d < bd) { bd = d; best = n; } } } return best; }
  /** направление вниз по полю */
  dir(f: Uint16Array, x: number, z: number, out: Vector3) { const c = this.near(x, z); out.set(0, 0, 0); if (c < 0) return out; const i = c % NAV, j = (c / NAV) | 0; const cd = f[c]!; if (this.idx(x, z) !== c) return out.set(i - HALF + 0.5 - x, 0, j - HALF + 0.5 - z).normalize(); if (cd === 65535) return out; for (let k = 0; k < 8; k++) { const ii = i + DX[k]!, jj = j + DZ[k]!; if (ii < 0 || jj < 0 || ii >= NAV || jj >= NAV) continue; const d = f[jj * NAV + ii]!; if (d === 65535) continue; if (k > 3 && (f[j * NAV + ii] === 65535 || f[jj * NAV + i] === 65535)) continue; const w = (cd - d) / (k > 3 ? 1.414 : 1); if (w > 0) { out.x += DX[k]! * w; out.z += DZ[k]! * w; } } return out.normalize(); }
  randomFree(cx: number, cz: number, r0: number, r1: number) { for (let t = 0; t < 40; t++) { const a = rand(TAU), r = rand(r0, r1), x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r, i = this.idx(x, z); if (i >= 0 && this.nav[i] === this.nav[i]) return new Vector3(x, this.nav[i]!, z); } return new Vector3(0, 0, 0); }
  private makePads() { for (const p of this.info.pads) { const a = new Vector3(...(p.p as [number, number, number])), b = new Vector3(...(p.to as [number, number, number])); const g = 24, apex = Math.max(b.y, a.y) + (p.up ? 9 : 3.2); const vy = Math.sqrt(2 * g * (apex - a.y)), t = vy / g + Math.sqrt((2 * (apex - b.y)) / g); this.padPts.push({ p: a, v: new Vector3((b.x - a.x) / t, vy, (b.z - a.z) / t) }); } }
  // ---------- растения
  private leafTex() { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!; const r = seeded(4); for (let i = 0; i < 46; i++) { const a = r() * TAU, d = Math.sqrt(r()) * 100, px = 128 + Math.cos(a) * d, py = 128 + Math.sin(a) * d, s = 13 + r() * 12; x.save(); x.translate(px, py); x.rotate(r() * TAU); const l = 150 + r() * 105; x.fillStyle = `rgb(${l},${l},${l})`; x.beginPath(); for (let k = 0; k <= 40; k++) { const t = (k / 40) * TAU, rr = s * (0.62 + 0.38 * Math.abs(Math.cos(t * 2.5))) * (1 - 0.2 * Math.cos(t)); x.lineTo(Math.cos(t) * rr, Math.sin(t) * rr); } x.fill(); x.restore(); } const t = new CanvasTexture(c); t.anisotropy = 4; return t; }
  private foliage(scene: Scene) {
    const N = 95; const tot = this.info.trees.reduce((s, t) => s + t.length, 0) * N; const g = new PlaneGeometry(1.5, 1.5); const m = new MeshStandardMaterial({ map: this.leafTex(), alphaTest: 0.45, side: DoubleSide, roughness: 0.75, envMapIntensity: 0.3 });
    patch(m, {}); const prev = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { prev.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n vOP = position; { vec3 ip = instanceMatrix[3].xyz; float w = sin(uTime*1.3+ip.x*.5+ip.z*.4)*.5+sin(uTime*2.9+ip.y+ip.x)*.25; transformed += vec3(w*.10, w*.06, w*.08); }`)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n objectNormal = aN; ').replace('#include <common>', '#include <common>\n attribute vec3 aN;').replace('mat3(instanceMatrix) * wn', 'aN').replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalMatrix * aN;');
      s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;').replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n { vec3 ev = normalize(vWP-cameraPosition); reflectedLight.directDiffuse += diffuseColor.rgb * uSunCol * pow(max(dot(ev,uSun),0.),3.) * 1.1; }`).replace('normalize(vWN) * (gl_FrontFacing ? 1. : -1.)', 'normalize(vWN)'); };
    m.customProgramCacheKey = () => 'leaf'; const im = new InstancedMesh(g, m, tot); const an = new Float32Array(tot * 3); let i = 0; const M = new Matrix4(), q = new Quaternion(), p = new Vector3(), s = new Vector3(), e = new Object3D(); const pal = [['#c2361f', '#e06a24'], ['#d98a22', '#f0b23c'], ['#a82626', '#d9502a']]; const col = new Color();
    this.info.trees.forEach((t, ti) => { const P = pal[ti % 3]!; for (const [x, y, z, r] of t) for (let k = 0; k < N; k++) { const d = new Vector3(srand(), srand(), srand()); if (d.lengthSq() > 1) d.normalize(); const rr = r! * 0.98; p.set(x! + d.x * rr, y! + d.y * rr * 0.72 + 0.25, z! + d.z * rr); e.rotation.set(rand(TAU), rand(TAU), rand(TAU)); q.setFromEuler(e.rotation); s.setScalar(rand(0.55, 1.15)); im.setMatrixAt(i, M.compose(p, q, s)); const nn = d.clone().add(new Vector3(0, 0.35, 0)).normalize(); an.set([nn.x, nn.y, nn.z], i * 3); col.set(P[0]!).lerp(new Color(P[1]), clamp(rand() * 0.8 + d.y * 0.25)); col.multiplyScalar(0.55 + 0.45 * clamp(d.length() * 0.8 + d.y * 0.35)); im.setColorAt(i, col); i++; } });
    g.setAttribute('aN', new InstancedBufferAttribute(an, 3)); im.castShadow = true; im.receiveShadow = false; im.frustumCulled = false; scene.add(im); this.leaves = im;
  }
  leaves!: InstancedMesh; grassM!: InstancedMesh; grassN = 0;
  private grass(scene: Scene) {
    const g = new BufferGeometry(); const pos: number[] = [], up: number[] = []; for (let b = 0; b < 5; b++) { const a = (b / 5) * TAU, r = b ? 0.11 : 0, x = Math.cos(a) * r, z = Math.sin(a) * r, w = 0.022, h = 0.24 + 0.17 * ((b * 37) % 5) / 5, lx = Math.cos(a * 2.3) * 0.1, lz = Math.sin(a * 2.3) * 0.1, cx = Math.cos(a + 1) * w, cz = Math.sin(a + 1) * w; const P = [[x - cx, 0, z - cz], [x + cx, 0, z + cz], [x - cx * 0.7 + lx * 0.4, h * 0.55, z - cz * 0.7 + lz * 0.4], [x + cx * 0.7 + lx * 0.4, h * 0.55, z + cz * 0.7 + lz * 0.4], [x + lx, h, z + lz]]; for (const i of [0, 1, 3, 0, 3, 2, 2, 3, 4]) { pos.push(...P[i]!); up.push(P[i]![1]! / 0.4); } }
    g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3)); g.setAttribute('aH', new BufferAttribute(new Float32Array(up), 1)); g.setAttribute('normal', new BufferAttribute(new Float32Array(pos.map((_, i) => (i % 3 === 1 ? 1 : 0))), 3));
    const m = patch(new MeshStandardMaterial({ color: '#ffffff', side: DoubleSide, roughness: 0.9, envMapIntensity: 0.15 }), {}); const prev = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { prev.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n attribute float aH; varying float vH;').replace('#include <begin_vertex>', `#include <begin_vertex>\n vOP = position; vH = aH; { vec3 ip = instanceMatrix[3].xyz; float w = sin(uTime*1.7+ip.x*.35+ip.z*.5)+.5*sin(uTime*3.7+ip.x*1.3); transformed.xz += vec2(.07,.05)*w*aH*aH; }`); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n varying float vH;').replace('#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb *= mix(.35, 1.25, vH);').replace('normalize(vWN) * (gl_FrontFacing ? 1. : -1.)', 'vec3(0.,1.,0.)').replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;'); }; m.customProgramCacheKey = () => 'grass';
    const N = 15000, im = new InstancedMesh(g, m, N); let n = 0; const M = new Matrix4(), q = new Quaternion(), s = new Vector3(), p = new Vector3(), up3 = new Vector3(0, 1, 0), c = new Color(); for (let t = 0; t < N * 5 && n < N; t++) { const a = rand(TAU), r = Math.sqrt(rand(0.2, 1)) * 48, x = Math.cos(a) * r, z = Math.sin(a) * r - 1.5; if (Math.abs(x) < 27.2 && Math.abs(z) < 27.2) continue; const y = this.floorY(x, 1.6, z, 3); if (y === null || y > 0.75) continue; if (this.blocked(x, y + 0.5, z, 0.25)) continue; const k = Math.sin(x * 0.4) * Math.sin(z * 0.37 + 1) + srand(0.6); if (k < -0.35) continue; p.set(x, y - 0.03, z); q.setFromAxisAngle(up3, rand(TAU)); s.set(1, rand(0.7, 1.7), 1).multiplyScalar(rand(0.8, 1.5)); im.setMatrixAt(n, M.compose(p, q, s)); c.set('#6d7a3a').lerp(new Color('#c9a24a'), clamp(rand() * 0.7 + k * 0.15)); im.setColorAt(n, c); n++; }
    im.count = this.grassN = n; im.receiveShadow = true; im.frustumCulled = false; scene.add(im); this.grassM = im;
  }
  update(t: number) { for (const f of this.floats) { const p = f.userData['p'] as Vector3, s = f.userData['s'] as number; f.position.y = p.y + Math.sin(t * 0.35 + s) * 0.45; f.rotation.y += 0.0009; f.rotation.x += 0.0005; } this.sun.color.copy(U.uSunCol.value); this.sun.intensity = 3.1 - U.uDawn.value * 0.5; }
}
const DX = [1, -1, 0, 0, 1, 1, -1, -1], DZ = [0, 0, 1, -1, 1, -1, 1, -1];
const _p = new Vector3(), _q = new Vector3(), _d = new Vector3(), _l = new Vector3(), _e1 = new Vector3(), _e2 = new Vector3(), _pl = new Vector3();
/** ближайшие точки треугольника и отрезка: onTri, onSeg; возвращает расстояние */
function closest(t: Triangle, a: Vector3, b: Vector3, onTri: Vector3, onSeg: Vector3) {
  let best = 1e18; const tryP = (s: Vector3, tr: Vector3) => { const d = s.distanceToSquared(tr); if (d < best) { best = d; onTri.copy(tr); onSeg.copy(s); } };
  // пересечение отрезка с плоскостью
  _d.subVectors(b, a); t.getNormal(_pl); const dn = _pl.dot(_d); if (Math.abs(dn) > 1e-8) { const k = _pl.dot(_l.subVectors(t.a, a)) / dn; if (k >= 0 && k <= 1) { _p.copy(a).addScaledVector(_d, k); if (t.containsPoint(_p)) { onTri.copy(_p); onSeg.copy(_p); return 0; } } }
  t.closestPointToPoint(a, _p); tryP(a, _p); t.closestPointToPoint(b, _p); tryP(b, _p);
  for (const [u, v] of [[t.a, t.b], [t.b, t.c], [t.c, t.a]] as const) { segseg(a, b, u, v, _p, _q); tryP(_p, _q); }
  return Math.sqrt(best);
}
function segseg(p1: Vector3, q1: Vector3, p2: Vector3, q2: Vector3, c1: Vector3, c2: Vector3) {
  _e1.subVectors(q1, p1); _e2.subVectors(q2, p2); _l.subVectors(p1, p2); const a = _e1.lengthSq(), e = _e2.lengthSq(), f = _e2.dot(_l), c = _e1.dot(_l), b = _e1.dot(_e2), den = a * e - b * b; let s = den > 1e-9 ? clamp((b * f - c * e) / den) : 0; let t = (b * s + f) / (e || 1e-9); if (t < 0) { t = 0; s = clamp(-c / (a || 1e-9)); } else if (t > 1) { t = 1; s = clamp((b - c) / (a || 1e-9)); } c1.copy(p1).addScaledVector(_e1, s); c2.copy(p2).addScaledVector(_e2, t);
}
export type { Texture };
