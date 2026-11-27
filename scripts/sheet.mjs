// 共用工具：loadPlaywright() 找到 Playwright；makeSheet() 把若干张图按网格拼成一张联络表 jpg，每格左上角标签。
// 用浏览器排版，不依赖 ffmpeg 的 drawtext。自己写辅助脚本时直接 import { loadPlaywright, makeSheet } from '<skill>/scripts/sheet.mjs'。
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import os from 'node:os';

// 找 Playwright：先找本地依赖，找不到就用全局安装的（npm root -g）
export function loadPlaywright() {
  const req = createRequire(import.meta.url);
  try { return req('playwright'); } catch {}
  // 可选：放在 ~/.local/share/code-video/node 的专用依赖目录，避免改动全局环境。
  const runtime = path.join(os.homedir(), '.local/share/code-video/node/package.json');
  try { return createRequire(runtime)('playwright'); } catch {}
  const root = execSync('npm root -g').toString().trim();
  return createRequire(path.join(root, 'noop.js'))('playwright');
}

export async function makeSheet(browser, items, outJpg, { cols = 4, cellW = 640, aspect = 16 / 9 } = {}) {
  // items: [{ file, label }]
  const dir = path.dirname(outJpg);
  const html = `<!doctype html><meta charset="utf-8"><style>
    body{margin:0;background:#fff;font:600 20px Menlo,"PingFang SC",monospace}
    .g{display:grid;grid-template-columns:repeat(${cols},${cellW}px);gap:6px;padding:6px}
    .c{width:${cellW}px}
    .c img{width:${cellW}px;height:${Math.round(cellW / aspect)}px;object-fit:contain;display:block;background:#ddd}
    .c b{display:block;height:30px;line-height:30px;padding:0 8px;background:#222;color:#fff;font-size:18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  </style><div class="g">${items.map(it => `<div class="c"><img src="${pathToFileURL(it.file).href}"><b>${it.label}</b></div>`).join('')}</div>`;
  const tmpHtml = path.join(dir, `.sheet-${process.pid}.html`);
  fs.writeFileSync(tmpHtml, html);
  const rows = Math.ceil(items.length / cols);
  const ctx = await browser.newContext({ viewport: { width: cols * (cellW + 6) + 6, height: rows * (Math.round(cellW / aspect) + 36) + 6 } });
  const page = await ctx.newPage();
  await page.goto(pathToFileURL(tmpHtml).href, { waitUntil: 'load' });
  await page.evaluate(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))));
  await page.screenshot({ path: outJpg, type: 'jpeg', quality: 85, fullPage: true });
  await ctx.close();
  fs.rmSync(tmpHtml, { force: true });
  return outJpg;
}
