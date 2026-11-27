#!/usr/bin/env node
// 把「时间 → 画面」的网页逐帧渲染成 MP4：Playwright 无头 Chromium 截图 → ffmpeg 编码 →（可选）混入音轨。
//
// 页面契约（二选一）：
//   seek 模式（默认，推荐）：页面提供 window.seek(t)，按秒把 t 时刻的画面画好（可返回 Promise）；
//                           可选 window.DURATION（秒）、window.ready（Promise，素材加载完成）。
//                           CSS/WAAPI 动画会被自动暂停并对齐到 t，所以也能用。
//   clock 模式（兜底）：页面用 requestAnimationFrame / setTimeout 自己跑，脚本用虚拟时钟逐帧推进。
//
// 用法：
//   node render.mjs page.html -o out.mp4 [--size 1920x1080] [--fps 30] [--duration 60]
//        [--from 0 --to 10] [--scale 0.5] [--workers 4] [--audio mix.wav]
//        [--stills 0,2.5,7] [--subframes 4] [--mode seek|clock] [--crf 18]
//   --scale 0.5    半分辨率小样（布局不变，只降像素），改稿阶段用
//   --subframes 4  每帧采 4 个子帧做运动模糊（慢 4 倍，终版再开）
//
// 关键帧模式（不出视频，只截 PNG 并拼联络表，先看分镜用）：
//   --stills 1.5,3.2:付费弹窗,5      指定时间点；冒号后是联络表上的标签（可省）
//   --every 0.5 [--from 10 --to 30]  每隔 N 秒截一张（比如每拍一张，查卡点和拥挤）
//   --dir build/stills               输出目录（默认 <页面目录>/build/stills；每次先清空旧图）
//   --per-sheet 24                   每张联络表最多几格，超出自动分成多张
//   --workers 4                      多路并行截图
//
// 检查：
//   --check-text 5,20,41 [--min-px 32]   这些时刻屏幕上小于 32px 的文字（按镜头缩放后的实际像素算）；也可配合 --every
//   （文字「可见」按不透明度 ≥ 0.35 算：做淡出时低于它就不算要读的字）
// 其他：
//   --serve [--root 目录]            用本地 http 服务打开页面（默认根目录是页面所在目录），页面里可以直接 fetch JSON
//   --export-events audio/events.json  导出页面登记的音效事件 window.SFX（[{type, t, …}]），给配乐脚本用
//   --gl [metal|swiftshader]         WebGL 页面（three.js）必须加，否则建不出 WebGL 上下文；默认 metal（本机 GPU）
import { spawn, execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { once } from 'node:events';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import { pathToFileURL } from 'node:url';
import { makeSheet, loadPlaywright } from './sheet.mjs';

function parseArgs(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k.startsWith('--')) {
      const key = k.slice(2);
      const v = argv[i + 1];
      if (v === undefined || v.startsWith('--')) a[key] = true; else { a[key] = v; i++; }
    } else if (k === '-o') { a.out = argv[++i]; } else a._.push(k);
  }
  return a;
}

const args = parseArgs(process.argv.slice(2));
const pageArg = args.page || args._[0];
if (!pageArg) { console.error('用法: node render.mjs page.html -o out.mp4 [选项]，见文件头注释'); process.exit(1); }
let url = /^https?:|^file:/.test(pageArg) ? pageArg : pathToFileURL(path.resolve(pageArg)).href;
let server = null;
if (args.serve && !/^https?:/.test(pageArg)) {
  const root = path.resolve(args.root || path.dirname(path.resolve(pageArg)));
  const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.svg': 'image/svg+xml', '.gif': 'image/gif', '.webp': 'image/webp', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.mp4': 'video/mp4' };
  server = http.createServer((req, res) => {
    const f = path.join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!f.startsWith(root)) { res.writeHead(403); return res.end(); }
    fs.readFile(f, (err, buf) => { if (err) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'content-type': types[path.extname(f).toLowerCase()] || 'application/octet-stream' }); res.end(buf); });
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  url = `http://127.0.0.1:${server.address().port}/` + path.relative(root, path.resolve(pageArg)).split(path.sep).map(encodeURIComponent).join('/');
}
const finish = async (code = 0) => { await browser.close(); if (server) server.close(); process.exit(code); };
const [W, H] = String(args.size || '1920x1080').split('x').map(Number);
const fps = Number(args.fps || 30);
const scale = Number(args.scale || 1);
const sub = Math.max(1, Number(args.subframes || 1));
const mode = args.mode || 'seek';
const crf = String(args.crf || 18);
const out = path.resolve(args.out || path.join(path.dirname(path.resolve(pageArg)), 'out.mp4'));
const workers = Math.max(1, Number(args.workers || Math.min(4, Math.floor(os.cpus().length / 2))));

const { chromium } = loadPlaywright();
// --gl：WebGL 页面（three.js 等）要加，默认启动参数下无头 Chromium 建不出 WebGL 上下文。metal 用本机 GPU（快），swiftshader 走 CPU 软件渲染（慢但稳）。
const glArgs = !args.gl ? [] : String(args.gl) === 'swiftshader' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--use-angle=metal'];
const browser = await chromium.launch({ headless: true, args: ['--force-color-profile=srgb', '--disable-lcd-text', '--font-render-hinting=none', ...glArgs] });
const ctxOpts = { viewport: { width: W, height: H }, deviceScaleFactor: scale };

async function openPage() {
  const ctx = await browser.newContext(ctxOpts);
  const page = await ctx.newPage();
  page.on('pageerror', e => console.error('[page error]', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('[console]', m.text()); });
  // 虚拟时钟装上后默认仍随真实时间走，要先暂停，之后只靠 runFor 逐帧推进
  if (mode === 'clock') { await page.clock.install({ time: 0 }); await page.clock.pauseAt(1000); }
  await page.goto(url, { waitUntil: 'load' });
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map(i => (i.decode ? i.decode().catch(() => {}) : null)));
    if (window.ready) await window.ready;
  });
  return { ctx, page };
}

async function seekTo(page, t) {
  if (mode === 'clock') return; // clock 模式由调用方推进时间
  await page.evaluate(async (t) => {
    for (const an of (document.getAnimations ? document.getAnimations() : [])) { an.pause(); an.currentTime = t * 1000; }
    if (typeof window.seek === 'function') await window.seek(t);
    await new Promise(r => requestAnimationFrame(() => r()));
  }, t);
}

const probe = await openPage();
let duration = Number(args.duration || 0) || await probe.page.evaluate(() => window.DURATION || 0);
if (mode === 'seek' && !(await probe.page.evaluate(() => typeof window.seek === 'function'))) {
  console.error('页面没有 window.seek(t)。要么补上，要么用 --mode clock。');
}

// ---------- 导出音效事件 ----------
if (args['export-events']) {
  const ev = await probe.page.evaluate(() => ({ sfx: (window.SFX || []).slice().sort((a, b) => a.t - b.t), duration: window.DURATION || null }));
  const f = path.resolve(String(args['export-events']));
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, JSON.stringify(ev, null, 1));
  const count = {}; ev.sfx.forEach(e => (count[e.type] = (count[e.type] || 0) + 1));
  console.log(`音效事件 ${ev.sfx.length} 个 → ${f}  ` + Object.entries(count).map(([k, v]) => `${k}×${v}`).join(' '));
  if (!ev.sfx.length) console.log('页面没有 window.SFX：在初始化时用 window.SFX.push({type, t}) 登记音效事件');
  await finish(0);
}

// ---------- 文字尺寸检查 ----------
if (args['check-text']) {
  const minPx = Number(args['min-px'] || 32);
  let ts = String(args['check-text']) === 'true' ? [] : String(args['check-text']).split(',').map(Number);
  if (args.every) { const step = Number(args.every), a = Number(args.from || 0), b = Number(args.to || duration); for (let t = a; t <= b + 1e-6; t += step) ts.push(+t.toFixed(3)); }
  const hits = [];   // 每个时刻的小字
  for (const t of ts) {
    await seekTo(probe.page, t);
    const small = await probe.page.evaluate((minPx) => {
      const out = new Map(), W = innerWidth, H = innerHeight;
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walker.nextNode())) {
        if (!n.textContent.trim()) continue;
        const el = n.parentElement; if (!el) continue;
        let e = el, op = 1, hidden = false;
        while (e && e !== document.documentElement) { const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') { hidden = true; break; } op *= parseFloat(cs.opacity); e = e.parentElement; }
        if (hidden || op < 0.35) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1 || r.right < 0 || r.bottom < 0 || r.left > W || r.top > H) continue;
        const fs = parseFloat(getComputedStyle(el).fontSize);
        let px;
        if (el instanceof SVGElement && el.getScreenCTM) { const m = el.getScreenCTM(); px = fs * Math.hypot(m.a, m.b); }
        else { let k = 1, p = el; while (p && p !== document.body) { const tf = getComputedStyle(p).transform; if (tf && tf !== 'none') { const mm = new DOMMatrix(tf); k *= Math.hypot(mm.a, mm.b); } p = p.parentElement; } px = fs * k; }
        if (px < minPx) {
          const block = el.closest('div,p,li,td,section,text,h1,h2,h3') || el;
          const key = block.textContent.trim().replace(/\s+/g, ' ').slice(0, 28);
          if (!out.has(key) || out.get(key) > px) out.set(key, px);
        }
      }
      return [...out].map(([text, px]) => ({ text, px: Math.round(px * 10) / 10 }));
    }, minPx);
    for (const x of small) hits.push({ t, ...x });
  }
  // 同一段文字在相邻采样里连续偏小，合并成一个时间段（镜头移动时同一标注会被反复报）
  const step = ts.length > 1 ? Math.min(...ts.slice(1).map((t, i) => t - ts[i]).filter(d => d > 0)) : 1;
  const spans = new Map();
  for (const h of hits.sort((a, b) => a.t - b.t)) {
    const list = spans.get(h.text) || []; const last = list[list.length - 1];
    if (last && h.t - last.t1 <= step * 1.5 + 1e-6) { last.t1 = h.t; last.px = Math.min(last.px, h.px); } else list.push({ t0: h.t, t1: h.t, px: h.px });
    spans.set(h.text, list);
  }
  const rows = [...spans].flatMap(([text, list]) => list.map(sp => ({ text, ...sp, dur: sp.t1 - sp.t0 + (ts.length > 1 ? step : 0) }))).sort((a, b) => a.t0 - b.t0);
  for (const r of rows) console.log(`${r.t0.toFixed(1)}–${(r.t1).toFixed(1)}s（约 ${r.dur.toFixed(1)} 秒）「${r.text}」最小 ${r.px}px`);
  const long = rows.filter(r => r.dur >= 1);
  console.log(rows.length ? `共 ${rows.length} 段偏小，其中持续 1 秒以上的 ${long.length} 段。一闪而过的（镜头移动途中）可以不管，持续停留又要读的字放大或推近镜头。`
    : `检查了 ${ts.length} 个时刻，没有小于 ${minPx}px 的文字。`);
  await finish(0);
}

// ---------- 只截关键帧 ----------
if (args.stills || args.every) {
  if (mode === 'clock') { console.error('关键帧模式只支持 seek 模式'); process.exit(1); }
  let items;
  if (args.every) {
    const step = Number(args.every), a = Number(args.from || 0), b = Number(args.to || duration);
    items = []; for (let t = a; t <= b + 1e-6; t += step) items.push({ t: +t.toFixed(3) });
  } else {
    items = String(args.stills).split(',').map(x => { const [t, ...lab] = x.split(':'); return { t: Number(t), label: lab.join(':') || null }; });
  }
  const dir = path.resolve(args.dir || (args.out ? out.replace(/\.mp4$/, '') + '_stills' : path.join(path.dirname(path.resolve(pageArg)), 'build', 'stills')));
  fs.mkdirSync(dir, { recursive: true });
  for (const f of fs.readdirSync(dir)) if (/\.(png|jpg)$/.test(f)) fs.rmSync(path.join(dir, f)); // 清掉上一轮的图，避免混进新联络表
  items.forEach((it, i) => { it.file = path.join(dir, `${String(i).padStart(3, '0')}_${it.t.toFixed(2)}s.png`); });
  const nP = Math.min(workers, items.length);
  const pages = [probe, ...(await Promise.all(Array.from({ length: nP - 1 }, () => openPage())))];
  await Promise.all(pages.map(async ({ page }, w) => {
    for (let i = w; i < items.length; i += nP) { await seekTo(page, items[i].t); await page.screenshot({ path: items[i].file }); }
  }));
  const nSheets = Math.ceil(items.length / Number(args['per-sheet'] || 24)), per = Math.ceil(items.length / nSheets), sheets = [];
  for (let k = 0; k < items.length; k += per) {
    const part = items.slice(k, k + per);
    const name = items.length > per ? `contact-${String(k / per + 1).padStart(2, '0')}.jpg` : 'contact.jpg';
    sheets.push(await makeSheet(browser, part.map(it => ({ file: it.file, label: it.label ? `${it.label} ${it.t.toFixed(2)}s` : `${it.t.toFixed(2)}s` })),
      path.join(dir, name), { cols: Math.min(4, part.length), aspect: W / H, cellW: W >= H ? 640 : 360 }));
  }
  console.log(`stills → ${dir}（${items.length} 张）\n` + sheets.map(s => `contact → ${s}`).join('\n'));
  await finish(0);
}

if (!duration) { console.error('不知道视频多长：页面设 window.DURATION 或传 --duration'); process.exit(1); }
const t0 = Number(args.from || 0), t1 = Math.min(Number(args.to || duration), duration);
const capFps = fps * sub;
const totalFrames = Math.round((t1 - t0) * capFps);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'render-'));
const nW = mode === 'clock' ? 1 : Math.min(workers, Math.max(1, Math.floor(totalFrames / (capFps * 2))));
const chunk = Math.ceil(totalFrames / nW);
const started = Date.now();
let done = 0;

function encoder(file) {
  const vf = [];
  if (sub > 1) vf.push(`tmix=frames=${sub}`, `framestep=${sub}`);
  vf.push('scale=out_color_matrix=bt709:out_range=tv', 'format=yuv420p');  // 显式转成 BT.709 + tv range 并在下面打标记；默认会输出 full range + BT.601，按 BT.709 解码的播放器会偏色
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(capFps), '-i', '-',
    '-vf', vf.join(','), '-r', String(fps), '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-x264-params', 'colorprim=bt709:transfer=bt709:colormatrix=bt709', '-movflags', '+faststart', file],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  return ff;
}

async function renderRange(idx, fStart, fEnd) {
  const file = path.join(tmp, `seg${String(idx).padStart(3, '0')}.mp4`);
  const { ctx, page } = idx === 0 ? probe : await openPage();
  const ff = encoder(file);
  const skipMs = t0 * 1000 + fStart * 1000 / capFps;
  if (mode === 'clock' && skipMs > 0) await page.clock.runFor(skipMs);
  for (let f = fStart; f < fEnd; f++) {
    const t = t0 + f / capFps;
    if (mode === 'clock') await page.clock.runFor(1000 / capFps); else await seekTo(page, t);
    const buf = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(buf)) await once(ff.stdin, 'drain');
    done++;
    const every = process.stdout.isTTY ? Math.max(1, Math.round(capFps * 2)) : Math.max(1, Math.round(totalFrames / 10));
    if (done % every === 0) {
      const el = (Date.now() - started) / 1000, msg = `${done}/${totalFrames} 帧  ${el.toFixed(0)}s  剩余约 ${((totalFrames - done) * el / done).toFixed(0)}s`;
      if (process.stdout.isTTY) process.stdout.write(`\r${msg}   `); else console.log(msg);  // 后台 / 管道里按行打印
    }
  }
  ff.stdin.end();
  await once(ff, 'close');
  await ctx.close();
  return file;
}

const jobs = [];
for (let i = 0; i < nW; i++) {
  const a = i * chunk, b = Math.min(totalFrames, a + chunk);
  if (a < b) jobs.push(renderRange(i, a, b));
}
const segs = await Promise.all(jobs);
await browser.close();
if (server) server.close();

const list = path.join(tmp, 'list.txt');
fs.writeFileSync(list, segs.map(s => `file '${s}'`).join('\n'));
const silent = path.join(tmp, 'video.mp4');
execSync(`ffmpeg -v error -y -f concat -safe 0 -i "${list}" -c copy "${silent}"`);
if (args.audio) {
  execSync(`ffmpeg -v error -y -i "${silent}" -ss ${t0} -i "${path.resolve(args.audio)}" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -af apad -shortest -movflags +faststart "${out}"`);
} else fs.copyFileSync(silent, out);
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n完成 → ${out}  (${(t1 - t0).toFixed(1)}s, ${W * scale}x${H * scale}, ${fps}fps, ${nW} 路并行, 用时 ${((Date.now() - started) / 1000).toFixed(0)}s)`);
