[![MR-04 余晖 · 原版视觉参照](showcase/cover.jpg)](showcase/afterglow-720p.mp4)

# Film Realism Workflow · 测试版　/　v3.0.0-beta.1

**写下故事，在本机生成一段带镜头、动作和声音的三维短片。** 支持在浏览器里试拍、暂停、续渲和下载母版。也可在能执行命令、查看画面的 AI 助手中直接发送故事。

[上手](#快速安装)　·　[新版试片](#先看新版实拍)　·　[代理入口](.agents/skills/film-realism-workflow/SKILL.md)　·　[测试记录](.agents/skills/film-realism-workflow/docs/VALIDATION.md)　·　[发布说明](PUBLISH.md)

封面来自原作 [《余晖》15 秒展示片](showcase/afterglow-720p.mp4)。下方的相机、望远镜和帆船是这一版实际运行得到的样片。V3 样片用于对照镜头语言、表面质感与连续性。不同题材还需要相应的模型、表演和灯光。

## 快速安装

**获取测试版**　使用 GitHub 的 Code → Download ZIP 下载当前分支，或用 Git 克隆仓库。升级前请备份自己的工程。建议先试拍，再制作 4K 成片。遇到问题可在 [Issues](https://github.com/mizunoreisuke/film-realism-workflow/issues) 提交复现步骤和去除隐私信息的日志。

下载并**完整解压**，保留隐藏的 `.agents` 和 `.github`。先安装 Python 3.10 或更新版本，确保命令行可用。推荐 Python 3.12。

| 系统 | 第一次启动 |
|---|---|
| Windows | 双击 [Start.cmd](Start.cmd)，缺少 FFmpeg 时会尝试调用 WinGet |
| macOS | 在终端进入解压目录，执行 `sh Start.command`。缺少工具时使用 Homebrew |
| Linux | 进入解压目录，执行 `sh Start.command`。需有 venv，Debian 系缺 FFmpeg 时会尝试 apt-get |

启动脚本会创建本地 Python 环境、安装 NumPy、检查 Blender 和编码器，在缺少工具时尝试下载安装。Windows 和 Linux 支持的平台会校验 Blender 5.0.1 官方包摘要。外部安装可能需要联网、系统权限和数 GB 空间。已有完整环境可直接用 `python setup_studio.py --system --open`。后续使用 `python console.py` 打开本机页面。若系统命令为 python3，请相应替换。

![控制台真实运行截图](showcase/studio.jpg)

1. 输入「清晨的湖面上，一艘帆船缓缓驶过灯塔。」点 **开始试拍**。默认 3 秒、640×360、12 fps。可在「导演、审片和渲染设备」选择模型与设备。
2. 看主体、动作和光影。满意后选择时长，点 **按此分镜制作 4K**，保留本次分镜与资产，另开工程，采用本地检测。也可以从输入页直接选择 4K 成片。
3. 成片默认 15 秒、3840×2160、60p，共 900 帧。需要大量渲染时间与存储，先用代表帧估时。暂停在帧末生效。再次打开页面可选择历史工程继续。完成后可直接下载 MP4。

**本地范围**　内置中英文规则，可组合 23 类主体与 8 类环境。常见主体包括相机、提灯、灯塔、木屋、松树、雪人、帆船、花瓶、茶杯、樱桃、陀螺、怀表、玻璃瓶、木箱、球、行星、卫星、风车、鸟、行人、电车、盆栽和机器人。本地程序会显示命中的词。未识别任何主体会停止，部分命中可能遗漏其他情节。

**题材扩展**　复杂故事交给能读写和执行本项目的代理，按故事设计零件、镜头与动作，也能导入授权模型。支持指定模型生成分镜和看图复审。高精度人物、动物表演、复杂布料和流体需要有针对性的资产、绑定或模拟。浏览器默认使用本地规则，选择外部模型后才向相应服务发送故事或审片图，并可能产生费用。

## 先看新版实拍

[![试拍三个镜头，依次为环境、光圈特写、回到全景](showcase/aperture-shots.jpg)](showcase/aperture-test.mp4)

| 输入与阶段 | 可下载证据 |
|---|---|
| 午后的工作台上，一台奶油白相机的光圈缓缓打开。 | [2 秒带声预演](showcase/aperture-test.mp4) · [光圈细节原图](showcase/aperture-detail.png) · [4K60 三帧编码测试](showcase/uhd-3frames.mp4) |
| 清晨的湖面上，一艘帆船缓缓驶过灯塔。 | [单镜头试拍](showcase/passage-test.mp4) · [位置对照](showcase/passage.jpg) |
| 工作台上的黄铜望远镜慢慢抬起，指向高窗。 | [77 项零件分镜](.agents/skills/film-realism-workflow/examples/telescope.json) · [转轴动画](showcase/telescope.mp4) |
| 灯塔逆光，刻意压低曝光后由代理看图纠正 | [原测试图](showcase/lighthouse-before.jpg) · [复拍](showcase/lighthouse-after.jpg) · [审片意见与技术记录](showcase/validation.json) |

[![望远镜沿横轴抬起](showcase/telescope.jpg)](showcase/telescope.mp4)

## 在 AI 助手中复用

把完整项目交给能访问文件、运行 Python 与 Blender 的助手，打开项目后发送下面这句话。只提供网页链接时，先确认助手能取得完整文件并运行渲染器。

> 使用 $film-realism-workflow 拍摄这个故事。雨后的旧车站，一辆红色电车缓缓驶过。先给我看试拍。

如已安装并登录 Codex CLI，可用 `python shoot.py --agent` 进入自由制作。只需整理故事和生成开工指令可用 `--prepare-only`。原有的手工场景、题材卡、测试台和离线制作单保留。

## 命令行

~~~sh
python setup_studio.py --install-tools
python check.py --doctor
python shoot.py "午后的工作台上，一台奶油白相机的光圈缓缓打开。" --profile preview --out projects/camera01
python shoot.py --file story.txt --plan-only --out projects/film01
python shoot.py --out projects/film01 --resume
~~~

最后两行使用自己保存的 UTF-8 故事，恢复后将按默认正式规格拍摄。先查看 `original/direction.json`，需要修改时使用一份副本与新的 --out。给模型导演、审片、GPU 和资产库设置参数，参见 [完整用法](.agents/skills/film-realism-workflow/references/V3.md)。

| 模式 | 运行方式 |
|---|---|
| 纯本地 | `python shoot.py --profile preview`，按提示输入故事，省略 --profile 时为正式渲染 |
| 可选模型 | `--director codex --vision codex` 或 `--director api --vision api`。分镜与图像审片可分开选择 |
| 由当前 AI 看图 | `--vision agent`，按 [审片流程](.agents/skills/film-realism-workflow/references/V3.md) 读取联系表、给出修改，并对照两版续跑 |
| 已有工程 | [scene.py 与 world.json](.agents/skills/film-realism-workflow/references/API.md) 继续通过 studio.py 构建和渲染 |

每部片有独立工程。先读 `result.json`，它标明母版、H.264 预览、分镜选择和待复核问题。主片使用 HEVC Main 10 和 SDR Rec.709，声音默认为环境声与简单拟音，可用 --silent。可编辑场景在 `final/stage/scene.blend`。保留工程和所用资产以便修改。编码完成后仍要看原片、接触点和动作节奏。

## 升级内容

| 问题 | v3.0.0-beta.1 的处理 |
|---|---|
| 故事入口依赖人工补脚本 | [故事解析和分镜](.agents/skills/film-realism-workflow/scripts/storyboard.py) 输出角色、时间线、场景与声音。代理可扩展结构化零件 |
| 缺少模型、绑定和交互 | [几何与装配](.agents/skills/film-realism-workflow/scripts/craft.py)、[资产登记](.agents/skills/film-realism-workflow/scripts/assets.py)、[运动与骨骼](.agents/skills/film-realism-workflow/scripts/motion.py) |
| 返修只改曝光和采样 | [图像审片与选版](.agents/skills/film-realism-workflow/scripts/director.py) 可调整灯位、对焦、构图、粗糙度与位置，拒绝新增警告的版本 |
| 只看根对象，部件会错位 | [连续性检查](.agents/skills/film-realism-workflow/scripts/match.py) 比较子对象相对姿态、材质、UV、骨骼和形态键 |
| 安装、版本与恢复 | 环境检查区分本地、Codex 和模型配置。Blender 4/5 动画兼容，支持设备探测、逐帧校验、浏览器控制与恢复 |


## 五个制作模块

| 模块 | 做了什么 | 怎样判断需要返修 |
|---|---|---|
| [写实材质](.agents/skills/film-realism-workflow/references/catalog.md) | 34 种起始参数。按物理尺度控制大范围色差、粗糙度、清漆、透射、散射和局部微粒，可接入本地 PBR 贴图 | 受光像塑料、细纹粘不住表面、过度锐化、虫状杂纹 |
| [摄影与灯光](.agents/skills/film-realism-workflow/scripts/optics.py) | 12 种镜头预设、8 组灯光，支持物距对焦、弧移、变焦、日光角度和实际发光面积 | 焦点错位、近远层贴在一起、投影断阶、所有光源都一样软 |
| [参数化建模](.agents/skills/film-realism-workflow/scripts/geometry.py) | 按投影误差处理轮廓，支持厚壁旋转体、圆角、管线、曲面、实例、叶片及带骨骼 GLB | 轮廓折线、薄片感、反光断裂、支点悬空 |
| [连续性](.agents/skills/film-realism-workflow/scripts/match.py) | 用同一份场景切镜，注册主角和环境，核对身份摘要、位置、方向、状态、接触点和每帧移动 | 同一物体变色、手离开把手、速度跳变、上段末态没有接上 |
| [验收与复测](.agents/skills/film-realism-workflow/references/QC.md) | 完整解码、逐镜检查亮度、闪帧、停帧、颗粒和原尺寸区域。有限调整曝光、提高采样并比较两版 | 数值只提供线索。几何、表演和叙事仍由代理看图修改，保留返修记录 |

保留原版 [16 步制作流程](.agents/skills/film-realism-workflow/docs/WORKFLOW.md)、[12 张题材卡](.agents/skills/film-realism-workflow/modules/README.md)、[离线制作单](.agents/skills/film-realism-workflow/BRIEF.html)、[特写曲面检查](.agents/skills/film-realism-workflow/docs/GEOMETRY.md) 和 [光学测试台](.agents/skills/film-realism-workflow/blender/Optics.blend)。题材卡是辅助检查项。历史、人物、自然、产品、交通、建筑、科幻等故事都可以另写场景。

## 示例工程

| [叶尖的露珠](.agents/skills/film-realism-workflow/examples/dew/scene.py) | [雨后的电车](.agents/skills/film-realism-workflow/examples/tram/scene.py) | [窗下的青瓷](.agents/skills/film-realism-workflow/examples/still/world.json) |
|---|---|---|
| ![林间的水珠](showcase/dew.jpg) | ![电车驶过](showcase/tram.jpg) | ![窗影移过红果](showcase/still.jpg) |
| 微距、接触、释放 | 动势、遮挡、场景揭示 | 厚壁、釉面、投影 |

以上是仓库示例实际渲染的 640 × 360 测试帧，保留采样颗粒。另有 [两镜雪夜预演](showcase/snow-pilot.mp4) 和 [实测范围与更多画面](showcase/README.md)。

[制作入口](.agents/skills/film-realism-workflow/SKILL.md) · [原工作流](.agents/skills/film-realism-workflow/README.md) · [执行接口](.agents/skills/film-realism-workflow/references/API.md) · [验片](.agents/skills/film-realism-workflow/references/QC.md) · [发布与复用](PUBLISH.md)

