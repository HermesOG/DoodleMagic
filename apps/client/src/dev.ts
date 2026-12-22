// Просмотр мира без игры: /?dev=x,y,z,yaw,pitch,dawn
import { Gfx } from './render/gfx'; import { Sky } from './render/sky'; import { Level } from './world/level'; import { makeNoise } from './render/noise'; import { U } from './render/uniforms';
export async function dev(canvas: HTMLCanvasElement, q: string) {
  const g = new Gfx(canvas); g.auto = false; U.uNoise.value = makeNoise(); const sky = new Sky(g.scene, g.renderer), lv = new Level(); await lv.load(g.scene, () => {}); (window as never as Record<string, unknown>)['D'] = { g, sky, lv, U };
  const set = (s: string) => { const [x, y, z, yaw, pit, dawn] = s.split(',').map(Number) as [number, number, number, number, number, number]; g.camera.position.set(x, y, z); g.camera.rotation.set(pit, yaw, 0, 'YXZ'); sky.setDawn(dawn || 0); sky.updateEnv(g.scene); };
  (window as never as Record<string, unknown>)['view'] = set; set(q); let t0 = performance.now(); const loop = (t: number) => { requestAnimationFrame(loop); const dt = Math.min(0.05, (t - t0) / 1000); t0 = t; U.uTime.value += dt; lv.update(U.uTime.value); g.render(dt); (window as never as Record<string, unknown>)['__f'] = ((window as never as Record<string, number>)['__f'] ?? 0) + 1; }; requestAnimationFrame(loop);
}
