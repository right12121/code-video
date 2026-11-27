"""配乐 / 混音自检：模型听不到声音，就用数字和图来验。只依赖 numpy + Pillow。

  uv run --with numpy --with pillow python audiocheck.py mix.wav \
      [--marks "0:开场,9.6:第二段,19.2:章节卡"] [--events 1.2,3.6,7.2] [--voice narration.wav] [-o envelope.png]
  --voice：传入旁白音轨后，和旁白每句开头重合的尖峰不再报（有旁白的片子，每句开头都会被当成尖峰）

输出：
  1. 整体响度（ffmpeg ebur128）：积分响度 I（目标约 -16 LUFS）、响度范围 LRA、真峰值 TP。
  2. 响度包络图：50ms 粒度，黑线是全频段 RMS，灰线是 1.5 kHz 以上（点击、打字、镲片这类高频声在全频段里会被鼓和贝斯盖住），红竖线是 --marks 段落标记。
  3. 自动检查：
     空洞：比中位数低 20 dB 以上、持续 0.3 秒以上（片头片尾各 0.5/1.5 秒不算）
     尖峰：比前后 1 秒中位数高 10 dB 以上（有意的重音可以忽略，但要心里有数）
     起音：--events 给的每个时刻，全频段或高频段比之前 150ms 高 1.5 dB 以上，才算听得出来
     对齐：--events 的每个时刻，声音真正起来的时间比画面早还是晚（毫秒）。声音要落在画面那一帧或晚 1 帧，不能早：
           声音先到比晚到容易察觉得多（ITU-R BT.1359：提前约 45ms、滞后约 125ms 开始能察觉）
  4. 频段分布：60Hz 以下、60–150Hz、150Hz–6kHz（手机外放主要能放出来的频段）、6kHz 以上各占多少能量，
     以及只算 200Hz–6kHz 的响度。代码合成的混音常把大半能量放在 60Hz 以下，电脑上听着饱满，手机外放几乎没声。
  可以直接传成片 mp4：AAC 编码会把真峰值抬高约 1 dB，最终响度和峰值以成片为准。
"""
import argparse, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SR = 48000
FONT = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    s = r[r.rfind('Summary:'):]
    g = lambda pat: float(re.search(pat, s).group(1)) if re.search(pat, s) else float('nan')
    return g(r'I:\s+(-?[\d.]+) LUFS'), g(r'LRA:\s+(-?[\d.]+) LU'), g(r'Peak:\s+(-?[\d.]+) dBFS')


def band_lufs(path, lo, hi):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', f'highpass=f={lo},lowpass=f={hi},ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = re.search(r'I:\s+(-?[\d.]+) LUFS', r[r.rfind('Summary:'):])
    return float(m.group(1)) if m else float('nan')


def onset_offset(x, t, sr=SR):
    """事件 t 附近（-80ms 到 +150ms）声音真正起来的时刻相对 t 的毫秒数；找不到返回 None。"""
    w = int(0.002 * sr)
    a0, a1 = int((t - 0.25) * sr), int((t + 0.15) * sr)
    if a0 < 0 or a1 > len(x):
        return None
    seg = x[a0:a1]
    n = len(seg) // w
    e = 20 * np.log10(np.sqrt((seg[: n * w].reshape(n, w) ** 2).mean(axis=1)) + 1e-9)
    base = np.median(e[: int(0.15 / 0.002)])          # 事件前 250–100ms 的底噪/垫底
    k0 = int(0.17 / 0.002)                             # 从 t-80ms 开始找
    for k in range(k0, n):
        if e[k] > base + 6:
            return round((a0 + k * w) / sr * 1000 - t * 1000)
    return None


def env_db(x, win):
    n = len(x) // win
    b = x[: n * win].reshape(n, win)
    return 20 * np.log10(np.sqrt((b ** 2).mean(axis=1)) + 1e-9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('wav')
    ap.add_argument('--marks', default='', help='"秒:标签,秒:标签"')
    ap.add_argument('--events', default='', help='要检查起音的时刻，逗号分隔')
    ap.add_argument('--voice', default=None, help='旁白音轨，用来排除说话起音造成的尖峰')
    ap.add_argument('-o', '--out', default=None)
    a = ap.parse_args()

    I, LRA, TP = loudness(a.wav)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.wav, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype='<f4').astype(np.float64)
    if not np.isfinite(x).all():
        sys.exit('音频里有 NaN / inf')
    X = np.fft.rfft(x)
    X[np.fft.rfftfreq(len(x), 1 / SR) < 1500] = 0
    hi = np.fft.irfft(X, len(x))
    W = int(0.05 * SR)
    full, high = env_db(x, W), env_db(hi, W)
    tw = (np.arange(len(full)) + 0.5) * 0.05
    dur = len(x) / SR

    body = (tw > 0.5) & (tw < dur - 1.5)
    med = np.median(full[body]) if body.any() else np.median(full)
    holes, run = [], None
    for t, v, ok in zip(tw, full, body):
        if ok and v < med - 20:
            run = run or [t, t]; run[1] = t
        elif run:
            if run[1] - run[0] >= 0.3: holes.append(tuple(run))
            run = None
    spikes = []
    for k in range(len(full)):
        a0, a1 = max(0, k - 20), min(len(full), k + 21)
        local = np.median(np.r_[full[a0:k], full[k + 1:a1]]) if a1 - a0 > 2 else full[k]
        if full[k] > local + 10 and (not spikes or tw[k] - spikes[-1] > 0.5):
            spikes.append(tw[k])
    if a.voice:   # 排除旁白起音：尖峰前后 0.3 秒内旁白从安静变响的，不算
        vr = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.voice, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
        vx = np.frombuffer(vr, dtype='<f4').astype(np.float64)
        venv = env_db(vx, W)
        def speech_onset(t):
            k = int(t / 0.05)
            a0, a1 = max(0, k - 6), min(len(venv), k + 6)
            return a1 > a0 + 1 and venv[a0:a1].max() - venv[max(0, a0 - 4):a0 + 1].min() > 12
        spikes = [sp for sp in spikes if not speech_onset(sp)]
    missing = []
    evs = [float(e) for e in a.events.split(',') if e.strip()]
    for e in evs:
        k = int(e / 0.05)
        if k < 3 or k + 2 >= len(full):
            continue
        before_f, before_h = full[k - 3:k].mean(), high[k - 3:k].mean()
        if full[k:k + 2].max() - before_f < 1.5 and high[k:k + 2].max() - before_h < 1.5:
            missing.append(e)

    # 去掉 300Hz 以下再找起音，不被低频垫底的起伏干扰；用 ffmpeg 的因果滤波，FFT 砍频会把起音「抹」到前面去
    hr = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.wav, '-af', 'highpass=f=300,highpass=f=300', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                        capture_output=True, check=True).stdout
    hp = np.frombuffer(hr, dtype='<f4').astype(np.float64)
    offsets = [(e, onset_offset(hp, e)) for e in evs]
    F = np.fft.rfftfreq(len(x), 1 / SR); P = np.abs(np.fft.rfft(x)) ** 2; tot = P.sum() + 1e-12
    share = lambda lo, hi: P[(F >= lo) & (F < hi)].sum() / tot * 100
    bands = [share(0, 60), share(60, 150), share(150, 6000), share(6000, SR / 2)]
    phone = band_lufs(a.wav, 200, 6000)

    # 图
    Wpx, Hpx, pad = 1800, 420, 50
    img = Image.new('RGB', (Wpx, Hpx), 'white'); d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(FONT, 16)
    except OSError:
        font = ImageFont.load_default()
    X0, X1, Y0, Y1 = pad, Wpx - 20, 20, Hpx - pad
    tx = lambda t: X0 + (X1 - X0) * t / dur
    ty = lambda db: Y1 - (Y1 - Y0) * (min(0, max(-60, db)) + 60) / 60
    for db in (-60, -40, -20, 0):
        d.line([(X0, ty(db)), (X1, ty(db))], fill='#eeeeee'); d.text((4, ty(db) - 8), f'{db}', fill='#999', font=font)
    for t in range(0, int(dur) + 1, 5):
        d.text((tx(t) - 8, Y1 + 8), f'{t}s', fill='#999', font=font)
    for h0, h1 in holes:
        d.rectangle([tx(h0), Y0, tx(h1), Y1], fill='#fff0c0')
    d.line([(tx(t), ty(v)) for t, v in zip(tw, high)], fill='#bbbbbb', width=1)
    d.line([(tx(t), ty(v)) for t, v in zip(tw, full)], fill='#222222', width=1)
    for m in [m for m in a.marks.split(',') if m.strip()]:   # 段落线最后画，不被曲线盖住
        t, _, lab = m.partition(':'); t = float(t)
        d.line([(tx(t), Y0), (tx(t), Y1)], fill='#C0002C', width=2); d.text((tx(t) + 4, Y0), lab, fill='#C0002C', font=font)
    for s in spikes:
        d.ellipse([tx(s) - 4, Y0 + 20, tx(s) + 4, Y0 + 28], fill='#e67e00')
    for e in missing:
        d.line([(tx(e), Y1 - 30), (tx(e), Y1)], fill='#1a63c9', width=3)
    out = a.out or re.sub(r'\.\w+$', '', a.wav) + '_envelope.png'
    img.save(out)

    print(f'整体响度 I={I:.1f} LUFS（目标约 -16）  响度范围 LRA={LRA:.1f} LU  真峰值 TP={TP:.1f} dBFS  时长 {dur:.1f}s')
    print(f'空洞 {len(holes)} 处：' + ('、'.join(f'{h0:.1f}–{h1:.1f}s' for h0, h1 in holes) or '无'))
    print(f'尖峰 {len(spikes)} 处：' + ('、'.join(f'{s:.1f}s' for s in spikes[:30]) or '无') + ('…' if len(spikes) > 30 else ''))
    if evs:
        print(f'事件起音：{len(evs) - len(missing)}/{len(evs)} 个听得出' + ('；听不出的：' + '、'.join(f'{e:.2f}s' for e in missing) if missing else ''))
    if evs:
        early = [(e, o) for e, o in offsets if o is not None and o < -10]
        late = [(e, o) for e, o in offsets if o is not None and o > 50]
        print('对齐（声音起来的时刻 − 画面时刻，ms）：' + '、'.join(f'{e:.2f}s {o:+d}' if o is not None else f'{e:.2f}s ?' for e, o in offsets[:40]))
        if early: print('  ⚠ 声音比画面早：' + '、'.join(f'{e:.2f}s（{o:+d}ms）' for e, o in early) + '。把音效往后挪到画面那一帧或晚 1 帧')
        if late: print('  ⚠ 声音晚了 50ms 以上：' + '、'.join(f'{e:.2f}s（{o:+d}ms）' for e, o in late) + '。检查音效文件开头有没有静音或起音太慢')
    print(f'频段能量：60Hz 以下 {bands[0]:.0f}% · 60–150Hz {bands[1]:.0f}% · 150Hz–6kHz {bands[2]:.0f}% · 6kHz 以上 {bands[3]:.0f}%；200Hz–6kHz 响度 {phone:.1f} LUFS（全频 {I:.1f}）')
    if bands[0] > 40 or I - phone > 6:
        print('  ⚠ 能量太集中在低频，手机外放会很小声：低音提高八度或减量，垫底和音效往 200Hz–6kHz 挪')
    print(f'包络图 → {out}（黑=全频段，灰=1.5kHz 以上，红=段落，黄底=空洞，橙点=尖峰，蓝线=听不出的事件）')


if __name__ == '__main__':
    main()
