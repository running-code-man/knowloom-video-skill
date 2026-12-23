# 内置风格：手绘羊皮纸（`paper`）

“手绘羊皮纸”是纯 CPU、固定机位的原创程序绘制风格，内部风格 ID 仍为 `paper`；旧称谓“纸面工程手绘”保留为兼容别名。它只提供视觉语法，不绑定电路或任何单一题材：

- 米黄纸纹、淡淡的方格与纤维颗粒
- 深棕手绘工程线、轻微不规则抖动
- 朱红用于关键动作与结论，蓝绿用于区分比较对象
- 粗线双层纸张边框与底部字幕安全区
- 固定舞台局部动画：沿线光点、箭头生长、节点亮灭、部件状态变化
- 属于全局固定舞台原则：不使用整幅漂浮、镜头推拉、呼吸摇摆或 3D 穿梭

## 新建工程

```shell
python tools/new.py work/my-topic --title "我的新短片" --style paper
```

脚手架会生成：

- `film.json`：`style` 为 `paper`，写入 `locked / local` 动效契约，含两个可替换的起始镜头
- `art.py`：可编辑的固定机位场景脚本
- `sources.md`：事实与素材来源记录
- `voice/`：按 `01.wav`、`02.wav` 放入分句旁白

`art.py` 中的 `frame(cut, k)` 返回 1080×1920 RGB 图像。`cut.shot["scene"]` 选择场景；`k` 是当前镜头内的帧号，`cut.length` 是该镜头总帧数。`cut.accent` 是关键词在本镜内的帧位。用 `engine.motion.reveal(cut, k)` 让局部状态在关键词附近出现并稳定停留。主体动作建议止于 `y <= 1390`，底部 `y >= 1450` 留给字幕。

## 常用工具

从 `styles.paper` 导入通用绘制函数：

- 画布：`paper()`、`SIZE`、纸色与墨色常量
- 文字：`put_text()`、`heading()`、`badge()`、`info_plate()`、`corner_note()`
- 手绘线：`hand_line()`、`hand_circle()`、`arrow()`、`agg_polyline()`、`agg_polygon()`
- 教学动作：`draw_dots()`、`point_on_path()`、`cross_out()`、`check_mark()`、`node()`
- 布局：`panel_box()`、`ease()`

完整、可运行的原创示例见 [examples/paper](../examples/paper)。它讲的是影子，不含电路素材，用来验证风格已经与具体选题解耦。

## 设计约束

1. 背景、主体布局、画框和标题保持静止，运动只发生在被讲解的部件、路径或标记上。
2. 每镜只安排一个主要动作，并在关键词响起附近出现状态变化，结论形成后不循环呼吸。
3. 科学示意要区分“模型”与“真实对象”，不要把示意线、光点或颜色误当成微观实物。
4. 重要事实写入 `sources.md`；面向儿童的类比要注明类比边界。
5. 字幕 `text` 最多 18 字，`key` 必须是 `text` 中的连续原文片段。

完整全局约束与可复用提示词见 [固定舞台与局部知识动画规范](motion-principles.md)。
