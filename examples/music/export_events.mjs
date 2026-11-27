// 从页面导出音效事件和章节时间，写到 audio/events.json，给 music.py 合成配乐和音效用。
import { loadPlaywright } from '../../scripts/sheet.mjs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import fs from 'node:fs';
import path from 'node:path';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { chromium } = loadPlaywright();
const b = await chromium.launch({ headless: true });
const p = await (await b.newContext({ viewport: { width: 1920, height: 1080 } })).newPage();
p.on('pageerror', (e) => console.error('[pageerror]', e.message));
await p.goto(pathToFileURL(path.join(root, 'index.html')).href);
await p.evaluate(() => window.ready);
const ev = await p.evaluate(() => ({ sfx: window.SFX, world: window.__world, segs: window.TIMELINE.map((s) => ({ id: s.id, start: s.start, end: s.end })) }));
ev.sfx.sort((a, c) => a.t - c.t);
fs.writeFileSync(path.join(root, 'audio', 'events.json'), JSON.stringify(ev, null, 1));
const count = {}; ev.sfx.forEach((e) => (count[e.type] = (count[e.type] || 0) + 1));
console.log('events', ev.sfx.length, JSON.stringify(count), 'duration', ev.world.duration);
console.log('chapters', ev.world.chapters.map((c) => `${c.t.toFixed(2)} ${c.label}`).join(' | '));
await b.close();
