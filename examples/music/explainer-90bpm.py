"""配乐 + 音效合成（纯代码，不用版权音乐）。

输入：audio/events.json（tools/export_events.mjs 从页面导出：章节时间、音效事件）
输出：audio/music.wav（配乐，48k 立体声）、audio/sfx.wav（音效）、audio/voice_sfx.wav（旁白 + 音效，给 mix.sh 当人声轨）

配乐：F 大调，90 BPM（1 拍 2/3 秒，1 小节 8/3 秒）。每一章从新的一小节开始，章节切换正好落在强拍上。
  开场         钢琴四分音符分解和弦
  个人简介     钢琴八分音符分解 + 垫底和弦
  核心论证     加贝斯
  项目一       加轻鼓（底鼓 1、3 拍，刷子 2、4 拍，沙锤八分）
  项目二       换成拨弦分解，鼓只留底鼓和沙锤；跨部门推进刷子回来
  组织影响力   分解和弦升八度，鼓全开
  收尾         鼓退出，钢琴放慢，「谢谢」后落主和弦长延音

运行：uv run --with numpy --with scipy python tools/music.py
"""
import json, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, 'audio', *p)
SR = 48000
ev = json.load(open(A('events.json'), encoding='utf-8'))
DUR = ev['world']['duration']
N = int(DUR * SR) + 1
rng = np.random.default_rng(20260926)
BEAT = 60 / 90
BAR = 4 * BEAT


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Bus:
    def __init__(self):
        self.L = np.zeros(N)
        self.R = np.zeros(N)

    def add(self, sig, t0, pan=0.0, gain=1.0):
        i = int(round(t0 * SR))
        if i >= N or len(sig) == 0:
            return
        if i < 0:
            sig = sig[-i:]
            i = 0
        n = min(len(sig), N - i)
        a = (pan + 1) * np.pi / 4
        self.L[i:i + n] += sig[:n] * np.cos(a) * gain
        self.R[i:i + n] += sig[:n] * np.sin(a) * gain


def tt(sec):
    return np.arange(int(sec * SR)) / SR


# ---------------- 乐器 ----------------
def piano(m, dur, vel):
    f, t = midi(m), tt(dur + 1.8)
    s = np.zeros_like(t)
    for k in range(1, 11):
        fk = k * f * np.sqrt(1 + 0.00025 * k * k)
        if fk > 15000:
            break
        amp = (1 / k ** 1.5) * np.exp(-(k - 1) * 0.45)  # 毛毡钢琴：高次谐波弱
        s += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t * (0.55 + 0.4 * k) * (1 + f / 1500))
    s *= np.clip(t / 0.007, 0, 1) * np.clip(1 - (t - dur) / 0.4, 0, 1)
    nh = int(0.004 * SR)
    s[:nh] += rng.normal(0, 1, nh) * 0.015 * np.linspace(1, 0, nh)
    return s * vel


def pluck(m, dur, vel):
    f, t = midi(m), tt(dur + 1.2)
    s = np.zeros_like(t)
    for k in range(1, 14):
        fk = k * f
        if fk > 11000:
            break
        amp = (1 / k ** 1.05) * (abs(np.sin(np.pi * k * 0.2)) + 0.04)
        s += amp * np.sin(2 * np.pi * fk * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t * (1.8 + 0.8 * k))
    s *= np.clip(t / 0.003, 0, 1) * np.clip(1 - (t - dur) / 0.25, 0, 1)
    return s * vel


def pad(ms, dur, vel):
    t = tt(dur + 2.2)
    s = np.zeros_like(t)
    for m in ms:
        f = midi(m)
        for det in (-0.0035, 0.0035):
            ph = rng.uniform(0, 2 * np.pi)
            s += np.sin(2 * np.pi * f * (1 + det) * t + ph) + 0.18 * np.sin(4 * np.pi * f * (1 + det) * t + ph)
    env = np.clip(t / 1.1, 0, 1) * np.clip(1 - (t - dur) / 2.0, 0, 1)
    return s * env * vel / (2 * len(ms))


def bass(m, dur, vel):
    f, t = midi(m), tt(dur + 0.5)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.08 * np.sin(6 * np.pi * f * t)
    return s * np.clip(t / 0.015, 0, 1) * np.exp(-t * 0.9) * np.clip(1 - (t - dur) / 0.35, 0, 1) * vel


SOS_BRUSH = butter(2, [1800, 6000], btype='band', fs=SR, output='sos')
SOS_HP = butter(2, 6500, btype='high', fs=SR, output='sos')
SOS_LP = butter(2, 2200, btype='low', fs=SR, output='sos')


def kick(vel):
    t = tt(0.45)
    f = 47 + 65 * np.exp(-t * 30)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    s[:60] += np.linspace(0.25, 0, 60)
    return s * vel


def brush(vel):
    t = tt(0.25)
    return sosfilt(SOS_BRUSH, rng.normal(0, 1, len(t))) * np.exp(-t * 20) * vel


def shaker(vel):
    t = tt(0.1)
    return sosfilt(SOS_HP, rng.normal(0, 1, len(t))) * np.clip(t / 0.012, 0, 1) * np.exp(-t * 45) * vel


def swell(dur, vel):
    t = tt(dur)
    return sosfilt(SOS_LP, rng.normal(0, 1, len(t))) * (t / dur) ** 2.6 * vel


# ---------------- 和声 ----------------
CH = {  # 名称: (贝斯, 五音排列)
    'F': (41, [53, 57, 60, 65, 69]), 'C/E': (40, [52, 55, 60, 64, 67]), 'Dm7': (38, [53, 57, 60, 62, 65]),
    'Bb': (46, [53, 57, 58, 62, 65]), 'Am7': (45, [52, 55, 57, 60, 64]), 'C': (48, [52, 55, 60, 64, 67]),
    'Gm7': (43, [53, 55, 58, 62, 65]),
}
ch = {c['label'][:2]: c['t'] for c in ev['world']['chapters']}
T1, T2, T3, T4, T5, T6 = ch['01'], ch['02'], ch['03'], ch['04'], ch['05'], ch['06']
TEND = ev['world']['endT']
seg_end = {s['id']: s['end'] for s in ev['segs']}
T_THANKS = seg_end['close'] - 0.9  # 收尾段分解和弦在「谢谢」前停下
T_CHORD = seg_end['close'] - 0.4  # 「谢谢」一说完就落主和弦（避开压低，旁白一停和弦正好浮上来）

SECTIONS = [  # (起, 止, 和弦进行, 风格)
    (0.15, T1, ['F', 'F'], 'intro'),
    (T1, T2, ['F', 'C/E', 'Dm7', 'Bb'], 'soft'),
    (T2, T3, ['F', 'C/E', 'Dm7', 'Bb'], 'bass'),
    (T3, T4, ['F', 'Am7', 'Bb', 'C', 'Dm7', 'Bb', 'F', 'C'], 'drums'),
    (T4, T5, ['Dm7', 'Bb', 'F', 'C'], 'pluck'),
    (T5, T6, ['Dm7', 'Bb', 'F', 'C'], 'pluck_drums'),
    (T6, TEND, ['Bb', 'C', 'Dm7', 'C'], 'lift'),
    (TEND, DUR, ['F', 'C/E', 'Bb', 'F'], 'outro'),
]

music = Bus()
drums = Bus()
for (a, b, prog, style) in SECTIONS:
    sec = Bus()
    nbar = int(np.ceil((b - a) / BAR))
    for bi in range(nbar):
        t0 = a + bi * BAR
        if t0 >= b - 0.05:
            break
        name = prog[bi % len(prog)]
        if style == 'outro' and t0 >= T_THANKS - BAR * 0.25:
            break
        bs, vo = CH[name]
        # 分解和弦
        if style == 'intro':
            for j, idx in enumerate([0, 2, 4, 2]):
                sec.add(piano(vo[idx], BEAT * 1.6, 0.20), t0 + j * BEAT, pan=-0.2 + 0.1 * idx)
        elif style in ('soft', 'bass', 'drums', 'lift'):
            pat = [0, 1, 2, 3, 4, 3, 2, 1] if style != 'lift' else [1, 2, 3, 4, 4, 3, 2, 3]
            lift = 12 if style == 'lift' else 0
            v = {'soft': 0.18, 'bass': 0.17, 'drums': 0.15, 'lift': 0.16}[style]
            for j, idx in enumerate(pat):
                acc = 1.15 if j % 2 == 0 else 0.85
                sec.add(piano(vo[idx] + lift, BEAT * 0.9, v * acc), t0 + j * BEAT / 2, pan=-0.35 + 0.17 * idx)
            sec.add(pad(vo[:4], BAR, 0.065), t0, pan=0)
        elif style in ('pluck', 'pluck_drums'):
            for j, idx in enumerate([0, 2, 3, 4, 1, 3, 2, 4]):
                sec.add(pluck(vo[idx], BEAT * 0.8, 0.17 * (1.1 if j % 2 == 0 else 0.85)), t0 + j * BEAT / 2, pan=0.3 - 0.15 * idx)
            sec.add(pad(vo[:4], BAR, 0.065), t0)
        elif style == 'outro':
            for j, idx in enumerate([0, 2, 4, 3]):
                sec.add(piano(vo[idx], BEAT * 1.8, 0.17), t0 + j * BEAT, pan=-0.2 + 0.1 * idx)
            sec.add(pad(vo[:4], BAR, 0.065), t0)
        # 贝斯
        if style in ('bass', 'drums', 'pluck', 'pluck_drums', 'lift'):
            sec.add(bass(bs, BEAT * 1.8, 0.24), t0)
            if style != 'bass':
                sec.add(bass(bs + 7 if bs + 7 < 52 else bs - 5, BEAT * 1.6, 0.18), t0 + 2 * BEAT)
        # 鼓
        if style in ('drums', 'pluck', 'pluck_drums', 'lift'):
            for beat in range(4):
                tb = t0 + beat * BEAT
                if tb >= b - 0.02:
                    break
                if beat in (0, 2):
                    drums.add(kick(0.30 if style != 'pluck' else 0.24), tb)
                if beat in (1, 3) and style in ('drums', 'pluck_drums', 'lift'):
                    drums.add(brush(0.09), tb, pan=0.1)
                for h in range(2):
                    th = tb + h * BEAT / 2
                    if th < b - 0.02:
                        drums.add(shaker(0.035 * (1.3 if h else 0.8)), th, pan=0.35)
    # 段尾：把越过边界的长音在 0.25 秒内收掉，混响尾巴留给下一段
    ib = int(b * SR)
    fl = int(0.25 * SR)
    for arr in (sec.L, sec.R):
        if ib < N:
            lo = max(0, ib - fl)
            arr[lo:ib] *= np.linspace(1, 0, ib - lo)
            arr[ib:] = 0
    music.L += sec.L
    music.R += sec.R

# 大段落前的铺垫（噪声渐强，落在新段第一拍）
for tb in (T3, T4, T6):
    music.add(swell(1.5, 0.05), tb - 1.5, pan=0)
# 收尾主和弦：「谢谢」处落下，长延音到片尾
bs, vo = CH['F']
for k, m in enumerate(vo):
    music.add(piano(m, 3.6, 0.14), T_CHORD + k * 0.03, pan=-0.3 + 0.15 * k)
music.add(piano(bs + 12, 3.6, 0.12), T_CHORD)
music.add(pad(vo[:4], DUR - T_CHORD - 1.2, 0.10), T_CHORD - 0.6)

# 混响（合成的指数衰减噪声脉冲响应）
def reverb(x, seconds=2.2, wet=0.22, seed=1):
    r = np.random.default_rng(seed)
    t = tt(seconds)
    ir = r.normal(0, 1, len(t)) * np.exp(-t * 3.2)
    ir = sosfilt(butter(1, 5000, btype='low', fs=SR, output='sos'), ir)
    ir /= np.sqrt((ir ** 2).sum())
    return (1 - wet) * x + wet * fftconvolve(x, ir)[: len(x)]


mL = reverb(music.L, seed=1) + reverb(drums.L, 1.2, 0.12, seed=3)
mR = reverb(music.R, seed=2) + reverb(drums.R, 1.2, 0.12, seed=4)
# 片尾 2.5 秒淡出到静音
fo = int(1.6 * SR)
env = np.ones(N)
env[-fo:] = np.linspace(1, 0, fo) ** 1.5
mL *= env
mR *= env


def write(path, L, R):
    x = np.stack([L, R], axis=1)
    assert np.isfinite(x).all(), 'NaN/inf in ' + path
    peak = np.quantile(np.abs(x), 0.9995)
    x = x / (peak + 1e-9) * 0.5 if peak > 0.5 else x
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


write(A('music_raw.wav'), mL, mR)

# ---------------- 音效 ----------------
sfx = Bus()
SOS_PENCIL = butter(2, [1800, 5500], btype='band', fs=SR, output='sos')
SOS_FLAP = butter(2, [400, 2200], btype='band', fs=SR, output='sos')
SOS_WL = butter(2, [250, 1400], btype='band', fs=SR, output='sos')
SOS_WH = butter(2, [900, 3500], btype='band', fs=SR, output='sos')
DB = lambda d: 10 ** (d / 20)
SCALE = [65, 67, 69, 72, 74, 77, 79, 81, 84]  # F 大调五声音阶（F4 起）


def pencil(dur, gain):
    t = tt(max(0.2, dur))
    grain = np.zeros_like(t)
    k = 0.0
    while k < t[-1]:  # 一笔一笔的沙沙声
        L = rng.uniform(0.03, 0.09)
        i0, i1 = int(k * SR), int(min(t[-1], k + L) * SR)
        if i1 > i0:
            grain[i0:i1] += rng.uniform(0.4, 1.0) * np.sin(np.linspace(0, np.pi, i1 - i0))
        k += L * rng.uniform(0.7, 1.1)
    s = sosfilt(SOS_PENCIL, rng.normal(0, 1, len(t))) * grain
    s *= np.clip(t / 0.05, 0, 1) * np.clip((t[-1] - t) / 0.2, 0, 1)
    return s / (np.abs(s).max() + 1e-9) * DB(-40) * gain


def tone(f, dur, parts=((1, 1),), decay=6.0, att=0.004):
    t = tt(dur)
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * decay * (1 + 0.6 * (m - 1))) for m, a in parts)
    return s * np.clip(t / att, 0, 1)


def stamp(gain):
    t = tt(0.35)
    f = 58 + 50 * np.exp(-t * 35)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)
    s += sosfilt(SOS_LP, rng.normal(0, 1, len(t))) * np.exp(-t * 60) * 0.6
    return s / np.abs(s).max() * DB(-26) * gain


def flag(gain):
    t = tt(0.35)
    s = sosfilt(SOS_FLAP, rng.normal(0, 1, len(t))) * (0.5 + 0.5 * np.sin(2 * np.pi * 22 * t) ** 2) * np.exp(-t * 9)
    return s / np.abs(s).max() * DB(-34) * gain + stamp(0.35)


def whoosh(dur, gain):
    t = tt(dur)
    x = t / dur
    env = np.sin(np.pi * np.clip(x, 0, 1)) ** 2
    n = rng.normal(0, 1, len(t))
    lo, hi = sosfilt(SOS_WL, n), sosfilt(SOS_WH, n)
    s = (lo * (1 - x) + hi * x) * env  # 两个固定滤波交叉渐变，不用时变滤波
    return s / (np.quantile(np.abs(s), 0.999) + 1e-9) * DB(-36) * gain


def bell(f, gain, dur=1.4):
    s = tone(f, dur, ((1, 1), (2.76, 0.35), (5.4, 0.12)), decay=2.6, att=0.002)
    return s / np.abs(s).max() * gain


for e in ev['sfx']:
    t, ty, g = e['t'], e['type'], e.get('gain', 1.0)
    if ty == 'pencil':
        sfx.add(pencil(e.get('dur', 0.6), g), t, pan=rng.uniform(-0.3, 0.3))
    elif ty == 'stamp':
        sfx.add(stamp(g), t)
    elif ty == 'flag':
        sfx.add(flag(g), t, pan=0.15)
    elif ty == 'pop':
        s = tone(760, 0.18, ((1, 1), (2, 0.2)), decay=28)
        sfx.add(s / np.abs(s).max() * DB(-33) * g, t)
    elif ty == 'step':
        m = SCALE[e.get('n', 0) % len(SCALE)]
        s = tone(midi(m), 0.6, ((1, 1), (4, 0.25), (10, 0.05)), decay=7)
        sfx.add(s / np.abs(s).max() * DB(-32) * g, t, pan=-0.2 + 0.1 * (e.get('n', 0) % 5))
    elif ty == 'bubble':
        m = SCALE[2 + e.get('n', 0) % 6] + 12
        s = tone(midi(m), 0.2, ((1, 1),), decay=22)
        sfx.add(s / np.abs(s).max() * DB(-38) * g, t, pan=rng.uniform(-0.4, 0.4))
    elif ty == 'mark':
        s = pencil(0.18, 1.0) * DB(10)
        sfx.add(s * g, t)
    elif ty == 'tock':
        s = tone(620, 0.12, ((1, 1), (2.3, 0.3)), decay=45) + sosfilt(SOS_FLAP, rng.normal(0, 1, len(tt(0.12)))) * np.exp(-tt(0.12) * 70) * 0.3
        sfx.add(s / np.abs(s).max() * DB(-36) * g, t)
    elif ty == 'turn':
        tq = tt(0.4)
        s = np.sin(2 * np.pi * np.cumsum(420 + 420 * tq / 0.4) / SR) * np.sin(np.pi * tq / 0.4) ** 2
        sfx.add(s * DB(-36) * g, t)
    elif ty == 'tick':
        s = tone(1500 + 120 * (e.get('n', 0) % 4), 0.06, ((1, 1),), decay=80)
        sfx.add(s / np.abs(s).max() * DB(-40) * g, t, pan=rng.uniform(-0.4, 0.4))
    elif ty == 'pops':
        for k in range(e.get('n', 5)):
            s = tone(midi(SCALE[k % 6] + 12), 0.15, ((1, 1),), decay=26)
            sfx.add(s / np.abs(s).max() * DB(-39) * g, t + k * e.get('gap', 0.08), pan=-0.4 + 0.08 * k)
    elif ty == 'ding':
        sfx.add(bell(1318.5 if e.get('soft') else 1046.5, DB(-40 if e.get('soft') else -33) * g), t, pan=0.25 if e.get('soft') else 0)
    elif ty == 'whoosh':
        sfx.add(whoosh(e.get('dur', 1.2), g), t)
    else:
        print('未知音效类型', ty)

sL, sR = reverb(sfx.L, 1.0, 0.15, seed=5), reverb(sfx.R, 1.0, 0.15, seed=6)
x = np.stack([sL, sR], axis=1)
assert np.isfinite(x).all()
with wave.open(A('sfx.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

# 旁白 + 音效 = mix.sh 的人声轨（音效不被压低，重的落章会让配乐轻轻让一下）
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', A('narration.wav'), '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
nar = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768
vo = np.zeros((N, 2))
n = min(N, len(nar))
vo[:n, 0] += nar[:n]
vo[:n, 1] += nar[:n]
vo += x[:N]
assert np.isfinite(vo).all()
with wave.open(A('voice_sfx.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(vo, -1, 1) * 32767).astype(np.int16).tobytes())
print('music_raw.wav / sfx.wav / voice_sfx.wav →', A(''), f'{DUR:.2f}s', 'sections', [(round(a, 2), s) for a, b, p, s in SECTIONS])
