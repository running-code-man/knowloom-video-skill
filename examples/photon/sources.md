# 一粒光子的十万年 · 物理依据与复现

- **辐射层随机游走时间**：太阳核心核聚变产生的伽马光子在高温高密度的辐射层中不断被自由电子与离子散射、吸收并重新发射（平均自由程约在毫米至厘米量级）。按标准太阳模型估算，能量从核心随机游走至表面通常需要约 **10 万至 17 万年**（参考 NASA Sun Fact Sheet 及天体物理教科书 *An Introduction to Modern Astrophysics*）。
- **日地光行时间**：地球与太阳平均距离约为 1 个天文单位（约 1.496 亿公里），光速约为 299,792 km/s，光从太阳光球层抵达地球耗时约 **499 秒（8 分 19 秒至 8 分 20 秒）**。
- **创作说明**：片中「十万年」「一厘米」「一亿五千万公里」「八分二十秒」为便于口语播报的科普量级表述；太阳内部等离子体迷宫与清晨茶杯为视觉意象，用于对照宏观宇宙尺度与日常瞬间。

## 重做这一期

- 本片使用 `film.json` 中的 `worlds`、`counter`、`finale` 字段驱动固定舞台多场景切换、局部计数环与题字揭示，无需改动任何 Python 代码。旧 `track`、`motes`、`leaves`、`weather` 字段仅作兼容读取，不再产生整幅运镜或全屏粒子。
- 旁白使用本机 Kokoro v1.1 zh 合成（`--sid 71 --speed 1.12`），关键词时间戳由 SenseVoice INT8 自动对齐。
- 运行 `python snapcut.py examples/photon/film.json --kit` 与 `python tools/check.py build/photon --bpm 90` 即可完整复现。
