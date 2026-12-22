import { BackSide, Color, Mesh, PlaneGeometry, PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, type WebGLRenderer, type WebGLRenderTarget } from 'three';
import { FOG_GLSL, U } from './uniforms';
import { lerp } from '../core/math';
const C = (h: string) => new Color(h);
/** Небо затмения. uDawn: 0 — полное затмение, 1 — рассвет. */
export class Sky {
  dome: Mesh; sea: Mesh; dawn = 0; private envK = { value: 0 }; private env = new Scene(); private pm: PMREMGenerator; private envRt: WebGLRenderTarget | null = null; envKey = -1;
  constructor(scene: Scene, private r: WebGLRenderer) {
    const mat = new ShaderMaterial({
      side: BackSide, depthWrite: false, uniforms: { uTime: U.uTime, uSun: U.uSun, uDawn: U.uDawn, uNoise: U.uNoise, uEnvK: this.envK },
      vertexShader: `varying vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position*100.,1.); gl_Position = p.xyww; }`,
      fragmentShader: /* glsl */ `varying vec3 d; uniform float uTime, uDawn, uEnvK; uniform vec3 uSun; uniform sampler2D uNoise;
      float n(vec2 p){ return texture2D(uNoise,p).r; }
      void main(){ vec3 r = normalize(d); float h = r.y; float sd = max(dot(r,uSun),0.); vec3 az = normalize(vec3(r.x,0.,r.z)+1e-5); float side = max(dot(az, normalize(vec3(uSun.x,0.,uSun.z)))*.5+.5, 0.);
        vec3 zen = mix(vec3(.012,.018,.060), vec3(.055,.20,.52), uDawn), mid = mix(vec3(.030,.070,.150), vec3(.24,.42,.68), uDawn), hor = mix(mix(vec3(.055,.11,.18), vec3(.62,.20,.10), pow(side,2.2)), mix(vec3(.56,.52,.62), vec3(1.15,.60,.30), pow(side,2.0)), uDawn);
        vec3 c = mix(hor, mid, smoothstep(-.05,.28,h)); c = mix(c, zen, smoothstep(.12,.85,h));
        // звёзды
        vec2 sp = r.xz/(1.2+abs(r.y))*7.; float s = texture2D(uNoise, sp*.23).a; float tw = .6+.4*sin(uTime*2.+s*90.); vec2 g = fract(sp*18.)-.5; vec2 id = floor(sp*18.); float hs = fract(sin(dot(id,vec2(127.1,311.7)))*43758.5453); float star = smoothstep(.16,.0,length(g-(vec2(fract(hs*37.),fract(hs*91.))-.5)*.6))*step(.93,hs); c += star*vec3(.8,.9,1.2)*(1.-uDawn)*smoothstep(.02,.3,h)*(.5+fract(hs*57.))*tw;
        // полярная вуаль — бирюзовая
        float au = n(vec2(az.x*.35+az.z*.21+uTime*.004, .3)); float bd = (h-.38-au*.22)*7., band = exp(-bd*bd); float cur = pow(n(vec2(atan(r.x,r.z)*.9+uTime*.006, h*.10+.1)),2.2); c += vec3(.03,.34,.32)*band*cur*1.8*(1.-uDawn)*(1.-side*.7);
        // затмение
        vec3 ux = normalize(cross(vec3(0,1,0),uSun)), uy = cross(uSun,ux); vec2 p = vec2(dot(r,ux),dot(r,uy)); float front = step(0.,dot(r,uSun)); float R = .125; float q = length(p)/R; float a = atan(p.y,p.x);
        vec2 off = vec2(-.55,.62)*uDawn*uDawn*3.4+vec2(-.05,.06)*uDawn; float moon = length(p/R-off); 
        float ray = n(vec2(a*.318*2.+uTime*.004, .12+uTime*.003))*.6+n(vec2(a*.318*5.-uTime*.007,.63))*.55; float fl = pow(ray,2.4);
        vec3 cor = vec3(1.,.38,.11)*1.7*exp(-(q-1.)*(5.2-3.4*fl))*step(1.,q)*(0.45+fl*2.2) + vec3(1.,.74,.44)*3.6*exp(-(q-1.)*22.)*step(.995,q); 
        cor += vec3(1.,.34,.12)*.30*exp(-(q-1.)*.75)*smoothstep(.9,1.2,q);
        float disc = smoothstep(1.,.985,q); vec3 sunc = vec3(1.,.80,.48)*mix(5.,3.4,uDawn); float lit = smoothstep(1.0,1.03,moon);
        vec3 black = vec3(.004,.004,.010)+vec3(.9,.15,.2)*.05*pow(clamp(q,0.,1.),8.);
        c = mix(c + cor*front*mix(1.,.55,uDawn), mix(black, sunc, lit*step(.001,uDawn)), disc*front*(1.-smoothstep(.55,.9,uDawn)*0.));
        c += vec3(1.,.55,.24)*uDawn*.30*pow(sd,40.)+vec3(1.,.5,.22)*uDawn*.08*pow(sd,5.);
        // перистые облака
        vec2 cp = r.xz/(abs(h)+.16); float cl = n(cp*.035+vec2(uTime*.0012,0.))*.65+n(cp*.09-vec2(uTime*.002,.2))*.45; float cm = smoothstep(.52,.86,cl)*smoothstep(.015,.16,h); vec3 cc = mix(vec3(.05,.08,.15), vec3(.95,.34,.15), pow(sd,2.5)*.9); cc = mix(cc, mix(vec3(.86,.72,.80), vec3(1.5,.86,.52), pow(sd,2.)), uDawn); 
        c = mix(c, cc+c*.35, cm*.62*(1.-disc*front));
        c *= mix(1.,.62,uDawn); if(uEnvK>.5) c = min(c, vec3(1.6)); gl_FragColor = vec4(c,1.); }`,
    });
    this.dome = new Mesh(new SphereGeometry(1, 48, 32), mat); this.dome.frustumCulled = false; this.dome.renderOrder = -10; scene.add(this.dome);
    const sm = new ShaderMaterial({
      uniforms: { uTime: U.uTime, uSun: U.uSun, uDawn: U.uDawn, uNoise: U.uNoise, uFogA: U.uFogA, uFogB: U.uFogB }, transparent: false,
      vertexShader: `varying vec3 w; void main(){ w = (modelMatrix*vec4(position,1.)).xyz; gl_Position = projectionMatrix*viewMatrix*vec4(w,1.); }`,
      fragmentShader: /* glsl */ `varying vec3 w; uniform float uTime, uDawn; uniform sampler2D uNoise; uniform vec3 uSun_; ${FOG_GLSL}
      float H(vec2 p){ return texture2D(uNoise,p*.0021+uTime*.0008).r*.62+texture2D(uNoise,p*.0067-uTime*.0011).r*.30+texture2D(uNoise,p*.021+uTime*.002).g*.13; }
      void main(){ vec2 p = w.xz; float h = H(p); vec2 sd = normalize(uSun.xz)*16.; float hl = H(p+sd); float lit = clamp((h-hl)*3.4+.42,0.,1.); vec3 e = normalize(w-cameraPosition); float s = pow(max(dot(e,uSun),0.),3.);
        vec3 dk = mix(vec3(.020,.038,.085), vec3(.30,.34,.54), uDawn), lt = mix(mix(vec3(.10,.17,.27),vec3(1.25,.42,.17),clamp(s*1.6,0.,1.)), mix(vec3(.86,.70,.72),vec3(1.45,.88,.52),s), uDawn);
        vec3 c = mix(dk, lt, lit*smoothstep(.25,.75,h)+.10); c = mix(c*.55, c, smoothstep(.2,.55,h));
        float L = length(w.xz-cameraPosition.xz); vec3 fg = mix(uFogA,uFogB,pow(max(dot(e,uSun),0.),5.)); vec3 hz = mix(mix(vec3(.055,.11,.18), vec3(.62,.20,.10), pow(max(dot(normalize(vec3(e.x,0.,e.z)),normalize(vec3(uSun.x,0.,uSun.z)))*.5+.5,0.),2.2)), mix(vec3(.56,.52,.62), vec3(1.15,.60,.30), pow(max(dot(normalize(vec3(e.x,0.,e.z)),normalize(vec3(uSun.x,0.,uSun.z)))*.5+.5,0.),1.6)), uDawn); c = mix(c, hz, smoothstep(120.,760.,L)); c *= mix(1.,.62,uDawn); gl_FragColor = vec4(c,1.); }`.replace('uniform vec3 uSun_;', ''),
    });
    this.sea = new Mesh(new PlaneGeometry(2600, 2600).rotateX(-Math.PI / 2), sm); this.sea.position.y = -58; scene.add(this.sea);
    this.pm = new PMREMGenerator(r); this.setDawn(0);
  }
  setDawn(k: number) {
    this.dawn = k; U.uDawn.value = k; const e = k * k * (3 - 2 * k); const mix = (t: Color, a: string, b: string, m: number) => t.copy(C(a)).lerp(C(b), e).multiplyScalar(m);
    mix(U.uAmbTop.value, '#5f86c4', '#a9c0ee', lerp(0.62, 0.74, e)); mix(U.uAmbBot.value, '#33406b', '#c79a86', lerp(0.42, 0.46, e));
    U.uSunCol.value.copy(C('#ff8b45')).lerp(C('#ffd29a'), e); mix(U.uFogA.value, '#1b3a5c', '#8f9cc4', lerp(0.62, 0.34, e)); mix(U.uFogB.value, '#e0602c', '#ffb068', lerp(0.75, 0.46, e));
  }
  /** обновить карту отражений, когда небо заметно изменилось */
  updateEnv(scene: Scene) {
    const k = Math.round(this.dawn * 12); if (k === this.envKey) return; this.envKey = k; const d = this.dome.clone(); this.envK.value = 1; this.env.add(d); const rt = this.pm.fromScene(this.env, 0.02, 0.1, 200); this.env.remove(d); this.envK.value = 0;
    this.envRt?.dispose(); /* освобождать надо весь холст: у его текстуры dispose ничего не чистит */ this.envRt = rt; scene.environment = rt.texture; scene.environmentIntensity = 1;
  }
}
