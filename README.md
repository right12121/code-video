# code-video：用写代码的方式做视频

一个给 AI 编程助手用的 Agent Skill（Claude Code、Codex、Antigravity 等支持 `SKILL.md` 的工具都能用）。

它让模型自己写 HTML / Canvas / SVG / WebGL 逐帧画面，用无头浏览器截帧、ffmpeg 合成，旁白和配乐也用代码生成。适合做讲解视频、产品宣传片、汇报开场片、数据故事、动效短片和 MV。

```mermaid
flowchart LR
  A["问清需求"] --> B["备料：事实底稿、素材、参考风格"]
  B --> C["分镜 + 关键帧联络表"]
  C --> D["写页面：seek(t) 逐帧可重算"]
  D --> E["渲染：Playwright 截帧 + ffmpeg"]
  E --> F["自检：文字、节奏、音画、响度"]
  F --> G["交付 / 改稿"]
```

## 这个 skill 提供什么

创意和实现交给模型自己发挥，skill 只补创作以外的东西：

- **流程节点**：先确认分镜和关键帧，再渲染整片；交付前有一套自检清单。
- **验证过的脚本**：渲染、旁白与字幕时间轴、混音、抽帧联络表、文字和音画检查、生图、免费图生视频。
- **参考资料**：风格参考库（带代表作链接）、运动规则、开题提示词写法、宣传片的故事框架、踩坑记录。

## 安装

把仓库克隆到你的助手读取 skill 的目录，例如：

```bash
# Claude Code
git clone https://github.com/right12121/code-video ~/.claude/skills/code-video
# 其他支持 Agent Skills 的工具，放到它对应的 skills 目录即可
```

然后装依赖：

```bash
npm i -g playwright && npx playwright install chromium   # 渲染
brew install ffmpeg                                      # 合成（Linux 用包管理器装）
pip install -r ~/.claude/skills/code-video/requirements.txt
python3 ~/.claude/skills/code-video/scripts/doctor.py    # 自检
```

可选依赖：生图脚本 `gen_image.py` 需要 [Codex CLI](https://github.com/openai/codex)；图生视频 `wan_i2v.py` 需要 `gradio_client`（Hugging Face 免费额度）。

## 怎么用

装好后直接跟助手说「帮我做个 30 秒的产品宣传片」「把这份文档做成 2 分钟讲解视频」，它会自动加载这个 skill。

页面约定只有一条：HTML 页面暴露 `window.DURATION`（秒）和 `window.seek(t)`，所有画面都是时间 t 的函数。最小示例见 [examples/minimal.html](examples/minimal.html)。

```bash
S=~/.claude/skills/code-video/scripts
node $S/render.mjs index.html --stills 1:开场,6:弹窗,12     # 关键帧联络表
node $S/render.mjs index.html -o preview.mp4 --scale 0.5    # 半分辨率小样
node $S/render.mjs index.html -o final.mp4 --audio mix.wav  # 终版
```

## 目录

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 主流程，助手读这个文件 |
| `scripts/` | 渲染、旁白、混音、检查、生图脚本 |
| `references/` | 风格库、运动规则、提示词、故事框架、评审、踩坑 |
| `examples/` | 最小页面、代码合成配乐、手绘笔记风零件 |

## 注意

- Edge TTS 旁白、Codex 生图、Hugging Face 图生视频都是联网服务，内容会发到对应服务商，涉密素材慎用。
- 文档以中文为主，脚本在 macOS 上验证过。

## License

MIT
