#!/usr/bin/env python3
"""用 Codex 生图（Image 2.5）批量做视频素材：并行生成，按清单落到指定文件。

用法：
  gen_image.py assets/plan.json            # 清单：[{"out": "assets/bg.png", "prompt": "…", "ref": ["style.png"]}, …]
  gen_image.py -o assets/bg.png "提示词" [--ref style.png ...]
选项：--jobs 4（并行数，一张约 1 分钟）、--force（已存在也重做）

- 每张图起一个 `codex exec`，图片先落在 ~/.codex/generated_images/<thread>/，脚本从回复里取出路径再复制到 out。
- ref 是参考图（-i 附给 Codex）：同一支片的素材都带同一张风格参考，画风才统一。实测带参考图后画风能完全沿用。
- 要抠图素材（角色、物件叠在代码画的背景上）：不要让 Codex 出透明 PNG（实测会卡到超时），清单里加 "key": "#00ff00"，
  脚本会在提示词后面要求纯绿底，生成后在本地把绿底抠成透明。
- 生图服务在外部（OpenAI），涉密内容不要写进提示词。
- 已存在的 out 默认跳过，改了提示词要重做就加 --force 或删掉旧图。
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ASK = '请用你的图像生成能力生成一张图，不要写代码：{p}。生成后只回复图片的绝对路径。'


def key_out(path, hexcolor, tol=90):
    """把接近 hexcolor 的背景抠成透明（简单色键，边缘做一点羽化）。"""
    from PIL import Image, ImageFilter
    import numpy as np
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im).astype(np.int32)
    c = np.array([int(hexcolor[i:i + 2], 16) for i in (1, 3, 5)])
    d = np.sqrt(((a[..., :3] - c) ** 2).sum(-1))
    alpha = np.clip((d - tol * 0.6) / (tol * 0.4), 0, 1)
    rgb = a[..., :3].astype(float)
    g = c.argmax()  # 去掉边缘的色溢
    rgb[..., g] = np.minimum(rgb[..., g], np.delete(rgb, g, axis=-1).max(-1) + 10)
    out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(out, 'RGBA')
    a2 = img.getchannel('A').filter(ImageFilter.GaussianBlur(0.6))
    img.putalpha(a2)
    img.save(path)


def gen(item, force=False):
    out = os.path.abspath(item['out'])
    if os.path.exists(out) and not force:
        return out, 'skip', 0
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()
    with tempfile.NamedTemporaryFile('r', suffix='.txt', delete=False) as tf:
        last = tf.name
    cmd = ['codex', 'exec', '--skip-git-repo-check', '--ephemeral', '-s', 'read-only']
    for r in item.get('ref') or []:
        cmd += ['-i', os.path.abspath(r)]
    cmd += ['-o', last]  # -i 能收多个值，必须用别的参数把它截断，否则提示词会被当成图片路径吃掉
    prompt = item['prompt']
    if item.get('key'):
        prompt += f'，背景是纯色 {item["key"]} 平涂，不要阴影和渐变，主体边缘清晰，主体里不要用这个颜色'
    cmd.append(ASK.format(p=prompt))
    reply = ''
    for attempt in range(2):
        try:
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            reply = 'timeout'
            continue
        reply = open(last, encoding='utf-8', errors='ignore').read() if os.path.exists(last) else ''
        if not reply.strip():
            reply = f'codex 退出码 {r.returncode}：' + (r.stderr or '')[-300:]
        m = re.findall(r'(/[^\s`\'"]+?\.(?:png|jpg|jpeg|webp))', reply)
        if m and os.path.exists(m[-1]):
            shutil.copy(m[-1], out)
            if item.get('key'):
                key_out(out, item['key'])
            return out, 'ok', time.time() - t0
    return out, 'fail: ' + reply.strip()[:200], time.time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('plan_or_prompt')
    ap.add_argument('-o', '--out')
    ap.add_argument('--ref', action='append')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.out:
        items = [{'out': a.out, 'prompt': a.plan_or_prompt, 'ref': a.ref or []}]
    else:
        items = json.load(open(a.plan_or_prompt, encoding='utf-8'))
    bad = 0
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for out, status, dt in ex.map(lambda it: gen(it, a.force), items):
            print(f'{status:<6} {dt:5.0f}s  {out}', flush=True)
            bad += not (status in ('ok', 'skip'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
