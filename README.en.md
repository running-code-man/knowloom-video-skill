<div align="center">

# 🎬 Knowloom Video Skill · Knowledge-Popularization Video Agent Skill

**Weave reliable knowledge into clear, efficient explainer videos.** Give Claude Code or Codex one topic sentence, edit the generated internal lesson brief as often as needed, and produce beat-synced 9:16 educational videos from one shared narration track.

**No Headless Browser · Works Offline · Optional Qwen TTS · Offline Mandarin TTS · Syllable-Aligned Captions · Fixed-Stage Local-Knowledge Motion · Dual-Ratio Covers & No-Music Stem**

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2ea043?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Agents-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Cursor-1f2937?style=flat-square" alt="AI Agents">
  <img src="https://img.shields.io/badge/Demos-5%20Built--in%20Films-d97706?style=flat-square" alt="5 Built-in Demos">
  <a href="README.md"><img src="https://img.shields.io/badge/文档-简体中文-d93829?style=flat-square" alt="简体中文"></a>
</p>

<p>
  <a href="#five-built-in-visual-worlds">5 Live Previews</a> ·
  <a href="#install-as-an-ai-agent-skill">Install Skill</a> ·
  <a href="#30-second-quickstart">30s Quickstart</a> ·
  <a href="#create-your-own-film-with-zero-python-code">Zero-Code JSON Worlds</a> ·
  <a href="README.md">简体中文</a>
</p>

</div>

---

## Five Built-in Visual Worlds

All **5 full-length demos** include pre-generated voice tracks and render straight out of the box — **no API keys, no model downloads, and no Chrome/Playwright needed**:

| Classical Silk · [8,000-Year Spring](examples/spring) | Cosmic Chiaroscuro · [100,000-Year Photon](examples/photon) | Abyssal Bioluminescence · [Mariana Trench](examples/abyss) | Cut-Paper Vector · [Wagon-Wheel Illusion](examples/wheel) | Hand-Drawn Parchment · [Why Shadows Follow You](examples/paper) |
| :---: | :---: | :---: | :---: | :---: |
| ![Spring demo GIF](docs/spring.gif) | ![Photon demo GIF](docs/photon.gif) | ![Abyss demo GIF](docs/abyss.gif) | ![Wheel demo GIF](docs/wheel.gif) | ![Shadow explainer demo GIF](docs/paper.gif) |
| Fixed-stage illustrated cuts · local title and counter reveals | **100% JSON-driven** · amber chiaroscuro · local title and counter reveals | **100% JSON-driven** · cyan abyss · local title and counter reveals | **Pure CPU vector rendering** · rotating spokes · angle comparison | **Fixed camera** · warm paper grain · vermilion accents · local teaching motion |
| [▶ Watch MP4](docs/spring.mp4) · [JSON](examples/spring/film.json) | [Physics Notes](examples/photon/sources.md) · [JSON](examples/photon/film.json) | [Oceanography Notes](examples/abyss/sources.md) · [JSON](examples/abyss/film.json) | [Sampling Notes](examples/wheel/sources.md) · [JSON](examples/wheel/film.json) | [Light Notes](examples/paper/sources.md) · [JSON](examples/paper/film.json) · [Style Guide](docs/paper-style.md) |

---

## Why Knowloom Video Skill?

- **Local-First & Browserless**: Renders directly to BT.709 H.264 / AAC 1080×1920 30fps via Python + ModernGL/GLSL (with a pure-CPU Pillow/aggdraw mode for vector explainers and B-roll cuts).
- **Fixed-Stage Knowledge Motion**: Every built-in and custom style uses `"motion": {"stage": "locked", "focus": "local"}` by default. Backgrounds, subjects, frames, titles, and subtitle safe zones stay still; only keyword-aligned teaching actions move inside the composition.
- **JSON-Driven Illustrated Scenes**: Define custom `worlds`, relief compositions, chapter labels, keyword-timed counters, and finales directly in `film.json`. Legacy `track`, `motes`, `leaves`, and `weather` fields remain readable but no longer create full-frame camera motion, particles, or weather loops.
- **Speech-Driven Beat Sync**: Automatically trims leading/trailing silence while preserving natural pauses, snaps shot boundaries to a half-beat grid, highlights keywords at exact SenseVoice ASR timestamps, triggers B-roll `insert` cuts on the spoken word, and ducks procedural BGM under narration.
- **Complete Creator Delivery Kit (`--kit`)**: Outputs `film.mp4`, `no-music.mp4` (narration + SFX only, ready for platform trending audio), `cover-9x16.jpg` (Douyin/TikTok/Reels/Shorts), `cover-3x4.jpg` (Xiaohongshu), `captions.srt`, `cuts.json`, `sheet.jpg`, `publish.txt`, and a 2160×3840 high-resolution vertical storyboard set with a manifest.
- **Opt-In Landscape & Lesson Deck**: `--kit --landscape` adds a full 1920×1080 video package and 3840×2160 landscape storyboards. `--kit --ppt` adds an image-only PowerPoint deck with one shot per slide: every page contains exactly one caption-free full-page picture and no visible title, keyword, page number, gradient, or decorative shape. Projects with validated native landscape artwork produce a 16:9 deck (3840×2160); otherwise the complete 9:16 frame is preserved on a matching 2160×3840 page instead of cropping and enlarging it. Speaker notes combine the full narration with shot-relevant teaching extensions from `brief.json.editorial`. For a deck-only request, `--ppt-only` exports just the presentation, its clean full-page images, contact sheet, and manifest without invoking FFmpeg or rendering any video. All add-ons reuse the same narration and timeline and are never generated by default.
- **Automated Quality Audit (`tools/check.py`)**: Full-stream decode verification checking exact frame count, A/V duration alignment, black frames, unintended freezes, audio peak headroom, and beat-grid drift.

---

## Install as an AI Agent Skill

Works with **Claude Code, Codex, Cursor, OpenClaw**, and any agent supporting `SKILL.md`:

Clone and install from GitHub:

```shell
git clone https://github.com/running-code-man/knowloom-video-skill.git
cd knowloom-video-skill
python -m pip install -r requirements.txt
python tools/font.py
```

Or install from the release archive:

```shell
# Extract the distribution archive and copy the top-level knowloom-video-skill/
# directory into your agent's Skills directory, for example:
# ~/.codex/skills/knowloom-video-skill
python -m pip install -r knowloom-video-skill/requirements.txt
python knowloom-video-skill/tools/font.py
```

Once installed, a single sentence is enough:

```text
Use $knowloom-video-skill to make a circuits explainer for third-grade students, with no style specified.
```

The skill first expands that sentence into an editable `brief.json` lesson brief: audience reading level, learning goals, must-cover knowledge, scientific boundaries, misconceptions, everyday examples, safety notes, local teaching actions, and sources. It then turns the brief into a shot-by-shot `film.json` and applies the default 9:16 / 1080×1920 / 30fps format, BPM 100, 18-character subtitles, fixed-stage local-knowledge motion, and shared narration. The number of shots is planned from the concepts, demonstration steps, and diagram-reading needs rather than a fixed target; an explicit total in the user's request takes precedence. A normal `--kit` delivery contains the vertical film and its high-resolution vertical storyboard only; landscape video and a lesson deck are added only when explicitly requested. When no style is named, it builds five real-topic storyboard trials from the same WAV set and waits for a choice. Add a preference only when you have one, such as “16:9, 45 seconds, hand-drawn parchment style.” The older Chinese label “纸面工程手绘” remains a compatibility alias. See [brief expansion](docs/brief-expansion.md) for the full rules.

The lesson brief (`brief.json`), editorial script (`film.json`), artwork, and voice tracks are managed separately. You can revise the brief or artwork many times without re-recording narration. Changing only `scene`, `world`, artwork, or style reuses the existing WAV files; changing `say`, `text`, `key`, keyword timing, or shot order requires regenerating the affected narration and `key_at`. `agents/openai.yaml` controls the Agent display name, hover summary, and default prompt.

### Alibaba Cloud Bailian Qwen TTS configuration

`config/voice.json` configures remote Qwen narration. `qwen.base_url` uses Alibaba Cloud Bailian's **OpenAI-style compatible endpoint** `https://token-plan.cn-beijing.maas.aliyuncs.com/compatible-mode/v1`. `qwen-audio-3.0-tts-plus` does not use `/audio/speech`; the adapter derives the workspace origin from this entry, calls the official non-realtime endpoint `/api/v1/services/audio/tts/SpeechSynthesizer`, downloads the signed audio URL in the JSON response, and normalizes each shot to WAV. `qwen.api_key_env` names the `DASHSCOPE_API_KEY` environment variable so no secret is stored in the file. `qwen.models.tts` is `qwen-audio-3.0-tts-plus`; `qwen.voice` defaults to the model-supported male voice `longanlufeng` (female: `longanlingxin`). The bundled default `qwen.instruction` is `请用温暖柔和的讲故事语气，像老师面对孩子慢慢解释。`, matching audition option 07. It can be changed or removed per topic; optional `qwen.speed`, `qwen.timeout`, and an explicit full-URL `qwen.endpoint` override are also supported.

`tools/speak.py` defaults to `auto`: when the config is complete and the environment variable has a value, Qwen is tried first. If the config is incomplete, the key is missing or rejected, or the request fails, the script falls back to the existing Kokoro flow whenever `--model` is supplied. Use `--provider qwen` to require Qwen and surface errors, or `--provider kokoro` to bypass the cloud configuration. Built-in demos and default runs without a configured API key still need no API key.

This customized build is distributed as `knowloom-video-skill/` and is independent of the upstream repository layout.

---

## 30-Second Quickstart

Requirements: **Python 3.10+** and **FFmpeg / ffprobe** with `libx264`.

```shell
cd knowloom-video-skill
python -m pip install -r requirements.txt

# Render any of the 5 built-in examples
python snapcut.py --kit                            # Classical Silk (Zhuangzi)
python snapcut.py examples/photon/film.json --kit  # Cosmic Astronomy (JSON-driven)
python snapcut.py examples/abyss/film.json --kit   # Deep-Sea Descent (JSON-driven)
python snapcut.py examples/wheel/film.json --kit   # Pure CPU Vector Explainer
python snapcut.py examples/paper/film.json --sheet # Hand-Drawn Parchment storyboard

# Audit your rendered output
python tools/check.py build/photon --bpm 90
```

Download the exact open-source Noto Serif SC / Noto Sans SC fonts used in previews (one-time):

```shell
python tools/font.py
```

---

## High-Resolution Storyboards, Landscape Video & Lesson PPT

The default delivery is a **vertical film plus high-resolution vertical storyboards**. Landscape video and PowerPoint are explicit add-ons; the skill does not generate them merely because the user did not prohibit them. Every variant derives from the same `film.json`, shot WAV files, `key_at`, BPM, and timeline, so nothing is re-voiced:

```shell
# Default: vertical film + 2160x3840 storyboard PNGs
python snapcut.py work/circuits/film.json --kit --out build/circuits

# Only when the user explicitly asks for a landscape video too
python snapcut.py work/circuits/film.json --kit --landscape --out build/circuits

# Only when the user explicitly asks for a teaching deck too
python snapcut.py work/circuits/film.json --kit --ppt --out build/circuits

# When both add-ons are requested
python snapcut.py work/circuits/film.json --kit --landscape --ppt --out build/circuits

# Deck only: no video, no FFmpeg, no captions/cuts/cover/publish files
python snapcut.py work/circuits/film.json --ppt-only --out build/circuits-ppt

# Audit vertical and optional landscape output
python tools/check.py build/circuits --bpm 100
python tools/check.py build/circuits/landscape --bpm 100
```

- **High-resolution vertical storyboards**: `storyboard/9x16/NN.png` contains clean, caption-free final-state frames enlarged 2× with Lanczos to 2160×3840. `storyboard/contact-sheet.jpg` gives an overview, while `storyboard/manifest.json` records source/output sizes, scale, SHA-256, timing, and animation verification.
- **Landscape add-on**: `landscape/` contains a 1920×1080 `film.mp4`, `no-music.mp4`, `cover-16x9.jpg`, captions, cut log, publish copy, and 3840×2160 `storyboard/16x9/NN.png` images. A project may supply native 1920×1080 artwork in `art_landscape.py`; without it, or when native validation fails, the entire set uses a fixed 16:9 teaching stage built from the complete vertical artwork without cropping or stretching.
- **Image-only lesson deck**: `--ppt` creates `lesson.pptx` with one clean storyboard image per shot under `storyboard/slides-16x9/` or `storyboard/slides-9x16/`. The deck contains no cover, no editable on-slide titles, keywords, page numbers, subtitles, gradients, or decorative shapes: each slide has exactly one picture stretched to the page edge. Validated native landscape art produces 3840×2160 16:9 pages; without it, the complete 2160×3840 9:16 frame is preserved without cropping or stretching. The manifest marks the 2× Lanczos output as `upscaled: true` rather than claiming native 4K. Speaker notes retain the full `say` and add shot-relevant knowledge points, accuracy boundaries, misconception corrections, examples, safety reminders, teaching cues, and sources. The deck embeds no audio and does not auto-advance.
- **Deck-only delivery**: `--ppt-only` is an independent entry point and cannot be combined with `--sheet`, `--pilot`, `--kit`, `--landscape`, or `--ppt`. It writes only `lesson.pptx`, `storyboard/slides-16x9/` or `slides-9x16/`, `storyboard/slides-contact-sheet.jpg`, and `storyboard/manifest.json`; no MP4, no-music cut, `landscape/` package, subtitles, cut log, cover, publish copy, `sheet.jpg`, or portrait high-resolution storyboard is produced. It never checks for or invokes FFmpeg: PCM WAV clips are decoded internally (standard uncompressed WAV, as produced by the bundled speech tools), while the fixed-stage local-motion gate, timeline, and teacher notes still run. Pointing it at an existing film directory only adds or refreshes deck files without deleting existing videos; use a fresh `--out` for a clean delivery.
- **Gated previews**: `--sheet` and `--pilot` remain lightweight and do not emit a formal deck. Style trials accept `--landscape` and/or `--ppt` to add per-candidate `preview/landscape.jpg` and `preview/ppt.jpg` layout previews. Selecting a candidate with native landscape artwork backs up and isolates the previous project script before promotion.

See [High-resolution storyboards, 16:9 video, and lesson decks](docs/landscape-ppt.md) for the complete contract, fallback rules, and directory layout. The add-on docs are currently written in Chinese.

---

## Create Your Own Film with Zero Python Code

Scaffold a new project in one command:

```shell
python tools/new.py work/my-topic --title "Why the Moon Follows You" --style silk
# Or pure CPU B-roll / typography cards:
python tools/new.py work/my-clip --title "Quick Explainer" --style drive
# Or a fixed-camera, locally animated hand-drawn parchment explainer:
python tools/new.py work/shadow --title "Why Shadows Follow You" --style paper
```

`--style silk` uses fixed-stage 9:16 art plates with local knowledge reveals; `--style drive` uses typography and B-roll; `--style paper` creates an editable, content-neutral `art.py` backed by `styles/paper.py` (procedural paper grain, ink linework, panels, arrows, path dots, and keyword-timed state changes). Every scaffold writes the locked-stage motion contract. Drop or draw 9:16 artwork in `work/my-topic/`, record or synthesize offline Mandarin narration with `tools/speak.py` (Kokoro v1.1 zh), align keyword timestamps with `tools/align.py` (SenseVoice INT8), and render with `python snapcut.py work/my-topic/film.json --kit`.

- Fixed-stage motion principles, 600-pixel / 55% validation gate, and `cuts.json` animation audit: [docs/motion-principles.md](docs/motion-principles.md)
- Storyboard & local B-roll guide: [docs/storyboard.md](docs/storyboard.md)
- Offline TTS & ASR keyword alignment: [docs/voice.md](docs/voice.md)
- Asset credits & third-party licenses: [docs/credits.md](docs/credits.md)

### Shared-WAV style trials and distribution

When the user has not chosen a visual style, finalize one editorial `film.json` plus its WAV clips, then compare five built-in style treatments made from **real artwork for the current topic**. Neutral placeholder storyboards are no longer generated:

```shell
python tools/style_trial.py work/moon/film.json --prepare
# The Agent now draws topic-specific art/ worlds or art.py scenes for each candidate,
# or reuses matching-topic finished projects with --source.
python tools/style_trial.py work/moon/film.json
python tools/style_trial.py work/moon/film.json --source paper=../moon-paper
python tools/style_trial.py work/moon/film.json --select paper
python tools/package_skill.py --out ../knowloom-video-skill.zip
```

`--prepare` writes per-shot drawing contracts under `trial-sources/<slug>/` without creating placeholder images. Every rendered candidate must supply real topic-specific artwork matching the master shot count and `say`/`text`/`key`; missing sources fail explicitly. The trial command writes `.style-trials/style-options.jpg`, five real-topic `preview/sheet.jpg` files, and a v2 `manifest.json` with `visual_source` and per-shot `visual_bindings`. Add `--landscape` and/or `--ppt` when candidates should also show `preview/landscape.jpg` or `preview/ppt.jpg`; these are layout previews, not final exports. All candidates still share the original WAV files; selecting a style promotes its real artwork directly. If the chosen candidate includes native landscape artwork, the previous project script is backed up and isolated before promotion. Named-style requests keep the original direct workflow. See the Chinese [style-trial guide](docs/style-trial.md) for the full route, sharing boundaries, and clean packaging rules.

---

## Contributing & Support

This customized build is based on [Vibe Short Video](https://github.com/Aminark/vibe-short-video), with the Knowloom brand, one-sentence editable lesson brief, shared-WAV real-topic style trials, built-in hand-drawn parchment style, fixed-stage local-knowledge motion contract, and clean distribution packaging added on top. Upstream copyright and MIT terms remain in [LICENSE](LICENSE).

- Use this repository's Issues for topic suggestions, bug reports, and feature discussions, and Pull Requests for code or documentation improvements.
- Before submitting changes, run `python -m unittest discover -s tests` and verify `python tools/package_skill.py --out ../knowloom-video-skill.zip --force` produces a clean distributable archive without virtual environments, caches, previews, finished videos, or user projects.

Released under the [MIT License](LICENSE).
