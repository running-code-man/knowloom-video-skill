# 素材来源

本仓库的代码、说明与自制示例按 [MIT](../LICENSE) 提供。对于使用生成工具制作的素材，该授权以贡献者有权许可的部分为限。依赖软件和模型各自遵循其许可。

| 内容 | 来源与复现方式 |
| --- | --- |
| 《八千岁为春》 | 取材自[《庄子·逍遥游》](../examples/spring/sources.md)。四张插画使用 OpenAI ImageGen 根据[文本提示词](../examples/spring/art/prompts.md)生成。当前 ModernGL 渲染器采用固定舞台与硬切，只用局部题字、计数和标注揭示知识；旧版 `track` 字段仅作兼容读取。 |
| 《一粒光子的十万年》 | 取材自太阳辐射层随机游走与日地光行时间科普（见[物理依据](../examples/photon/sources.md)）。四张 9:16 宇宙与晨光插画由文本生图模型根据[提示词](../examples/photon/art/prompts.md)生成，通过 JSON `worlds` 切换固定构图场景并执行局部计数与题字揭示。 |
| 《潜入马里亚纳海沟》 | 取材自海洋光照分层、深海热液喷口与挑战者深渊测深数据（见[海洋学依据](../examples/abyss/sources.md)）。四张 9:16 深海博物插画根据[提示词](../examples/abyss/art/prompts.md)生成；`motes: "cyan"` 作为旧配色字段保留，固定舞台模式不渲染全屏微粒。 |
| 《车轮为什么会倒转》 | 车、海岸和轮盘均由 [Python 绘制](../examples/wheel/art.py)。固定车身与道路，仅保留轮辐旋转、角度弧线和比较标记等局部知识动作。[知识点与假设](../examples/wheel/sources.md) |
| 声音 | 旁白默认使用 [Kokoro v1.1 zh](https://huggingface.co/hexgrad/Kokoro-82M-v1.1-zh) 通过 sherpa-onnx 在本机合成；配置 `config/voice.json` 并提供 `DASHSCOPE_API_KEY` 时，可优先使用阿里云百炼的 `qwen-audio-3.0-tts-plus`。配乐和音效由 [silk.py](../engine/silk.py) 与 [score.py](../engine/score.py) 合成。 |
| 字体 | 预览使用 Google Fonts 的 [Noto Serif SC](https://github.com/google/fonts/blob/main/ofl/notoserifsc/OFL.txt) 和 [Noto Sans SC](https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt)，字体采用 SIL Open Font License。 |

仓库只附渲染所需的示例图、分句录音和一条压缩预览。模型权重、字体和 FFmpeg 程序需独立安装。默认离线流程不调用云端配音接口；启用 `config/voice.json` 后，脚本会按 `qwen-audio-3.0-tts-plus` 的官方非实时 HTTP 协议向用户配置的百炼工作空间发送旁白文本以合成语音。Skill 不读取抖音账号。发布自制作品前，请确认新增素材的使用范围、第三方服务条款，并按发布平台要求标识合成内容。
