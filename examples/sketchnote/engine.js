// 引擎：旁白时间轴 → 关键词时刻；镜头（在一张大画纸上平移/推拉）；HUD（章节签、进度圆点、字幕）；seek(t)。
(function () {
  const S = SK, C = S.C;
  const TLN = window.TIMELINE;
  const byId = Object.fromEntries(TLN.map((s) => [s.id, s]));
  const seg = (id) => { const s = byId[id]; if (!s) console.error('[seg] 没有这一段', id); return s; };

  // 按「读音量」估算一句话里某个词的时刻（中文 1 字 1 拍，数字/字母/符号另算）
  function syl(ch) {
    if (/[一-鿿]/.test(ch)) return 1;
    if (/[0-9]/.test(ch)) return 0.85;
    if (ch === '%') return 2.4;
    if (ch === '.') return 0.7;
    if (/[A-Za-z]/.test(ch)) return 0.5;
    if (/[，、；：]/.test(ch)) return 0.9;
    if (/[。？！]/.test(ch)) return 0.5;
    return 0.05;
  }
  const weight = (s) => [...s].reduce((a, c) => a + syl(c), 0);
  function kt(id, phrase, frac = 0) {
    const s = seg(id);
    for (const c of s.cues) {
      const i = c.text.indexOf(phrase);
      if (i >= 0) {
        const tot = weight(c.text), b = weight(c.text.slice(0, i)), l = weight(phrase);
        return c.start + ((c.end - c.start) * (b + l * frac)) / tot;
      }
    }
    console.error('[kt] 旁白里找不到', id, phrase);
    return s.start;
  }
  window.TL = { seg, kt, list: TLN };

  // ---------- 字幕：句级 cue → 按标点切成短行，按读音量分配时间 ----------
  const NO_SUB = new Set(['open']); // 开场标题本身就是这句话，不重复上字幕
  const ON_CANVAS = new Set(['谢谢']);
  function buildChunks() {
    const out = [];
    for (const s of TLN) {
      if (NO_SUB.has(s.id)) continue;
      for (const c of s.cues) {
        const parts = c.text.split(/(?<=[，；：。？！、])/);
        const pieces = []; let cur = '';
        for (const p of parts) {
          const L = (cur + p).replace(/\s/g, '').length;
          const hard = /；$/.test(cur); // 分号是句级停顿，不跨过它合并
          if (!cur || (L <= 19 && !hard)) { cur += p; continue; }
          if (/、$/.test(cur)) { // 不在顿号处断行：退到前一个逗号/冒号断开；没有就整体并入下一行
            const k = Math.max(cur.lastIndexOf('，'), cur.lastIndexOf('：'));
            if (k > 0) { pieces.push(cur.slice(0, k + 1)); cur = cur.slice(k + 1) + p; } else cur += p;
            continue;
          }
          pieces.push(cur); cur = p;
        }
        if (cur) pieces.push(cur);
        const w = pieces.map(weight), tot = w.reduce((a, b) => a + b, 0); let acc = 0;
        pieces.forEach((p, i) => {
          const ts = c.start + ((c.end - c.start) * acc) / tot; acc += w[i];
          const te = c.start + ((c.end - c.start) * acc) / tot;
          const txt = p.trim().replace(/[，。；：、]$/, '');
          if (ON_CANVAS.has(txt)) return; // 画面上已经写出来的词，不再上字幕
          out.push({ ts, te, text: txt });
        });
      }
    }
    return out;
  }

  // ---------- 镜头：van Wijk 平滑缩放路径（远距离移动时先拉远再推近） ----------
  function zoomPath(p0, p1, rho = 1.15) {
    const rho2 = rho * rho, rho4 = rho2 * rho2;
    const [ux0, uy0, w0] = p0, [ux1, uy1, w1] = p1;
    const dx = ux1 - ux0, dy = uy1 - uy0, d2 = dx * dx + dy * dy;
    if (d2 < 1e-6) { const Sx = Math.log(w1 / w0) / rho; return (t) => [ux0 + t * dx, uy0 + t * dy, w0 * Math.exp(rho * t * Sx)]; }
    const d1 = Math.sqrt(d2);
    const b0 = (w1 * w1 - w0 * w0 + rho4 * d2) / (2 * w0 * rho2 * d1), b1 = (w1 * w1 - w0 * w0 - rho4 * d2) / (2 * w1 * rho2 * d1);
    const r0 = Math.log(Math.sqrt(b0 * b0 + 1) - b0), r1 = Math.log(Math.sqrt(b1 * b1 + 1) - b1), Sx = (r1 - r0) / rho;
    return (t) => {
      const s = t * Sx, c0 = Math.cosh(r0), u = (w0 / (rho2 * d1)) * (c0 * Math.tanh(rho * s + r0) - Math.sinh(r0));
      return [ux0 + u * dx, uy0 + u * dy, (w0 * c0) / Math.cosh(rho * s + r0)];
    };
  }
  let SHOTS = [];
  const DRIFT = 0.0035; // 停留时每秒轻推 0.35%，避免死画面
  function camAt(t) {
    // shot: {t0, t1, x, y, s}，t0 开始移动，t1 到位
    let i = 0; while (i + 1 < SHOTS.length && SHOTS[i + 1].t0 <= t) i++;
    const sh = SHOTS[i];
    const hold = (k, tt) => { const sc = k.s * (1 + DRIFT * Math.max(0, tt - k.t1)); return [k.x, k.y, sc]; };
    if (i === 0 || t >= sh.t1) return hold(sh, t);
    const prev = hold(SHOTS[i - 1], sh.t0);
    const f = zoomPath([prev[0], prev[1], 1920 / prev[2]], [sh.x, sh.y, 1920 / sh.s], sh.rho || 1.15);
    const k = S.E.io(S.clamp((t - sh.t0) / (sh.t1 - sh.t0)));
    const [x, y, w] = f(k); return [x, y, 1920 / w];
  }

  // ---------- HUD ----------
  let HUD = {};
  function buildHUD(hud, chapters) {
    const { el, text, stroke, fillPath, rrectD, rrectCleanD, ellipseD, ellipseCleanD } = S;
    // 章节签（左上）
    HUD.tags = chapters.map((ch, i) => {
      const g = el('g', { visibility: 'hidden' }, hud);
      const probe = text(g, ch.label, 0, 0, { size: 32, color: '#fff' }); const w = probe.getComputedTextLength(); probe.remove();
      const x = 64, y = 44, h = 58, W = w + 56;
      fillPath(g, rrectCleanD(x + 4, y + 5, W, h, 29), C.ink, 1);
      fillPath(g, rrectCleanD(x, y, W, h, 29), C.red, 1);
      stroke(g, rrectD(x, y, W, h, 29, { seed: 300 + i, amp: 1.2 }), { w: 3 });
      text(g, ch.label, x + W / 2, y + 40, { size: 32, color: '#fff', anchor: 'middle' });
      return { g, cx: x + W / 2, cy: y + h / 2, ch };
    });
    // 进度圆点（右上）
    const N = 6, R = 26, gap = 68, x0 = 1852 - (N - 1) * gap, y0 = 76;
    const dotsG = el('g', {}, hud);
    for (let i = 0; i < N - 1; i++) stroke(dotsG, S.lineD(x0 + i * gap + R + 3, y0, x0 + (i + 1) * gap - R - 3, y0, { seed: 400 + i, amp: 0.8 }), { w: 3, color: C.ink2 });
    HUD.dots = [];
    for (let i = 0; i < N; i++) {
      const cx = x0 + i * gap, g = el('g', {}, dotsG);
      const fill = el('path', { d: ellipseCleanD(cx, y0, R, R), fill: C.card }, g);
      stroke(g, ellipseD(cx, y0, R, R, { seed: 410 + i, amp: 0.8, turns: 1.04 }), { w: 3 });
      const num = text(g, String(i + 1), cx, y0 + 12, { size: 32, anchor: 'middle' });
      HUD.dots.push({ g, fill, num, cx, cy: y0 });
    }
    HUD.dotsG = dotsG;
    // 字幕框（底部居中）
    HUD.chunks = buildChunks();
    const subG = el('g', { visibility: 'hidden' }, hud);
    const shadow = el('path', { fill: C.ink }, subG);
    const box = el('path', { fill: C.card }, subG);
    const line = el('path', { fill: 'none', stroke: C.ink, 'stroke-width': 3.2, 'stroke-linecap': 'round' }, subG);
    const st = text(subG, '', 960, 0, { size: 46, anchor: 'middle' });
    const meas = text(hud, '', -9999, -9999, { size: 46 });
    HUD.chunks.forEach((c, i) => {
      meas.textContent = c.text; const w = meas.getComputedTextLength() + 88, h = 84, x = 960 - w / 2, y = 1000 - h;
      c.box = rrectCleanD(x, y, w, h, 18); c.shadow = rrectCleanD(x + 6, y + 7, w, h, 18); c.line = rrectD(x, y, w, h, 18, { seed: 900 + i, amp: 1.1, over: 10 }); c.ty = y + 57;
    });
    meas.remove();
    HUD.sub = { g: subG, shadow, box, line, st, cur: -1 };
    // 片尾品牌红条
    const bar = el('g', { visibility: 'hidden' }, hud);
    el('rect', { x: 0, y: 1010, width: 1920, height: 70, fill: C.red }, bar);
    text(bar, '绽放智慧的力量', 64, 1058, { size: 34, color: '#fff', family: "'Songti SC','STSong',serif", weight: 600, ls: 6 });
    HUD.bar = bar;
  }
  function updateHUD(t, chapters, endT) {
    // 章节签：切换时旧的缩走、新的弹出
    let cur = -1; chapters.forEach((ch, i) => { if (t >= ch.t) cur = i; });
    if (t >= endT) cur = -1;
    HUD.tags.forEach((tg, i) => {
      const ch = chapters[i], next = chapters[i + 1], tOut = next ? next.t : endT;
      const kIn = S.clamp((t - ch.t) / 0.45), kOut = S.clamp((t - tOut) / 0.3);
      const vis = t >= ch.t && kOut < 1;
      tg.g.setAttribute('visibility', vis ? 'visible' : 'hidden');
      if (!vis) return;
      const s = kOut > 0 ? 1 - kOut : S.lerp(0.4, 1, S.E.back(kIn));
      tg.g.setAttribute('transform', `translate(${tg.cx} ${tg.cy}) scale(${Math.max(0.001, s).toFixed(4)}) translate(${-tg.cx} ${-tg.cy})`);
      tg.g.style.opacity = kOut > 0 ? 1 - kOut : S.clamp(kIn * 2);
    });
    // 进度圆点
    const first = chapters[0].t;
    HUD.dotsG.style.opacity = S.clamp((t - first + 0.3) / 0.5);
    HUD.dots.forEach((d, i) => {
      const ch = chapters[i]; const done = t >= endT || (chapters[i + 1] && t >= chapters[i + 1].t); const active = !done && t >= ch.t;
      d.fill.setAttribute('fill', active ? C.red : done ? '#EDB9C3' : C.card);
      d.num.setAttribute('fill', active ? '#fff' : C.ink);
      const k = S.clamp((t - ch.t) / 0.5), s = active ? S.lerp(1.35, 1, S.E.out(k)) : 1;
      d.g.setAttribute('transform', `translate(${d.cx} ${d.cy}) scale(${s.toFixed(3)}) translate(${-d.cx} ${-d.cy})`);
    });
    // 字幕
    const ch = HUD.chunks; let i = -1; for (let j = 0; j < ch.length; j++) if (ch[j].ts <= t) i = j;
    let show = false;
    if (i >= 0) { const c = ch[i], n = ch[i + 1]; show = t < c.te + 0.35 || (n && n.ts - c.te < 1.3 && t < n.ts); }
    const sub = HUD.sub; sub.g.setAttribute('visibility', show ? 'visible' : 'hidden');
    if (show && sub.cur !== i) {
      const c = ch[i]; sub.shadow.setAttribute('d', c.shadow); sub.box.setAttribute('d', c.box); sub.line.setAttribute('d', c.line);
      sub.st.textContent = c.text; sub.st.setAttribute('y', c.ty); sub.cur = i;
    }
    if (show) { const since = t - ch[i].ts, prevGap = i > 0 ? ch[i].ts - ch[i - 1].te : 99; sub.g.style.opacity = prevGap > 1.3 ? S.clamp(since / 0.2) : 1; }
    // 片尾红条
    const kb = S.clamp((t - HUD.barT) / 0.6); // 旁白全部说完后再滑入
    HUD.bar.setAttribute('visibility', kb > 0 ? 'visible' : 'hidden');
    HUD.bar.setAttribute('transform', `translate(0 ${(1 - S.E.out(kb)) * 80})`);
  }

  // ---------- 启动 ----------
  const ENGINE = {};
  ENGINE.start = async function () {
    await document.fonts.load('700 40px "Hannotate SC"');
    await document.fonts.load('400 40px "Hannotate SC"');
    const svg = document.getElementById('stage');
    const defs = S.el('defs', {}, svg); S.setDefs(defs);
    const world = S.el('g', { id: 'world' }, svg);
    const L = {};
    for (const k of ['grid', 'pencil', 'under', 'roadEdge', 'roadFill', 'roadTop', 'ink', 'top']) L[k] = S.el('g', { id: 'L-' + k }, world);
    L.defs = defs;
    const hud = S.el('g', { id: 'hud' }, document.getElementById('hudsvg'));
    const W = window.WORLD.build(L);
    SHOTS = W.shots;
    buildHUD(hud, W.chapters);
    window.__chunks = HUD.chunks.map((c) => ({ ts: +c.ts.toFixed(2), te: +c.te.toFixed(2), text: c.text }));
    window.__world = { chapters: W.chapters, endT: W.endT, duration: W.duration, shots: W.shots.map((x) => ({ t0: +x.t0.toFixed(2), t1: +x.t1.toFixed(2) })) };
    const endT = W.endT;
    HUD.barT = TLN[TLN.length - 1].end + 0.1;
    window.DURATION = W.duration;
    const grid = W.grid;
    window.seek = function (t) {
      const [x, y, s] = camAt(t);
      world.setAttribute('transform', `translate(960 540) scale(${s.toFixed(5)}) translate(${(-x).toFixed(2)} ${(-y).toFixed(2)})`);
      if (grid) { const k = S.clamp((s - 0.2) / 0.28); grid.minor.style.opacity = k; grid.major.style.opacity = 0.55 + 0.45 * (1 - k); }
      S.runAnims(t);
      updateHUD(t, W.chapters, endT);
      window.__cam = { x, y, s };
    };
    window.seek(0);
  };
  window.ENGINE = ENGINE;
})();
