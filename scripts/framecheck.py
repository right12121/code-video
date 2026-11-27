"""成片画面自检：模型看不到连续画面，就把几类常见毛病算出来。只依赖 numpy。

  uv run --with numpy python framecheck.py final.mp4 [--loop] [--fps 30]

检查四件事：
  1. 空白帧：整帧几乎一个颜色（亮度标准差很小）持续 0.3 秒以上。片头片尾的有意淡入淡出会被列出来，自己判断；片中出现基本就是素材没加载或切换出错。
  2. 蓝紫占比：蓝到紫（色相 200–300°）的饱和色占画面的比例。全片平均超过 30% 时提醒：蓝紫渐变是模型的默认审美之一，确认这是品牌色而不是默认。
  3. 闪烁：任意 1 秒内大面积（超过画面 25%）亮度来回剧变超过 3 次。WCAG 2.3.1 的上限是每秒 3 次，超过可能引发光敏性癫痫，必须改。
  4. 循环接缝（--loop）：最后一帧和第一帧差多少。循环片应接近 0；明显跳变说明渲染了第 N 帧（应只渲 0 到 N−1）或运动没按整圈走。
"""
import argparse, subprocess, json
import numpy as np


def frames(path, fps, w=96):
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'json', path],
                        capture_output=True, text=True, check=True)
    s = json.loads(pr.stdout)['streams'][0]
    h = int(round(s['height'] * w / s['width'] / 2) * 2)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.uint8)
    return a.reshape(-1, h, w, 3).astype(np.float32) / 255.0


def spans(mask, fps, min_len):
    out, start = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and start is None: start = i
        if not m and start is not None:
            if (i - start) / fps >= min_len: out.append((start / fps, i / fps))
            start = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--fps', type=float, default=30)
    ap.add_argument('--loop', action='store_true')
    a = ap.parse_args()
    F = frames(a.video, a.fps)
    n = len(F); dur = n / a.fps
    lin = np.where(F <= 0.04045, F / 12.92, ((F + 0.055) / 1.055) ** 2.4)
    L = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]          # 相对亮度 0–1

    # 1. 空白帧
    blank = L.reshape(n, -1).std(axis=1) < 0.004
    bl = spans(blank, a.fps, 0.3)
    print(f'时长 {dur:.1f}s，{n} 帧（按 {a.fps:g}fps 抽）')
    print('空白帧（≥0.3 秒）：' + ('、'.join(f'{s:.2f}–{e:.2f}s' + ('（片头/片尾）' if s < 0.5 or e > dur - 0.5 else '') for s, e in bl) or '无'))

    # 2. 蓝紫占比
    mx, mn = F.max(axis=-1), F.min(axis=-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = F[..., 0], F[..., 1], F[..., 2]
    d = np.maximum(mx - mn, 1e-6)
    hue = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    bp = ((hue >= 200) & (hue <= 300) & (sat > 0.3) & (mx > 0.2)).reshape(n, -1).mean(axis=1)
    print(f'蓝紫饱和色占画面：全片平均 {bp.mean() * 100:.0f}%，最高 {bp.max() * 100:.0f}%（{bp.argmax() / a.fps:.1f}s）'
          + ('  ⚠ 超过 30%，确认是品牌色而不是默认的蓝紫渐变' if bp.mean() > 0.3 else ''))

    # 3. 闪烁：相邻帧大面积亮度剧变（变化 > 0.1 的像素超过 25%），按方向交替计次
    dL = np.diff(L, axis=0).reshape(n - 1, -1)
    up = (dL > 0.1).mean(axis=1) > 0.25
    down = (dL < -0.1).mean(axis=1) > 0.25
    ev = [(i + 1) / a.fps for i in range(n - 1) if up[i] or down[i]]
    sign = [1 if up[i] else -1 for i in range(n - 1) if up[i] or down[i]]
    worst, at = 0, None
    for i, t in enumerate(ev):
        j, flips, last = i, 0, None
        while j < len(ev) and ev[j] - t < 1.0:
            if sign[j] != last: flips += 1; last = sign[j]
            j += 1
        if flips // 2 > worst: worst, at = flips // 2, t
    print(f'大面积闪烁：最密的 1 秒里 {worst} 次' + (f'（从 {at:.2f}s 起）  ⚠ 超过每秒 3 次，必须放慢或减小亮度变化' if worst > 3 else ''))

    # 4. 循环接缝
    if a.loop:
        seam = np.abs(F[-1] - F[0]).mean() * 255
        inner = np.median(np.abs(np.diff(F, axis=0)).reshape(n - 1, -1).mean(axis=1)) * 255
        print(f'循环接缝：最后一帧和第一帧平均差 {seam:.1f}（片中相邻帧的中位数 {inner:.1f}）'
              + ('  ⚠ 接缝处明显跳一下' if seam > max(3 * inner, 2) else ''))


if __name__ == '__main__':
    main()
