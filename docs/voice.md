# 生成普通话旁白

`tools/speak.py` 默认使用 `auto` 模式：Skill 的 `config/voice.json` 配置完整且对应环境变量有值时，优先调用千问 `qwen-audio-3.0-tts-plus`；配置缺失、密钥为空、接口拒绝密钥或请求失败时，回退到本机 Kokoro。显式指定 `--provider kokoro` 可跳过云端流程，显式指定 `--provider qwen` 则只尝试千问并把错误直接显示出来。

## 千问优先（百炼非实时 HTTP）

默认配置位于 `config/voice.json`：

```json
{
  "provider": "qwen",
  "qwen": {
    "base_url": "https://token-plan.cn-beijing.maas.aliyuncs.com/compatible-mode/v1",
    "api_key_env": "DASHSCOPE_API_KEY",
    "voice": "longanlufeng",
    "instruction": "请用温暖柔和的讲故事语气，像老师面对孩子慢慢解释。",
    "models": {
      "tts": "qwen-audio-3.0-tts-plus"
    }
  }
}
```

- `base_url` 是阿里云百炼提供的 OpenAI 风格兼容入口。`qwen-audio-3.0-tts-plus` 并不使用 `/audio/speech`；脚本从该入口识别工作空间与地域，按其官方非实时 HTTP 协议向 `{origin}/api/v1/services/audio/tts/SpeechSynthesizer` 发送请求，并使用 `Authorization: Bearer <DASHSCOPE_API_KEY>`。如需使用其他兼容网关，可在 `qwen.endpoint` 显式填写完整 TTS 地址。
- 配置文件只保存环境变量名 `api_key_env`，不要把真实密钥写入 JSON。
- `qwen-audio-3.0-tts-plus` 当前支持两种系统音色：`longanlufeng`（男，默认）和 `longanlingxin`（女）。不能填写其他模型的音色 ID。Skill 内置默认方案为 `longanlufeng` 搭配 `instruction`「请用温暖柔和的讲故事语气，像老师面对孩子慢慢解释。」，与试听样本 07 一致；可按选题修改或删除该指令。还可选填 `speed`（映射为接口的 `rate`，范围 0.5–2.0）和 `timeout`（秒，默认 120）。
- 非流式请求先返回 JSON，其中 `output.audio.url` 是有效期为 24 小时的签名音频地址；脚本随即下载音频并规范化为 24 kHz、16 位单声道 WAV。
- 配置完整、密钥有效且接口可用时，不需要提供 Kokoro 模型：

```powershell
python tools/speak.py work/my-topic/film.json --force
```

- 发生回退时必须让脚本知道 Kokoro 模型位置；通常仍传入 `--model` 即可，脚本会优先尝试千问，失败后自动使用 Kokoro：

```powershell
python tools/speak.py work/my-topic/film.json --model .cache/kokoro-multi-lang-v1_1 --sid 3 --speed 1.12 --force
```

- 需要排查千问配置时使用 `--provider qwen`；需要完全离线时使用 `--provider kokoro`。

脚本按镜头顺序写入 `voice/01.wav`、`02.wav` 等，输出统一为 24 kHz、16 位单声道 WAV。音色或语速改变后应重新试听，并重做 `key_at`。无论使用千问还是 Kokoro，成片中使用的都是合成音。

接口依据：[模型说明](https://help.aliyun.com/zh/model-studio/qwen-audio-3-0-tts-plus)、[Qwen-Audio-TTS HTTP API](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api)、[系统音色列表](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list)。

## 安装并回退到 Kokoro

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

## 用 Kokoro 生成

下面的命令会**替换样片的配音**。首次为新项目配音时，把路径换成自己的分镜文件并去掉 `--force`。

```powershell
python tools/speak.py examples/wheel/film.json --model .cache/kokoro-multi-lang-v1_1 --sid 3 --speed 1.12 --force
```

- 每个镜头的 `say` 写成要读出的句子，如「正好差三十度」。字幕 `text` 可保留「正好差 30°」。在生成前检查多音字、数字和英文缩写，生成后逐句试听。
- `--sid` 可选女声 3–57、男声 58–102，默认 3。`--speed` 未指定时 Kokoro 默认 1.12，值越大越快；`--threads` 默认 4。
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
