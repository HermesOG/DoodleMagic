import { chromium } from 'playwright-core';
// node sky.mjs [url] : смотрит на небо по кругу и ищет «битые» точки: чёрный пиксель в ярком ореоле
const url = process.argv[2] ?? 'http://localhost:5173/?bot=1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', ...(process.env.NV ? ['--force_high_performance_gpu'] : [])] });
const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); await p.goto(url); await p.waitForFunction(() => window.G && window.menu, null, { timeout: 50000, polling: 200 });
await p.evaluate(() => { G.input.lock = () => {}; G.input.free = true; G.gfx.auto = false; menu.onPlay(false); G.player.hurt = () => false; }); await p.waitForTimeout(700);
await p.addStyleTag({ content: 'body > *:not(canvas), #ui, .hud { visibility: hidden !important }' }); let all = 0;
const see = async (yaw, pitch, dawn) => { await p.evaluate(({ yaw, pitch }) => { G.player.pos.set(0, 0.05, 9); G.player.vel.set(0, 0, 0); G.player.yaw = yaw; G.player.pitch = pitch; G.enemies.clear(); }, { yaw, pitch }); await p.waitForTimeout(140); const s = (await p.screenshot({ type: 'png' })).toString('base64');
  const bad = await p.evaluate(async (s) => { const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data, w = c.width, L = (i) => d[i * 4] + d[i * 4 + 1] + d[i * 4 + 2]; const o = []; for (let y = 4; y < c.height - 4; y++) for (let q = 4; q < w - 4; q++) { const i = y * w + q; if (L(i) < 40 && L(i - 3) > 540 && L(i + 3) > 540) o.push([q, y]); } return o; }, s); all += bad.length; if (bad.length) console.log('yaw', yaw.toFixed(2), 'pitch', pitch, 'точек', bad.length, JSON.stringify(bad.slice(0, 4))); };
const back = await p.evaluate(() => { const s = G.gfx.scene.children.map((m) => m.material?.uniforms?.uSun?.value).find(Boolean); return s ? Math.atan2(s.x, s.z) : 0; }); console.log('спиной к солнцу yaw', back.toFixed(3));
for (const pt of [0.15, 0.45, 0.8]) for (const dy of [-0.02, -0.007, 0, 0.003, 0.011, 0.02]) await see(back + dy, pt); for (let i = 0; i < 12; i++) await see(back + 0.4 + i * 0.5, 0.35);
console.log('битых точек всего', all); await b.close();
