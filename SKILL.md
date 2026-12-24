---
name: knowloom-video-skill
description: 面向知识普及类科普视频创作的高效工具：用户可用一句自然语言点题，Skill 自动补全受众、知识点、科学边界、规格、动效与画风路由，再做成带重音字幕与素材卡点的 9:16 科普短片。所有风格统一采用固定舞台与局部知识动画；未指定画风时用同一份旁白生成五套风格试稿，再交付可复现的 MP4、SRT、封面与高清分镜，并可按需追加 16:9 横屏成片或附教师拓展备注的纯图教学 PPT。
---

# Knowloom Video Skill

把本文件所在目录记为 ROOT。用 ROOT 的 Python 环境运行工具，项目 JSON 和素材保存在用户项目内。命令示例假设工作目录为 ROOT，其他位置请给工具与项目传绝对路径。

## 一句话需求，内部扩写

用户只需说清主题和受众，有偏好时再补一句；不要要求用户预先写出画幅、字幕、动效、配音、风格试稿或科学校对细则。收到简短需求后，按 [一句话需求与内部扩写](docs/brief-expansion.md) 在内部完成制作简报。

1. 先运行 `python tools/brief.py "<用户原话>" --out <项目目录>/brief.json`。工具会标准化受众、默认规格、固定舞台、配音复用与画风路由。
2. 把 `editorial` 扩写成课题专属内容：开场反差、核心目标、必须讲清的知识点、准确表述、常见误解、生活实例、必要安全提醒、局部教学动作和可核查来源。分镜数量由知识点、实验步骤、图解阅读和内容节奏自适应决定，不套用统一的 14–18 镜或固定 16 镜；用户明确指定总镜数时优先遵从。完成扩写后把实际计划镜数写入 `brief.json.shot_plan.target`，再把 `status` 改为 `ready`。这些事实必须随选题研究，不把某个示例领域的规则套到其他主题。
3. 用户明确说出的时长、画幅、受众、音色、风格或制作阶段优先于默认值；只有选题或成品用途无法判断时才问最小澄清问题，不因缺少可选偏好而停下。
4. 把扩写留在 `brief.json` 供制作与验收使用；向用户只汇报简短结论和真正需要决定的事项，不倾倒长提示词或整份 JSON。

## 追加交付路由

默认只交付竖屏成片及高清竖版分镜；横屏与 PPT 是按需追加项，不因用户没说“不要”就默认生成。

- **默认成片**：运行 `python snapcut.py <film.json> --kit --out <成片目录>`。除竖屏 MP4、封面、字幕、切点表和发布文案外，生成 `storyboard/9x16/NN.png`（2160×3840）、`storyboard/contact-sheet.jpg` 和 `storyboard/manifest.json`。
- **明确要求同时生成 16:9 横屏视频**：运行 `python snapcut.py <film.json> --kit --landscape --out <成片目录>`。另有 `landscape/film.mp4`、`landscape/no-music.mp4`、`landscape/cover-16x9.jpg`、横屏字幕/切点/发布文案，以及 `landscape/storyboard/16x9/NN.png`（3840×2160）和该目录下的清单。
- **明确要求同时生成教学 PPT**：运行 `python snapcut.py <film.json> --kit --ppt --out <成片目录>`。另有 `lesson.pptx`、对应高清无字幕底图目录与 PPT 预览拼图。PPT 为纯图片模式：每镜一页，每页只有一个铺满页面的高清分镜图片对象；不生成封面页，不叠加标题、主题句、关键词、页码、渐变、装饰或视频字幕。项目有通过验收的原生横屏画稿时输出 16:9 与 `storyboard/slides-16x9/`（3840×2160）；否则保留完整竖版构图，输出 9:16 与 `storyboard/slides-9x16/`（2160×3840），绝不横裁竖图后硬放大。演讲者备注继续提供完整旁白，并自动从 `brief.json.editorial` 补充本页相关拓展知识、准确表述边界、易错点纠正、生活实例、安全提醒、画面讲解提示与查证来源。PPT 不嵌入音频，也不自动播放。
- **只生成教学 PPT、不渲染任何视频**：运行 `python snapcut.py <film.json> --ppt-only --out <课件目录>`。这是独立交付入口，不需要 `--kit`，不检查或调用 FFmpeg，不生成任何 MP4、无配乐版、字幕、切点表、封面、发布文案、`sheet.jpg`、竖屏高清分镜或 `landscape/`；只写出 `lesson.pptx`、对应画幅的 `storyboard/slides-16x9/` 或 `storyboard/slides-9x16/`、`storyboard/slides-contact-sheet.jpg` 和 `storyboard/manifest.json`。它仍复用已有分句 WAV、`key_at`、BPM 与时间轴，仍执行固定舞台/局部动画像素验收与教师备注筛选。纯内部解码要求分句为未压缩 PCM WAV（本 Skill 的语音合成产物满足）；16:9 页面仍以通过验收的原生横屏画稿为条件，否则输出完整 9:16。
- 两项都明确要求时可同时传 `--landscape --ppt`。`--landscape`、`--ppt` 只能追加到完整 `--kit`；`--sheet` 与 `--pilot` 不生成 PPT 或正式追加交付。
- `--ppt-only` 只能独立使用，不能与 `--sheet`、`--pilot`、`--kit`、`--landscape` 或 `--ppt` 同用；它不会删除目标目录中已有的成片文件，需要干净交付时请使用新的输出目录。用户说“只生成教学 PPT / 只要课件 / 不渲染任何视频”时走此入口，不要先渲染成片。
- 竖屏、横屏、高清分镜与 PPT 始终复用同一份 `film.json`、分句 WAV、`key_at`、BPM 和时间轴，不重新配音。横屏既可使用项目声明的原生 `art_landscape.py`，也可由完整竖版固定舞台合成；原生画稿缺失声明目标或验收失败时按 [横屏与教学 PPT](docs/landscape-ppt.md) 的整套回退规则处理。PPT 不采用“竖屏加右侧文字区”，也不把竖图横裁成 16:9：优先使用通过验收的原生横屏无字幕稳定帧；没有原生画稿时，整张竖版稳定帧以 9:16 页面铺满保留完整构图。
- `tools/brief.py` 会把自然语言中的交付意图记录到 `brief.json.delivery`，其中 `ppt_only: true` 表示只交付教学 PPT；执行时以用户最终明确要求为准，不把旧项目文件路径当成本次授权。

## 全局动效硬约束

所有内置和自定义风格都采用**固定舞台、局部知识动画**，无需用户每次重复说明。完整提示词与验收规则见 [固定舞台与局部知识动画规范](docs/motion-principles.md)。

- `film.json` 默认并推荐声明 `"motion": {"stage": "locked", "focus": "local"}`；省略时引擎自动采用该默认值，传入全幅运动配置则报错。
- 每一镜内，背景、主体、画框、标题和字幕安全区保持固定；禁止整幅平移、缩放、旋转、漂浮、呼吸、摇摆、推拉、3D 穿梭、全幅视差，以及无信息意义的全屏粒子、雾纹、雨丝、光斑循环。
- 只允许与当前知识点及关键词时刻对齐的局部教学动画，如路径流动、节点亮灭、部件状态切换、分流汇合、箭头标注、数量变化和正误对照。
- 每镜只保留一个主要视觉焦点，动作在关键词附近触发，结论形成后稳定停留。主体动作建议止于 `y <= 1390`，底部 `y >= 1450` 留给字幕。
- 静态图片固定居中裁切；真实视频可保留素材自身记录的动态，渲染器不得额外增加推近、平移、旋转或视差。
- 各画风只改变材质、色彩、构图、造型和局部动效语言，不改变固定舞台原则。
- `snapcut.py` 会在 `--sheet`、`--pilot`、`--kit` 渲染前抽取干净帧做像素级验收：标题区和字幕安全区必须静止，主体区必须有真实的局部变化，静态画面或全幅运动直接报错。Silk 必须提供有效 `local_motion`；CPU `art.py` 必须让局部部件、路径、节点或状态随 `cut.accent` 真实变化。通过结果写入 `cuts.json` 的 `animation_verified` 与 `animation`。

## 从选题到画面

- 先找观众能亲眼看懂的反差。用一句话写开场、一个动作揭示原因、一个变化验证结论。文学改编分清原文、注解与新写的比喻。专业事实找一手出处，记录到项目旁的 sources.md。
- 根据素材选择 [分镜字段和镜头写法](docs/storyboard.md)。本地视频剪辑优先用 media。让 insert 在关键词响起时换入第二段画面。用一个新的主题时，同时换画面和案例数据。
- 做固定舞台多场景插画时，使用 `python tools/new.py work/<项目名> --title "<标题>" --style silk` 生成工程骨架，参考 `examples/photon/film.json`（宇宙暗金）或 `examples/abyss/film.json`（深海荧光）在 `film.json` 中声明 `worlds`、`relief`、`label`、`counter` 和 `finale`。旧版 `track`、`motes`、`leaves`、`weather` 仍可读取，但不会产生整幅运镜、全屏粒子或天气循环。
- 使用内置“手绘羊皮纸”时，运行 `python tools/new.py work/<项目名> --title "<标题>" --style paper`。它会生成 `"style": "paper"` 的 `film.json` 和可编辑的原创 `art.py`，并加载通用绘制库 `styles/paper.py`。参考 `examples/paper`（影子几何）和 [手绘羊皮纸规范](docs/paper-style.md)：背景与机位静止，用 `engine.motion.reveal()` 让路径、箭头、零件状态或遮挡关系在关键词附近局部变化；不要把某个旧项目的电路内容当成风格模板。旧称谓“纸面工程手绘”仍作为兼容别名识别，对外统一显示为“手绘羊皮纸”。
- 写一行一口气能读完的字幕，最多 18 字。用 say 展开数字读法，text 保留易读写法，key 必须是 text 的原文片段。把关键字留给论点或动作。尽量用同一角色、物件或运动串起前后镜头。

## 画风路由

- 用户明确指定一个内置或已有画风时，直接按该画风建工程并沿用原流程，不生成候选试稿。
- 用户没有指定画风时，先把同一份 editorial `film.json` 和分句 WAV 定稿一次。先运行 `python tools/style_trial.py <film.json> --prepare`，在 `trial-sources/<编号>/` 得到逐镜绘制契约；随后 Agent 必须为所需候选手工完成**当前课题的真实分镜画面**：Silk 候选项绘制真实 `art/` 插画并在 `film.json` 声明 `worlds`，Paper/Papercut 候选项编写真实 `art.py` 与逐镜 `scene`。也可用 `--source <编号>=<同课题已完成项目目录>` 复用同课题既有画面。只有真实课题画面源齐全后才运行 `python tools/style_trial.py <film.json>`；缺失时工具直接报错，绝不回退到内容中立占位模板。向用户展示 `.style-trials/style-options.jpg` 与各候选 `preview/sheet.jpg`，等待选定；不要替用户决定，也不要为五套候选重新配音或复制 WAV。
- 若候选阶段也需要直观比较追加交付效果，可在生成试稿时加 `--landscape` 或 `--ppt`，分别得到每个候选的 `preview/landscape.jpg` 与 `preview/ppt.jpg`；它们只是版式预览，不导出正式成片或课件。`--prepare`、`--select` 不与这两个追加标志同用。
- 用户选定后运行 `python tools/style_trial.py <film.json> --select <编号>`。可用编号为 `guofeng`、`cosmic-amber`、`deep-sea`、`papercut`、`paper`。提升的是已经通过当前课题校验与固定舞台/局部动画像素验收的真实分镜画面、`art.py` 或 `art/`，不是视觉语法占位；`--select` 会在临时目录重新渲染候选，静态画面或复验失败时拒绝提升。
- 每个试稿候选都会写入 `locked / local` 动效契约，并在标记与清单中记录 `animation_verified: true` 和 `animation_gate: fixed-stage-local`；旧的静态候选不会并入新的试稿清单，也不能被提升。画风差异不改变固定舞台规则。
- 选择规则、共享字段、备份、清单和分发打包见 [同音轨五风格试稿](docs/style-trial.md)。

## 制作与复核

1. 拿到分句录音后按顺序存入 voice/01.wav 等。需要合成或换声时，按 [配音说明](docs/voice.md) 使用 tools/speak.py：默认 `auto` 模式在 `config/voice.json` 完整且 `DASHSCOPE_API_KEY` 可用时优先调用千问 `qwen-audio-3.0-tts-plus`；缺少配置、密钥失效或请求失败时回退到现有 Kokoro 流程（回退需提供 `--model`，也可用 `--provider qwen|kokoro` 显式选择）。换音频要重做 key_at，时间从裁掉首尾静音后的句首算起。用 tools/align.py 查对重音并复核同音字。若采用估时，在交付时说明。
2. 运行 `python snapcut.py <film.json> --sheet --out <预览目录>` 核对画面与字幕。需要看节奏时加做 `python snapcut.py <film.json> --pilot 6 --out <试片目录>`，预览会延伸至完整分句。用户只要试片时就交付试片。要求完整成片时继续渲染。
3. 按“追加交付路由”运行 `python snapcut.py <film.json> --kit --out <成片目录>`；仅在用户明确要求时追加 `--landscape`、`--ppt`。用户只要教学 PPT 且明确不渲染视频时，改运行 `python snapcut.py <film.json> --ppt-only --out <课件目录>`。成片模式再运行 `python tools/check.py <成片目录> --bpm <项目BPM>`；有横屏时运行 `python tools/check.py <成片目录>/landscape --bpm <项目BPM>`。检查字幕是否压住动作，运动有没有跳变，人声是否被配乐淹没，并列核对横竖画幅的尺寸、帧率、编码、时长、音频峰值、黑帧与切点。切点误差针对分句计划，素材插入另看 `cuts.json` 中的 `key_frame`。PPT-only 没有视频可查，改为核对 `lesson.pptx` 的页数、页面比例、每页单一铺满图片与备注，以及 `storyboard/manifest.json` 的尺寸、倍率和纯图标记。
4. 交付成片、高清分镜及可修改的工程，标明合成音、插画来源及需复核的字音。只有用户明确要求时才交付横屏成片、横屏高清分镜或教学 PPT。涉及上传或公开发布时，以用户授权的账号、仓库和范围为准。
