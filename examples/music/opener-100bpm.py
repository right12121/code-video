"""开场片配乐：纯代码合成，100 BPM，D 大调，和画面共用同一套拍点（1 拍 = 0.6 秒）。
运行：uv run --with numpy --with scipy python music.py  →  audio/music.wav
"""
import os, wave
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

SR, BPM = 48000, 100
BEAT = 60 / BPM
TOTAL = 120 * BEAT + 2.5          # 72 秒 + 余响
N = int(TOTAL * SR)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)   # 干声
RV = np.zeros(N)                   # 混响送量（单声道）
t_all = np.arange(N) / SR

def bt(b): return b * BEAT
def idx(sec): return int(sec * SR)
def add(sig, at, pan=0.0, rev=0.0, gain=1.0):
    i = idx(at); j = min(N, i + len(sig))
    if j <= i: return
    s = sig[: j - i] * gain
    L[i:j] += s * np.sqrt(0.5 * (1 - pan)); R[i:j] += s * np.sqrt(0.5 * (1 + pan))
    if rev: RV[i:j] += s * rev
def lp(x, fc, order=2): return sosfilt(butter(order, fc, 'low', fs=SR, output='sos'), x)
def hp(x, fc, order=2): return sosfilt(butter(order, fc, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)

NOTE = {'B1': 61.74, 'D2': 73.42, 'E2': 82.41, 'G2': 98.00, 'A2': 110.0, 'B2': 123.47, 'C#3': 138.59, 'D3': 146.83,
        'E3': 164.81, 'F#3': 185.0, 'G3': 196.0, 'A3': 220.0, 'B3': 246.94, 'C#4': 277.18, 'D4': 293.66, 'E4': 329.63,
        'F#4': 369.99, 'G4': 392.0, 'A4': 440.0, 'B4': 493.88, 'D5': 587.33, 'E5': 659.25, 'F#5': 739.99, 'A5': 880.0}
CH = {  # 和弦：根音（低音）+ 铺底三音
    'D': ('D2', ['D4', 'F#4', 'A4']), 'A': ('A2', ['C#4', 'E4', 'A4']),
    'Bm': ('B1', ['D4', 'F#4', 'B4']), 'G': ('G2', ['D4', 'G4', 'B4'])}
# 每小节（4 拍）一个和弦，共 30 小节
BARS = ['Bm', 'G', 'D', 'A'] + ['D', 'A', 'Bm', 'G'] * 5 + ['Bm', 'G', 'A', 'A'] + ['D', 'D']
BARS = BARS[:30]

# ---------- 乐器 ----------
def pad_note(f, dur, att=0.5, rel=0.8):
    n = int((dur + rel) * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for det in (-0.12, 0.0, 0.11):          # 三层轻微失谐
        ff = f * 2 ** (det / 12)
        for h in range(1, 7):
            s += np.sin(2 * np.pi * ff * h * t + rng.uniform(0, 6.28)) / h ** 1.6
    env = np.minimum(1, t / att) * np.where(t < dur, 1, np.exp(-(t - dur) / (rel / 3)))
    return lp(s * env, 1500) * 0.06

def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 44 + 110 * np.exp(-t * 32)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * 7.5) + 0.25 * np.exp(-t * 300) * rng.normal(0, 1, n)
    return np.tanh(s * 1.6) * 0.55

def clap():
    n = int(0.3 * SR); s = np.zeros(n)
    for k, d in enumerate((0, 0.011, 0.022)):
        i = int(d * SR); m = int(0.012 * SR)
        s[i:i + m] += rng.normal(0, 1, m) * (0.8 - k * 0.15)
    tail = rng.normal(0, 1, n) * np.exp(-np.arange(n) / SR * 18) * 0.5
    return bp(s + tail, 900, 3200) * 0.35

def hat(open_=False):
    n = int((0.25 if open_ else 0.06) * SR); t = np.arange(n) / SR
    return hp(rng.normal(0, 1, n), 7000) * np.exp(-t * (14 if open_ else 70)) * 0.12

def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
    env = np.minimum(1, t / 0.01) * np.exp(-t * 2.5)
    return np.tanh(s * env * 1.4) * 0.28

def pluck(f, dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (4 + 3 * h)) / h ** 1.3 for h in range(1, 7))
    return s * np.minimum(1, t / 0.003) * 0.13

def bell(f, dur=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    idx_ = 2.2 * np.exp(-t * 3)
    s = np.sin(2 * np.pi * f * t + idx_ * np.sin(2 * np.pi * f * 3.5 * t))
    return s * np.exp(-t * 2.2) * np.minimum(1, t / 0.002) * 0.16

def riser(dur):
    # 三段固定滤波的噪声交叉渐变（低→中→高）+ 升调正弦，听感上是一次上扫；不用时变滤波，数值稳定
    n = int(dur * SR); t = np.arange(n) / SR; k = t / dur
    x = rng.normal(0, 1, n)
    y = lp(x, 1200) * (1 - k) ** 2 + bp(x, 1500, 4000) * np.sin(np.pi * k) + hp(x, 5000) * k ** 2
    sw = np.sin(2 * np.pi * np.cumsum(220 * 2 ** (2 * k)) / SR) * 0.12
    return (y * 0.08 + sw) * k ** 2

def impact():
    n = int(2.6 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-t * 12)) / SR) * np.exp(-t * 2.2)
    noise = lp(rng.normal(0, 1, n), 2500) * np.exp(-t * 5) * 0.4
    return np.tanh((boom + noise) * 1.3) * 0.5

def whoosh(dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 2
    return bp(rng.normal(0, 1, n), 800, 5000) * env * 0.05

def tick(f=1800):
    n = int(0.08 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 60) * 0.08

# ---------- 编排 ----------
# 铺底：全曲
for b, name in enumerate(BARS):
    root, tones = CH[name]
    start = bt(b * 4)
    if b == 27:   # 108–110 拍：A 和弦两拍，推向结尾的 D
        for k, nt in enumerate(CH['A'][1]):
            add(pad_note(NOTE[nt], 2 * BEAT, rel=0.3) * 1.2, start, pan=(k - 1) * 0.5, rev=0.35)
        add(bass(NOTE['A2'], 2 * BEAT), start)
        continue
    if b > 27:    # 结尾：D 和弦从 110 拍落下后一直延续
        continue
    for k, nt in enumerate(tones):
        add(pad_note(NOTE[nt], 4 * BEAT + 0.1), start, pan=(k - 1) * 0.5, rev=0.35)
# 结尾大和弦（110 拍）
for k, nt in enumerate(['D3', 'A3', 'D4', 'F#4', 'A4', 'D5']):
    add(pad_note(NOTE[nt], bt(9), att=0.02, rel=2.5) * 1.5, bt(110), pan=(k - 2.5) * 0.25, rev=0.5)
add(bell(NOTE['D5'], 4.0) * 1.2, bt(110), rev=0.6); add(bell(NOTE['A5'], 4.0) * 0.6, bt(110.02), pan=0.4, rev=0.6)
add(impact() * 0.9, bt(110))

# 开头心跳（0–16 拍）
for b in range(0, 16, 4):
    for off in (0, 0.55):
        add(kick() * 0.45, bt(b + off))
# 开头文字出现时的点缀
for b, nt in [(2, 'F#5'), (7.5, 'D5'), (11.3, 'A4'), (12.2, 'B4')]:
    add(pluck(NOTE[nt], 1.2) * 1.4, bt(b), pan=0.3, rev=0.5)

def groove(b0, b1, kick_pat='four', clap_on=True, hats='8', bass_on=True, arp=None):
    for b in np.arange(b0, b1, 1.0):
        bar = int(b // 4); root = NOTE[CH[BARS[bar]][0]]
        beat_in_bar = int(b % 4)
        if kick_pat == 'four' or (kick_pat == 'half' and beat_in_bar in (0, 2)):
            add(kick(), bt(b))
        if clap_on and beat_in_bar in (1, 3):
            add(clap(), bt(b), rev=0.15)
        if hats:
            step = 0.5 if hats == '8' else 0.25
            for s in np.arange(0, 1, step):
                if hats == '8' and s == 0: continue
                add(hat(), bt(b + s), pan=0.35)
        if bass_on:
            for s in (0, 0.5):
                add(bass(root * (2 if s == 0.5 and beat_in_bar == 3 else 1), BEAT * 0.48), bt(b + s))
        if arp:
            tones = [NOTE[x] for x in CH[BARS[bar]][1]]
            seq = [tones[0] * 2, tones[1] * 2, tones[2] * 2, tones[1] * 2]
            for k, s in enumerate(np.arange(0, 1, 0.25 if arp == '16' else 0.5)):
                add(pluck(seq[(int(b * 4) + k) % 4]), bt(b + s), pan=-0.3 + 0.6 * ((k % 2)), rev=0.3)

# 段落 B：半拍底鼓 + 低音
groove(16, 24, kick_pat='half', clap_on=False, hats=None)
groove(24, 31, kick_pat='half', clap_on=False, hats='8')
# 段落 C：满编
groove(34, 42, kick_pat='four', hats='8')
groove(42, 54, kick_pat='four', hats='8', arp='8')
groove(54, 65, kick_pat='four', hats='16', arp='16')
# 段落 D：先留一口气，再回来
groove(68, 70, kick_pat=None, clap_on=False, hats=None, bass_on=True, arp='8')
groove(70, 90, kick_pat='four', hats='8', arp='16')
groove(90, 94, kick_pat='four', hats='16', arp='16')
# 段落 E：收，铺底 + 琶音，底鼓退出
groove(94, 102, kick_pat=None, clap_on=False, hats=None, bass_on=True, arp='8')
groove(102, 108, kick_pat='half', clap_on=False, hats='8', bass_on=True, arp='8')

# 转场：上升音 + 重拍
for b_end, dur in [(16, bt(2)), (32, bt(2)), (66, bt(2.5)), (110, bt(2))]:
    add(riser(dur), bt(b_end) - dur, rev=0.2)
for b in (32, 66):
    add(impact(), bt(b), rev=0.3); add(hat(True) * 2, bt(b), rev=0.3)
add(impact() * 0.8, bt(34))                                   # −60% 砸下
for b, nt in [(60.2, 'A5'), (61.6, 'F#5'), (63, 'D5'), (90, 'A5'), (91, 'D5')]:   # 数字落地
    add(bell(NOTE[nt]), bt(b), pan=0.2, rev=0.45)
for b in (6, 11, 23, 42, 46, 50, 54, 76, 84, 94, 102):          # 场景切换
    add(whoosh(), bt(b) - 0.25, rev=0.2)
for b in (16.3, 19, 43.8, 76.4, 77.4, 78.4, 98, 98.5, 99, 99.5): # 卡片 / 标签出现
    add(tick(), bt(b), pan=0.2)

# ---------- 侧链压缩感：底鼓后压低铺底和低音 ----------
# （简化：对整轨按底鼓时刻做包络；只在有底鼓的段落生效）
duck = np.ones(N)
kick_times = []
for b in np.arange(16, 31, 1.0):
    if int(b % 4) in (0, 2): kick_times.append(bt(b))
for rng_ in [(34, 65), (70, 94)]:
    kick_times += [bt(b) for b in np.arange(*rng_, 1.0)]
kick_times += [bt(b) for b in np.arange(102, 108, 2.0)]
for kt in kick_times:
    i = idx(kt); j = min(N, i + int(0.4 * SR)); tt = np.arange(j - i) / SR
    duck[i:j] = np.minimum(duck[i:j], 1 - 0.35 * np.exp(-tt * 9))

# ---------- 混响 + 母带 ----------
ir_n = int(2.4 * SR); tt = np.arange(ir_n) / SR
irL = rng.normal(0, 1, ir_n) * np.exp(-tt * 2.6); irR = rng.normal(0, 1, ir_n) * np.exp(-tt * 2.6)
irL = lp(irL, 5000); irR = lp(irR, 5000)
rv_in = hp(RV, 180)
wetL = fftconvolve(rv_in, irL)[:N] * 0.012; wetR = fftconvolve(rv_in, irR)[:N] * 0.012
outL = L * duck + wetL; outR = R * duck + wetR
fade = np.ones(N); fi = idx(TOTAL - 2.0); fade[fi:] = np.linspace(1, 0, N - fi) ** 2
outL *= fade; outR *= fade
assert np.isfinite(outL).all() and np.isfinite(outR).all(), '音频里有 NaN/inf'
peak = max(np.percentile(np.abs(outL), 99.95), np.percentile(np.abs(outR), 99.95))  # 按高分位归一，个别尖峰交给 tanh 软削
outL, outR = np.tanh(outL / peak * 1.1) * 0.9, np.tanh(outR / peak * 1.1) * 0.9
os.makedirs('audio', exist_ok=True)
with wave.open('audio/music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([outL, outR], 1) * 32767).astype(np.int16).tobytes())
print(f'audio/music.wav  {TOTAL:.1f}s')
