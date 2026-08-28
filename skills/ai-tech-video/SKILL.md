---
name: ai-tech-video
description: Build short Chinese technical explainer videos with fact-checked, human-approved narration; punctuation-level MiniMax TTS; measured audio timing; coherent continuous visuals; SRT subtitles; sparse transition SFX; progress bar; and FFmpeg composition. Use for JVM, Spring, MySQL and similar two-to-six-minute knowledge videos, or when maintaining this repository's video projects.
---

# AI Tech Video

按“事实优先、审批锁稿、音频定时、连续画面”的顺序工作。开始前读取仓库的 `docs/pipeline.md`；涉及画面规划时再读取 `docs/visual-language.md`。

## 不可破坏的约束

- 保持严格 16:9，默认 1920×1080。
- 不添加 BGM。只允许口播和少量转场/强调 SFX。
- 未获得用户对**当前完整口播稿**的明确批准前，不得运行 `approve-script`、真实 TTS、渲染或最终合成。
- 沉默、含糊回复、旧稿批准和“看起来没问题”都不是批准。
- 用户批准后锁定全文 SHA-256；任何字词变化都要重新展示、复核并批准。
- 逐标点拆句，每个短句单独发起一次 MiniMax 请求；不可为了省请求把相邻短句偷偷合并。
- 时间轴以标准化后音频的 `ffprobe` 实测时长为准，不用字数估算替代。

## 选题与写稿

1. 把题目缩成一个视频能回答的问题，并定义受众和 2–6 分钟目标时长。
2. 优先查官方文档、规范或一手资料。分开记录事实、类比和个人判断。
3. 写适合说出来的技术初稿：开头提出误区或问题，中段只保留一条解释主线，结尾用一张认知地图收束。
4. 若 `qu-ai-wei` 可用，用它处理已有初稿。先锁定术语、版本号、数字、因果关系和否定词，再改写；它不能代替技术写作和事实核验。
5. 若相关去 AI 味、图片或动画 Skill 不可用，明确告诉用户并采用仓库内的确定性备选方案；不要静默安装第三方代码。
6. 改写后逐条对照事实笔记，尤其检查 JDK/框架/数据库版本差异。
7. 完成上述两步后运行 `record-review --skill ... --skill-version ... --fact-checked-by ...`，让记录哈希绑定当前候选稿。不得虚构 Skill 名称或版本。

不要机械使用“首先、其次、最后”、空洞总结、夸张承诺或连续反问。用具体例子和自然停顿代替模板句式，但不要牺牲术语精度。

## 用户审批硬门

将仅含口播正文的候选稿写入项目 `script/review.md`，并验证匹配的 `script/review.json`。在对话里完整展示它，并明确说明这是 TTS 前最后确认。然后停止，等待用户明确批准或提出修改。

只有在用户批准刚刚展示的同一版本后，才可运行：

```bash
techvideo approve-script --project PROJECT
```

交互输入完整 SHA-256。自动化环境可以传 `--confirmation`，但仅限当前用户已明确批准完全相同文本的情况。随后运行 `verify-approval`；不要手工伪造 `approval.json`。

## 配音与排轴

1. 先运行 `voice-check`，再用 `synthesize --limit 1` 做短测。`Podcast_girl` 是否可用取决于 MiniMax 账号。
2. 运行 `split` 并检查短句。分割器只改变请求边界，不改变口播文字。
3. 用 `synthesize` 逐句请求 `speech-2.6-turbo`。不要打印密钥或完整服务响应。
4. 运行 `timeline`。确认所有片段为 `ready`，并检查总音频与分段累计漂移。
5. 抽听专有名词、英文字母、数字和句间节奏。需要改正文时回到 review 状态并重新批准；仅发音提示可放在独立的合成配置中，但必须验证去掉提示后的口播文字不变。

详细命令和故障处理见 `references/workflow.md`。

## 连续画面

- 先建立一个概念世界，再移动视线；不要为每句话随机生成一张图。
- 相邻事件复用稳定对象 ID。通过位置、尺寸、透明度和焦点插值保持空间关系。
- 一句口播只安排一个主要视觉变化；需要阅读时让画面停住。
- 技术结构使用 SVG/HTML/Manim 等确定性图形。AI 图片仅用于隐喻，并使用上一张已批准图片作为后续编辑/参考以保持角色、镜头、光线和配色连贯。
- 不在 AI 图片中生成技术文字；由渲染器叠加可校对的文本。
- 在 `assets/credits.json` 记录来源、许可、生成模型/提示和修改。
- 借鉴优秀创作者的清晰度和节奏，不复制其脚本、品牌、画面资产或标志性版式。

## 合成与验收

先让 Remotion 输出无声画面，再运行 `compose` 混入口播、稀疏 SFX 和字幕。成片前检查：

- 首尾无截断，字幕不越安全区，进度条走满。
- 每个事件覆盖正确的短句 ID；转场音效只出现在事件边界且不盖住口播。
- 画面、口播和字幕在片尾的误差不超过一帧或可解释的编码尾差。
- 全片没有 BGM 输入或残留音轨。
- 技术名词、版本边界和所有素材许可再次通过人工检查。

发布到 GitHub 前运行测试、Skill 校验和全历史密钥扫描。不得提交 `.env`、生成语音、下载素材、限制字体、`build/` 或 Remotion 输出。
