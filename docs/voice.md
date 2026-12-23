# 在本机生成普通话旁白

两部样片都带分句配音。大椿样片使用 `--sid 71 --speed 1.14`，车轮样片使用 `--sid 3 --speed 1.12`。改了 `film.json` 的 `shots[].say` 或想换声音时，才需要下载模型。脚本在 CPU 上离线合成，文案留在本机。

## 安装

在仓库根目录、已安装项目依赖的 Python 环境中运行。以下命令使用 PowerShell，已在 Windows 和 Python 3.12 上验证合成。

```powershell
python -m pip install "sherpa-onnx==2.0.4"
New-Item -ItemType Directory -Force .cache | Out-Null
$archive = ".cache/kokoro-multi-lang-v1_1.tar.bz2"
curl.exe -fL "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_1.tar.bz2" -o $archive
if ($LASTEXITCODE -ne 0) { throw "模型下载失败" }
$sha256 = "b78e1ac42b852e839cceaafbe88f66806bf5860992d1d7b9a3f2ad1198427aed"
if ((Get-FileHash -Algorithm SHA256 $archive).Hash -ne $sha256) { throw "模型校验失败，请检查下载来源" }
tar -xf $archive -C .cache
```

压缩包约 365 MB。其他系统可下载[同一模型包](https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_1.tar.bz2)，核对上面的 SHA-256 后解压到 `.cache/`。模型目录内应能直接看到 `model.onnx` 和 `voices.bin`。

## 生成

下面的命令会**替换样片的配音**。首次为新项目配音时，把路径换成自己的分镜文件并去掉 `--force`。

```powershell
python tools/speak.py examples/wheel/film.json --model .cache/kokoro-multi-lang-v1_1 --sid 3 --speed 1.12 --force
```

- 每个镜头的 `say` 写成要读出的句子，如「正好差三十度」。字幕 `text` 可保留「正好差 30°」。在生成前检查多音字、数字和英文缩写，生成后逐句试听。
- `--sid` 可选女声 3–57、男声 58–102，默认 3。`--speed` 默认 1.12，值越大越快。`--threads` 默认 4。
- 脚本按镜头顺序在分镜文件旁写入 `voice/01.wav`、`02.wav` 等，使用 24 kHz、16 位单声道并保留原始停顿。若任一目标文件已存在，省略 `--force` 会在合成前退出。也可以用自己的录音替换对应文件。

[Kokoro 82M v1.1 中文模型](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) 标注 Apache-2.0。这里使用 [sherpa-onnx 提供的中英模型包与音色编号](https://k2-fsa.github.io/sherpa/onnx/tts/all/Chinese-English/kokoro-multi-lang-v1_1.html)。模型权重不随本仓库分发。

## 可选步骤 · 把字幕重音对齐到旁白

换过录音或语速后，可以用 [SenseVoice INT8 模型](https://k2-fsa.github.io/sherpa/onnx/sense-voice/pretrained.html) 在本机查找关键词的起始时间。需要 FFmpeg、项目依赖和上文的 `sherpa-onnx`，无需下载 Kokoro。[识别模型压缩包](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09.tar.bz2) 约 166 MB。

```powershell
New-Item -ItemType Directory -Force .cache | Out-Null
$name = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09"
$archive = ".cache/$name.tar.bz2"
curl.exe -fL "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$name.tar.bz2" -o $archive
if ($LASTEXITCODE -ne 0) { throw "模型下载失败" }
if ((Get-FileHash -Algorithm SHA256 $archive).Hash -ne "7305f7905bfcf77fa0b39388a313f3da35c68d971661a65475b56fb2162c8e63") { throw "识别模型校验失败" }
tar -xf $archive -C .cache
python tools/align.py examples/wheel/film.json --model ".cache/$name"
```

脚本读取镜头的 `audio` 文件，默认依次使用 `voice/01.wav` 等。它按渲染时的规则裁去首尾静音，打印每句转写，将关键词首次出现的秒数写入同目录的 `aligned.json` 副本。原稿保持不变。要替换已有副本，追加 `--force`。

关键词优先用 `spoken_key`，省略时用 `key`。例如字幕写 `"key": "30°"` 时，在同一镜头加上 `"spoken_key": "三十度"`。同音字可能导致匹配失败，脚本会标出「需复核」并清除副本中该镜的旧 `key_at`。请试听后填入从该镜裁剪后旁白起点算起的秒数，再用 `aligned.json` 渲染。
