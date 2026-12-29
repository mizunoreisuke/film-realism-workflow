# 影视写实制作工作流

**Film Realism Workflow　/　v3.0.0-beta.1　/　中文**

把故事、参考和交付要求交给 AI，让它依次处理镜头设计、空间、材质、动作、摄影、声音、验收和下一集交接。适用于三维制作、生成式视频、实拍合成与纯文字规划。仅做策划可以使用单份 Markdown，实际成片需要完整脚本和渲染环境。

**[AI 入口](AI_START.md)　·　[离线制作单](BRIEF.html)　·　[16 步制作手册](docs/WORKFLOW.md)　·　[12 个题材](modules/README.md)　·　[可选工具](docs/TOOLS.md)**

## v3.0　从故事直接运行

完整目录可以在本机直接出片。读 [运行指南](references/V3.md) 和 [实测范围](docs/VALIDATION.md)。在本目录运行以下命令。第一次运行先准备 Python 3.10+、NumPy、Blender 4.3+、FFmpeg 及 ffprobe。

~~~sh
python scripts/health.py
python scripts/direct.py "清晨的湖面上，一艘帆船缓缓驶过灯塔。" --profile preview
~~~

完整发行包的根目录提供图形控制台和依赖安装入口。只复制本目录可独立运行脚本，也可以使用 `python scripts/panel.py` 打开本地控制台。

## v2.0　故事直达三维制作

拿到完整目录时读 [拍片入口](SKILL.md)、[执行接口](references/API.md)、[验收流程](references/QC.md) 和 [参数表](references/catalog.md)。以下手册保留只用文字、离线制作单、光学测试台等原有使用方式。文中命令从本目录执行。

## v1.1　特写曲面与接触

先在最近的机位找出非设计的折角，再用移动高光检查反射。改完外形，核对受力点与摆动中心，保留同一帧、同样大小的前后对照。已写入 AI 入口和离线制作单。若有三维模型，可按成片中的投影尺寸，用 Python 估算圆弧的起始分段数。

[操作方法与题材示例](docs/GEOMETRY.md)　·　[特写检查表](templates/CLOSEUP.md)　·　[可选计算工具](tools/curve_budget.py)

## 开拍前，任选一种用法

| 手头条件 | 怎么做 |
|---|---|
| AI 能访问 GitHub | 打开 [AI_START.md](AI_START.md)，复制文件页链接，发给 AI，并附上本次故事和下方开工指令 |
| AI 不能访问链接，或你使用私有仓库 | 直接上传 AI_START.md，或把文件全文粘贴给 AI。只有仓库链接时不要假设对方能看见内容 |
| 你想每次只发一份定制文件 | 下载 [BRIEF.html](BRIEF.html) 到本机，用浏览器打开，填写故事，选择交付、帧率和题材，点击「保存为 Markdown」。将生成的文件交给 AI |
| 已有工程，AI 能解压或读取目录 | 使用整个仓库，先读 [SKILL.md](SKILL.md) 和开工说明，附上需要使用的工程、参考或续集资料 |

### 可直接复制的开工指令

```text
请先读取这份影视写实制作工作流，按本次要求执行。
如果你无法读取某份资料，请明确指出，继续做能完成的部分。
本次故事是【主角做什么，最后发生什么变化】。
目标【时长、画幅、分辨率、帧率】，交付到【文字方案 / 样片 / 成片 / 成片和工程】。
参考片和必须保持的设定是【可选】。
先用最难的连续动作检验真实感，再按约定范围推进。
交付时说明哪些内容已经实际生成、观看或验证，并留下下一镜接点。
```

想少打字可直接发「按附件流程制作一段 15 秒的 4K60 机器人维修镜头。重点看镜片反射、插头脱离和线缆余摆。先给我样片。」

**拍续集时**　把工作流、最新 [系列设定](templates/SERIES.md)、[上集交接单](templates/HANDOFF.md)、末帧画面或接缝短片一起提供。换新系列时只沿用通用技法。新对话是否能读取旧文件取决于当前工具与访问权限。

## 工作流如何落地

| 阶段 | 验收问题 | 复用材料 |
|---|---|---|
| G1 空间与结构 | 去掉贴图，尺度、支撑和视差还成立吗？ | [制作单](templates/BRIEF.md) · [参考表](templates/REFERENCE.md) |
| G2 材质与光 | 光源或物体移动时，反射、投影和间接光是否一致？ | [材质与摄影](docs/LOOKDEV.md) · [资产清单](templates/ASSETS.csv) |
| G3 动作与交互 | 逐帧看接触、承重和脱离，每个部件有去向吗？ | [逐镜提示](templates/SHOT.md) · [事件表](templates/EVENTS.csv) |
| G4 动态样片 | 最难的 3–8 秒能否经得起正常播放、慢看和 A/B？ | [验收单](templates/REVIEW.md) · [故障定位](docs/QC.md) |
| G5 交付与复现 | 发出的文件能否完整播放，下一位能否从同一帧继续？ | [工具与限制](docs/TOOLS.md) · [交接单](templates/HANDOFF.md) |

## 三个跨题材示例

| 项目 | 规格与目标 | 可直接阅读的材料 |
|---|---|---|
| 最后一个接头 | 15 秒，4K60。夹持、解锁、线缆与警示灯 | [制作单](examples/service/NOTES.md) · [900 帧表](examples/service/project.json) |
| 末班车以后 | 12 秒，4K24。雨夜、列车、反射与剧情揭示 | [制作单](examples/city/NOTES.md) · [288 帧表](examples/city/project.json) |
| 穿出云影 | 10 秒，4K24。座舱、面罩、人物和云海 | [制作单](examples/flight/NOTES.md) · [240 帧表](examples/flight/project.json) |

以上三项是分镜和提示词示例。切换题材后可组合使用不同模块。原生分辨率、帧率和画质以实际生成或渲染记录为依据。工作流不会给纯文本 AI 增加渲染能力。

## 可选实操 · 光学测试台

![光学测试台实渲帧，可查看弧面上的条形反光、金属环与地面接触](blender/lab-0023.jpg)

[打开 Blender 测试工程](blender/Optics.blend) · [生成器](blender/build_lab.py) · [场景检查与出帧](blender/run.py) · [复现步骤](docs/TOOLS.md)

图中是随附测试工程的 F23，Cycles 直接渲染，1056×594，最高 256 采样。工程有 4 秒旋转动画、14 个程序化材质、灯光和相机。用它核对不同角度的光学反射与运动。独立测试工程无需第三方贴图。正式制作仍需符合故事的资产、绑定、模拟与艺术判断。

## 给维护者

- 核心规则写在 [AI_START.md](AI_START.md)。扩充题材在 [modules](modules/README.md) 内增加 Markdown，并同步索引和测试预期。每种题材写明锁定条件、动作、摄影、测试和返工。
- 修改内容后执行 `python tools/build_brief.py` 刷新单文件离线页，再运行 `python -m unittest discover -s tests -v`。详见 [验证记录](docs/VALIDATION.md)。
- 新项目用 `python tools/film.py init`，检查帧表用 `check`，生成单份 AI 制作单用 `packet`。媒体流程提供 `frames`、`review` 与 `probe`。所有项目保存在本机，工具无需账户密钥。
