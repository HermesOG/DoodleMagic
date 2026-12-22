import { Color, Vector2, Vector3, type IUniform, type Material, type Texture } from 'three';
/** Общие величины мира: один объект на все шейдеры. */
/** где видно затмение */
export const SUN = new Vector3(0, 0.235, -1).normalize();
/** откуда светит (чуть выше, чтобы тени были читаемыми) */
export const LIGHT = new Vector3(0, 0.40, -1).normalize();
export const U = {
  uTime: { value: 0 } as IUniform<number>,
  uSun: { value: SUN } as IUniform<Vector3>,
  uSunCol: { value: new Color(1.0, 0.55, 0.28) } as IUniform<Color>,
  uAmbTop: { value: new Color() } as IUniform<Color>,
  uAmbBot: { value: new Color() } as IUniform<Color>,
  uLamp: { value: new Color(1.0, 0.56, 0.2) } as IUniform<Color>,
  uFogA: { value: new Color() } as IUniform<Color>,
  uFogB: { value: new Color() } as IUniform<Color>,
  uDawn: { value: 0 } as IUniform<number>,
  uLM: { value: null } as IUniform<Texture | null>,
  uNoise: { value: null } as IUniform<Texture | null>,
  uRes: { value: new Vector2(1, 1) } as IUniform<Vector2>,
  uEye: { value: new Vector3() } as IUniform<Vector3>,
};
export const FOG_GLSL = /* glsl */ `
uniform vec3 uFogA, uFogB, uSun; 
vec3 worldFog(vec3 col, vec3 wp, vec3 eye){
  vec3 d = wp - eye; float L = length(d); vec3 r = d / max(L, .001);
  float h = max(0., -min(wp.y, eye.y)) * .02 + 1.; 
  float f = 1. - exp(-L * .0046 * h - max(0., -wp.y - 6.) * .02 * smoothstep(20., 90., L));
  float s = pow(max(dot(r, uSun), 0.), 5.);
  return mix(col, mix(uFogA, uFogB, s), clamp(f, 0., 1.));
}`;
const NOISE = /* glsl */ `uniform sampler2D uNoise;`;
export interface PatchOpts { lm?: boolean; weather?: boolean; uv?: number; dissolve?: IUniform<number>; rim?: number; sway?: boolean; world?: boolean; flash?: IUniform<number>; frost?: IUniform<number>; tint?: string; }
/** Добавляет к стандартному материалу запечённый свет, цвет неба, туман, износ, растворение. */
export function patch<T extends Material>(m: T, o: PatchOpts = {}): T {
  m.onBeforeCompile = (s) => {
    for (const k of ['uTime', 'uSun', 'uSunCol', 'uAmbTop', 'uAmbBot', 'uLamp', 'uFogA', 'uFogB', 'uLM', 'uNoise'] as const) s.uniforms[k] = U[k];
    if (o.rim) s.uniforms['uRim'] = { value: o.rim };
    if (o.dissolve) s.uniforms['uDis'] = o.dissolve;
    if (o.flash) s.uniforms['uFlash'] = o.flash;
    if (o.frost) s.uniforms['uFrost'] = o.frost;
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vWP; varying vec3 vWN; varying vec3 vOP; ${o.lm ? 'attribute vec2 uv1; varying vec2 vLM;' : ''} uniform float uTime;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n vOP = position; ${o.lm ? 'vLM = uv1;' : ''}`)
      .replace('#include <project_vertex>', `#include <project_vertex>
        { vec4 w = vec4(transformed, 1.); vec3 wn = objectNormal;
        #ifdef USE_INSTANCING
          w = instanceMatrix * w; wn = mat3(instanceMatrix) * wn;
        #endif
        w = modelMatrix * w; vWP = w.xyz; vWN = normalize(mat3(modelMatrix) * wn); }`);
    let f = s.fragmentShader;
    f = f.replace('#include <common>', `#include <common>
      varying vec3 vWP; varying vec3 vWN; varying vec3 vOP; uniform vec3 uSunCol, uAmbTop, uAmbBot, uLamp; uniform float uTime; ${o.lm ? 'varying vec2 vLM; uniform sampler2D uLM;' : ''}
      ${NOISE} ${FOG_GLSL} ${o.rim ? 'uniform float uRim;' : ''} ${o.dissolve ? 'uniform float uDis;' : ''} ${o.flash ? 'uniform float uFlash;' : ''} ${o.frost ? 'uniform float uFrost;' : ''}`);
    if (o.weather) f = f.replace('#include <map_fragment>', `#include <map_fragment>
      { vec2 nu = abs(vWN.y) > .6 ? vWP.xz : vec2(vWP.x + vWP.z, vWP.y); float n1 = texture2D(uNoise, nu * .021).r, n2 = texture2D(uNoise, nu * .11).g;
        float dirt = smoothstep(.45, .8, n1 * .7 + n2 * .4); diffuseColor.rgb *= mix(vec3(1.06), vec3(.70, .66, .60), dirt * .75);
        float base = exp(-max(0., vWP.y) * 1.2) * step(abs(vWN.y), .6); diffuseColor.rgb *= 1. - .35 * base * n2 * 1.4; }`);
    if (o.dissolve) f = f.replace('#include <alphatest_fragment>', `#include <alphatest_fragment>
      float dn = texture2D(uNoise, vOP.xy * .55 + vOP.z * .31).r * .6 + texture2D(uNoise, vOP.zy * 1.3).g * .4; float dEdge = dn - uDis * 1.05; if (uDis > .001 && dEdge < 0.) discard;`);
    f = f.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      { vec3 wn = normalize(vWN) * (gl_FrontFacing ? 1. : -1.);
        #ifdef USE_NORMALMAP
          wn = normalize(mix(wn, inverseTransformDirection(normal, viewMatrix), .8));
        #endif
        vec3 amb = mix(uAmbBot, uAmbTop, wn.y * .5 + .5) + uSunCol * .22 * pow(max(dot(wn, normalize(uSun * vec3(1., .3, 1.))), 0.), 1.5);
        ${o.lm ? `vec3 lm = texture2D(uLM, vLM).rgb; lm *= lm; float fl = .92 + .08 * sin(uTime * 7. + vWP.x * .3) * sin(uTime * 4.3 + vWP.z * .4);
        vec3 ind = amb * lm.r + uLamp * lm.g * 3.4 * fl + uSunCol * lm.b * 1.5; reflectedLight.indirectSpecular *= clamp(lm.r * 1.5, 0., 1.);`
        : 'vec3 ind = amb;'}
        reflectedLight.indirectDiffuse = ind * diffuseColor.rgb * (1. - metalnessFactor * .7);
        ${o.lm ? 'reflectedLight.directDiffuse = min(reflectedLight.directDiffuse, vec3(2.2));' : 'vec3 dd = reflectedLight.directDiffuse; reflectedLight.directDiffuse = dd / (1. + max(0., max(dd.r, max(dd.g, dd.b)) - .35) * 1.3); reflectedLight.directSpecular = min(reflectedLight.directSpecular, vec3(1.2));'} }`);
    f = f.replace('#include <opaque_fragment>', `
      ${o.rim ? `{ float r = pow(1. - clamp(dot(nonPerturbedNormal, normalize(vViewPosition)), 0., 1.), 3.); outgoingLight += (uSunCol * .9 * pow(max(dot(normalize(vWP - cameraPosition), uSun), 0.), 1.5) + uAmbTop * 1.2) * r * uRim; }` : ''}
      ${o.frost ? 'outgoingLight = mix(outgoingLight, vec3(.35, .75, 1.) * (.25 + .9 * pow(1. - clamp(dot(nonPerturbedNormal, normalize(vViewPosition)), 0., 1.), 2.)) + outgoingLight * .4, uFrost);' : ''}
      ${o.flash ? 'outgoingLight = mix(outgoingLight, vec3(1.6, 1.35, 1.2), uFlash);' : ''}
      ${o.dissolve ? 'if (uDis > .001) outgoingLight += vec3(4., .7, .5) * smoothstep(.10, .0, dEdge);' : ''}
      outgoingLight = min(outgoingLight, vec3(9.)); outgoingLight = worldFog(outgoingLight, vWP, cameraPosition);
      #include <opaque_fragment>`);
    s.fragmentShader = f;
  };
  m.customProgramCacheKey = () => JSON.stringify([o.lm, o.weather, !!o.dissolve, !!o.rim, !!o.flash, !!o.frost]);
  return m;
}
