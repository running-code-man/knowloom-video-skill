<div align="center">

# 🎬 Knowloom Video Skill · 知织科普短片 Agent Skill
## 专为知识普及与课堂教学打造的 AI 科普视频工作台。

**把可靠知识织成好懂、好看的科普短片。** 面向教师、科普创作者、知识博主与课程设计者：给 Claude Code / Codex 一句话主题，就能把可靠知识织成可编辑的教案、逐镜脚本、固定舞台教学动画、竖屏科普成片、横屏课堂视频、高清分镜与附教师拓展备注的纯图教学 PPT。

**知识普及与教学专用 · 一句话扩写知识教案 · 同音轨五风格真实分镜试选 · 固定舞台局部教学动画 · 重音字幕 · 高清分镜 · 可选横屏与 PPT · 免浏览器 · 离线可用**

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2ea043?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Agents-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Cursor-1f2937?style=flat-square" alt="AI Agents">
  <img src="https://img.shields.io/badge/Purpose-Knowledge%20Popularization%20%26%20Teaching-0f766e?style=flat-square" alt="Knowledge Popularization and Teaching">
  <img src="https://img.shields.io/badge/Demos-5%20Built--in%20Films-d97706?style=flat-square" alt="5 Built-in Demos">
  <a href="README.en.md"><img src="https://img.shields.io/badge/Docs-English-0969da?style=flat-square" alt="English README"></a>
</p>

<p>
  <a href="#为知识普及与教学而生">教学定位</a> ·
  <a href="#五种画风真实试稿与动态预览">五种画风预览</a> ·
  <a href="#30-秒跑出第一条视频">30 秒上手</a> ·
  <a href="#安装为-ai-agent-skill">安装 Skill</a> ·
  <a href="#提示词示例可直接复制">提示词示例</a> ·
  <a href="#一句话知识教案与画风迭代">知识教案与画风迭代</a> ·
  <a href="#零代码定制新题材">零代码换题材</a> ·
  <a href="#为什么它更适合知识普及与教学">核心特性</a> ·
  <a href="docs/storyboard.md">分镜教程</a> ·
  <a href="docs/voice.md">离线配音与对齐</a> ·
  <a href="README.en.md">English</a>
</p>

</div>

---

## 为知识普及与教学而生

Knowloom 不是通用娱乐短视频模板，而是围绕**知识准确性、解释顺序、课堂展示与内容复用**设计的科普创作 Skill。它先把一个主题扩写成可审阅、可反复修改的知识教案，再把每个知识点变成“看得见变化”的局部教学动作，最后从同一份脚本派生适合不同教学场景的成品。

适合这些场景：**课堂教学与课前导入、知识点总结复习、科普短视频、家校辅导、展馆与社区科普、教师课件补充、课程内容二次创作**。

| 新增能力 | 它解决的教学问题 |
| :--- | :--- |
| **一句话扩写知识教案** | 自动补齐受众水平、学习目标、必须讲清的知识点、准确表述、常见误解、生活实例、安全提醒和可核查来源，写进可编辑的 `brief.json` |
| **同音轨五风格真实分镜试选** | 未指定画风时，为当前课题真实绘制五套分镜，共用同一份 `film.json` 与 WAV，不因反复试风格重复配音 |
| **固定舞台与局部知识动画** | 整幅画面稳定，只让路径、节点、部件状态、分流汇合、箭头和正误对照在关键词附近变化，避免整幅漂浮分散学习注意力 |
| **竖屏成片与高清竖版分镜** | 竖屏用于快速总结、回顾和移动端传播；2160×3840 无字幕稳定帧可用于二次讲解、讲义、图文和课堂活动设计 |
| **按需追加 16:9 横屏视频** | 适合课堂投影、录课、会议展示和横屏平台；横屏成片与 3840×2160 横版分镜继续复用同一套旁白与时间轴 |
| **按需追加纯图教学 PPT** | 自动生成 `lesson.pptx`：每镜一页，每页只有一张无字幕高清分镜截图铺满页面，不叠加标题、关键词、页码、渐变或其他图形；有原生横屏画稿时输出 16:9，否则保留完整 9:16 构图。演讲者备注继续提供完整讲稿与 `brief.json` 补充的拓展知识、准确边界、误解、实例与安全提醒。也可一键只导出教学 PPT：不生成任何视频、不调用 FFmpeg，直接得到可上课的课件 |
| **内容与画风分离** | 教案、脚本、画面、配音、配乐和交付格式独立保存；改标题、换案例、换画风时尽量复用已有 WAV 和时间轴 |
| **全链路质量验收** | 检查字幕长度与关键词、固定舞台局部动画、黑帧、音轨峰值、切点偏差，以及竖屏和横屏的视频规格 |

> **一套可靠知识，四种教学形态：**竖屏成片用于知识总结与回顾，高清分镜用于灵活重组内容，横屏视频用于课堂展示，教学 PPT 用于教师主讲、停顿提问与课堂互动。

---

## 五种画风真实试稿与动态预览

### 同一课题的五种真实分镜

下面五张高清分镜拼图来自真实科普项目 **《认识光敏电阻》**：五套试稿共用同一份逐镜脚本和分句中文旁白，分别用五种内置画风绘制当前课题的真实分镜，并通过固定舞台与局部知识动画验收。内容与旁白保持一致，可以直观看出不同画风的视觉语法差异。

| 国风工笔 | 宇宙暗金 | 深海荧光 | 复古剪纸 | 手绘羊皮纸 |
| :---: | :---: | :---: | :---: | :---: |
| ![《认识光敏电阻》国风工笔高清分镜拼图](docs/国风工笔.jpg) | ![《认识光敏电阻》宇宙暗金高清分镜拼图](docs/宇宙暗金.jpg) | ![《认识光敏电阻》深海荧光高清分镜拼图](docs/深海荧光.jpg) | ![《认识光敏电阻》复古剪纸高清分镜拼图](docs/复古剪纸.jpg) | ![《认识光敏电阻》手绘羊皮纸高清分镜拼图](docs/手绘羊皮纸.jpg) |
| 宣纸与青绿山水 · 窗棂灯笼 · 固定舞台局部动画 | 深空黑金 · 金线轨迹 · 琥珀星点 · 固定舞台局部动画 | 深海青黑 · 荧光轨迹 · 冷色光束 · 固定舞台局部动画 | 叠纸色块 · 切边层次 · 固定舞台局部知识揭示 | 米黄羊皮纸纹 · 深棕手绘线 · 朱红重点 · 局部教学动画 |

<details>
<summary><b>展开查看《认识光敏电阻》五种风格高清分镜长图</b></summary>

#### 1. 《认识光敏电阻》（国风工笔）
![认识光敏电阻](docs/国风工笔.jpg)

#### 2. 《认识光敏电阻》（宇宙暗金）
![认识光敏电阻](docs/宇宙暗金.jpg)

#### 3. 《认识光敏电阻》（深海荧光）
![认识光敏电阻](docs/深海荧光.jpg)

#### 4. 《认识光敏电阻》（复古剪纸）
![认识光敏电阻](docs/复古剪纸.jpg)

#### 5. 《认识光敏电阻》（手绘羊皮纸）
![认识光敏电阻](docs/手绘羊皮纸.jpg)

</details>



---

## 为什么它更适合知识普及与教学？

| 教学需求 | 普通短视频做法 | Knowloom Video Skill |
| :--- | :--- | :--- |
| **先讲对，再讲好** | 拿到主题直接写口号式旁白，容易漏掉前提、误解和安全边界 | 先把主题扩写成结构化知识教案，明确学习目标、核心概念、常见误解、生活实例、准确表述、安全提醒与可核查来源 |
| **让抽象知识看得见** | 整幅画面漂浮、缩放或堆满装饰粒子，注意力被运镜带走 | 所有画风统一采用固定舞台；只在关键词附近移动路径、节点、部件状态、分流关系或对照标记，让动作服务于解释 |
| **风格反复比较不返工** | 每换一种模板就重做脚本，旁白也可能重复生成 | 未指定画风时先生成五套当前课题的真实分镜，五套共享同一份逐镜脚本和 WAV；选定后直接提升真实画面 |
| **一堂课需要多种材料** | 只有一条竖屏视频，课堂投影、讲义和互动环节还要重新制作 | 同一份内容可交付竖屏成片、高清竖版分镜、16:9 横屏成片、高清横版分镜和纯图教学 PPT |
| **老师要能掌控讲解节奏** | 课件页面堆满自动生成的标题、关键词、编号和装饰，既遮住分镜又显得杂乱 | PPT 页面只保留一张铺满页面的高清无字幕分镜；完整 `say`、关键词和按当前镜筛选的拓展知识点、科学边界、误解纠正、生活实例、安全提醒与讲解动作全部放进演讲者备注，不嵌入音频、不自动播放 |
| **内容需要持续打磨** | 改一句文案就要连画风、配音、字幕和成片全部重来 | 教案、分镜脚本、画面、旁白和画风分开保存；只改画面或风格时复用已有 WAV，改文案时只重做受影响分句 |
| **儿童与大众科普要读得顺** | 字幕过长、术语密集、旁白和关键词不同步 | 每条字幕最多 18 字，`key` 必须来自字幕原文；半拍切镜、关键词重音高亮、自动压低配乐，并支持千问或离线中文配音 |
| **成片必须可检查** | 肉眼看一遍就交付，黑帧、静帧、爆音和切点漂移难发现 | 内置 `tools/check.py` 全帧解码验收，检查帧数、黑帧、异常定格、音轨峰值、切点偏差，以及竖屏和横屏规格 |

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

Skill 会先把这句话扩写成 `brief.json` 内部知识教案：推断受众阅读水平，补齐学习目标、知识点、科学边界、常见误解、生活实例、安全提醒、镜头局部动作和来源要求，再把教案展开为逐镜 `film.json`。默认使用 9:16 / 1080×1920 / 30fps、BPM 100、每条字幕不超过 18 字、固定舞台局部知识动画；分镜数量根据知识点、实验步骤和画面阅读节奏自适应，不设固定镜数，用户明确指定总镜数时优先遵从。未指定画风时，先用同一份旁白和五套当前课题真实分镜试稿等待选择，不重复配音。用户不需要把这些细则写进提示词。

只有确实有偏好时才需要多说一句，例如“要 16:9 横屏、45 秒、手绘羊皮纸”或“先只做分镜，不要配音”。没说到的部分由 Skill 自动补齐。旧称谓“纸面工程手绘”仍可识别，但新工程和界面统一显示为“手绘羊皮纸”。扩写规则和示例见 [一句话需求与内部扩写](docs/brief-expansion.md)。

本定制版由 `knowloom-video-skill/` 独立分发，不依赖原上游仓库中的同名目录。

### 提示词示例（可直接复制）

最新版已经把受众适配、科学边界、固定舞台、局部知识动画、字幕安全区和配音复用内置到 Skill 中，因此提示词只需说清主题、受众和真正在意的偏好，不需要重复制作细则。

通用模板：

```text
用 $knowloom-video-skill 给[受众]制作一条关于[主题]的科普短片。
```

**创建与风格选择**

1. 不指定风格，用同一套旁白生成五套当前课题的真实风格试稿：

```text
用 $knowloom-video-skill 给小学三年级做一条电路科普，不指定风格。
```

2. 直接指定内置风格，不生成五套候选：

```text
用 $knowloom-video-skill 给小学三年级做一条电路科普，风格使用内置【手绘羊皮纸】。
```

内置画风可替换为：【国风工笔/国风穿梭】、【宇宙暗金】、【深海荧光】、【复古剪纸】、【手绘羊皮纸】。旧称谓“纸面工程手绘”仍可识别，但对外统一显示为“手绘羊皮纸”。

3. 指定时长和配音方式：

```text
用 $knowloom-video-skill 给五年级做一条约 90 秒的太阳系科普，使用千问语音合成，先给我看分镜拼图。
```

4. 五套候选同时比较横屏和 PPT 版式：

```text
用 $knowloom-video-skill 给小学四年级做一条声音传播科普，不指定风格，五个候选都附带横屏和 PPT 版式预览，先不要导出正式成片。
```

5. 只做分镜确认，暂不渲染成片：

```text
用 $knowloom-video-skill 给小学三年级做一条关于摩擦力的科普，先完成分镜拼图，等我确认后再继续。
```

**分镜确认与交付**

6. 只交付默认竖屏成片和高清竖版分镜：

```text
分镜确认，按当前方案导出完整竖屏成片和高清竖版分镜。
```

7. 同时追加横屏视频：

```text
分镜确认，直接成片，同时生成横屏视频。
```

8. 同时追加教学 PPT：

```text
分镜确认，直接成片，同时生成教学 PPT。
```

9. 竖屏、横屏和 PPT 全部交付：

```text
分镜确认，直接成片，同时生成横屏视频和教学 PPT。
```

不明确说“同时生成横屏视频”或“同时生成教学 PPT”时，默认只交付竖屏成片与高清竖版分镜。

**修改与复用**

10. 只修改某一镜：

```text
保持其他分镜、配音和时间轴不变，只修改第03镜，让画面更清楚地表现闭合回路。
```

11. 保留内容与配音，只换风格：

```text
保留现有的科普内容、配音和时间轴，把画风改为内置【深海荧光】，先重新生成分镜拼图供我确认。
```

12. 已有竖屏工程追加横屏，不重新配音：

```text
使用现有竖屏工程，保持文案、WAV 和时间轴不变，追加 16:9 横屏成片和横屏高清分镜。
```

13. 已有工程追加教学 PPT：

```text
使用现有工程生成教学 PPT，保留现有文案、配音和时间轴，并使用高清分镜作为课件底图。
```

14. 只生成教学 PPT，完全不渲染视频：

```text
使用 $knowloom-video-skill 新建课程《认识舵机》，受众为小学三年级，风格使用【手绘羊皮纸】，输出到 D:\课程\认识舵机。只生成教学 PPT，不渲染任何视频；制作原生 1920×1080 横屏画稿，让课件成为 16:9 宽屏纯图 PPT，并在演讲者备注中补充教师拓展知识。
```

也可以对已有工程说：

```text
使用现有工程，只生成教学 PPT，不渲染任何视频；保留现有文案、配音和时间轴。
```

15. 只修改标题：

```text
保持现有内容和分镜不变，只把主标题改为《声音是怎样旅行的》。
```

日常使用时，最推荐先用一句自然语言让 Skill 自动扩写知识教案并生成分镜；看到五套真实分镜后回复“选择第几个”或“使用【手绘羊皮纸】”，确认最终方案后再明确是否需要追加横屏视频或教学 PPT。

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

如果还没选画风，Skill 会用同一份 `film.json` 和 `voice/` 生成五种当前课题的真实分镜拼图；上方《认识光敏电阻》的五张高清拼图就是这一流程的真实产物。选定后只提升对应风格的真实画面，不重新配音。以后再次切换画风仍沿用原有 WAV；只有改动文案、关键词时刻或分句顺序时，才需要更新相关音频和 `key_at`。完整规则见 [一句话需求与内部扩写](docs/brief-expansion.md) 与 [同音轨五风格试稿](docs/style-trial.md)。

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
- `storyboard/9x16/NN.png`、`storyboard/contact-sheet.jpg`、`storyboard/manifest.json` — 2160×3840 高清竖版分镜、总览与逐镜清单

> **小贴士**
> - **同款字体**：运行 `python tools/font.py` 自动下载开源思源宋体与思源黑体（只需一次）。
> - **先看试片**：追加 `--pilot 12` 仅渲染前 12 秒并保留完整分句；追加 `--sheet` 秒出分镜拼图。
> - **自动体检**：运行 `python tools/check.py build/photon --bpm 90` 核对音画时长、0 黑帧与节拍精度。

---

## 一套知识内容，多种教学交付

默认交付是**竖屏成片 + 高清竖版分镜**。横屏与 PPT 不会擅自生成，只有用户明确要求对应成品时才追加；四类产物共用同一份 `film.json`、分句 WAV、`key_at`、BPM 与时间轴，不重新配音：

| 教学交付 | 生成方式 | 最适合的用途 |
| :--- | :--- | :--- |
| **9:16 竖屏成片 + 高清竖版分镜** | 默认 `--kit` | 知识总结、手机观看、短视频发布、快速回顾；高清分镜可用于讲义、图文和二次讲解 |
| **16:9 横屏成片 + 高清横版分镜** | 明确要求后追加 `--landscape` | 课堂投影、录课、横屏展示；不重新配音，直接复用竖屏母版的时间轴 |
| **纯图教学 PPT** | 明确要求后追加 `--ppt` | 教师主讲、课堂提问、分组讨论和按自己的节奏展开讲解；每镜一页，页面只有一个铺满页面的无字幕高清分镜图片，备注附完整讲稿与本页相关拓展知识 |
| **只生成教学 PPT（不渲染视频）** | 明确要求后独立运行 `--ppt-only` | 只要课件、不要成片时最省时间：不调用 FFmpeg、不生成 MP4、字幕、切点表、封面或发布文案，只留下 `lesson.pptx`、高清底图、拼图和清单 |
| **全部交付** | 明确要求后追加 `--landscape --ppt` | 同一主题同时需要传播成片、课堂投影与教师课件 |

```shell
# 默认：竖屏成片 + 高清竖版分镜
python snapcut.py work/circuits/film.json --kit --out build/circuits

# 用户明确说“同时生成横屏视频”时追加 16:9 成片与横屏高清分镜
python snapcut.py work/circuits/film.json --kit --landscape --out build/circuits

# 用户明确说“同时生成教学 PPT”时追加纯图课件与高清分镜底图
python snapcut.py work/circuits/film.json --kit --ppt --out build/circuits

# 用户明确说“只生成教学 PPT，不渲染任何视频”时独立导出课件
python snapcut.py work/circuits/film.json --ppt-only --out build/circuits-ppt

# 两项都明确要求时一起追加
python snapcut.py work/circuits/film.json --kit --landscape --ppt --out build/circuits
```

- **高清竖版分镜**：`storyboard/9x16/NN.png` 为无字幕稳定帧放大 2 倍的 2160×3840 PNG；清单如实记录源尺寸、倍率和 SHA-256。
- **横屏追加**：写入 `landscape/`，包含 1920×1080 的 `film.mp4`、`no-music.mp4`、`cover-16x9.jpg`、字幕、切点表、发布文案，以及 3840×2160 的 `storyboard/16x9/NN.png`。项目可提供原生 `art_landscape.py`；未提供或原生画稿验收失败时，整套横屏回退到完整竖版画面加固定教学信息区的舞台，不裁切拉伸。
- **教学 PPT 追加**：在成片根目录生成 `lesson.pptx` 与对应高清无字幕底图目录。PPT 为**纯图片模式**：每镜一页，每页只有一个铺满页面的图片对象，不叠加标题、主题句、关键词、页码、渐变、装饰或封面，也不包含视频字幕。项目有通过验收的原生 `art_landscape.py` 时输出 16:9（`slides-16x9/`，3840×2160）；没有原生横屏画稿时保留完整竖版构图，输出 9:16（`slides-9x16/`，2160×3840），绝不把 1080×1920 竖图横裁后硬放大成 16:9。底图源帧均为无字幕稳定帧，2 倍 Lanczos 输出在清单中明确标注 `upscaled: true`，不宣称原生 4K。演讲者备注保留完整 `say`，并按当前镜从 `brief.json.editorial` 补充相关拓展知识、准确表述、误解纠正、实例、安全、讲解提示与来源。
- **PPT-only 独立交付**：`--ppt-only` 不需要 `--kit`，不能与 `--sheet`、`--pilot`、`--kit`、`--landscape`、`--ppt` 同用。输出目录只写入 `lesson.pptx`、`storyboard/slides-16x9/` 或 `slides-9x16/`、`storyboard/slides-contact-sheet.jpg` 与 `storyboard/manifest.json`；不生成任何 MP4、无配乐版、`landscape/`、`captions.srt`、`cuts.json`、`cover-*.jpg`、`publish.txt`、`sheet.jpg` 或竖屏高清分镜。它不调用或检查 FFmpeg，分句 WAV 由内置 PCM 解码读取（标准未压缩 WAV；本 Skill 的合成音满足），仍会执行固定舞台/局部动画验收并复用原时间轴。指向已有成片目录时只新增或刷新课件文件，不删除原成片；想要干净目录请传入新的 `--out`。
- **质量验收**：竖屏运行 `python tools/check.py build/circuits --bpm 100`；有横屏时再运行 `python tools/check.py build/circuits/landscape --bpm 100`。检查器自动识别 1080×1920 与 1920×1080。

只有正式成片模式才接受 `--landscape`、`--ppt`；`--sheet`、`--pilot` 保持轻量预览；`--ppt-only` 是独立课件入口。生成五风格试稿时也可以加 `--landscape`、`--ppt`，为每个候选项增加 `preview/landscape.jpg` 与 `preview/ppt.jpg` 版式预览。完整设计、命名、原生横屏脚本接口、选稿备份与回退规则见 [高清分镜、16:9 横屏与教学 PPT](docs/landscape-ppt.md)。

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

- **固定舞台硬约束**：所有内置与自定义风格默认采用 `"motion": {"stage": "locked", "focus": "local"}`，用户不必在每次提示词里重复。背景、主体、标题和字幕安全区整镜静止，只允许关键词触发的局部教学动作。`--sheet`、`--pilot`、`--kit` 与 `--ppt-only` 都会先抽取开头、关键词前后和结尾的干净帧做像素级验收：标题区和字幕安全区必须静止，主体区至少有 600 个像素发生真实局部变化且变化比例不超过 55%，静态画面或整幅运动都会直接报错。通过结果写入 `cuts.json` 的 `animation_verified` 与 `animation`。完整提示词、引擎契约与验收清单见 [固定舞台与局部知识动画规范](docs/motion-principles.md)。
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

若要在选画风时同步比较追加交付，可在试稿生成命令上加 `--landscape` 或 `--ppt`，每个候选会多出 `preview/landscape.jpg` 与 `preview/ppt.jpg`；它们只是版式预览，不渲染正式成片或 PPT。选定带原生横屏画稿的候选时，工具会先备份并隔离项目旧横屏脚本，再提升候选脚本，避免新风格错误沿用旧画面。

自定义 Skill 可以直接打成可分发的干净压缩包：

```shell
python tools/package_skill.py --out ../knowloom-video-skill.zip
```

详见 [同音轨五风格试稿与分发说明](docs/style-trial.md)。

---

## 从一句话到完整教学交付

0. **先织知识教案**：一句自然语言需求先扩写为可反复编辑的 `brief.json`，明确受众、核心目标、必须讲清的内容、准确表述、常见误解、生活实例、安全边界、局部教学动作和可核查来源，再据此生成逐镜 `film.json`。
1. **先听旁白**：FFmpeg 解码每句录音，自动裁去首尾静音并保留句中呼吸停顿；镜头长度向上对齐到半拍网格，绝不截断尾音。
2. **再锁重音**：音乐节拍控制句子交接，关键词时间戳（`key_at`）精确控制高亮变色与 `insert` 切镜，允许在两拍之间丝滑切换画面。
3. **比较画风**：未指定画风时，用同一套逐镜脚本与 WAV 生成五套当前课题的真实分镜；每套都通过固定舞台与局部知识动画验收，选定后再进入成片。
4. **生成教学交付**：ModernGL + GLSL（或纯 CPU Pillow/aggdraw）逐帧渲染固定舞台画面，程序合成配乐与转场音效，人声响起自动闪避音乐，再按需输出竖屏成片、高清分镜、16:9 横屏成片，以及“整页纯图片 + 无字幕高清分镜 + 拓展教师备注”的教学 PPT。

---

## 开源协作与致谢

本定制版基于 [Vibe Short Video](https://github.com/Aminark/vibe-short-video) 扩展，新增了知织科普品牌、一句话知识教案、同音轨五风格真实课题试稿、手绘羊皮纸内置风格、固定舞台局部知识动画契约与干净分发打包。上游的版权与 MIT 许可声明继续保留在 [LICENSE](LICENSE) 中。

- 选题建议、缺陷报告与功能讨论请通过本开源仓库的 Issues 提交；代码或文档改进可提交 Pull Request。
- 提交前请运行 `python -m unittest discover -s tests`，并确认 `python tools/package_skill.py --out ../knowloom-video-skill.zip --force` 只包含可分发文件。
- 打包后的压缩包解压即可安装为独立 Skill，不包含虚拟环境、缓存、试片、成片或用户项目。

本项目受 [vibe-knowledge-film](https://github.com/HeyChengC/vibe-knowledge-film) 的知识动画思路、[vibe-zhishi](https://github.com/gnipbao/vibe-zhishi) 的试片与发布流程及 [chengfeng-videocut-skills](https://github.com/Agentchengfeng/chengfeng-videocut-skills) 的剪辑工作流启发，与抖音、小红书及以上项目无官方合作关系。

[MIT 开源许可](LICENSE) · [示例素材来源与第三方依赖](docs/credits.md) · [English Documentation](README.en.md)
