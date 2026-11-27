"""免费图生视频：Hugging Face 上的 Wan 2.2 I2V 加速版 Space（ZeroGPU 免费额度）。网络不稳时自动重连重试，结果用 curl 带重试下载。
2026-10 实测可用（人物镜头 3.5–5 秒，每条排队加生成几分钟到二十几分钟）。

用法：uv run --with gradio_client python wan_i2v.py <首帧图> "<运动描述>" <输出.mp4> [秒数=3.5]
批量：写个 shell，已存在的输出就跳过，可以反复重跑。

- 首帧图会上传到 Hugging Face 的公开 Space，含未公开信息的画面不要用。
- 运动描述用英文，写清谁在做什么动作、背景怎么动、镜头怎么走（例：the camera slowly pushes in）；文字、logo、界面不要指望它画，交给代码叠层。
- 生成的只当底片：人物动作来自它，字幕、界面、数字由代码在 HTML 里叠（见 references/assets.md）。
"""
import sys, time, os, subprocess
from gradio_client import Client, handle_file

img, prompt, out = sys.argv[1], sys.argv[2], sys.argv[3]
dur = float(sys.argv[4]) if len(sys.argv) > 4 else 3.5
NEG = ("static, frozen, morphing face, distorted hands, extra fingers, text, watermark, subtitles, logo, "
       "low quality, blurry, jitter, flicker, warped body")
STYLE = " Cinematic, photorealistic, natural motion, consistent identity, steady professional camera."
SPACE = 'zerogpu-aoti/wan2-2-fp8da-aoti-faster'
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
t0 = time.time()
for attempt in range(8):
    try:
        c = Client(SPACE, verbose=False, download_files=False)   # 只拿结果地址，下载交给 curl，避免生成完了却下载失败白跑
        job = c.submit(input_image=handle_file(img), prompt=prompt + STYLE, steps=6, negative_prompt=NEG,
                       duration_seconds=dur, guidance_scale=1, guidance_scale_2=1, seed=42, randomize_seed=False,
                       api_name='/generate_video')
        last = None
        while not job.done():
            try:
                st = job.status()
                msg = (st.code.name if hasattr(st.code, 'name') else str(st.code), getattr(st, 'rank', None), getattr(st, 'queue_size', None))
                if msg != last: print(round(time.time() - t0), 'status', msg, flush=True); last = msg
            except Exception as e:
                print('status err', str(e)[:120], flush=True)
            if time.time() - t0 > 1500: raise TimeoutError('too long')
            time.sleep(6)
        r = None
        for k in range(6):
            try: r = job.result(); break
            except Exception as e: print('result err', k, str(e)[:160], flush=True); time.sleep(5)
        if r is None: raise RuntimeError('no result')
        v = r[0] if isinstance(r, (list, tuple)) else r
        f = v.get('video', v) if isinstance(v, dict) else v
        url = f.get('url') if isinstance(f, dict) else f
        for k in range(12):
            p = subprocess.run(['curl', '-sSL', '--retry', '3', '--max-time', '120', '-o', out, url])
            if p.returncode == 0 and os.path.getsize(out) > 10000: break
            time.sleep(5)
        assert os.path.getsize(out) > 10000, 'download failed'
        print('ok', out, round(time.time() - t0), 's', flush=True)
        break
    except Exception as e:
        print('retry', attempt, type(e).__name__, str(e)[:240], flush=True)
        time.sleep(min(60, 6 * (attempt + 1)))
