[← Film Realism Workflow](../)　 /　 MIZUNO　 /　 SHOWCASE

# MR-04　 /　 Afterglow

[![《火星 · 撤离日》余晖 · 15 秒静音循环预览](afterglow.webp)](https://raw.githubusercontent.com/mizunoreisuke/film-realism-workflow/main/showcase/afterglow-720p.mp4)

**[▶ 播放有声版 · 720p 60 fps](https://raw.githubusercontent.com/mizunoreisuke/film-realism-workflow/main/showcase/afterglow-720p.mp4)**　 ·　 [MP4 文件](afterglow-720p.mp4)　 ·　 [MR-04 互动展厅](https://mizunoreisuke.github.io/MR-04/)

上方是静音循环预览。点击画面可打开完整 15 秒视频。原片为 3840 × 2160、60 fps、10 位 HEVC，网页视频保留全部 900 帧和原始 AAC 音轨。

![三个镜头的时间点](shots.jpg)

| 时间 | 画面 | 可以观察什么 |
| --- | --- | --- |
| 00:02 | 镜片中的塔架与落日 | 光圈开合时，玻璃反射与内部叶片怎样分层 |
| 00:05.6 | 机械臂转向设备面板 | 肘部与末端怎样配合，让观众看清动作目标 |
| 00:09 | 接口特写 | 插头轮廓、金属高光和指示灯如何交代接触位置 |
| 00:14 | MR-04 回望 | 镜片里的余晖呼应开场，结束这段无对白的表演 |

本片作为视觉参考独立展示，仓库未包含 MR-04 专用场景与模型。下列记录对应仓库自带的示例工程。

---

# v3.0.0 实测

[相机短样](aperture-test.mp4) · [望远镜转轴](telescope.mp4) · [帆船经过灯塔](passage-test.mp4) · [曝光修订记录](validation.json) · [复现命令](../.agents/skills/film-realism-workflow/docs/VALIDATION.md)

![机械光圈三个镜头](aperture-shots.jpg)

[1920 × 1080 光圈原图](aperture-detail.png) 来自正式时间线的第 390 帧。另有 [3 帧 UHD 输出](uhd-3frames.mp4)，可用于查看编码参数。

| 刻意降低曝光 | 代理查看后调整灯光与构图 |
|---|---|
| ![原版](lighthouse-before.jpg) | ![修订](lighthouse-after.jpg) |

# v2.0.0 渲染实测记录

这里展示的是本次在 Blender 4.3.2、Python 3.12.16、NumPy 2.3.5 和 FFmpeg 7.1.6 下渲染的原创测试。缩略图由实际帧转为 JPEG。片段与测试帧仅验证特定操作。未对任意故事作画质保证。

## 一句故事能否形成独立的表演

> 雪夜里，一座小屋的窗亮了。雪人身上露出一道迟来的暖光。

[8 帧静音预演](snow-pilot.mp4) · [项目帧表](../.agents/skills/film-realism-workflow/examples/snow/project.json) · [场景源文件](../.agents/skills/film-realism-workflow/examples/snow/scene.py)

![窗先亮起，雪人才接到侧光。每行首、中、尾帧](snow-review.jpg)

执行代理只收到这个新故事和技术试片规格。它自行建立场景，切换两个机位，在第 3 帧点亮窗户，第 6 帧起增强脸侧暖光。320 × 180、8 fps、1 秒。首次 4 采样的两镜都触发颗粒提示。改用 64 采样重拍，两个镜头的亮度残差从 4.82、8.90 降到 1.11、2.22。数值是代理画面的筛查指标，不能直接衡量真实感。

## 露珠与水面

| 第 8 帧 | 第 43 帧 |
|---|---|
| ![露珠悬在叶尖](dew.jpg) | ![涟漪](ripples.jpg) |

[场景源文件](../.agents/skills/film-realism-workflow/examples/dew/scene.py)。640 × 360，192 采样上限。叶尖和水滴用接触标记检查第 1 至 34 帧，最大间距小于 0.001 毫米，限值 0.25 毫米。水波为时变形状键近似。高光处仍可见噪点，正式片需要按原分辨率进一步复核。

## 电车和站台

| 第 33 帧 | 第 48 帧 |
|---|---|
| ![车身遮住候车灯](tram.jpg) | ![车尾露出长椅与灯](platform.jpg) |

[场景源文件](../.agents/skills/film-realism-workflow/examples/tram/scene.py)。640 × 360，160 采样上限。两镜共 72 帧的运动检查记录到单帧最大位移约 0.3333 米，低于项目限值 0.36 米。这里展示两张测试帧，车厢内部与背景建筑按示意场景制作。

## 青瓷、阴影和技术检查

![开窗时，青瓷、杯口和红果的受光发生改变](still.jpg)

[声明式场景](../.agents/skills/film-realism-workflow/examples/still/world.json)。上图为改过取景的第 10 帧，640 × 360，192 采样上限。另用 320 × 180、12 fps、12 帧完成了 HEVC 主片、H.264 预览和 48 kHz 立体声效果轨的端到端检查。该低采样版仍有颗粒提示。

| 反向测试或技术测试 | 实测情况 |
|---|---|
| 连续性 | 相同场景续接通过。故意换掉釉色触发 vase 身份变化，阻止继续渲染 |
| 材质与骨骼 | 34 种材质都在 Blender 中成功创建。一个带骨骼和蒙皮的测试 GLB 完成导出、导入和绑定核验。移动根节点不改变身份，替换材质触发差异 |
| 有限复测 | 将测试场景故意压暗到 -5.5 EV，两次复测累计加 2 EV。亮度均值约 6.66、13.79、19.84。保留较好版本并继续提示欠曝 |
| 原尺寸噪声 | 同一段 4K 低采样画面在缩小后残差约 2.22，五区域原尺寸检查约 53.00，触发 check_grain |
| 4K60 编码 | 原生 3840 × 2160、60 fps 中的两帧，1 采样。HEVC Main 10 主片、1920 × 1080 H.264 预览、Rec.709、48 kHz 双声道 AAC 测试轨通过解码和时间戳检查。此轨使用静音数据验证封装 |
| 自动化 | 30 项本地测试通过，包括原有曲面、表单、帧表、媒体检查，以及曝光、停帧、闪帧、原尺寸颗粒、选版、音效时长等 |

本轮没有渲染新的完整 900 帧 4K60 短片。未验证真人数字替身、长剧情或大型流体模拟。模型服务、平台权限、设备、资产和每次创作决策都会影响结果。
