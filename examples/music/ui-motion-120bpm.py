"""配乐 + UI 音效合成，只用 numpy。

读 ../timeline.json（和画面共用的节拍网格与事件点），写 music.wav（48kHz 立体声 float32）。
    python3 audio/music.py
然后用 skill 的 mix.sh 统一响度：mix.sh audio/music.wav - audio/mix.wav

设计约束（lessons.md 的坑）：
- 不用时变滤波器。铺底的明暗靠加法合成时的谐波衰减控制；噪声类声音用 FFT 幅度滤波（固定、零相位，不会发散）。
- 归一化按 99.95 分位，不按最大值；写出前断言没有 NaN / inf。
"""
import json
import pathlib
import struct

import numpy as np

SR = 48000
HERE = pathlib.Path(__file__).resolve().parent
TL = json.load(open(HERE.parent / "timeline.json", encoding="utf-8"))
BEAT = TL["beat"]
BAR = 4 * BEAT
DUR = TL["duration"]
N = int(round(DUR * SR))
Q = TL["cue"]
EV = TL["events"]
rng = np.random.default_rng(20260926)


def T(pos):
    """小节.拍.十六分 → 秒（与 grid.py 同一套记法）。"""
    p = [int(x) for x in pos.split(".")]
    bar, beat, six = p[0], (p[1] if len(p) > 1 else 1), (p[2] if len(p) > 2 else 1)
    return ((bar - 1) * 4 + (beat - 1) + (six - 1) / 4) * BEAT


STEMS = {k: np.zeros((2, N)) for k in ["kick", "clap", "hat", "bass", "pad", "arp", "pulse", "fx", "ui"]}


def put(stem, sig, t, gain=1.0, pan=0.0, right=None):
    """把单声道 sig 放到 t 秒处（等功率声像）；给了 right 就当作立体声左右两路。"""
    i0 = int(round(t * SR))
    if i0 >= N or len(sig) == 0:
        return
    l = np.asarray(sig, dtype=np.float64) * gain
    r = (np.asarray(right, dtype=np.float64) * gain) if right is not None else None
    if i0 < 0:
        l = l[-i0:]
        r = r[-i0:] if r is not None else None
        i0 = 0
    l = l[: N - i0]
    if r is None:
        a = (pan + 1) * np.pi / 4
        STEMS[stem][0, i0:i0 + len(l)] += l * np.cos(a) * np.sqrt(2)
        STEMS[stem][1, i0:i0 + len(l)] += l * np.sin(a) * np.sqrt(2)
    else:
        r = r[: N - i0]
        STEMS[stem][0, i0:i0 + len(l)] += l
        STEMS[stem][1, i0:i0 + len(r)] += r


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def fft_filter(x, lo=None, hi=None, order=2):
    """固定的零相位幅度滤波（Butterworth 形状），用于噪声类声音。"""
    n = len(x)
    nfft = 1 << (2 * n - 1).bit_length()
    X = np.fft.rfft(x, nfft)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    H = np.ones_like(f)
    if hi:
        H /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo:
        H /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    return np.fft.irfft(X * H, nfft)[:n]


def noise(dur):
    return rng.standard_normal(int(dur * SR))


# ───────────────────────── 乐器 ─────────────────────────
def pluck(m, dur=0.7, tau=0.22, bright=0.35):
    t = tt(dur)
    f = hz(m)
    s = np.sin(2 * np.pi * f * t) + bright * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (tau * 0.45)) \
        + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / (tau * 0.25))
    return s * np.minimum(1, t / 0.003) * np.exp(-t / tau)


def saw_voice(m, dur, detune_cents, bright):
    """加法合成的锯齿波；bright 控制谐波衰减（代替低通滤波）。"""
    t = tt(dur)
    f = hz(m) * 2 ** (detune_cents / 1200)
    s = np.zeros_like(t)
    for k in range(1, 12):
        if f * k > 9000:
            break
        s += np.sin(2 * np.pi * f * k * t + 0.7 * k) * (1 / k) * np.exp(-(k - 1) / bright)
    return s


def pad_chord(notes, dur, bright=2.2, attack=0.15, release=0.45):
    total = dur + release
    t = tt(total)
    env = np.minimum(1, t / attack) * np.where(t < dur, 1.0, np.exp(-(t - dur) / (release / 3)))
    L = sum(saw_voice(m, total, -7, bright) for m in notes)
    R = sum(saw_voice(m, total, +7, bright) for m in notes)
    return L * env / len(notes), R * env / len(notes)


def kick(gain=1.0, low=False):
    t = tt(0.45)
    f = (40 if low else 46) + 110 * np.exp(-t / 0.032)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.22 if low else 0.2))
    click = fft_filter(noise(0.45), lo=1500) * np.exp(-t / 0.003) * 0.25
    return (s + (0 if low else click)) * gain


def clap():
    t = tt(0.35)
    n = fft_filter(noise(0.35), lo=900, hi=4200)
    env = np.zeros_like(t)
    for d in (0.0, 0.011, 0.023):
        env += np.where(t >= d, np.exp(-(t - d) / (0.012 if d < 0.02 else 0.13)), 0)
    return n * env * 0.6


HAT_N = fft_filter(noise(0.25), lo=7000)


def hat(open_=False):
    t = tt(0.25)
    return HAT_N * np.exp(-t / (0.11 if open_ else 0.028))


def bass_note(m, dur):
    t = tt(dur + 0.08)
    f = hz(m)
    s = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) + 0.18 * np.sin(2 * np.pi * 3 * f * t)
    env = np.minimum(1, t / 0.006) * np.where(t < dur, 1 - 0.35 * np.minimum(1, t / 0.25), 0.65 * np.exp(-(t - dur) / 0.03))
    return np.tanh(1.4 * s) * env


# ───────────────────────── UI 音效 ─────────────────────────
def ui_click(pitch=2300, g=1.0):
    t = tt(0.05)
    n = fft_filter(noise(0.05), lo=2500) * np.exp(-t / 0.0035)
    b = np.sin(2 * np.pi * pitch * t) * np.exp(-t / 0.011)
    return (0.55 * n + 0.6 * b) * g


def whoosh(dur=0.5, lo=350, hi=2600):
    t = tt(dur)
    env = np.where(t < 0.11, (t / 0.11) ** 2, np.exp(-(t - 0.11) / 0.1))
    return fft_filter(noise(dur), lo=lo, hi=hi) * env


def chime(notes, decay=0.9):
    t = tt(decay * 2.2)
    s = np.zeros_like(t)
    for m in notes:
        f = hz(m)
        s += np.sin(2 * np.pi * f * t) * np.exp(-t / decay) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (decay * 0.35)) \
            + 0.1 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / (decay * 0.2))
    return s * np.minimum(1, t / 0.004) / len(notes)


def stab(notes, tau=0.4):
    return sum(pluck(m, dur=tau * 3, tau=tau, bright=0.5) for m in notes) / len(notes)


def drop():
    t = tt(1.2)
    f = 38 + 72 * np.exp(-t / 0.28)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.45)
    thump = fft_filter(noise(1.2), hi=220) * np.exp(-t / 0.05)
    return s + 0.8 * thump


def beep(m, dur=0.09):
    t = tt(dur + 0.05)
    return np.sin(2 * np.pi * hz(m) * t) * np.minimum(1, t / 0.004) * np.where(t < dur, 1, np.exp(-(t - dur) / 0.01))


def riser(dur):
    t = tt(dur)
    return fft_filter(noise(dur), lo=1200, hi=7000) * (t / dur) ** 2.2


def crash():
    t = tt(2.2)
    return fft_filter(noise(2.2), lo=3500) * np.exp(-t / 0.7) * np.minimum(1, t / 0.005)


# ───────────────────────── 和声 ─────────────────────────
BARCH = {1: "D", 2: "D", 3: "G", 4: "Bm", 5: "Bm", 6: "G", 7: "D", 8: "A", 9: "D", 10: "A", 11: "Bm", 12: "G",
         13: "Bm", 14: "G", 15: "D", 16: "A", 17: "D", 18: "A", 19: "D", 20: "G", 21: "Bm", 22: "G", 23: "Em",
         24: "A", 25: "Bm", 26: "G", 27: "D", 28: "A", 29: "G", 30: "A", 31: "G", 32: "A"}
PAD = {"D": [62, 66, 69], "G": [62, 67, 71], "A": [61, 64, 69], "Bm": [62, 66, 71], "Em": [59, 64, 67]}
ARP = {"D": [74, 78, 81], "G": [74, 79, 83], "A": [73, 76, 81], "Bm": [74, 78, 83], "Em": [71, 76, 79]}
ROOT = {"D": 38, "G": 43, "A": 45, "Bm": 47, "Em": 40}
END_T = Q["end"]                          # 最后一个和弦落在回到按钮的那一刻
NBARS = int(np.ceil(END_T / BAR))

# 铺底：每小节一个和弦，前后交叉淡化；明暗随段落变化
for b in range(1, NBARS + 1):
    t0 = (b - 1) * BAR
    t1 = min(b * BAR, END_T)
    if t1 <= t0:
        continue
    c = BARCH[b]
    act2 = 21 <= b <= 28
    bright = 1.3 if b <= 2 else (1.6 if act2 else (2.6 if 17 <= b <= 20 else 2.1))
    g = 0.10 if b <= 4 else (0.2 if b in (29, 30) else (0.16 if b >= 9 else 0.13))
    notes = PAD[c] + ([PAD[c][0] - 12] if act2 else []) + ([PAD[c][2] + 12] if 17 <= b <= 20 else [])
    L, R = pad_chord(notes, t1 - t0, bright=bright)
    put("pad", L, t0, g, right=R)

# 最后一个和弦：D 大三和弦铺底 + 上行拨弦，自然衰减到片尾
L, R = pad_chord([50, 62, 66, 69, 74], DUR - END_T - 0.9, bright=2.0, attack=0.02, release=1.4)
put("pad", L, END_T, 0.2, right=R)
for i, m in enumerate([62, 66, 69, 74, 78]):
    put("arp", pluck(m, dur=3.0, tau=0.9, bright=0.4), END_T + i * BEAT / 4, 0.24, pan=-0.3 + 0.15 * i)
put("bass", bass_note(38, 1.6), END_T, 0.32)
put("fx", crash(), END_T, 0.10)

# 引子与下坠：八分音符的轻脉冲，下坠之后停掉
for k in range(int(Q["drop_in"] / (BEAT / 2))):
    t0 = k * BEAT / 2
    c = BARCH[int(t0 // BAR) + 1]
    m = PAD[c][0] if k % 2 == 0 else PAD[c][2]
    put("pulse", pluck(m, dur=0.3, tau=0.07, bright=0.2), t0, 0.16 * (1.0 if k % 4 == 0 else 0.7), pan=0.15 if k % 2 else -0.15)

# 第 4 小节「心跳」：1 拍、3 拍各一个低沉的双响（画面上 −60% 同时轻跳）
for bt, g in [(1, 1.0), (1.5, 0.4), (3, 1.0), (3.5, 0.4)]:
    put("kick", kick(low=True), Q["drop_in"] + bt * BEAT, 0.8 * g)

# 气泡弹出、排版归位这两个「小时刻」：鼓全部让开，只留铺底和这几个音
QUIET = lambda ta: (Q["bubble0"] - 0.2 <= ta <= Q["bubble8"] + 0.2) or (Q["fmt0"] - 0.2 <= ta <= Q["fmt6"] + 0.2)

# 鼓、贝斯、琶音：按小节编排
for b in range(5, NBARS + 1):
    t0 = (b - 1) * BAR
    if t0 >= END_T:
        break
    c = BARCH[b]
    four = 7 <= b <= 28 and b != 23
    kb = [0, 1, 2, 3] if four else ([0, 2] if b in (5, 6, 31) else ([0] if b in (23, 32) else []))
    for k in kb:
        tk = t0 + k * BEAT
        if tk < END_T and not QUIET(tk):
            put("kick", kick(), tk, 0.5 if b == 5 else (0.6 if b == 6 else (0.5 if b in (29, 30) else 0.9)))
    if b in (29, 30):                                    # 抽空段：每小节第一拍一个轻底鼓，别整段空掉
        put("kick", kick(), t0, 0.5)
        put("bass", bass_note(ROOT[c], BAR * 0.9), t0, 0.2)
    if (7 <= b <= 22 or 24 <= b <= 28) and b != 23:
        for k in (1, 3):
            if not QUIET(t0 + k * BEAT):
                put("clap", clap(), t0 + k * BEAT, 0.34, pan=0.05)
    if 5 <= b <= 8 or 21 <= b <= 22 or 24 <= b <= 28 or b == 31:
        for k in range(8):
            put("hat", hat(open_=(k % 4 == 2 and b >= 21)), t0 + k * BEAT / 2, 0.16 if k % 2 else 0.1, pan=0.25)
    if 9 <= b <= 20:
        for k in range(16):
            if not QUIET(t0 + k * BEAT / 4):
                put("hat", hat(), t0 + k * BEAT / 4, [0.13, 0.05, 0.09, 0.05][k % 4], pan=0.25)
    if b == 8:                                           # 进主段前的小加花
        for k in range(4):
            put("hat", hat(), t0 + 3 * BEAT + k * BEAT / 4, 0.08 + 0.02 * k, pan=0.25)
    if 7 <= b <= 28 and b != 23:                         # 贝斯：八分音符切分
        pat = [1, 0, 1, 1, 0, 1, 1, 0] if b < 21 else [1, 1, 1, 1, 1, 1, 1, 1]
        for k, on in enumerate(pat):
            if on:
                m = ROOT[c] + (7 if (k == 7 and b < 21) else 0)
                put("bass", bass_note(m, BEAT / 2 * 0.9), t0 + k * BEAT / 2, 0.32 if b >= 21 else 0.3)
    if b == 23:
        put("bass", bass_note(ROOT[c], BAR * 0.95), t0, 0.26)
    if b == 6:
        for k in range(4):
            put("bass", bass_note(ROOT[c], BEAT * 0.8), t0 + k * BEAT, 0.22)
    if 9 <= b <= 20 or 27 <= b <= 28:                    # 十六分音符的轻琶音
        tones = ARP[c]
        for k in range(16):
            ta = t0 + k * BEAT / 4
            if Q["bubble0"] - 0.1 <= ta <= Q["bubble8"] + 0.15 or Q["fmt0"] - 0.1 <= ta <= Q["fmt6"] + 0.15:
                continue
            m = tones[k % 3] + (12 if (k // 3) % 2 else 0)
            put("arp", pluck(m, dur=0.3, tau=0.09, bright=0.25), ta, 0.07 if k % 4 else 0.1,
                pan=-0.35 if k % 2 else 0.35)
    if b in (31,):
        put("bass", bass_note(ROOT[c], BEAT * 1.8), t0, 0.28)
        put("bass", bass_note(ROOT[c], BEAT * 1.8), t0 + 2 * BEAT, 0.24)
    if b == 32:
        put("bass", bass_note(ROOT["A"], BEAT * 0.9), t0, 0.28)

# 段落之间的过门：起音前的上扬噪声、段首的镲
put("fx", riser(1.0), Q["click_reach"] - 1.0, 0.07)          # 进主段
put("fx", crash(), T("9.1"), 0.09)
put("fx", riser(Q["rev_swap"] - Q["rev_draw"]), Q["rev_draw"], 0.06)   # 收入线往上画
put("fx", riser(1.0), Q["click_rev"] - 1.0, 0.08)            # 进灵犀段
put("fx", crash(), Q["click_rev"], 0.1)
put("fx", crash(), Q["click_add"], 0.1)                      # 加量后释放

# ───────────────────────── UI 音效（和画面事件一一对应） ─────────────────────────
for s in TL["states"][1:]:                                   # 每次变形：一阵轻气流
    lo, hi = (220, 1600) if s["id"] in ("bubble", "lingxi", "end") else (350, 2600)
    put("ui", whoosh(0.5, lo, hi), s["t"] - 0.03, 0.06 if s["id"] == "palette" else 0.10)

for e in EV:
    k, t0, id_ = e["type"], e["t"], e["id"]
    if k == "click":
        put("ui", ui_click(), t0, 0.65 if id_ == "click_drop" else 0.5, pan=0.2)
    elif id_ == "grab":
        put("ui", ui_click(1700), t0, 0.45, pan=-0.2)
    elif id_ == "release":
        put("ui", ui_click(1400, 0.7), t0, 0.3, pan=0.1)

put("ui", ui_click(1200), Q["click_toggle"] + 0.045, 0.35)   # 开关：两下
put("ui", ui_click(1900), Q["click_toggle"] + 0.09, 0.3)
put("fx", drop(), Q["drop_in"], 0.75)

GIFT = Q["gift"]                                             # 体验卡：第一个明亮和弦 + 上行闪光
put("fx", stab([62, 66, 69, 74], tau=0.5), GIFT, 0.42)
for i, m in enumerate([86, 90, 93, 98]):
    put("fx", pluck(m, dur=0.6, tau=0.18, bright=0.2), GIFT + i * BEAT / 4, 0.12, pan=0.4 - 0.25 * i)

put("fx", chime([81, 88]), Q["reach"] + 0.5, 0.32)          # Toast 的勾描出来时

DETENT_NOTES = [69, 71, 73, 74, 78, 81, 83, 86]              # 放量档位：八个音逐级上行
for i, m in enumerate(DETENT_NOTES):
    put("fx", pluck(m, dur=0.6, tau=0.16, bright=0.3), Q[f"detent{i + 1}"], 0.34, pan=-0.3 + 0.08 * i)

BUBBLE_NOTES = [59, 62, 67, 71, 74, 79, 83, 86, 91]         # 四象限气泡：G 大调琶音，最后一个（排版）重
for i, m in enumerate(BUBBLE_NOTES):
    put("fx", pluck(m, dur=0.7, tau=0.2 if i < 8 else 0.45, bright=0.35), Q[f"bubble{i}"], 0.34 if i < 8 else 0.46,
        pan=-0.5 + i / 8)

put("fx", whoosh(0.7, 200, 1200), Q["bubble"], 0.16)         # 卡片收成气泡
FMT_NOTES = [74, 76, 78, 81, 83, 86, 88]                     # 排版归位：五声音阶上行的短促木鱼声
for i, m in enumerate(FMT_NOTES):
    put("fx", pluck(m, dur=0.25, tau=0.045, bright=0.6), Q[f"fmt{i}"], 0.42, pan=0.3 - 0.1 * i)
put("ui", whoosh(0.4, 600, 3000), Q["unlock_bar"], 0.08)     # 解锁条滑出
put("fx", stab([57, 61, 64, 69], tau=0.45), Q["click_unlock"], 0.34)
put("fx", pluck(86, dur=0.8, tau=0.25, bright=0.3), Q["stat_swap"], 0.3)
put("fx", pluck(90, dur=0.8, tau=0.25, bright=0.3), Q["stat_swap"] + BEAT / 4, 0.24)
put("fx", stab([62, 66, 69], tau=0.4), Q["rev_swap"], 0.3)
put("fx", pluck(81, dur=0.8, tau=0.25), Q["rev_swap"] + BEAT / 2, 0.2)
put("fx", stab([55, 59, 62, 67], tau=0.4), Q["click_year"], 0.3)

for i, st in enumerate(["step1", "step2", "step3", "step4"]):  # 灵犀每一步：计量滴答
    put("fx", pluck([79, 83, 86, 88][i], dur=0.3, tau=0.07, bright=0.5), Q[st], 0.26)
put("fx", beep(57), Q["step4"] + 0.06, 0.2)                  # 额度告急：两声低提示
put("fx", beep(57), Q["step4"] + 0.06 + BEAT / 4, 0.2)
put("fx", pluck(76, dur=0.5, tau=0.15), Q["click_add"], 0.26)  # 加量：上行两音 + 明亮和弦
put("fx", pluck(81, dur=0.8, tau=0.25), Q["click_add"] + BEAT / 4, 0.3)
put("fx", stab([57, 61, 64, 69], tau=0.45), Q["click_add"], 0.28)
for i, m in enumerate([71, 74, 78]):                         # 商业模式三个词
    put("fx", pluck(m, dur=0.6, tau=0.2), Q[f"model{i + 1}"], 0.3, pan=-0.3 + 0.3 * i)
put("fx", chime([79, 83]), Q["launch"] + 0.5, 0.3)           # 两条上线通知
put("fx", chime([81, 86]), Q["launch_row2"] + 0.5, 0.3)
for i in range(8):                                           # 敲字
    put("ui", ui_click(1800 + 130 * ((i * 5) % 7), 0.8), Q[f"key{i}"], 0.55, pan=-0.1 + 0.03 * i)
for i in range(4):
    put("ui", ui_click(3000, 0.5), Q[f"row{i}"], 0.35)
for i, k in enumerate(["nav0", "nav1", "nav2", "nav3"]):     # 方向键逐行
    put("fx", pluck([74, 78, 81, 83][i], dur=0.3, tau=0.07, bright=0.4), Q[k], 0.22)
put("ui", whoosh(0.4, 500, 3500), Q["navall"], 0.1)
put("fx", pluck(86, dur=0.5, tau=0.14), Q["navall"], 0.24)
put("ui", ui_click(1100), Q["enter"], 0.55)
put("fx", stab([55, 59, 62, 67], tau=0.4), Q["enter"], 0.26)
put("fx", chime([79, 86]), Q["toast"] + 0.5, 0.3)

# ───────────────────────── 混合、限幅、写出 ─────────────────────────
GAIN = {"kick": 0.95, "clap": 0.8, "hat": 0.8, "bass": 1.0, "pad": 1.0, "arp": 1.0, "pulse": 1.0, "fx": 1.0, "ui": 1.0}
mix = sum(STEMS[k] * g for k, g in GAIN.items())
fade = int(0.9 * SR)                                         # 片尾最后 0.9 秒收干净
mix[:, -fade:] *= np.linspace(1, 0, fade) ** 2
assert np.isfinite(mix).all(), "混音里有 NaN / inf"
p = np.percentile(np.abs(mix), 99.95)
mix = np.tanh(mix / p * 0.75 / 0.9) * 0.9                    # 按 99.95 分位归一，再软限幅
assert np.isfinite(mix).all()


def write_f32(path, x):
    data = x.T.astype("<f4").tobytes()
    ch = x.shape[0]
    hdr = b"RIFF" + struct.pack("<I", 4 + 26 + 8 + len(data)) + b"WAVE"
    hdr += b"fmt " + struct.pack("<IHHIIHHH", 18, 3, ch, SR, SR * ch * 4, ch * 4, 32, 0)
    hdr += b"data" + struct.pack("<I", len(data))
    open(path, "wb").write(hdr + data)


write_f32(HERE / "music.wav", mix)
print(f"music.wav  {DUR:.2f}s  {SR}Hz  stereo  峰值 {np.abs(mix).max():.3f}  99.95 分位原始 {p:.3f}")
