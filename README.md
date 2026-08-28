# AI Tech Video Workflow

一个面向 2–6 分钟技术知识分享的、可审计的 AI 视频生产工作流。它把“写稿、人工确认、逐句配音、实测音频时长、连续画面、字幕、音效、进度条、FFmpeg 成片”拆成可复现的阶段。

> 当前状态：可运行的 v0.1.0 工程骨架。Python 流程、审批硬门、MiniMax 逐句合成、时间轴/SRT 和 FFmpeg 合成已实现；Remotion 连续画面渲染器提供可扩展的基础组件。仓库不包含 API Key、字体、第三方素材或 BGM。

## 设计约束

- 默认画布 `1920×1080`，配置必须保持严格 `16:9`。
- **不使用 BGM**；最终音轨只包含口播和短促的转场/强调音效。
- 口播稿必须由人明确确认。脚本一旦改动，审批哈希立即失效，TTS 会拒绝运行。
- 口播按中文/英文标点切成短句，**每个短句单独请求** MiniMax `speech-2.6-turbo`，默认音色 `Podcast_girl`。
- 每段音频经 FFmpeg 标准化后用 `ffprobe` 实测时长；字幕、事件、画面和进度条都服从这条音频时间轴。
- 技术结构优先使用 SVG/HTML/Manim 等可控图形；AI 图片只用于隐喻或氛围，并通过参考图链保持连续。
- 画面是一个持续存在的“对象世界”：事件切换时复用同一对象 ID，移动、缩放、聚焦，而不是随机换一张幻灯片。

## 总体流程

```mermaid
flowchart TD
    A[选题与事实资料] --> B[技术初稿]
    B --> C[去 AI 味改写]
    C --> D[事实复核]
    D --> E{用户明确确认}
    E -- 修改 --> B
    E -- 批准并锁定哈希 --> F[按标点拆句]
    F --> G[MiniMax 逐句 TTS]
    G --> H[ffprobe 实测时长]
    H --> I[时间轴 + SRT]
    I --> J[连续画面渲染]
    J --> K[口播 + SFX + 字幕]
    K --> L[FFmpeg 最终成片]
```

## 快速开始

要求：Python 3.11+、FFmpeg/ffprobe、Node.js 20+。Remotion 仅在渲染画面时需要。

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .

# 将密钥放进当前 shell 或密钥管理器；程序不会读取 .env 文件，也不会打印密钥
export MINIMAX_API_KEY='your-key'

techvideo doctor --project examples/jvm-runtime
```

### 1. 写稿与确认

项目中的 `script/review.md` 是等待用户确认的纯口播文本。先运行项目 Skill 所描述的“技术初稿 → qu-ai-wei 改写 → 事实复核”流程，然后把最终候选稿放入该文件，并记录本次处理：

```bash
techvideo record-review --project examples/jvm-runtime \
  --skill qu-ai-wei --skill-version v0.9.0 \
  --fact-checked-by your-name \
  --source 'https://primary-source.example/doc'
```

`script/review.json` 的哈希必须和候选稿一致；候选稿修改后，要重新执行去 AI 味与事实复核并更新记录。

```bash
techvideo approve-script --project examples/jvm-runtime
```

命令会完整显示文本及 SHA-256，并要求输入完整哈希。它会生成 `script/approved.md` 和 `script/approval.json`。**自动化代理不得因沉默、默认同意或历史版本而执行这一步。**

### 2. 拆句、逐句合成和时间轴

```bash
techvideo split --project examples/jvm-runtime
techvideo synthesize --project examples/jvm-runtime
techvideo timeline --project examples/jvm-runtime
```

首次正式合成前建议先检查账号是否能使用目标音色：

```bash
techvideo voice-check --project examples/jvm-runtime
techvideo synthesize --project examples/jvm-runtime --limit 1
```

`synthesize` 会逐句调用 TTS、缓存原始响应、追加与标点对应的短停顿、标准化为 48 kHz 单声道 WAV，并实测每个文件时长。`timeline` 生成：

若专有名词需要发音覆盖，可把 `script/pronunciation.example.json` 复制为 `script/pronunciation.json`，按 MiniMax `pronunciation_dict.tone` 格式填写。它不会修改已批准正文，但会参与 TTS 缓存键。

- `build/timeline.json`
- `build/subtitles.srt`
- `build/audio/narration.wav`
- `apps/renderer/public/timeline.json`（或配置的渲染器数据路径）

### 3. 连续画面与成片

```bash
cd apps/renderer
npm install
npm run render -- --props=../../examples/jvm-runtime/build/timeline.json
cd ../..

techvideo compose --project examples/jvm-runtime \
  --visual apps/renderer/out/visuals.mp4
```

最终文件位于 `examples/jvm-runtime/build/final.mp4`。`compose` 会按阶段生成口播+音效混音、烧录字幕并封装成片；不会加入 BGM。

## 项目文件约定

```text
my-video/
├── project.toml
├── script/
│   ├── review.md          # 等待确认的最终候选稿
│   ├── review.json        # humanizer 与事实复核记录
│   ├── approved.md        # 由审批命令生成
│   ├── approval.json      # 文本哈希和审批记录
│   └── pronunciation.json # 可选发音映射，不改正文
├── scene_plan.json        # 事件、对象状态、转场音效
├── assets/
│   ├── images/
│   ├── video/
│   └── sfx/
└── build/                 # 可重建，不提交
```

完整的数据契约和阶段说明见 [docs/pipeline.md](docs/pipeline.md)，连续画面原则见 [docs/visual-language.md](docs/visual-language.md)，Skill 选择和许可证说明见 [docs/skills-and-licenses.md](docs/skills-and-licenses.md)。

## GitHub 发布前检查

```bash
python -m unittest discover -s tests -v
python /root/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/ai-tech-video
git secrets --scan  # 如本机安装了 git-secrets
```

CI 不调用真实 API，也不需要密钥。请勿提交 `.env`、`build/`、下载素材、带限制的字体或 TTS 产物。若密钥曾出现在聊天、日志或提交历史中，请立即轮换。

## 许可证

本仓库自有代码使用 MIT License。Remotion 有单独的商业使用条件，并非单纯 MIT 依赖；使用前请阅读 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 及其官方许可证。`qu-ai-wei`、Manim 等推荐能力不会被复制进本仓库，应由使用者按各自许可证独立安装。
