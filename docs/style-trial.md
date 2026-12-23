# 同音轨五风格课题试稿

`tools/style_trial.py` 用来在**不改旁白、不重新配音、不复制 WAV** 的前提下，比较同一课题的五种内置画风。每个候选都必须使用当前主题的真实分镜画面，工具不再生成内容中立的占位图，也不会在缺少课题画面时回退到占位模板。

## 何时使用

| 用户输入 | 执行路径 |
| :--- | :--- |
| 明确点名一个风格 | 保持原流程：直接建对应工程，运行 `snapcut.py <film.json> --sheet` |
| 没有指定风格 | 先定稿同一份 `film.json` 和分句 WAV；为五个候选准备当前课题真实画面，再生成五套真实分镜拼图，等用户选定后进入试片和成片 |

未指定风格时，不要重复合成配音。五套候选共用项目 `voice/` 中的原音频；但五套视觉必须是当前课题的真实构图，而不是只有材质不同的通用演示页。

## 工作流

### 1. 写逐镜绘制契约

先准备 editorial `film.json` 和全部 WAV，然后运行：

```shell
python tools/style_trial.py work/my-topic/film.json --prepare
```

这会创建五个工具标记目录，只记录逐镜 `say`、`text`、`key` 和绘制要求，不写占位图片，也不生成 `preview/sheet.jpg`：

```text
trial-sources/
├── guofeng/
|   ├── .trial-source.json
|   └── film.json
├── cosmic-amber/
├── deep-sea/
├── papercut/
└── paper/
```

`--prepare` 可搭配 `--styles paper,cosmic-amber` 只创建部分契约。已存在的契约默认保留；`--force` 只能重建尚未绘制、仍带工具标记的契约，不能覆盖已有真实画面。

### 2. Agent 完成当前课题的真实画面

用户只给主题时，这一步由 Agent 内部完成，不要求用户提供素材或工程。

- **Silk 三类（`guofeng`、`cosmic-amber`、`deep-sea`）**：在对应 `trial-sources/<编号>/art/` 绘制 9:16 当前课题插画，编辑该目录 `film.json` 的 `worlds`，为每个真实场景登记 `art`、构图、可选标注和有效 `local_motion`，再给每镜填写合法 `world`。`style` 必须是 `"silk"`。不得把通用山水、星空或海沟图当作本课题画面，也不能只放静态插画。
- **CPU 两类（`papercut`、`paper`）**：在对应目录编写真实 `art.py`，实现与当前主题相关的逐镜场景；在 `film.json` 中为每镜填写非空且不等于 `card` 的 `scene`。`paper` 声明 `"style": "paper"`，`papercut` 保持 CPU 场景脚本即可。可用 `trial-sources/<编号>/art/`、`assets/` 放脚本引用的辅助素材。
- 所有候选保留固定舞台与局部知识动画：背景、主体、标题和字幕安全区整镜静止，只让路径、部件、节点、亮灭、分支或比较标记在关键词 `cut.accent` 附近发生真实局部变化。主体动作必须落在 `y=360..1390`。
- Silk 的 `local_motion` 支持 `flow`、`trace`、`pulse`、`toggle`；CPU `art.py` 可直接用 `engine.motion.reveal()` 驱动局部状态。始终返回同一张静态图的候选会在渲染前被像素验收拒绝。

也可以用 `--source` 复用**同一课题、同一镜头文案**的已完成项目：

```shell
python tools/style_trial.py work/my-topic/film.json \
  --source guofeng=../topic-guofeng \
  --source cosmic-amber=../topic-cosmic \
  --source deep-sea=../topic-deepsea \
  --source papercut=../topic-cutpaper \
  --source paper=../topic-paper
```

显式来源会覆盖该编号的默认 `trial-sources/<编号>/`。可用逗号形式省略部分来源，其余候选仍从项目内 `trial-sources/` 读取。

### 3. 生成真实分镜拼图

真实画面源齐全后运行：

```shell
python tools/style_trial.py work/my-topic/film.json
```

默认输出：

```text
.style-trials/
├── manifest.json
├── style-options.jpg
├── guofeng/
|   ├── film.json
|   ├── art/...
|   └── preview/sheet.jpg
├── cosmic-amber/
├── deep-sea/
├── papercut/
|   ├── film.json
|   ├── art.py
|   └── preview/sheet.jpg
└── paper/
```

五个固定编号：

| 编号 | 中文名 | 引擎 | 当前课题真实画面源 |
| :--- | :--- | :--- | :--- |
| `guofeng` | 国风工笔 | Silk | 真实 `art/` + `worlds` |
| `cosmic-amber` | 宇宙暗金 | Silk | 真实 `art/` + `worlds` |
| `deep-sea` | 深海荧光 | Silk | 真实 `art/` + `worlds` |
| `papercut` | 复古剪纸 | CPU | 真实 `art.py` + 逐镜 `scene` |
| `paper` | 手绘羊皮纸 | CPU | 真实 `art.py` + 逐镜 `scene` |

`paper` 的旧称谓“纸面工程手绘”仍作为提示词兼容别名，但新工程、界面、试稿总览和文档统一显示为“手绘羊皮纸”。

只重建部分候选：

```shell
python tools/style_trial.py work/my-topic/film.json \
  --styles paper,cosmic-amber \
  --force
```

`--force` 只替换带当前版本 `.style-trial.json` 标记的候选目录；无关目录不会被删除。部分运行会合并 v2 清单中仍存在的其他候选。

### 追加横屏与 PPT 版式预览

如果还要在挑风格时一起比较横屏或课件效果，可在生成试稿时追加标志：

```shell
python tools/style_trial.py work/my-topic/film.json --landscape --ppt
```

每个候选会额外得到 `preview/landscape.jpg`（16:9 横屏拼图预览）和 `preview/ppt.jpg`（教学 PPT 版式拼图）。它们与 `preview/sheet.jpg` 一样只用于选稿，不导出横屏成片或正式 `lesson.pptx`，也不重新配音。候选源若带项目内原生 `art_landscape.py`（或 `film.json.landscape.art` 声明的横屏脚本），该脚本会随真实画面复制到候选目录；没有原生脚本时预览按固定横屏教学舞台合成。

`--prepare` 只写绘制契约，`--select` 只提升已确认候选，因此这两个标志都不能与 `--landscape` 或 `--ppt` 同时使用；需要版式预览时，在真实画面源齐全后的试稿生成命令上追加。

## 同课题校验与共享边界

工具会在渲染前检查每个画面源：

1. 镜头数与母版一致；每镜的 `say`、`text`、`key` 与母版逐字一致，防止拿别的主题项目冒充。
2. Silk 源必须声明 `style: "silk"`，每镜都有合法 `world`，所有 `worlds[*].art` 都在源项目 `art/` 内且文件存在。
3. CPU 源必须有 `art.py`，每镜都有非空、非 `card` 的真实 `scene`。
4. 每个候选都必须通过固定舞台/局部动画像素验收：标题区和字幕安全区静止，主体区在关键词前后发生至少 600 个像素的真实局部变化；静态、近乎不可见的闪烁或全幅运动候选直接失败。
5. 缺少任一真实画面源时直接报错，不会创建 `.style-trials/` 的伪试稿，也不会调用 `tools/speak.py`。

渲染时：

- 保留母版：`title`、`cover_line`、`description`、`bpm`、`say`、`text`、`key`、`spoken_key`、`key_at`、`fx` 和原分句音频。
- 从同课题画面源合入：各风格的真实 `worlds`、`scene`、`world`、`headline`、`count` 及自定义视觉字段；CPU 候选还复制真实 `art.py` 与可选 `art/`、`assets/`。
- 强制统一：`"motion": {"stage": "locked", "focus": "local"}`，防止旧源工程破坏固定舞台约束。
- 音频只引用母版原文件。候选目录不复制 `voice/`，不重新合成，也不替换旁白。
- 验收通过后，候选 `.style-trial.json` 与 `manifest.json` 均记录 `animation_verified: true` 和 `animation_gate: "fixed-stage-local"`；未通过或旧版静态条目不会并入清单。

所有五套拼图因此都是当前主题可直接用于后期的真实分镜。Silk 候选的四类材质、配色、构图和局部知识语法不同；CPU 候选由各自的课题场景脚本绘制。

## 选定并提升到项目

看过 `style-options.jpg` 和各候选 `preview/sheet.jpg` 后，由用户决定编号，再运行：

```shell
python tools/style_trial.py work/my-topic/film.json --select paper
```

选定操作只接受 schema v2 且带 `topic_specific: true`、`trial_art_is_final: true`、`animation_verified: true`、`animation_gate: "fixed-stage-local"` 的候选；旧版 v1 内容中立试稿或旧静态候选会被拒绝。选定前还会再次核对候选与当前母版的逐镜文案一致，并在临时目录重新渲染候选；如果重新验收发现画面已变成静态或出现整幅运动，提升会中止且不改动项目文件。

提升会：

1. 首次覆盖前保存 `film.before-style.json`；若原项目已有 `art.py`，另存 `art.before-style.py`。
2. 把候选 `film.json` 提升到项目根，并把音频路径改回原项目 `voice/`。
3. 对 Silk 候选，把真实课题插画复制到 `art/topic-trial-<编号>/`，并改写 `worlds` 路径。
4. 对 CPU 候选，提升真实 `art.py`；候选自带的 `art/`、`assets/` 会按原相对路径合并，遇到内容不同的同名文件会在改动前报错，避免覆盖用户素材。
5. 处理可选横屏画稿：候选脚本必须留在候选目录内，提升目标也不能越出项目。项目旧横屏画稿先备份为 `<名称>.before-style.py`；若同名备份已经存在且内容不同，则改用带内容哈希的 `<名称>.before-style-<哈希>.py`，绝不覆盖旧备份。随后移除旧横屏脚本；候选带原生脚本时复制其脚本，不带时项目使用固定横屏教学舞台。
6. 在 `manifest.json` 的 `selected` 中记录 `landscape_art` 与 `landscape_backup`，不修改 `voice/`。

选中后的画面已经是当前课题的真实课题分镜，可直接运行 `snapcut.py <film.json> --pilot` 或 `--kit`。需要继续调整时，修改提升后的 `art.py`、`art/` 或 `film.json` 即可。若修改了 `say`、`text`、`key` 或分句顺序，原 WAV 不再匹配，必须重新生成受影响的配音与 `key_at`；这不属于更换画风。

## 清单结构

`.style-trials/manifest.json` 使用 schema `knowloom-video-skill/style-trial/v2`，主要字段包括：

- `trial_art_is_final: true` 与 `topic_specific: true`；
- 标题、BPM、镜数、源 `film.json`、共享音频路径；
- 每个候选的编号、引擎、入口、`preview/sheet.jpg`；
- `visual_source`：来自 `trial-sources/` 还是显式 `--source` 项目；
- `visual_bindings`：逐镜记录真实 `scene`，或真实 `world`、插画和浮雕配置；
- `animation_verified: true` 与 `animation_gate: "fixed-stage-local"`：证明候选通过干净帧像素验收；
- 用户选定结果、原分镜与横屏画稿备份路径；提升候选带原生横屏脚本时，`selected.landscape_art` 记录项目内相对路径。

工具仍能读取 v1 清单，但 v1 是内容中立占位版本，不会混入 v2 候选，也不能直接 `--select`。遇到旧清单时请重新提供真实课题画面并生成 v2。

## 分发与安装

在 Skill 根目录运行：

```shell
python tools/package_skill.py --out ../knowloom-video-skill.zip
```

打包器保留 `SKILL.md`、引擎、工具、文档、示例与测试，排除 `.cache/`、`__pycache__/`、`.style-trials/`、`trial-sources/` 以外的临时产物、`build/`、`work/`、虚拟环境和临时文件。解压后的顶层目录就是可安装的 Skill：

```shell
python -m pip install -r knowloom-video-skill/requirements.txt
python knowloom-video-skill/tools/font.py
```

Skill 内所有命令均以 Skill 根目录为基准；项目路径由调用者传入，不写入个人绝对目录。试选逻辑只位于 `tools/style_trial.py`，不再分发内容中立的 `templates/style_trial_*.py` 占位模板。
