import { ACESFilmicToneMapping, Color, DepthTexture, HalfFloatType, LinearFilter, Mesh, NoToneMapping, OrthographicCamera, PCFShadowMap, PerspectiveCamera, PlaneGeometry, RawShaderMaterial, Scene, UnsignedIntType, Vector2, Vector3, WebGLRenderer, WebGLRenderTarget, GLSL3, type IUniform } from 'three';
import { SUN, U } from './uniforms';
import { clamp, damp } from '../core/math';
void ACESFilmicToneMapping;
export type Quality = 'low' | 'med' | 'high';
const VS = `in vec3 position; out vec2 v; void main(){ v = position.xy*.5+.5; gl_Position = vec4(position.xy, 0., 1.); }`;
const pass = (fs: string, uniforms: Record<string, IUniform>) => new RawShaderMaterial({ glslVersion: GLSL3, vertexShader: VS, fragmentShader: `precision highp float; in vec2 v; out vec4 o;\n${fs}`, uniforms, depthTest: false, depthWrite: false });
const LEVELS = 6;
export class Gfx {
  renderer: WebGLRenderer; scene = new Scene(); camera = new PerspectiveCamera(72, 1, 0.05, 1400);
  quality: Quality = 'high'; scale = 1; auto = true; private rt!: WebGLRenderTarget; private mips: WebGLRenderTarget[] = []; private rays!: WebGLRenderTarget;
  private quad = new Mesh(new PlaneGeometry(2, 2)); private qs = new Scene(); private qc = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  shakeK = 1; baseFov = 74; hurt = 0; flash = 0; flashCol = new Color(1, 1, 1); aberr = 0; dim = 0; gray = 0; low = 0;
  private down = pass(`uniform sampler2D t; uniform vec2 px; uniform float first; 
    vec3 s(vec2 d){ vec3 c = texture(t, v + d*px).rgb; if(!(dot(c,vec3(1.)) < 400.)) c = vec3(0.); if(first>.5){ float l = max(c.r,max(c.g,c.b)); float k = max(0., l-1.0); k = k/(k+.6)*l; c *= k/max(l,1e-4); c = min(c, vec3(14.)); } return c; }
    void main(){ vec3 c = s(vec2(0.))*.25; c += (s(vec2(1.,1.))+s(vec2(-1.,1.))+s(vec2(1.,-1.))+s(vec2(-1.,-1.)))*.125; c += (s(vec2(2.,0.))+s(vec2(-2.,0.))+s(vec2(0.,2.))+s(vec2(0.,-2.)))*.0625; o = vec4(c,1.); }`, { t: { value: null }, px: { value: new Vector2() }, first: { value: 0 } });
  private up = pass(`uniform sampler2D t; uniform sampler2D b; uniform vec2 px; uniform float k; 
    void main(){ vec3 c = texture(t,v).rgb*4.; c += (texture(t,v+px*vec2(1,0)).rgb+texture(t,v-px*vec2(1,0)).rgb+texture(t,v+px*vec2(0,1)).rgb+texture(t,v-px*vec2(0,1)).rgb)*2.; c += texture(t,v+px).rgb+texture(t,v-px).rgb+texture(t,v+px*vec2(1,-1)).rgb+texture(t,v+px*vec2(-1,1)).rgb; o = vec4(texture(b,v).rgb + c/16.*k, 1.); }`, { t: { value: null }, b: { value: null }, px: { value: new Vector2() }, k: { value: 1 } });
  private upT: WebGLRenderTarget[] = [];
  private ray = pass(`uniform sampler2D t; uniform sampler2D dz; uniform vec2 sun; uniform float on; 
    void main(){ vec2 d = (sun - v) / 26.; vec2 p = v; vec3 a = vec3(0.); float w = 1.; float j = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898,78.233)))*43758.5453); p += d*j;
    for(int i=0;i<26;i++){ float sky = step(.99999, texture(dz,p).r); vec3 c = min(texture(t,p).rgb, vec3(5.)); float l = dot(c, vec3(.33)); a += c*sky*smoothstep(.35,1.6,l)*w; w *= .93; p += d; } o = vec4(a/12.*on, 1.); }`, { t: { value: null }, dz: { value: null }, sun: { value: new Vector2() }, on: { value: 0 } });
  private final = pass(`uniform sampler2D t, bl, ry; uniform vec2 res; uniform float time, hurt, flash, ab, dim, gray, dawn, low; uniform vec3 fc;
    vec3 aces(vec3 x){ x *= .72; return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.); }
    void main(){ vec2 q = v-.5; float r2 = dot(q,q); vec2 of = q*r2*ab*.06; vec3 c;
      if(ab>.01){ c = vec3(texture(t,v+of).r, texture(t,v).g, texture(t,v-of).b); } else c = texture(t,v).rgb; if(!(dot(c,vec3(1.)) < 400.)){ vec2 e = 2./res; c = vec3(0.); for(int i=0;i<4;i++){ vec3 n = texture(t, v + vec2(i<2?float(i)*2.-1.:0., i<2?0.:float(i)*2.-5.)*e).rgb; if(dot(n,vec3(1.)) < 400.) c += n*.25; } }
      vec2 rp = 4./res; vec3 ryc = texture(ry,v).rgb*.28; ryc += (texture(ry,v+rp).rgb+texture(ry,v-rp).rgb+texture(ry,v+vec2(rp.x,-rp.y)).rgb+texture(ry,v+vec2(-rp.x,rp.y)).rgb)*.18; c += texture(bl,v).rgb*mix(.42,.26,dawn) + ryc*mix(.42,.13,dawn); c *= 1.-dim*.55; 
      c = mix(c, vec3(dot(c,vec3(.25,.6,.15))), gray);
      c += fc*flash*(.35+r2*1.6);
      float l0 = dot(c, vec3(.2126,.7152,.0722)); c *= mix(vec3(.90,.98,1.12), vec3(1.05,1.,.94), smoothstep(.0,.55,l0));
      c = aces(c*(1.18)); 
      float l = dot(c, vec3(.2126,.7152,.0722)); c = mix(vec3(l), c, 1.14); c = pow(max(c,0.), vec3(1./2.2)); c = mix(c, c*c*(3.-2.*c), .22);
      float vg = smoothstep(.95,.25,length(q*vec2(1.15,1.))); c *= mix(.62,1.,vg);
      float hv = smoothstep(.12,.62,r2*1.9); c = mix(c, vec3(.75,.02,.10), hv*clamp(hurt,0.,1.)*.75); c = mix(c, vec3(.45,.0,.06)*(.6+.4*sin(time*6.)), hv*low*.6);
      c += (fract(sin(dot(gl_FragCoord.xy+time*60., vec2(12.9898,78.233)))*43758.5453)-.5)/160.; o = vec4(c,1.); }`,
    { t: { value: null }, bl: { value: null }, ry: { value: null }, res: { value: new Vector2() }, time: U.uTime, hurt: { value: 0 }, flash: { value: 0 }, ab: { value: 0 }, dim: { value: 0 }, gray: { value: 0 }, dawn: U.uDawn, fc: { value: this.flashCol }, low: { value: 0 } });
  constructor(public canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false });
    const r = this.renderer; r.toneMapping = NoToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap; r.info.autoReset = false; r.setPixelRatio(1);
    this.qs.add(this.quad); this.quad.frustumCulled = false; addEventListener('resize', () => this.resize()); this.resize();
  }
  setQuality(q: Quality) { this.quality = q; this.fr = -1; this.resize(); }
  resize() {
    const dpr = Math.min(devicePixelRatio, this.quality === 'high' ? 1.5 : 1), k = this.scale * (this.quality === 'low' ? 0.75 : 1); const W = innerWidth, H = innerHeight;
    const w = Math.max(320, Math.round(W * dpr * k)), h = Math.max(200, Math.round(H * dpr * k)); this.renderer.setSize(Math.round(W * dpr), Math.round(H * dpr), false); this.canvas.style.width = W + 'px'; this.canvas.style.height = H + 'px';
    this.camera.aspect = W / H; this.camera.updateProjectionMatrix(); for (const t of [this.rt, this.rays, ...this.mips, ...this.upT]) t?.dispose();
    const mk = (a: number, b: number, o = {}) => new WebGLRenderTarget(a, b, { type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, ...o });
    this.rt = mk(w, h, { depthBuffer: true, samples: this.quality === 'low' ? 0 : this.quality === 'med' ? 2 : 4 }); this.rt.depthTexture = new DepthTexture(w, h, UnsignedIntType);
    this.mips = []; this.upT = []; for (let i = 0; i < LEVELS; i++) { const a = Math.max(2, w >> (i + 1)), b = Math.max(2, h >> (i + 1)); this.mips.push(mk(a, b)); if (i < LEVELS - 1) this.upT.push(mk(a, b)); }
    this.rays = mk(w >> 2, h >> 2); (this.final.uniforms['res']!.value as Vector2).set(w, h); U.uRes.value.set(w, h);
  }
  private blit(m: RawShaderMaterial, to: WebGLRenderTarget | null) { this.quad.material = m; this.renderer.setRenderTarget(to); this.renderer.render(this.qs, this.qc); }
  private ft = 16; private cool = 0; private fr = -1; private poor = 0; onPoor: () => void = () => {};
  render(dt: number) {
    const r = this.renderer; r.info.reset(); this.fr++; r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = this.quality === 'high' || this.fr % (this.quality === 'med' ? 2 : 3) === 0; U.uEye.value.copy(this.camera.position);
    r.setRenderTarget(this.rt); r.clear(); r.render(this.scene, this.camera);
    let src = this.rt.texture; let d = this.down.uniforms;
    for (let i = 0; i < LEVELS; i++) { d['t']!.value = src; (d['px']!.value as Vector2).set(1 / (src.image as { width: number }).width, 1 / (src.image as { height: number }).height); d['first']!.value = i === 0 ? 1 : 0; this.blit(this.down, this.mips[i]!); src = this.mips[i]!.texture; }
    const u = this.up.uniforms; let acc = this.mips[LEVELS - 1]!;
    for (let i = LEVELS - 2; i >= 0; i--) { u['t']!.value = acc.texture; u['b']!.value = this.mips[i]!.texture; (u['px']!.value as Vector2).set(1 / acc.width, 1 / acc.height); u['k']!.value = 0.95; this.blit(this.up, this.upT[i]!); acc = this.upT[i]!; }
    const sp = new Vector3().copy(SUN).multiplyScalar(500).add(this.camera.position).project(this.camera), fw = this.camera.getWorldDirection(new Vector3()).dot(SUN); const R = this.ray.uniforms;
    R['t']!.value = this.mips[0]!.texture; R['dz']!.value = this.rt.depthTexture; (R['sun']!.value as Vector2).set(sp.x * 0.5 + 0.5, sp.y * 0.5 + 0.5); R['on']!.value = this.quality === 'low' ? 0 : clamp((fw - 0.25) * 2.2); R['t']!.value = this.rt.texture; this.blit(this.ray, this.rays);
    const F = this.final.uniforms; F['t']!.value = this.rt.texture; F['bl']!.value = acc.texture; F['ry']!.value = this.rays.texture; F['hurt']!.value = this.hurt; F['flash']!.value = this.flash; F['ab']!.value = this.aberr; F['dim']!.value = this.dim; F['gray']!.value = this.gray; F['low']!.value = this.low; this.blit(this.final, null);
    this.hurt = damp(this.hurt, 0, 4, dt); this.flash = damp(this.flash, 0, 7, dt); this.aberr = damp(this.aberr, 0, 6, dt);
  }
  /** плавная подстройка разрешения под частоту кадров */
  adapt(ms: number) {
    if (!this.auto || document.hidden) return; this.ft = this.ft * 0.96 + Math.min(ms, 100) * 0.04; if (--this.cool > 0) return;
    if (this.ft > 24 && this.scale < 0.75) { this.poor++; if (this.poor > 3) { this.poor = 0; this.onPoor(); this.cool = 200; return; } } else if (this.ft < 18) this.poor = 0;
    if (this.ft > 21 && this.scale > 0.55) { this.scale = Math.max(0.55, this.scale - 0.12); this.cool = 90; this.resize(); }
    else if (this.ft < 12 && this.scale < 1) { this.scale = Math.min(1, this.scale + 0.08); this.cool = 240; this.resize(); }
  }
}
