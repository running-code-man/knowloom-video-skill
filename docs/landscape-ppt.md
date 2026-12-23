# 高清分镜、16:9 横屏与教学 PPT

Knowloom 以 9:16 竖屏成片为默认和编辑母版。高清分镜、横屏视频与教学 PPT 都从同一份 `film.json`、分句 WAV、`key_at`、BPM 和时间轴派生，不重新配音，也不改写科普内容。

## 交付规则

| 用户要求 | 命令 | 追加交付 |
| :--- | :--- | :--- |
| 只要求完整竖屏成片 | `python snapcut.py <film.json> --kit --out <成片目录>` | 竖屏成片与 2160×3840 高清竖版分镜 |
| 明确要求同时生成横屏视频 | `python snapcut.py <film.json> --kit --landscape --out <成片目录>` | 上述内容，加 1920×1080 横屏成片、封面、字幕、切点表和 3840×2160 横版分镜 |
| 明确要求同时生成教学 PPT | `python snapcut.py <film.json> --kit --ppt --out <成片目录>` | 上述默认内容，加 `lesson.pptx` 与 3840×2160 无字幕课件底图 |
| 两项都明确要求 | `python snapcut.py <film.json> --kit --landscape --ppt --out <成片目录>` | 全部追加交付 |

`--landscape`、`--ppt` 是完整 `--kit` 的追加项，不能与 `--sheet` 或 `--pilot` 代替成片。默认调用不会生成 `landscape/`、`lesson.pptx` 或 `storyboard/slides-16x9/`。`tools/brief.py` 会把自然语言意图写入 `brief.json.delivery`，但执行以用户最终明确要求为准。

自然语言映射示例：

| 用户原话 | `delivery.landscape_video` | `delivery.lesson_ppt` |
| :--- | :---: | :---: |
| “做成竖屏科普片” | `false` | `false` |
| “同时生成横屏视频” | `true` | `false` |
| “不要横屏，另外做一份教学 PPT” | `false` | `true` |
| “横屏不用，PPT 也不要” | `false` | `false` |

否定判断只在当前子句生效，不会从“不要横屏”或“PPT 不用”跨过“改用、另外、同时、但”等转折词误伤后面的交付要求。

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
    ├── slides-16x9/
    │   ├── 00-cover.png
    │   ├── 01.png
    │   └── ...
    └── slides-contact-sheet.jpg
```

`lesson.pptx` 是标准 16:9 课件，页数为 `1 + 镜头数`。每页左侧嵌入完整无字幕竖版稳定帧，右侧保留干净的 16:9 教学区，由 PowerPoint 原生对象覆盖：

- 封面标题、副标题为原生可编辑文本框；
- 每镜主题句、关键词标签和页码为原生可编辑文本框，关键词用加粗与强调色标出；
- 演讲者备注含镜号、建议讲述位置、时间范围、关键词与完整 `say`；
- 幻灯片底板是图片，插画细节若要改字或重排，应回到 `film.json` 与画稿后重新导出。

PPT 不嵌入音频，不设置自动翻页，因此不会假装替代有声视频。它用于课堂讲解、停顿讨论和按需编辑；视频用于快速总结与复习。修改 PPT 的文字不会反写到视频工程。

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

检查项目包括画幅、分辨率、帧率、编码、时长、音频峰值、黑帧、异常定格与切点偏差。高清分镜与 PPT 另核对 `storyboard/manifest.json` 的尺寸、倍率、SHA-256、页数与原生文本。
