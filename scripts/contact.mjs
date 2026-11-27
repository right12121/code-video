#!/usr/bin/env node
// 从成片抽帧拼联络表，用来自检节奏、构图、文字是否可读。
// 用法：node contact.mjs video.mp4 [-n 16] [--from 10 --to 30] [--at 1.5,4,9] [-o sheet.jpg] [--cols 4]
//   -n 16            均匀抽 16 帧（默认，整片或 --from/--to 区间内）
//   --from/--to      只看其中一段（细看参考视频的某一段）
//   --at ...         改为在指定秒数抽帧
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { makeSheet, loadPlaywright } from './sheet.mjs';

const argv = process.argv.slice(2);
const opt = { n: 16, cols: 4 };
const pos = [];
for (let i = 0; i < argv.length; i++) {
  const k = argv[i];
  if (k === '-n') opt.n = Number(argv[++i]);
  else if (k === '--at') opt.at = argv[++i].split(',').map(Number);
  else if (k === '--from') opt.from = Number(argv[++i]);
  else if (k === '--to') opt.to = Number(argv[++i]);
  else if (k === '-o') opt.out = argv[++i];
  else if (k === '--cols') opt.cols = Number(argv[++i]);
  else pos.push(k);
}
const video = path.resolve(pos[0] || '');
if (!pos[0] || !fs.existsSync(video)) { console.error('用法: node contact.mjs video.mp4 [-n 16] [--at 1,2,3] [-o sheet.jpg]'); process.exit(1); }
const dur = Number(execSync(`ffprobe -v error -show_entries format=duration -of csv=p=0 "${video}"`).toString().trim());
const [w, h] = execSync(`ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "${video}"`).toString().trim().split(',').map(Number);
const a = opt.from || 0, b = Math.min(opt.to || dur, dur);
const ts = opt.at || Array.from({ length: opt.n }, (_, i) => a + ((b - a) * (i + 0.5)) / opt.n);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'contact-'));
const items = ts.map((t, i) => {
  const f = path.join(tmp, `${String(i).padStart(3, '0')}.jpg`);
  execSync(`ffmpeg -v error -y -ss ${t.toFixed(3)} -i "${video}" -frames:v 1 -q:v 3 "${f}"`);
  return { file: f, label: `${t.toFixed(1)}s` };
});
const out = path.resolve(opt.out || video.replace(/\.mp4$/i, '') + '_contact.jpg');
const { chromium } = loadPlaywright();
const browser = await chromium.launch({ headless: true });
await makeSheet(browser, items.filter(it => fs.existsSync(it.file)), out, { cols: opt.cols, aspect: w / h, cellW: w >= h ? 640 : 360 });
await browser.close();
fs.rmSync(tmp, { recursive: true, force: true });
console.log(out);
