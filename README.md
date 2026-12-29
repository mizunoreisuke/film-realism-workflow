[![Film Realism Workflow Beta · 从一句故事，到一部写实三维短片。点击观看 MR-04 余晖](showcase/cover.jpg)](https://raw.githubusercontent.com/mizunoreisuke/film-realism-workflow/main/showcase/afterglow-720p.mp4)

<div align="center">

**[▶ 观看《余晖》 · 00:15](https://raw.githubusercontent.com/mizunoreisuke/film-realism-workflow/main/showcase/afterglow-720p.mp4)**　 ·　 [动态预览](showcase/)　 ·　 [快速安装](#快速安装)　 ·　 [五个制作模块](#五个制作模块)　 ·　 [SKILL.md](.agents/skills/film-realism-workflow/SKILL.md)

</div>

# Film Realism Workflow · 测试版

**Codex Skill　 /　 Blender Cycles　 /　 v2.0.0-beta.1**

> **Beta 试用建议**　先用雪夜示例验证渲染环境，再投入长片制作。遇到问题时，欢迎在 [Issues](https://github.com/mizunoreisuke/film-realism-workflow/issues) 提交复现步骤、软件版本和去除隐私信息的报错日志。

写下一段故事，AI 代理会把它拆成镜头，在 Blender 里搭建场景、布光、制作动画，再检查渲染结果，按问题返修。新短片默认 **15 秒 · 4K · 60 fps**，也可以先做一段低采样预演。

## MR-04　 /　 余晖

> 火星基地里，MR-04 抬起机械臂。它转过头时，镜片里还映着最后一点日光。

[![《余晖》原片截帧：镜片反射、机械臂抬起、接口特写](showcase/shots.jpg)](showcase/)

[播放完整片段 ↗](https://raw.githubusercontent.com/mizunoreisuke/film-realism-workflow/main/showcase/afterglow-720p.mp4)　 ·　 [查看机器人设计 ↗](https://mizunoreisuke.github.io/MR-04/)　 ·　 [分镜与动态预览 →](showcase/)

《火星 · 撤离日》中的这段 **Afterglow V3** 用来展示镜头设计与材质表现。原片为 4K 60 fps，网页预览为 720p 60 fps。下方的雪夜、露珠、电车和青瓷示例附有可运行的工程。

## 快速安装

先准备 Python 3.10+、Blender、FFmpeg 和 ffprobe。要从自由文本开始创作，还需要能读写文件、运行命令和查看画面的 AI 代理。使用命令行启动时，请先配置 Codex CLI。

~~~sh
git clone https://github.com/mizunoreisuke/film-realism-workflow.git
cd film-realism-workflow
python -m pip install -r requirements.txt
python check.py --doctor
python shoot.py
~~~

也可以直接在 Codex 中打开仓库，发送一句故事。

~~~text
$film-realism-workflow 雪夜里，一座小屋的窗亮了。雪人身上露出一道迟来的暖光。
~~~

[看雪夜试片](https://raw.githubusercontent.com/mizunoreisuke/film-realism-workflow/main/showcase/snow-pilot.mp4)　 ·　 [查看两镜分镜表](.agents/skills/film-realism-workflow/examples/snow/project.json)　 ·　 [无代理试渲染](#先用-8-帧验证机器)

## 示例工程

| [叶尖的露珠](.agents/skills/film-realism-workflow/examples/dew/scene.py) | [雨后的电车](.agents/skills/film-realism-workflow/examples/tram/scene.py) | [窗下的青瓷](.agents/skills/film-realism-workflow/examples/still/world.json) |
|---|---|---|
| ![林间的水珠](showcase/dew.jpg) | ![电车驶过](showcase/tram.jpg) | ![窗影移过红果](showcase/still.jpg) |
| 微距、接触、释放 | 动势、遮挡、场景揭示 | 厚壁、釉面、投影 |

以上是仓库示例实际渲染的 640 × 360 测试帧，保留采样颗粒。另有 [两镜雪夜预演](showcase/snow-pilot.mp4) 和 [实测范围与更多画面](showcase/README.md)。

[制作入口](.agents/skills/film-realism-workflow/SKILL.md) · [原工作流](.agents/skills/film-realism-workflow/README.md) · [执行接口](.agents/skills/film-realism-workflow/references/API.md) · [验片](.agents/skills/film-realism-workflow/references/QC.md) · [发布与复用](PUBLISH.md)

## 第一次使用

下载 ZIP 时请完整解压，保留隐藏目录 `.agents`。在仓库根目录确认 `shoot.py` 和 `.agents/skills/film-realism-workflow/SKILL.md` 都存在。启动器沿用你的 Codex 账户与权限，调用模型会产生相应的服务用量。每个故事保存在 `projects/` 下的独立目录，工具不会自动对外发布。

已选中工作流时可以只写故事。如果只想快速看动作，加一句“先出 2 秒低采样预演”。处理长故事可用 `python shoot.py --file story.txt`。只想获得本地开工指令时用 `python shoot.py --prepare-only`。未安装 CLI 时启动器仍保留原始故事，并显示可以复制到代理会话的指令。参考 [Codex 本地工作流目录](https://learn.chatgpt.com/docs/build-skills) 和 [命令说明](https://developers.openai.com/codex/cli/reference/)。

**谁在理解剧情**　代理将自由文本转化为本片的可执行场景，选择题材、设计镜头并完成实际工作。命令行中的 start 单独使用只创建项目。已写好的工程可以离线渲染。示例、模板和本地工具中不包含通用视频模型、云端算力或大型角色资产库。

## 本地环境

实际测试使用 Linux、Python 3.12、NumPy 2.3、Blender 4.3.2 和 FFmpeg 7.1.6。建议先使用同一 Blender 系列，其他版本先做试片。系统 Python 需 3.10 或更高。请把 blender、ffmpeg、ffprobe 放到 PATH。FFmpeg 要有 libx264、libx265、AAC、zscale 和 10 位 HEVC 编码支持。Blender 使用 Cycles，GLB 需要启用 glTF 导入。Node.js 仅用于离线表单测试。

在独立 Python 环境中执行以下两行。Windows 根据安装方式可将 python 替换为 py -3。

~~~sh
python -m pip install -r requirements.txt
python check.py --doctor
~~~

只验证渲染环境可以运行 `python .agents/skills/film-realism-workflow/scripts/studio.py doctor`。系统工具和代理需另行安装。已经具备 Blender 和 FFmpeg 的机器可跳过代理，直接运行下方自包含示例。

## 先用 8 帧验证机器

在仓库根目录执行。命令只运行本仓库的雪夜示例。请先审阅所用代码。用户提供的未知场景脚本不应直接执行。

~~~sh
python .agents/skills/film-realism-workflow/scripts/studio.py run .agents/skills/film-realism-workflow/examples/snow --python-scene --pilot 1 9 --samples 4 --retries 0 --out projects/snow-test-01
~~~

查看 `projects/snow-test-01/pass-00/pilot.mp4`。这是 320 × 180 的低采样测试。提高到 64 采样并更换输出目录，可复现仓库内的雪夜预演。重复运行务必使用新目录。无需执行项目脚本的版本可选青瓷场景。

~~~sh
python .agents/skills/film-realism-workflow/scripts/studio.py run .agents/skills/film-realism-workflow/examples/still --pilot 1 13 --size 320x180 --samples 8 --retries 0 --out projects/still-test-01
~~~

## 五个制作模块

| 模块 | 做了什么 | 怎样判断需要返修 |
|---|---|---|
| [写实材质](.agents/skills/film-realism-workflow/references/catalog.md) | 34 种起始参数。按物理尺度控制大范围色差、粗糙度、清漆、透射、散射和局部微粒，可接入本地 PBR 贴图 | 受光像塑料、细纹粘不住表面、过度锐化、虫状杂纹 |
| [摄影与灯光](.agents/skills/film-realism-workflow/scripts/optics.py) | 12 种镜头预设、8 组灯光，支持物距对焦、弧移、变焦、日光角度和实际发光面积 | 焦点错位、近远层贴在一起、投影断阶、所有光源都一样软 |
| [参数化建模](.agents/skills/film-realism-workflow/scripts/geometry.py) | 按投影误差处理轮廓，支持厚壁旋转体、圆角、管线、曲面、实例、叶片及带骨骼 GLB | 轮廓折线、薄片感、反光断裂、支点悬空 |
| [连续性](.agents/skills/film-realism-workflow/scripts/match.py) | 用同一份场景切镜，注册主角和环境，核对身份摘要、位置、方向、状态、接触点和每帧移动 | 同一物体变色、手离开把手、速度跳变、上段末态没有接上 |
| [验收与复测](.agents/skills/film-realism-workflow/references/QC.md) | 完整解码、逐镜检查亮度、闪帧、停帧、颗粒和原尺寸区域。有限调整曝光、提高采样并比较两版 | 数值只提供线索。几何、表演和叙事仍由代理看图修改，保留返修记录 |

保留原版 [16 步制作流程](.agents/skills/film-realism-workflow/docs/WORKFLOW.md)、[12 张题材卡](.agents/skills/film-realism-workflow/modules/README.md)、[离线制作单](.agents/skills/film-realism-workflow/BRIEF.html)、[特写曲面检查](.agents/skills/film-realism-workflow/docs/GEOMETRY.md) 和 [光学测试台](.agents/skills/film-realism-workflow/blender/Optics.blend)。题材卡是辅助检查项。历史、人物、自然、产品、交通、建筑、科幻等故事都可以另写场景。

## 输出与边界

没有明确规格的新短故事默认 15 秒、3840 × 2160、60p，共 900 帧。成片使用 SDR Rec.709 的 HEVC Main 10，附 H.264 预览和可编辑工程。已指定的时长、画幅、帧率和系列设定优先。试片默认静音。成片可配 48 kHz 立体声效果轨或外部授权混音。

- 先看输出根目录的 decision.json，再打开 selected 指向的 pass 目录。主片为 master.mp4，预览为 preview.mp4，测试片为 pilot.mp4。stage 内有场景和连续性记录。项目交付需一并保留源文件、所用资产、依赖和模拟缓存。
- 先测原尺寸最重帧，用耗时和体积估算全片。900 张 4K 的 RGB 16 位图在压缩前约 41.7 GiB。帧缓存、重试版本和工程另占空间。当前场景默认 CPU，渲染时间取决于采样、反射折射、模拟和机器配置。
- 迁移的是 V3 的镜头设计、建模与验收方法。这里采用可移植的 Cycles 流程，未附带原片专用资产和渲染实现。真人脸、复杂动物、布料、毛发、大规模流体等仍需合适的资产、绑定、模拟和审片。任何题材都能从故事开始，最终观感需要按镜头验证。
- 输出目录已存在时换新版本。缺少 GLB 导入器时检查 glTF 支持。编码器、路径或帧表出错时看 build.log、对应的 blender.log 与报告。只需要策划时可单独用 [开工说明](.agents/skills/film-realism-workflow/AI_START.md)。
