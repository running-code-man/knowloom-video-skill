<div align="center">

# 🎬 Knowloom Video Skill · 知织科普短片 Agent Skill

**把可靠知识织成好懂、好看的科普短片。** 给 Claude Code / Codex 一句话主题，就能反复编辑内部知识教案，并以同一套旁白高效完成分镜、真实课题画风试稿与 9:16 有声科普成片。

**免浏览器 · 离线可用 · 可选千问配音 · 一句话扩写知识教案 · 离线中文配音 · 重音高亮字幕 · 固定舞台局部知识动画 · 双比例封面与无配乐版一键出片**

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2ea043?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Agents-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Cursor-1f2937?style=flat-square" alt="AI Agents">
  <img src="https://img.shields.io/badge/Demos-5%20Built--in%20Films-d97706?style=flat-square" alt="5 Built-in Demos">
  <a href="README.en.md"><img src="https://img.shields.io/badge/Docs-English-0969da?style=flat-square" alt="English README"></a>
</p>

<p>
  <a href="#五种画风实时预览">五种画风预览</a> ·
  <a href="#30-秒跑出第一条视频">30 秒上手</a> ·
  <a href="#安装为-ai-agent-skill">安装 Skill</a> ·
  <a href="#一句话知识教案与画风迭代">知识教案与画风迭代</a> ·
  <a href="#零代码定制新题材">零代码换题材</a> ·
  <a href="#为什么选择-knowloom-video-skill">核心特性</a> ·
  <a href="docs/storyboard.md">分镜教程</a> ·
  <a href="docs/voice.md">离线配音与对齐</a> ·
  <a href="README.en.md">English</a>
</p>

</div>

---

## 五种画风实时预览

仓库内置 **5 条完整可复现样片**（均自带分句中文旁白，克隆即可直接渲染，**无需下载模型、无需 API Key、无需 Chrome/Playwright**）：

| 国风工笔 · [《八千岁为春》](examples/spring) | 宇宙暗金 · [《一粒光子的十万年》](examples/photon) | 深海荧光 · [《潜入马里亚纳海沟》](examples/abyss) | 复古剪纸 · [《车轮为什么会倒转》](examples/wheel) | 手绘羊皮纸 · [《影子为什么跟着你走》](examples/paper) |
| :---: | :---: | :---: | :---: | :---: |
| ![八千岁为春动图预览](docs/spring.gif) | ![一粒光子的十万年动图预览](docs/photon.gif) | ![潜入马里亚纳海沟动图预览](docs/abyss.gif) | ![车轮为什么会倒转动图预览](docs/wheel.gif) | ![影子为什么跟着你走动图预览](docs/paper.gif) |
| 固定舞台 · 青绿山水 · 局部题字与计数 | **纯 JSON 驱动** · 琥珀暗金 · 局部题字与计数 | **纯 JSON 驱动** · 深海荧光 · 局部题字与计数 | **纯 CPU 矢量渲染** · 轮辐旋转 · 角度对照 | **固定机位** · 米黄纸纹 · 朱红重点 · 局部教学动画 |
| [▶ 有声成片 MP4](docs/spring.mp4) · [源码](examples/spring/film.json) | [物理依据](examples/photon/sources.md) · [源码](examples/photon/film.json) | [海洋依据](examples/abyss/sources.md) · [源码](examples/abyss/film.json) | [原理拆解](examples/wheel/sources.md) · [源码](examples/wheel/film.json) | [光影依据](examples/paper/sources.md) · [源码](examples/paper/film.json) · [风格规范](docs/paper-style.md) |

<details>
<summary><b>展开查看高清五联分镜长图（《八千岁为春》 / 《一粒光子的十万年》 / 《潜入马里亚纳海沟》）</b></summary>

#### 1. 《八千岁为春》（《庄子·逍遥游》国风改编）
[![八千岁为春五联分镜](docs/frames.jpg)](docs/spring.mp4)

#### 2. 《一粒光子的十万年》（太阳辐射层随机游走 · 零 Python 改动）
![一粒光子的十万年五联分镜](docs/photon-frames.jpg)

#### 3. 《潜入马里亚纳海沟》（10,984 米深海垂直下潜 · 蓝绿荧光微粒）
![潜入马里亚纳海沟五联分镜](docs/abyss-frames.jpg)

</details>

---

## 为什么选择 Knowloom Video Skill？

| 痛点 | 传统脚本 / 浏览器渲染方案 | Knowloom Video Skill |
| :--- | :--- | :--- |
| **渲染依赖** | 需要重型无头浏览器 + Node/Remotion 工程 | 纯 Python + FFmpeg，OpenGL / CPU 双引擎直出 H.264 |
| **画风复用** | 换个题材就要重写整套前端动效代码 | `film.json` 直接配置 `worlds / relief / label / counter / finale`，统一固定舞台，只做局部知识动画 |
| **字幕与卡点** | 字幕与语音脱节、音乐盖过人声 | **先听旁白再排半拍网格**，SenseVoice 毫秒级对齐关键词重音，说话自动压低 BGM |
| **实拍混剪** | 只能做纯动画或只能剪实拍 | 原生支持本地照片/视频 `media`，读到关键词瞬间自动 `insert` 切镜 |
| **发布交付** | 只导出一个裸视频，封面文案还得另做 | `--kit` 一次输出 `film.mp4`、`no-music.mp4`（方便换平台热门音乐）、9:16/3:4 封面、SRT 字幕、分镜拼图和发布文案 |
| **内容迭代** | 换风格就要重新做脚本、配音和渲染 | 知识教案、分镜脚本、画面、旁白和画风分开保存；只换画风时复用同一套 WAV，不重复配音 |
| **质量验收** | 肉眼排查黑帧、音画不同步 | 内置 `tools/check.py` 自动全帧解码验收：检查帧数、黑帧、定格、音轨峰值与切点偏差 |

---

## 安装为 AI Agent Skill

支持 **Claude Code、Codex、Cursor、OpenClaw** 等兼容 `SKILL.md` 规范的 AI 编程 Agent：

从 GitHub 克隆并安装：

```shell
git clone https://github.com/running-code-man/knowloom-video-skill.git
cd knowloom-video-skill
python -m pip install -r requirements.txt
python tools/font.py
```

也可以解压发布压缩包后安装：

```shell
# 解压分发压缩包后，把顶层 knowloom-video-skill/ 复制到目标 Agent 的 Skills 目录
# 例如 Codex 全局目录：~/.codex/skills/knowloom-video-skill
python -m pip install -r knowloom-video-skill/requirements.txt
python knowloom-video-skill/tools/font.py
```

装好后，一句话就能开工：

```text
用 $knowloom-video-skill 给小学三年级做一条电路科普，不指定风格。
```

Skill 会先把这句话扩写成 `brief.json` 内部知识教案：推断受众阅读水平，补齐学习目标、知识点、科学边界、常见误解、生活实例、安全提醒、镜头局部动作和来源要求，再把教案展开为逐镜 `film.json`。默认使用 9:16 / 1080×1920 / 30fps、BPM 100、每条字幕不超过 18 字、固定舞台局部知识动画。未指定画风时，先用同一份旁白和五套当前课题真实分镜试稿等待选择，不重复配音。用户不需要把这些细则写进提示词。

只有确实有偏好时才需要多说一句，例如“要 16:9 横屏、45 秒、手绘羊皮纸”或“先只做分镜，不要配音”。没说到的部分由 Skill 自动补齐。旧称谓“纸面工程手绘”仍可识别，但新工程和界面统一显示为“手绘羊皮纸”。扩写规则和示例见 [一句话需求与内部扩写](docs/brief-expansion.md)。

本定制版由 `knowloom-video-skill/` 独立分发，不依赖原上游仓库中的同名目录。

### 一句话知识教案与画风迭代

Skill 把“讲什么”和“怎么画”分开管理，方便多次改稿而不必从头重做：

| 修改位置 | 作用 | 修改后的处理 |
| :--- | :--- | :--- |
| `brief.json` | 内部知识教案：受众、目标、必须讲清的知识点、科学边界、误解、实例、安全、局部教学动作与来源 | 可直接反复编辑；修改后让 Agent 据此同步更新 `film.json`、来源与画面 |
| `film.json` | 逐镜脚本与制作参数：`say`、`text`、`key`、顺序、`scene` / `world`、局部动作、BPM 等 | 只改画面或画风时复用原 WAV；改了 `say`、`text`、`key` 或分镜顺序，要重做受影响音频与 `key_at` |
| `art/`、`art.py`、`worlds` | 当前课题的真实插画、电池/导线/节点等部件与局部知识动作 | 可直接调整画面细节；无需重配旁白，但仍要通过固定舞台与局部动画验收 |
| `agents/openai.yaml` | Agent 列表中的显示名、悬浮简介和默认提示词 | 只影响 Skill 在支持该配置的 Agent 中的展示，不改变成片内容 |

### 阿里云百炼 Qwen TTS 配置

`config/voice.json` 配置远程 Qwen 配音：`qwen.base_url` 使用阿里云百炼提供的 **OpenAI 风格兼容入口** `https://token-plan.cn-beijing.maas.aliyuncs.com/compatible-mode/v1`。`qwen-audio-3.0-tts-plus` 不使用 `/audio/speech`；适配器从该入口识别工作空间与地域，调用同源的官方非实时地址 `/api/v1/services/audio/tts/SpeechSynthesizer`，下载返回的签名音频后写入分句 WAV。`qwen.api_key_env` 指向环境变量 `DASHSCOPE_API_KEY`，配置文件内不保存密钥；`qwen.models.tts` 为 `qwen-audio-3.0-tts-plus`，`qwen.voice` 内置默认使用该模型支持的男声 `longanlufeng`（女声为 `longanlingxin`），`qwen.instruction` 内置默认使用「请用温暖柔和的讲故事语气，像老师面对孩子慢慢解释。」，与试听方案 07 一致。可按选题修改或删除 `instruction`，也可选填 `qwen.speed`、`qwen.timeout` 或覆盖完整地址的 `qwen.endpoint`。

`tools/speak.py` 默认 `auto` 模式：配置完整且环境变量有值时优先使用 Qwen；请求成功就写入分句 WAV。缺少配置、未设置密钥、密钥被接口拒绝或请求失败时，只要同时提供 `--model`，就自动回退到现有 Kokoro 流程。可用 `--provider qwen` 强制千问并让错误直接暴露，或用 `--provider kokoro` 跳过云端配置。内置样片与未配置密钥的默认流程仍不需要 API Key。

如果还没选画风，Skill 会用同一份 `film.json` 和 `voice/` 生成五种当前课题的真实分镜拼图；选定后只提升对应风格的真实画面，不重新配音。以后再次切换画风仍沿用原有 WAV；只有改动文案、关键词时刻或分句顺序时，才需要更新相关音频和 `key_at`。完整规则见 [一句话需求与内部扩写](docs/brief-expansion.md) 与 [同音轨五风格试稿](docs/style-trial.md)。

---

## 30 秒跑出第一条视频

环境只需 **Python 3.10+** 和带 `libx264` 的 **FFmpeg / ffprobe**（Windows / macOS / Linux 均可，建议虚拟环境）：

```shell
cd knowloom-video-skill
python -m pip install -r requirements.txt

# 1) 渲染默认国风样片《八千岁为春》（带封面、无配乐版、SRT 字幕、发布文案）
python snapcut.py --kit

# 2) 渲染宇宙科普样片《一粒光子的十万年》
python snapcut.py examples/photon/film.json --kit

# 3) 渲染深海探索样片《潜入马里亚纳海沟》
python snapcut.py examples/abyss/film.json --kit

# 4) 无显卡 / 纯 CPU 环境？直接渲染复古剪纸样片《车轮为什么会倒转》或两镜实拍示例
python snapcut.py examples/wheel/film.json --kit
python snapcut.py examples/paper/film.json --sheet
python snapcut.py examples/first/film.json
```

打开 **`build/<项目名>/film.mp4`** 即可观看成片，同目录还会生成：
- `no-music.mp4` — 保留旁白与转场音效的无配乐版（上传抖音/小红书时直接配平台热歌）
- `cover-9x16.jpg` & `cover-3x4.jpg` — 抖音竖屏与小红书 3:4 双比例高对比封面
- `captions.srt`、`cuts.json`、`sheet.jpg`、`publish.txt` — 外挂字幕、帧级切点表、分镜拼图与发布文案

> **小贴士**
> - **同款字体**：运行 `python tools/font.py` 自动下载开源思源宋体与思源黑体（只需一次）。
> - **先看试片**：追加 `--pilot 12` 仅渲染前 12 秒并保留完整分句；追加 `--sheet` 秒出分镜拼图。
> - **自动体检**：运行 `python tools/check.py build/photon --bpm 90` 核对音画时长、0 黑帧与节拍精度。

---

## 零代码定制新题材

用内置脚手架 1 秒创建新项目（支持 `silk` 固定舞台多场景插画 / `drive` 纯 CPU 实拍卡点 / `paper` 手绘羊皮纸）：

```shell
python tools/new.py work/moon --title "为什么月亮总跟着我走" --style silk
# 固定机位、局部动画的原创讲解稿：
python tools/new.py work/shadow --title "影子为什么跟着你走" --style paper
```

只需在 `work/moon/film.json` 里填写 `worlds`（场景图、构图浮雕、章节竖字）、`counter`（关键词附近逐步点亮的计数环）和 `finale`（收尾题字），**无需修改任何 Python 代码**即可渲染固定舞台短片。旧工程的 `track`、`motes`、`leaves`、`weather` 仍可读取，但不再产生整幅运镜、全屏粒子或天气循环。

选择 `paper` 时，脚手架会生成 `"style": "paper"` 的 `film.json` 和一份可编辑的原生 `art.py`。通用视觉工具位于 `styles/paper.py`：程序生成米黄羊皮纸纹、深棕手绘线、朱红强调、标签面板、箭头与沿线光点；题材内容仍由每个项目原创绘制。完整说明见 [手绘羊皮纸规范](docs/paper-style.md)。

- **固定舞台硬约束**：所有内置与自定义风格默认采用 `"motion": {"stage": "locked", "focus": "local"}`，用户不必在每次提示词里重复。背景、主体、标题和字幕安全区整镜静止，只允许关键词触发的局部教学动作。`--sheet`、`--pilot`、`--kit` 都会先抽取开头、关键词前后和结尾的干净帧做像素级验收：标题区和字幕安全区必须静止，主体区至少有 600 个像素发生真实局部变化且变化比例不超过 55%，静态画面或整幅运动都会直接报错。通过结果写入 `cuts.json` 的 `animation_verified` 与 `animation`。完整提示词、引擎契约与验收清单见 [固定舞台与局部知识动画规范](docs/motion-principles.md)。
- 详细字段与本地素材混剪写法见 [**分镜与实拍剪辑指南**](docs/storyboard.md)
- 需要离线合成中文配音（Kokoro v1.1 zh）与自动校准关键词时间（SenseVoice INT8），见 [**离线配音与对齐教程**](docs/voice.md)

### 未指定画风：用同一套 WAV 先看五种分镜

如果还没决定用哪一种视觉语法，先把 `film.json` 和分句 WAV 定稿一次。每个候选都必须使用当前课题的真实分镜画面，不使用内容中立的占位模板：

```shell
# 1. 写五套逐镜绘制契约，不生成占位图
python tools/style_trial.py work/moon/film.json --prepare
# 2. Agent 完成各候选当前课题的 art/ 或 art.py；也可复用同课题已完成项目
python tools/style_trial.py work/moon/film.json
python tools/style_trial.py work/moon/film.json \
  --source paper=../moon-paper \
  --source cosmic-amber=../moon-cosmic
# 只重做指定候选：
python tools/style_trial.py work/moon/film.json --styles paper,cosmic-amber --force
# 用户确认后直接提升该候选的真实画面：
python tools/style_trial.py work/moon/film.json --select paper
```

命令会输出 `.style-trials/style-options.jpg`、五套当前课题的 `preview/sheet.jpg` 和 v2 版本化 `manifest.json`。Silk 候选来自真实 `art/` 与 `worlds`，Paper/Papercut 候选来自真实 `art.py` 与逐镜 `scene`；缺失时直接报错，不会回退占位图。每个候选都必须通过固定舞台/局部动画验收，清单记录 `animation_verified` 与逐镜 `visual_bindings`；`--select` 提升前还会重新渲染复验，静态候选不能进入成片。五套只读取原项目 `voice/` 中的 WAV，不重新配音、不复制音频。选定后直接提升真实画面并先备份原 `film.json` 与 `art.py`。明确指定画风时仍走原流程，不生成候选。

自定义 Skill 可以直接打成可分发的干净压缩包：

```shell
python tools/package_skill.py --out ../knowloom-video-skill.zip
```

详见 [同音轨五风格试稿与分发说明](docs/style-trial.md)。

---

## 工作原理

0. **先织知识教案**：一句自然语言需求先扩写为可反复编辑的 `brief.json`，明确受众、核心目标、必须讲清的内容、准确表述、常见误解、生活实例、安全边界、局部教学动作和可核查来源，再据此生成逐镜 `film.json`。
1. **先听旁白**：FFmpeg 解码每句录音，自动裁去首尾静音并保留句中呼吸停顿；镜头长度向上对齐到半拍网格，绝不截断尾音。
2. **再锁重音**：音乐节拍控制句子交接，关键词时间戳（`key_at`）精确控制高亮变色与 `insert` 切镜，允许在两拍之间丝滑切换画面。
3. **最后合成**：ModernGL + GLSL（或纯 CPU Pillow/aggdraw）逐帧渲染 1080×1920 30fps 画面，程序合成五声调式/电钢配乐与转场音效，人声响起自动闪避音乐，经 FFmpeg 编码输出 BT.709 H.264 / AAC。

---

## 开源协作与致谢

本定制版基于 [Vibe Short Video](https://github.com/Aminark/vibe-short-video) 扩展，新增了知织科普品牌、一句话知识教案、同音轨五风格真实课题试稿、手绘羊皮纸内置风格、固定舞台局部知识动画契约与干净分发打包。上游的版权与 MIT 许可声明继续保留在 [LICENSE](LICENSE) 中。

- 选题建议、缺陷报告与功能讨论请通过本开源仓库的 Issues 提交；代码或文档改进可提交 Pull Request。
- 提交前请运行 `python -m unittest discover -s tests`，并确认 `python tools/package_skill.py --out ../knowloom-video-skill.zip --force` 只包含可分发文件。
- 打包后的压缩包解压即可安装为独立 Skill，不包含虚拟环境、缓存、试片、成片或用户项目。

本项目受 [vibe-knowledge-film](https://github.com/HeyChengC/vibe-knowledge-film) 的知识动画思路、[vibe-zhishi](https://github.com/gnipbao/vibe-zhishi) 的试片与发布流程及 [chengfeng-videocut-skills](https://github.com/Agentchengfeng/chengfeng-videocut-skills) 的剪辑工作流启发，与抖音、小红书及以上项目无官方合作关系。

[MIT 开源许可](LICENSE) · [示例素材来源与第三方依赖](docs/credits.md) · [English Documentation](README.en.md)
