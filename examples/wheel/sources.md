# 车轮为什么会倒转 · 演示条件

时间采样会让重复图案出现方向错觉。可对照[华盛顿大学的采样实验](https://faculty.washington.edu/tcchen/EE235/Labs/EE235-Lab6.pdf#page=2)和[斯坦福大学摄影课讲义](https://graphics.stanford.edu/courses/cs178-09/lectures/sampling-14apr09.pdf#page=28)。

这里采用十二根完全相同、等间距的辐条，夹角 360° ÷ 12 = 30°。每帧转过 27°，其图案与往回转 3° 重合。按相邻帧最小位移配对，车轮就显得在倒转。每帧恰好转过 30° 时，图案与上一帧重合。亮色辐条只在慢放分解时加入，以方便追踪不同的辐条。真实拍摄中的曝光、运动模糊、胎纹等都会影响观感。

[动画实现](art.py) · [镜头与台词](film.json)
