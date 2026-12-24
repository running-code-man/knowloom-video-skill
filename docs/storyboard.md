# 用 Knowloom Video Skill 做自己的第一条科普短片

先用仓库里的两句旁白和两张图试剪。第一句显示大字，第二句固定显示城市，读到「百分之一」时硬切到古树。全程在本机渲染，脚本不会上传录音、图片或成片。

## 先试剪两句

准备好 Python 3.10 或更高版本、FFmpeg 和 ffprobe。在仓库根目录运行以下命令。首次安装依赖和下载中文字体需要联网。

```shell
python -m pip install -r requirements.txt
python tools/font.py
```

仓库内已有 [可运行的两镜示例](../examples/first/film.json)。想自己动手，可以新建 `work/first/film.json`，用 UTF-8 保存下面的内容。素材路径相对于 **分镜文件所在目录**，所以这里用 `../../` 回到仓库根目录。

```json
{
  "title": "一棵树的春天",
  "bpm": 120,
  "shots": [
    {
      "text": "你活了八十年",
      "key": "八十年",
      "scene": "card",
      "headline": "80 年",
      "audio": "../../examples/spring/voice/01.wav"
    },
    {
      "text": "这棵树的春天，才过了百分之一",
      "key": "百分之一",
      "key_at": 2.28,
      "media": "../../examples/spring/art/city.png",
      "insert": "../../examples/spring/art/tree.png",
      "audio": "../../examples/spring/voice/02.wav"
    }
  ]
}
```

先导出拼图看字和构图，再导出整片听切换时机。

```shell
python snapcut.py work/first/film.json --sheet
python snapcut.py work/first/film.json
python tools/check.py build/first --bpm 120
```

打开 `build/first/film.mp4` 看成片。`sheet.jpg` 每镜只抽一帧，带 `insert` 的镜头通常只看到切换后的画面。`captions.srt` 按镜头起止时间给出每句字幕，成片画面里也已经带字。`cuts.json` 记录计划切点、关键词帧和旁白秒数。

如果选题还没有指定画风，先不要为五种画风各复制一份工程，也不要用内容中立的演示页代替当前主题。把同一套 editorial `film.json` 和 WAV 准备好后，先运行 `python tools/style_trial.py <film.json> --prepare`；由 Agent 按逐镜契约完成当前课题的真实插画或 `art.py`，或用 `--source <编号>=<同课题已完成项目>` 复用既有画面。画面源齐全后运行 `style_trial.py <film.json>`，它会共用原 WAV 生成五套真实课题分镜和一个总览；选定后用 `--select <编号>` 直接提升该候选真实画面。缺画面时工具会报错，不会回退到占位模板。显式指定画风时仍直接使用 `snapcut.py --sheet`。完整规则见 [同音轨五风格试稿](style-trial.md)。

## 高清分镜、横屏与教学 PPT

完整交付使用 `--kit`。它默认在竖屏成片旁生成 `storyboard/9x16/01.png` 起的 2160×3840 高清竖版分镜、`contact-sheet.jpg` 和记录尺寸、倍率、SHA-256 与逐镜动画验收的 `manifest.json`；不默认生成横屏成片或 PPT。

```shell
# 默认：竖屏成片 + 高清竖版分镜
python snapcut.py work/first/film.json --kit --out build/first

# 用户明确要求“同时生成横屏视频”时追加
python snapcut.py work/first/film.json --kit --landscape --out build/first

# 用户明确要求“同时生成教学 PPT”时追加
python snapcut.py work/first/film.json --kit --ppt --out build/first

# 用户明确要求“只生成教学 PPT，不渲染任何视频”时独立导出
python snapcut.py work/first/film.json --ppt-only --out build/first-ppt
```

追加横屏后，`build/first/landscape/` 内还有 1920×1080 的 `film.mp4`、`no-music.mp4`、`cover-16x9.jpg`、`captions.srt`、`cuts.json`、`sheet.jpg`、`publish.txt` 与 3840×2160 的 `storyboard/16x9/NN.png`。追加 PPT 后，根目录出现 `lesson.pptx` 和高清无字幕底图：有原生横屏画稿时是 `storyboard/slides-16x9/`（16:9），否则是 `storyboard/slides-9x16/`（9:16）。PPT 为纯图片模式，每镜一页且页面只有一个铺满页面的分镜图片，不叠加标题、关键词、页码、渐变、装饰、字幕或封面；完整讲稿与从 `brief.json.editorial` 筛选的拓展知识只放在演讲者备注。竖屏、横屏、高清分镜与 PPT 共用同一份脚本、旁白与时间轴，不重新配音。完整规则、原生横屏脚本接口与回退清单见 [高清分镜、16:9 横屏与教学 PPT](landscape-ppt.md)。

使用 `--ppt-only` 时不生成任何视频、字幕、切点表、封面、发布文案或竖屏高清分镜，只写出 `lesson.pptx`、对应画幅的 `storyboard/slides-16x9/` 或 `slides-9x16/`、`storyboard/slides-contact-sheet.jpg` 与 `storyboard/manifest.json`；它不需要 FFmpeg，但仍会读取分句 WAV 并完成固定舞台与局部动画验收。

## 换成你自己的素材

1. **写一句，录一句。** 每个 `shot` 对应一句录音。`text` 是单行字幕，含标点和空格共 1 至 18 个字符。删掉示例里的 `audio`，按顺序把录音放进 `work/first/voice/01.wav`、`02.wav` 等。想沿用手机录音文件名，可写 `"audio": "voice/开场.m4a"`。也可以为每镜补上要朗读的 `say`，按[离线配音教程](voice.md)先生成 WAV。
2. **选画面。** 把文件放到 `work/first/`，例如用 `"media": "海边.mp4"`。图片支持 JPG、JPEG、PNG、WebP，视频支持 MP4、MOV、WebM。素材会等比放大或缩小，居中裁满 1080 × 1920，横屏两侧会裁掉很多，先确认主体在中间。
3. **让画面跟着关键词走。** 把 `key` 设为字幕中连续出现的词。`insert` 会在关键词帧替换原画面，持续到该镜结束。换过录音就先删掉旧的 `key_at`，程序会按关键词在字幕中的位置估算。听过试片后可手填秒数，例如 `0.8` 表示本句裁去首尾静音后，从开头算起第 0.8 秒，必须早于这句录音结束。也可用[离线识别](voice.md)找第一次读到该词的时间。
4. **留出听清楚的时间。** 程序先为整句录音留足帧数，再把镜头结尾排到半拍网格上，按 30 帧每秒取整。速度 `bpm` 可设 60 至 200，120 时每半拍 0.25 秒。片尾另留约半秒。检查时把 `--bpm` 改成同一个值，报告的偏差来自计划切点与网格的比较。

静态图片固定居中裁切，不在渲染器中额外推近、平移或旋转。视频只取素材自身记录的动态，默认从头播放，太短会停在最后一帧。用 `"offset": 2.5` 跳过主视频开头 2.5 秒，插入视频对应的字段是 `insert_offset`。

没拍到合适画面时，删掉 `media` 和 `insert` 即可用默认大字卡。卡片优先显示 `headline`，省略时依次尝试 `key`、`text`。长片可用 `python snapcut.py work/first/film.json --pilot 10` 先看约十秒，程序会保留完整分句，输出到 `build/first-pilot/`。

## 想改样片里的动画，或直接新建题材

运行 `python tools/new.py work/my-topic --title "我的新短片" --style silk`（或 `--style drive`、`--style paper`）可直接生成带注释模板的工程目录。三个模板都会写入 `"motion": {"stage": "locked", "focus": "local"}`；省略时引擎也自动采用该默认值。

- **自定义固定舞台多场景片（无需改 Python 代码）**：参考[《一粒光子的十万年》](../examples/photon/film.json)，在 `film.json` 里设置 `"style": "silk"`，并写 `worlds`（每个场景指定 `art` 插画路径、`relief` 浮雕预设 `canopy`/`macro`/`close`/`panorama`、可选 `label`/`label_side`）、`counter` 计数环和 `finale` 落版题字。场景之间采用硬切，固定舞台内只保留题字、计数和标注等局部揭示。旧字段 `track`、`motes`、`leaves`、`weather` 继续兼容读取，但不会产生整幅运镜、全屏粒子或天气循环；完整约束见 [固定舞台与局部知识动画规范](motion-principles.md)。
- **古树样片**：[《八千岁为春》](../examples/spring/film.json)沿用内置默认 `worlds` 配置，复制项目时带上整个 `art/` 即可复用。
- **纯 CPU 矢量动画**：[《车轮为什么会倒转》](../examples/wheel/film.json)用 `scene` 选择具体动画。车、道路和标题保持固定，只有轮辐旋转、角度弧线和比较标记做局部知识动作。若在自己的项目目录下新建 `art.py` 并实现 `frame(cut, k)`，渲染器会自动加载当前项目的 `art.py`，无需改动主程序；请用 `engine.motion.reveal()` 把状态变化对齐到关键词时刻。
- **手绘羊皮纸**：`--style paper` 会生成可编辑 `art.py`。该风格固定羊皮纸舞台，只做局部教学动画；通用工具和原创示例分别见 [手绘羊皮纸规范](paper-style.md)与 [《影子为什么跟着你走》](../examples/paper)。旧称谓“纸面工程手绘”仅保留为兼容别名。
