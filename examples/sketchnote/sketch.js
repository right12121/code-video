// 手绘笔记风的基础画笔：带种子的随机、抖动线条、排线填充、文字、逐帧动画登记。
// 所有随机都用固定种子，保证任意时刻 seek(t) 画出来都一样（多路并行渲染不会闪）。
(function () {
  const NS = 'http://www.w3.org/2000/svg';

  const C = {
    ink: '#29241F', ink2: '#4B443D', sub: '#7A7168', pencil: '#B9AE9C',
    paper: '#F4EFE4', card: '#FFFDF8', road: '#EFE2C2', roadEdge: '#29241F',
    red: '#C0002C', redDk: '#9E0024', redLt: '#FBEAEC', redHatch: '#C0002C',
    gold: '#E8A317', blue: '#2F80C8', mag: '#B7329E', gray: '#A0A0A0',
  };
  const FONT = "'Hannotate SC','HanziPen SC','PingFang SC',sans-serif";

  // ---------- 随机 ----------
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  let _seed = 20260926;
  function nextSeed() { _seed = (_seed * 48271) % 2147483647; return _seed; }
  function RNG(s) {
    const r = mulberry32(s == null ? nextSeed() : s);
    return { u: r, n: (a) => (r() * 2 - 1) * a, range: (a, b) => a + (b - a) * r() };
  }
  function noise1(r) {
    const v = []; for (let i = 0; i < 512; i++) v.push(r.u() * 2 - 1);
    return (x) => {
      const i = Math.floor(x), f = x - i, a = v[((i % 512) + 512) % 512], b = v[(((i + 1) % 512) + 512) % 512];
      const u = (1 - Math.cos(f * Math.PI)) / 2; return a * (1 - u) + b * u;
    };
  }

  // ---------- 数学 ----------
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, p) => a + (b - a) * p;
  const E = {
    lin: (p) => p,
    out: (p) => 1 - Math.pow(1 - p, 3),
    in: (p) => p * p * p,
    io: (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2),
    back: (p) => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); },
  };

  // ---------- SVG ----------
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    if (attrs) for (const k in attrs) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  let DEFS = null;
  function setDefs(d) { DEFS = d; }
  let _id = 0; const uid = (p) => `${p}${++_id}`;

  // ---------- 路径生成 ----------
  function resample(pts, step) {
    const out = []; let acc = 0;
    for (let i = 0; i < pts.length - 1; i++) {
      const [x1, y1] = pts[i], [x2, y2] = pts[i + 1];
      const L = Math.hypot(x2 - x1, y2 - y1); if (L < 0.01) continue;
      const n = Math.max(1, Math.ceil(L / step)), nx = -(y2 - y1) / L, ny = (x2 - x1) / L;
      for (let j = 0; j < n; j++) { const p = j / n; out.push({ x: x1 + (x2 - x1) * p, y: y1 + (y2 - y1) * p, s: acc + L * p, nx, ny }); }
      acc += L;
    }
    const a = pts[pts.length - 1], b = pts[pts.length - 2] || a; const L = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1;
    out.push({ x: a[0], y: a[1], s: acc, nx: -(a[1] - b[1]) / L, ny: (a[0] - b[0]) / L });
    return out;
  }
  // 沿法线方向加低频抖动，模拟手画的不直
  function wobble(pts, o = {}) {
    const amp = o.amp == null ? 1.6 : o.amp, wave = o.wave || 110, step = o.step || 14;
    const r = RNG(o.seed); const n1 = noise1(r), n2 = noise1(r);
    return resample(pts, step).map((p) => {
      const d = amp * (0.75 * n1(p.s / wave) + 0.25 * n2(p.s / (wave * 0.33)));
      return [p.x + p.nx * d, p.y + p.ny * d];
    });
  }
  function catmull(pts) {
    if (pts.length < 2) return '';
    const P = [pts[0], ...pts, pts[pts.length - 1]];
    const f = (v) => v.toFixed(1);
    let d = `M${f(pts[0][0])} ${f(pts[0][1])}`;
    for (let i = 1; i < P.length - 2; i++) {
      const p0 = P[i - 1], p1 = P[i], p2 = P[i + 1], p3 = P[i + 2];
      d += `C${f(p1[0] + (p2[0] - p0[0]) / 6)} ${f(p1[1] + (p2[1] - p0[1]) / 6)} ${f(p2[0] - (p3[0] - p1[0]) / 6)} ${f(p2[1] - (p3[1] - p1[1]) / 6)} ${f(p2[0])} ${f(p2[1])}`;
    }
    return d;
  }
  // 单调三次插值（数据曲线用，不会在两点之间凭空冒出高点）
  function monotone(pts) {
    const n = pts.length; if (n < 3) return catmull(pts);
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    const dx = [], m = [];
    for (let i = 0; i < n - 1; i++) { dx.push(xs[i + 1] - xs[i]); m.push((ys[i + 1] - ys[i]) / dx[i]); }
    const t = [m[0]];
    for (let i = 1; i < n - 1; i++) t.push(m[i - 1] * m[i] <= 0 ? 0 : (3 * (dx[i - 1] + dx[i])) / ((2 * dx[i] + dx[i - 1]) / m[i - 1] + (dx[i] + 2 * dx[i - 1]) / m[i]));
    t.push(m[n - 2]);
    const f = (v) => v.toFixed(1);
    let d = `M${f(xs[0])} ${f(ys[0])}`;
    for (let i = 0; i < n - 1; i++) {
      const h = dx[i];
      d += `C${f(xs[i] + h / 3)} ${f(ys[i] + (t[i] * h) / 3)} ${f(xs[i + 1] - h / 3)} ${f(ys[i + 1] - (t[i + 1] * h) / 3)} ${f(xs[i + 1])} ${f(ys[i + 1])}`;
    }
    return d;
  }
  // 手画折线/曲线：点列 → 抖动 → 平滑
  function roughPath(pts, o = {}) { return catmull(wobble(pts, o)); }
  function lineD(x1, y1, x2, y2, o = {}) {
    const r = RNG(o.seed == null ? nextSeed() : o.seed + 7);
    const L = Math.hypot(x2 - x1, y2 - y1), ov = o.over == null ? Math.min(6, L * 0.02) : o.over;
    const ux = (x2 - x1) / (L || 1), uy = (y2 - y1) / (L || 1);
    const a = [x1 - ux * r.u() * ov, y1 - uy * r.u() * ov], b = [x2 + ux * r.u() * ov, y2 + uy * r.u() * ov];
    const bow = (o.bow == null ? 0.012 : o.bow) * L * (r.u() * 2 - 1);
    const mid = [(a[0] + b[0]) / 2 - uy * bow, (a[1] + b[1]) / 2 + ux * bow];
    return roughPath([a, mid, b], { amp: o.amp == null ? 1.2 : o.amp, seed: o.seed, wave: o.wave || 80 });
  }
  function rrectPts(x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2)); const pts = [];
    const arc = (cx, cy, a0, a1) => { for (let i = 0; i <= 6; i++) { const a = a0 + ((a1 - a0) * i) / 6; pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); } };
    pts.push([x + r, y]); pts.push([x + w - r, y]); arc(x + w - r, y + r, -Math.PI / 2, 0);
    pts.push([x + w, y + h - r]); arc(x + w - r, y + h - r, 0, Math.PI / 2);
    pts.push([x + r, y + h]); arc(x + r, y + h - r, Math.PI / 2, Math.PI);
    pts.push([x, y + r]); arc(x + r, y + r, Math.PI, 1.5 * Math.PI);
    return pts;
  }
  function rrectD(x, y, w, h, r, o = {}) {
    const pts = rrectPts(x, y, w, h, r); pts.push([x + r + (o.over == null ? 14 : o.over), y + 1.5]);
    return roughPath(pts, { amp: o.amp == null ? 1.8 : o.amp, seed: o.seed, wave: o.wave || 120 });
  }
  function rrectCleanD(x, y, w, h, r) { const p = rrectPts(x, y, w, h, r); return 'M' + p.map((q) => q[0].toFixed(1) + ' ' + q[1].toFixed(1)).join('L') + 'Z'; }
  function ellipsePts(cx, cy, rx, ry, o = {}) {
    const turns = o.turns || 1.08, a0 = o.a0 == null ? -2.3 : o.a0, n = Math.ceil(72 * turns), drift = o.drift == null ? 0.05 : o.drift;
    const pts = []; for (let i = 0; i <= n; i++) { const a = a0 + 2 * Math.PI * turns * (i / n), k = 1 + drift * (i / n - 0.5); pts.push([cx + rx * k * Math.cos(a), cy + ry * k * Math.sin(a)]); }
    return pts;
  }
  function ellipseD(cx, cy, rx, ry, o = {}) { return roughPath(ellipsePts(cx, cy, rx, ry, o), { amp: o.amp == null ? Math.max(1.2, Math.min(rx, ry) * 0.02) : o.amp, seed: o.seed, wave: o.wave || 90 }); }
  function ellipseCleanD(cx, cy, rx, ry) { return `M${cx - rx} ${cy}a${rx} ${ry} 0 1 0 ${2 * rx} 0a${rx} ${ry} 0 1 0 ${-2 * rx} 0Z`; }

  // ---------- 元素 ----------
  // 可「描出来」的线：pathLength=1，配合 dashoffset 逐帧控制
  function stroke(parent, d, o = {}) {
    return el('path', {
      d, fill: 'none', stroke: o.color || C.ink, 'stroke-width': o.w == null ? 4 : o.w,
      'stroke-linecap': o.cap || 'round', 'stroke-linejoin': 'round', opacity: o.op == null ? 1 : o.op,
      pathLength: o.dash ? null : 1, 'stroke-dasharray': o.dash || null, class: o.cls || null,
    }, parent);
  }
  function fillPath(parent, d, color, op = 1) { return el('path', { d, fill: color, stroke: 'none', opacity: op }, parent); }
  // 排线填充：斜线裁进形状里
  function hatch(parent, clipD, bb, o = {}) {
    const id = uid('hc'); const cp = el('clipPath', { id }, DEFS); el('path', { d: clipD, 'clip-rule': o.rule || 'nonzero' }, cp);
    const g = el('g', { 'clip-path': `url(#${id})` }, parent);
    const r = RNG(o.seed), gap = o.gap || 11, width = o.w || 2.6, color = o.color || C.red, op = o.op == null ? 0.8 : o.op;
    const a = ((o.angle == null ? -52 : o.angle) * Math.PI) / 180, dx = Math.cos(a), dy = Math.sin(a), nx = -dy, ny = dx;
    const cx = bb.x + bb.w / 2, cy = bb.y + bb.h / 2, R = Math.hypot(bb.w, bb.h) / 2 + 8;
    const lines = [];
    for (let off = -R; off <= R; off += gap * (0.8 + 0.4 * r.u())) {
      const px = cx + nx * off, py = cy + ny * off, x1 = px - dx * R, y1 = py - dy * R, x2 = px + dx * R, y2 = py + dy * R;
      const mx = (x1 + x2) / 2 + nx * r.n(gap * 0.25), my = (y1 + y2) / 2 + ny * r.n(gap * 0.25);
      lines.push(el('path', {
        d: `M${(x1 + r.n(2)).toFixed(1)} ${(y1 + r.n(2)).toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`,
        fill: 'none', stroke: color, 'stroke-width': (width * (0.75 + 0.5 * r.u())).toFixed(2), 'stroke-linecap': 'round',
        opacity: (op * (0.7 + 0.3 * r.u())).toFixed(2), pathLength: 1,
      }, g));
    }
    return { g, lines };
  }
  function text(parent, str, x, y, o = {}) {
    const t = el('text', {
      x, y, 'font-size': o.size || 44, 'font-weight': o.weight || 700, fill: o.color || C.ink,
      'text-anchor': o.anchor || 'start', 'font-family': o.family || FONT, 'letter-spacing': o.ls || null,
      opacity: o.op == null ? null : o.op, 'dominant-baseline': o.base || null, transform: o.rot ? `rotate(${o.rot} ${x} ${y})` : null,
    }, parent);
    t.textContent = str; return t;
  }

  // ---------- 动画登记（所有时间都是全片绝对秒数） ----------
  const ANIMS = [];
  function at(t0, dur, fn, ease = E.out) { ANIMS.push({ t0, dur: Math.max(0.001, dur), fn, ease }); }
  function runAnims(t) { for (const a of ANIMS) { if (a.raw) a.raw(t); else a.fn(a.ease(clamp((t - a.t0) / a.dur))); } }
  // 每帧直接拿绝对时间 t 的钩子（天平摆动、游标之类）
  function every(fn) { ANIMS.push({ raw: fn }); }
  // 只在 [t0, t1) 可见（地图缩放层级标注用）
  function show(e, t0, t1 = 1e9) { every((t) => { e.style.visibility = t >= t0 && t < t1 ? 'visible' : 'hidden'; }); return e; }
  // 描线
  function draw(p, t0, dur, ease = E.io) {
    at(t0, dur, (k) => { p.style.strokeDasharray = '1 1'; p.style.strokeDashoffset = String(1 - k); p.style.visibility = k <= 0.0005 ? 'hidden' : 'visible'; }, ease);
    return p;
  }
  // 排线一根根扫进去
  function hatchIn(h, t0, dur, o = {}) {
    const N = h.lines.length, spread = o.spread == null ? 0.72 : o.spread;
    h.lines.forEach((ln, i) => {
      const s = t0 + (dur * spread * i) / Math.max(1, N - 1);
      draw(ln, s, dur * (1 - spread) + 0.02, E.out);
    });
    return h;
  }
  function fade(e, t0, dur, from = 0, to = 1) { at(t0, dur, (k) => { const v = lerp(from, to, k); e.style.opacity = v; e.style.visibility = v <= 0.001 ? 'hidden' : 'visible'; }); return e; }
  // 弹出（带一点回弹），cx/cy 为缩放中心
  function pop(e, t0, dur, cx, cy, o = {}) {
    const s0 = o.s0 == null ? 0.6 : o.s0;
    at(t0, dur, (k) => {
      const s = lerp(s0, 1, k); e.setAttribute('transform', `translate(${cx} ${cy}) scale(${s.toFixed(4)}) translate(${-cx} ${-cy})`);
      e.style.opacity = clamp(k * 2.2); e.style.visibility = k <= 0.001 ? 'hidden' : 'visible';
    }, E.back);
    return e;
  }
  // 文字「写出来」：从左到右擦出
  function write(tEl, t0, dur, o = {}) {
    const g = tEl.parentNode; const id = uid('wc'); const cp = el('clipPath', { id }, DEFS);
    const pad = o.pad || 40; const bb = tEl.getBBox();
    const rect = el('rect', { x: bb.x - pad, y: bb.y - pad, width: 0, height: bb.height + pad * 2 }, cp);
    const wrap = el('g', { 'clip-path': `url(#${id})` }, g); wrap.appendChild(tEl);
    at(t0, dur, (k) => { rect.setAttribute('width', ((bb.width + pad * 2) * k).toFixed(1)); wrap.style.visibility = k <= 0.001 ? 'hidden' : 'visible'; }, E.lin);
    return wrap;
  }
  // 数字/短标注：写出来 + 结尾轻微放大，保证落点就是原值
  function stamp(e, t0, dur, cx, cy, rot = 0) {
    at(t0, dur, (k) => {
      const s = lerp(1.6, 1, k); e.setAttribute('transform', `translate(${cx} ${cy}) rotate(${rot}) scale(${s.toFixed(4)}) translate(${-cx} ${-cy})`);
      e.style.opacity = clamp(k * 3); e.style.visibility = k <= 0.001 ? 'hidden' : 'visible';
    }, E.out);
    return e;
  }

  // ---------- 音效事件（页面登记，导出给配乐脚本合成，保证音画同步） ----------
  const SFX = (window.SFX = []);
  function sfx(type, t, o = {}) { SFX.push(Object.assign({ type, t: +(+t).toFixed(3) }, o)); }

  // ---------- 组合件 ----------
  // 双线描边的手画形状（主线 + 一条淡的副线）
  function sketchShape(parent, dMain, dSecond, o = {}) {
    const g = el('g', {}, parent);
    const a = stroke(g, dMain, { color: o.color || C.ink, w: o.w || 4 });
    const b = dSecond ? stroke(g, dSecond, { color: o.color || C.ink, w: (o.w || 4) * 0.45, op: 0.45 }) : null;
    return { g, a, b, drawIn(t0, dur) { draw(a, t0, dur); if (b) draw(b, t0 + dur * 0.25, dur * 0.8); } };
  }
  // 排线填色的圆角块（带墨线轮廓）
  function hatchBox(parent, x, y, w, h, o = {}) {
    const g = el('g', {}, parent), r = o.r == null ? 16 : o.r;
    const bg = o.bg ? fillPath(g, rrectCleanD(x, y, w, h, r), o.bg, o.bgOp == null ? 1 : o.bgOp) : null;
    const hh = hatch(g, rrectCleanD(x + 3, y + 3, w - 6, h - 6, r), { x, y, w, h }, { color: o.color || C.red, gap: o.gap, w: o.hw, op: o.op, seed: o.seed, angle: o.angle });
    const s = sketchShape(g, rrectD(x, y, w, h, r, { seed: o.seed }), o.double === false ? null : rrectD(x + 2, y - 2, w - 3, h + 2, r, { seed: (o.seed || 1) + 11, amp: 2.4 }), { w: o.lw || 4 });
    return { g, hatch: hh, outline: s, drawIn(t0, dur) { if (bg) fade(bg, t0, dur * 0.4, 0, o.bgOp == null ? 1 : o.bgOp); s.drawIn(t0, dur * 0.55); hatchIn(hh, t0 + dur * 0.35, dur * 0.65); } };
  }
  function hatchCircle(parent, cx, cy, rad, o = {}) {
    const g = el('g', {}, parent);
    const bg = o.bg ? fillPath(g, ellipseCleanD(cx, cy, rad, rad), o.bg) : null;
    const hh = hatch(g, ellipseCleanD(cx, cy, rad - 3, rad - 3), { x: cx - rad, y: cy - rad, w: rad * 2, h: rad * 2 }, { color: o.color || C.red, gap: o.gap, w: o.hw, op: o.op, seed: o.seed });
    const s = sketchShape(g, ellipseD(cx, cy, rad, rad, { seed: o.seed }), null, { w: o.lw || 4 });
    return { g, hatch: hh, outline: s, drawIn(t0, dur) { if (bg) fade(bg, t0, dur * 0.4); s.drawIn(t0, dur * 0.55); hatchIn(hh, t0 + dur * 0.3, dur * 0.7); } };
  }
  function arrowHead(parent, x, y, ang, size, o = {}) {
    const a1 = ang + Math.PI * 0.82, a2 = ang - Math.PI * 0.82;
    const d = `M${(x + Math.cos(a1) * size).toFixed(1)} ${(y + Math.sin(a1) * size).toFixed(1)}L${x.toFixed(1)} ${y.toFixed(1)}L${(x + Math.cos(a2) * size).toFixed(1)} ${(y + Math.sin(a2) * size).toFixed(1)}`;
    return stroke(parent, d, { color: o.color || C.ink, w: o.w || 4 });
  }
  // 手画箭头（点列给出路线）
  function arrow(parent, pts, o = {}) {
    const g = el('g', {}, parent);
    const body = stroke(g, roughPath(pts, { amp: o.amp == null ? 1.5 : o.amp, seed: o.seed }), { color: o.color, w: o.w || 4 });
    const a = pts[pts.length - 1], b = pts[pts.length - 2];
    const head = arrowHead(g, a[0], a[1], Math.atan2(a[1] - b[1], a[0] - b[0]), o.head || 18, o);
    return { g, body, head, drawIn(t0, dur) { draw(body, t0, dur * 0.8); draw(head, t0 + dur * 0.78, dur * 0.22 + 0.05); } };
  }
  // 手画的圈重点
  function circleMark(parent, cx, cy, rx, ry, o = {}) {
    return stroke(parent, ellipseD(cx, cy, rx, ry, { seed: o.seed, turns: 1.15, drift: 0.09, amp: o.amp }), { color: o.color || C.red, w: o.w || 5 });
  }
  // 荧光笔划重点（粗半透明笔触）
  function highlight(parent, x1, y, x2, o = {}) {
    const d = roughPath([[x1, y + 3], [(x1 + x2) / 2, y - 2], [x2, y + 2]], { amp: 2, seed: o.seed });
    return stroke(parent, d, { color: o.color || C.red, w: o.w || 18, op: o.op == null ? 0.28 : o.op, cap: 'round' });
  }

  window.SK = {
    NS, C, FONT, RNG, nextSeed, clamp, lerp, E, el, setDefs, uid,
    wobble, catmull, monotone, roughPath, lineD, rrectD, rrectCleanD, ellipseD, ellipseCleanD, ellipsePts,
    stroke, fillPath, hatch, text, ANIMS, at, runAnims, every, show, draw, hatchIn, fade, pop, write, stamp, sfx,
    sketchShape, hatchBox, hatchCircle, arrow, arrowHead, circleMark, highlight,
  };
})();
