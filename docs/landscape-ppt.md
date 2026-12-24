# 高清分镜、16:9 横屏与教学 PPT

Knowloom 以 9:16 竖屏成片为默认和编辑母版。高清分镜、横屏视频与教学 PPT 都从同一份 `film.json`、分句 WAV、`key_at`、BPM 和时间轴派生，不重新配音，也不改写科普内容。

## 交付规则

| 用户要求 | 命令 | 追加交付 |
| :--- | :--- | :--- |
| 只要求完整竖屏成片 | `python snapcut.py <film.json> --kit --out <成片目录>` | 竖屏成片与 2160×3840 高清竖版分镜 |
| 明确要求同时生成横屏视频 | `python snapcut.py <film.json> --kit --landscape --out <成片目录>` | 上述内容，加 1920×1080 横屏成片、封面、字幕、切点表和 3840×2160 横版分镜 |
| 明确要求同时生成教学 PPT | `python snapcut.py <film.json> --kit --ppt --out <成片目录>` | 上述默认内容，加纯图 `lesson.pptx` 与对应画幅的无字幕高清分镜底图 |
| 两项都明确要求 | `python snapcut.py <film.json> --kit --landscape --ppt --out <成片目录>` | 全部追加交付 |
| 只生成教学 PPT，不渲染任何视频 | `python snapcut.py <film.json> --ppt-only --out <课件目录>` | 只有纯图 `lesson.pptx`、对应画幅的高清底图、PPT 拼图与清单，不生成任何视频或其他成片附件 |

`--landscape`、`--ppt` 是完整 `--kit` 的追加项，不能与 `--sheet` 或 `--pilot` 代替成片。默认调用不会生成 `landscape/`、`lesson.pptx`、`storyboard/slides-16x9/` 或 `storyboard/slides-9x16/`。`--ppt-only` 是独立的课件交付入口，不需要 `--kit`，也不能与 `--sheet`、`--pilot`、`--kit`、`--landscape`、`--ppt` 同用。`tools/brief.py` 会把自然语言意图写入 `brief.json.delivery`，但执行以用户最终明确要求为准。

自然语言映射示例：

| 用户原话 | `delivery.landscape_video` | `delivery.lesson_ppt` | `delivery.ppt_only` |
| :--- | :---: | :---: | :---: |
| “做成竖屏科普片” | `false` | `false` | `false` |
| “同时生成横屏视频” | `true` | `false` | `false` |
| “不要横屏，另外做一份教学 PPT” | `false` | `true` | `false` |
| “只生成教学 PPT，不渲染任何视频” | `false` | `true` | `true` |
| “生成教学 PPT 和视频” | `false` | `true` | `false` |
| “只修改 PPT 备注，不要视频” | `false` | `false` | `false` |
| “横屏不用，PPT 也不要” | `false` | `false` | `false` |

否定判断只在当前子句生效，不会从“不要横屏”或“PPT 不用”跨过“改用、另外、同时、但”等转折词误伤后面的交付要求。

## 只生成教学 PPT（不渲染任何视频）

用户明确说“只生成教学 PPT”“只要课件”“不渲染任何视频”时，直接运行独立入口，不要先导出成片：

```shell
python snapcut.py work/circuits/film.json --ppt-only --out build/circuits-ppt
```

该命令只写出以下文件：

```text
build/circuits-ppt/
├── lesson.pptx
└── storyboard/
    ├── slides-16x9/          # 仅当有通过验收的原生横屏画稿
    │   ├── 01.png
    │   └── ...
    ├── slides-9x16/          # 没有原生横屏画稿时保留完整竖版构图
    │   ├── 01.png
    │   └── ...
    ├── slides-contact-sheet.jpg
    └── manifest.json
```

- 不生成 `film.mp4`、`no-music.mp4`、`landscape/`、`cover-*.jpg`、`captions.srt`、`cuts.json`、`publish.txt`、`sheet.jpg`、`storyboard/9x16/`、`storyboard/16x9/` 或 `storyboard/contact-sheet.jpg`。
- 不调用 FFmpeg，也不进入配乐、编码或混流链路，因此机器未安装 FFmpeg 也能导出。为复用时间轴，内置 PCM 解码支持未压缩 WAV（8/16/24/32-bit 整数 PCM，任意常见采样率与声道数，会转为 48 kHz 单声道）；非 PCM 或压缩 WAV 请先转换为 PCM WAV。本 Skill 的千问与离线语音合成产物都是标准 PCM WAV。
- 仍然完整执行 `_prepare()`：读取现有分句 WAV、`key_at`、BPM 与时间轴，并抽样验收固定舞台和局部知识动画。它不会为了出 PPT 重新配音或修改任何科普内容。
- PPT 页面规则与 `--kit --ppt` 完全一致：每镜一页、每页只有一张铺满页面的无字幕高清底图，教师备注包含完整旁白与按当前镜筛选的拓展知识；有通过验收的原生 `art_landscape.py` 时输出 16:9，否则输出完整 9:16，绝不横裁竖图。
- 若目标目录已经是从前导出的成片目录，`--ppt-only` 只新增或刷新课件相关文件，不会删除已有 MP4。想要一份干净、只含课件的交付目录，请给 `--out` 传入新目录。

## 默认成片目录

```text
build/<项目名>/
├── film.mp4
├── no-music.mp4
├── cover-9x16.jpg
├── cover-3x4.jpg
├── captions.srt
├── cuts.json
├── publish.txt
├── sheet.jpg
└── storyboard/
    ├── 9x16/
    │   ├── 01.png
    │   └── ...
    ├── contact-sheet.jpg
    └── manifest.json
```

`storyboard/9x16/NN.png` 是从无字幕、结论已形成的干净竖版稳定帧以 Lanczos 放大 2 倍得到的 2160×3840 PNG。`manifest.json` 逐镜记录时间轴、文字、关键词、源尺寸、输出尺寸、倍率、SHA-256 与动画验收结果；它明确标注 `upscaled: true`，不把插值放大描述成原生 4K 拍摄。

## 追加横屏视频

启用 `--landscape` 后，横屏文件独立放在 `landscape/`，不覆盖竖屏母版：

```text
build/<项目名>/landscape/
├── film.mp4                 # 1920×1080，30fps，H.264 + AAC
├── no-music.mp4             # 同一横屏画面与旁白，不带配乐
├── cover-16x9.jpg
├── captions.srt
├── cuts.json
├── publish.txt
├── sheet.jpg
└── storyboard/
    ├── 16x9/
    │   ├── 01.png           # 3840×2160
    │   └── ...
    ├── contact-sheet.jpg
    └── manifest.json
```

横屏有两种画面来源，二者都遵守固定舞台与局部知识动画约束。

### 项目原生横屏画稿

项目根目录可放置 `art_landscape.py`，实现：

```python
from PIL import Image


def frame(cut, k):
    # cut.accent 是关键词帧；k 是当前镜头内的帧序号。
    # 背景与构图静止，只让路径、节点、部件或状态做局部知识动作。
    return Image.new("RGB", (1920, 1080), (244, 231, 202))
```

也可在 `film.json` 显式声明项目内相对路径：

```json
{
  "landscape": {
    "art": "art_landscape.py"
  }
}
```

脚本必须返回 `1920×1080` 的 Pillow 图像，并在每个镜头通过固定舞台与局部知识动画验收。相对路径不得越出项目目录。显式声明了不存在的路径会直接报错，避免把配置错误伪装成正常回退。

### 固定横屏教学舞台与整套回退

项目没有原生横屏脚本时，`engine/landscape.py` 把完整竖版画面等比缩小到左侧，保留全部安全区，不裁切、不拉伸；右侧用当前画稿的明暗色调生成固定教学信息区，并在关键词附近做局部下划线揭示。

如果隐式 `art_landscape.py` 存在但返回类型或尺寸不合规，或任一镜头未通过固定舞台/局部知识动画像素验收，**整套横屏**统一回退到固定横屏教学舞台，不混用原生与舞台镜头。回退原因会写入：

- `landscape/cuts.json` 每个镜头的 `fallback_reason`；
- `landscape/storyboard/manifest.json` 的 `landscape.fallback_reason`。

原生画稿正常时，`landscape/cuts.json` 记录 `landscape_mode: "native"`；回退时整套记录 `"stage"`。横屏视频、横屏高清分镜、封面和清单使用同一次判定结果。

## 追加教学 PPT

启用 `--ppt` 后在成片根目录新增：

```text
build/<项目名>/
├── lesson.pptx
└── storyboard/
    ├── slides-16x9/        # 仅当项目有通过验收的原生横屏画稿
    │   ├── 01.png
    │   └── ...
    ├── slides-9x16/        # 没有原生横屏画稿时保留完整竖版构图
    │   ├── 01.png
    │   └── ...
    └── slides-contact-sheet.jpg
```

`lesson.pptx` 是**纯图片模式**的教学课件，页数等于镜头数，每镜一页。每页只有一个图片对象，并精确铺满整页：

- 不生成封面页；
- 不叠加标题、主题句、关键词、页码、渐变、装饰形状或视频字幕；
- 不嵌入音频，也不自动翻页；
- 幻灯片本身不含可编辑文本，完整讲稿与拓展资料只放在演讲者备注中。

### 页面画幅与底图来源

PPT 根据画面来源选择页面比例，不横裁、不拉伸、也不拼贴缩略图：

1. **原生横屏画稿**：项目提供并通过固定舞台与局部动画验收的 `art_landscape.py` 时，输出 16:9 页面，幻灯片尺寸为 `13.333333 × 7.5` 英寸。每镜取结论已形成的 1920×1080 无字幕稳定帧，以 Lanczos 放大 2 倍至 3840×2160，存入 `storyboard/slides-16x9/`。清单标记 `source_kind: "native"`、`method: "full-bleed-native-landscape"` 与 `page_ratio: "16:9"`。
2. **竖版母版完整保留**：项目没有可用的原生横屏画稿时，输出 9:16 页面，幻灯片尺寸为 `7.5 × 13.333333` 英寸。每镜取 1080×1920 无字幕稳定帧，保留完整构图，以 Lanczos 放大 2 倍至 2160×3840，存入 `storyboard/slides-9x16/`。清单标记 `source_kind: "portrait"`、`method: "full-bleed-clean-portrait"` 与 `page_ratio: "9:16"`。旧版“横裁竖图寻找 16:9 内容区”和 `ppt_focus` 已停用。

以上两种底图都以 2 倍 Lanczos 插值输出，清单明确记录 `upscaled: true`，不把插值结果宣称为原生 4K。竖版项目的清晰度较旧方案明显改善，因为不再先把 1080×1920 横裁成约 1080×608 后再放大约 3.56 倍；若成片需要真正 16:9 的原生高清 PPT，应为项目提供通过验收的 1920×1080 `art_landscape.py`。

9:16 页面会在 PowerPoint 中铺满整张幻灯片。使用 16:9 显示器全屏放映时，播放器可能为保持比例在左右留黑；这是不裁切完整竖图、也不拉伸画面的必然取舍。用户选择竖版页面时应预期这一显示效果。

PPT 导出只清理两个底图目录里的旧 PNG，再写入当前画幅；如果同一成片目录先导出过 16:9 再改为 9:16，旧 `slides-16x9/` 中的页面会被清空，不会混入另一套比例。

### 无字幕说明

PPT 页面取自干净稳定帧，不含视频字幕层。若画面里本身绘有“光敏电阻”等科学标注，那是插画的组成部分，不属于字幕；它们会随分镜一起保留。若插画细节需要改字或重排，应回到 `film.json`、`brief.json` 与对应画稿后重新导出。

### 演讲者备注

备注面向教师和科普讲解者，不只复制旁白。每镜固定包含镜号、建议讲述位置、时间范围、关键词与完整 `say`；项目存在 `brief.json` 时，还会按当前镜的 `text`、`key`、`say`、`scene` 与课题语境，从 `editorial` 中挑选最相关的内容写入备注：

- `must_cover`：本页相关拓展知识，优先最多 2 条；
- `accuracy_rules`：准确表述边界或容易说绝对的地方；
- `misconceptions`：常见误解与纠正；
- `examples`：对应生活实例；
- `safety`：本页相关的实验或生活安全提醒；
- `local_teaching_actions`：可配合当前画面进行的讲解提示；
- `sources`：延伸查证来源。

筛选优先匹配当前镜 `key`、`text`、`headline`、`scene` 里的核心概念，`say` 与全课目标只作弱辅助；`local_teaching_actions` 还要命中至少两个本页核心词。每个栏目设有最低相关度，第二条必须达到首条的一定比例，所以不会因为“每类都要有一条”而硬凑；列中没有合适内容时，该栏目直接省略，由教师按课堂需要追问。没有 `brief.json` 的旧工程仍可正常出 PPT，备注保留基础讲稿。纯图片模式不再生成单独的封面页，因此也不再有封面备注。

需要人工补充时，可使用以下任一种写法，内容会追加到对应镜头备注：

- 在 `film.json` 的单镜中写 `"teacher_notes": ["可追问：为什么开关闭合后灯才亮？"]`；
- 在 `brief.json` 或 `film.json` 顶层写 `"teacher_notes": {"03": ["补充讲解内容"]}`，键可用 `"3"` 或 `"03"`。

PPT 不嵌入音频，不设置自动翻页，因此不会假装替代有声视频。它用于课堂讲解、停顿讨论和按需展示；视频用于快速总结与复习。要修改备注或页面，应优先修改 `film.json`、`brief.json` 或画稿后重新导出；手动修改 PPT 备注不会反写到视频工程。

依赖由 `requirements.txt` 管理，新增 `python-pptx>=1.0,<2`。缺少该库时生成 PPT 会给出明确的安装提示，不影响默认竖屏或横屏视频。

## 风格试选时的追加预览

未指定风格、正在比较五个候选时，可以让每个候选附带版式预览：

```shell
python tools/style_trial.py work/my-topic/film.json --landscape --ppt
```

每个候选目录会增加 `preview/landscape.jpg` 和 `preview/ppt.jpg`。它们只用于判断横屏构图或课件版式，不会导出正式横屏成片或 `lesson.pptx`。`--prepare` 与 `--select` 不能和 `--landscape`、`--ppt` 同用。

选稿时，候选若有原生横屏脚本，会被复制到其候选目录；`--select` 会：

1. 校验横屏脚本仍在候选目录内，不能借相对路径越界；
2. 先备份项目旧横屏脚本为 `<名称>.before-style.py`；若该备份已存在且内容不同，则改用带内容哈希的 `<名称>.before-style-<哈希>.py`，不覆盖旧备份；
3. 移除旧横屏脚本，再提升候选脚本；候选没有原生横屏脚本时，项目回到固定横屏教学舞台；
4. 在 `.style-trials/manifest.json` 的 `selected` 中记录 `landscape_art` 与 `landscape_backup`。

这一过程不修改 `voice/`，不重新合成任何 WAV。

## 验收

竖屏与横屏使用同一个检查器，它会按画幅自动选择对应像素验收区域：

```shell
python tools/check.py build/<项目名> --bpm 100
python tools/check.py build/<项目名>/landscape --bpm 100
```

检查项目包括画幅、分辨率、帧率、编码、时长、音频峰值、黑帧、异常定格与切点偏差。高清分镜与 PPT 另核对 `storyboard/manifest.json` 的尺寸、倍率、SHA-256、页数、页面比例与纯图片标记；PPTX 结构验收应确认每页只有一个 `PICTURE` 对象、精确铺满页面、没有文本框或其他形状，且演讲者备注包含对应讲稿与拓展资料。

`--ppt-only` 不产生视频，不运行成片检查器；核对 `lesson.pptx` 的页数、页面比例、单一铺满图片与备注，以及 `storyboard/manifest.json` 中 `presentation` 段和底图目录即可。
