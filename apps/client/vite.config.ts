import { readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { defineConfig, type Plugin } from 'vite';
// модели в сборке сжимаем сами: Vercel не сжимает .glb
const zip: Plugin = { name: 'glz', apply: 'build', closeBundle() { const d = 'dist/models/'; for (const f of readdirSync(d)) if (f.endsWith('.glb')) { writeFileSync(d + f.replace('.glb', '.glz'), gzipSync(readFileSync(d + f), { level: 9 })); rmSync(d + f); } } };
// метка сборки: после обновления браузер не смешивает старые модели с новым кодом
export default defineConfig({ plugins: [zip], define: { __V__: JSON.stringify(process.env.VERCEL_GIT_COMMIT_SHA?.slice(0, 8) ?? Date.now().toString(36)) }, build: { target: 'es2022', chunkSizeWarningLimit: 1500 } });
