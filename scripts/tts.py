"""按段合成旁白（微软 Edge TTS），产出给页面用的时间轴：逐词时间、切好的字幕行、关键词定位函数 kt()。

旁白稿是 JSON 列表，每段一个对象：
  [{"id": "open", "text": "……", "gap": 0.4}, ...]     # gap 可选：本段结束后留白秒数
产出（写到 out_dir）：
  <id>.mp3                每段音频
  narration.wav           按时间轴拼好的整条旁白（48kHz 单声道）
  timeline.json / .js     每段 start/end/dur，以及
                            words：逐词 {t 开始秒, d 时长, i0/i1 在本段文字里的位置}
                            lines：切好的字幕行（每行不超过 --max-chars 字，句号/问号/感叹号/分号必断，顿号不断）
                            cues： 整句（兼容旧用法）
                          .js 形如 window.TIMELINE=[...]，页面直接 <script src> 引用（file:// 页面 fetch 本地 JSON 会被拦）。
                          .js 里还带两个函数：
                            kt(段id, 词, 第几次=0)    旁白说到这个词的时刻（秒），用来让画面「说到哪、画到哪」
                            ktEnd(段id, 词, 第几次=0) 这个词说完的时刻
                            subAt(t)                  t 时刻应显示的字幕行文字（没有则返回 ''）

运行（依赖用 uv 临时拉取，不装进系统）：
  uv run --with edge-tts --with numpy python tts.py script.json out_dir \
      [--voice zh-CN-XiaoxiaoNeural] [--rate +15%] [--lead 0.6] [--gap 0.35] [--max-chars 18]

语速参考（实测）：晓晓 +0% 约 3.9 字/秒，+15% 约 4.5 字/秒。3 分钟的片子旁白约 800 字（+15%）。
注意：Edge TTS 是联网服务，旁白全文会发到微软服务器合成。稿子含敏感信息时先征得用户同意。
常用中文音色：zh-CN-XiaoxiaoNeural（温暖女声）、zh-CN-YunyangNeural（新闻男声）、zh-CN-YunxiNeural（年轻男声）。
"""
import argparse, asyncio, json, os, subprocess, wave
import numpy as np
import edge_tts

SR = 48000
STRONG, MEDIUM = set('。！？；!?;…'), set('，：,:')


async def synth(text, voice, rate, mp3):
    for attempt in range(4):
        try:
            com = edge_tts.Communicate(text, voice, rate=rate, boundary='WordBoundary')
            words = []
            with open(mp3, 'wb') as f:
                async for ch in com.stream():
                    if ch['type'] == 'audio':
                        f.write(ch['data'])
                    elif ch['type'] == 'WordBoundary':
                        words.append({'t': ch['offset'] / 1e7, 'd': ch['duration'] / 1e7, 'w': ch['text']})
            return words
        except Exception:  # 网络偶发失败，重试
            if attempt == 3:
                raise
            await asyncio.sleep(2 * (attempt + 1))


def align(text, words):
    """把每个词对回原文位置；词后面的标点记进 tail。"""
    pos = 0
    for w in words:
        i = text.find(w['w'], pos)
        if i < 0:
            i = pos
        w['i0'], w['i1'] = i, min(len(text), i + len(w['w']))
        pos = w['i1']
    for k, w in enumerate(words):
        nxt = words[k + 1]['i0'] if k + 1 < len(words) else len(text)
        w['tail'] = text[w['i1']:nxt]
    return words


def make_lines(text, words, max_chars):
    lines, cur = [], []
    def flush():
        if not cur:
            return
        a, b = cur[0]['i0'], cur[-1]['i1'] + len(cur[-1]['tail'])
        s = text[a:b].strip().rstrip('，。；、：,.;:')
        if s:
            lines.append({'start': cur[0]['t'], 'end': cur[-1]['t'] + cur[-1]['d'], 'text': s})
        cur.clear()
    for k, w in enumerate(words):
        cur.append(w)
        length = cur[-1]['i1'] - cur[0]['i0']
        nxt_len = (words[k + 1]['i1'] - cur[0]['i0']) if k + 1 < len(words) else 0
        tail = set(w['tail'])
        if tail & STRONG or (tail & MEDIUM and length >= 6) or nxt_len > max_chars:
            flush()
    flush()
    for a, b in zip(lines, lines[1:]):      # 短停顿时字幕不闪
        if b['start'] - a['end'] < 0.6:
            a['end'] = b['start'] - 0.02
    return lines


def make_sentences(text, words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if set(w['tail']) & STRONG or w is words[-1]:
            a, b = cur[0]['i0'], cur[-1]['i1'] + len(cur[-1]['tail'])
            out.append({'start': cur[0]['t'], 'end': cur[-1]['t'] + cur[-1]['d'], 'text': text[a:b].strip()})
            cur = []
    return out


def decode(mp3):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


JS_HELPERS = r"""
window.kt = function (id, word, n = 0, end = false) {
  const seg = window.TIMELINE.find(s => s.id === id);
  if (!seg) throw new Error('kt: 没有这一段 ' + id);
  let idx = -1;
  for (let k = 0; k <= n; k++) { idx = seg.text.indexOf(word, idx + 1); if (idx < 0) throw new Error('kt: 段 ' + id + ' 里没有「' + word + '」'); }
  const target = end ? idx + word.length - 1 : idx;
  const w = seg.words.find(w => w.i1 > target);
  if (!w) return end ? seg.end : seg.start + (idx / seg.text.length) * seg.dur;
  const f = Math.max(0, Math.min(1, (target - w.i0 + (end ? 1 : 0)) / Math.max(1, w.i1 - w.i0)));
  return w.t + f * w.d;
};
window.ktEnd = (id, word, n = 0) => window.kt(id, word, n, true);
window.subAt = function (t) {
  for (const s of window.TIMELINE) for (const l of s.lines) if (t >= l.start && t < l.end) return l.text;
  return '';
};
"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('script')
    ap.add_argument('out_dir')
    ap.add_argument('--voice', default='zh-CN-XiaoxiaoNeural')
    ap.add_argument('--rate', default='+0%')
    ap.add_argument('--lead', type=float, default=0.6, help='片头留白秒数')
    ap.add_argument('--gap', type=float, default=0.35, help='段间默认留白秒数')
    ap.add_argument('--max-chars', type=int, default=18, help='字幕每行最多字数')
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    items = json.load(open(a.script, encoding='utf-8'))
    results = await asyncio.gather(*[synth(it['text'], it.get('voice', a.voice), it.get('rate', a.rate),
                                           os.path.join(a.out_dir, f"{it['id']}.mp3")) for it in items])
    t, timeline, clips = a.lead, [], []
    for it, words in zip(items, results):
        text = it['text']
        pcm = decode(os.path.join(a.out_dir, f"{it['id']}.mp3"))
        dur = len(pcm) / SR
        words = align(text, words)
        for w in words:
            w['t'] = round(w['t'] + t, 3); w['d'] = round(w['d'], 3)
        lines = make_lines(text, words, a.max_chars)
        sents = make_sentences(text, words)
        for x in lines + sents:
            x['start'], x['end'] = round(x['start'], 3), round(x['end'], 3)
        timeline.append({'id': it['id'], 'text': text, 'start': round(t, 3), 'end': round(t + dur, 3), 'dur': round(dur, 3),
                         'words': [{'t': w['t'], 'd': w['d'], 'i0': w['i0'], 'i1': w['i1']} for w in words],
                         'lines': lines, 'cues': sents})
        clips.append((t, pcm))
        t += dur + float(it.get('gap', a.gap))
    total = t + 0.8
    buf = np.zeros(int(total * SR) + 1, dtype=np.float32)
    for start, pcm in clips:
        i = int(start * SR)
        buf[i:i + len(pcm)] += pcm
    with wave.open(os.path.join(a.out_dir, 'narration.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())
    json.dump(timeline, open(os.path.join(a.out_dir, 'timeline.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with open(os.path.join(a.out_dir, 'timeline.js'), 'w', encoding='utf-8') as f:
        f.write('window.TIMELINE = ' + json.dumps(timeline, ensure_ascii=False) + ';\nwindow.NARRATION_END = ' + f'{total:.3f}' + ';\n' + JS_HELPERS)
    chars = sum(len(s['text']) for s in timeline); speech = sum(s['dur'] for s in timeline)
    for s in timeline:
        print(f"{s['id']:>12}  {s['start']:7.2f}s → {s['end']:7.2f}s  ({s['dur']:.2f}s, {len(s['lines'])} 行字幕)  {s['text'][:24]}")
    print(f'总长 {total:.2f}s，{chars} 字，语速约 {chars / max(speech, 0.1):.1f} 字/秒 → {a.out_dir}/narration.wav, timeline.js')


asyncio.run(main())
