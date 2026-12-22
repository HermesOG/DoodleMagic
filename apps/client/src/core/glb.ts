import { GLTFLoader, type GLTF } from 'three/addons/loaders/GLTFLoader.js';
declare const __V__: string;
/** В собранной игре модели лежат сжатыми (.glz): грузить почти втрое меньше. */
export async function loadGlb(name: string, onP: (bytes: number) => void = () => {}): Promise<GLTF> {
  const r = await fetch(`/models/${name}.${import.meta.env.PROD ? 'glz' : 'glb'}?v=${__V__}`); if (!r.ok || !r.body) throw new Error(`модель ${name}: ${r.status}`); let n = 0;
  const count = new TransformStream<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>({ transform(c, k) { onP((n += c.byteLength)); k.enqueue(c); } }); let s: ReadableStream = r.body.pipeThrough(count); if (import.meta.env.PROD) s = s.pipeThrough(new DecompressionStream('gzip'));
  return new GLTFLoader().parseAsync(await new Response(s).arrayBuffer(), '/models/');
}
