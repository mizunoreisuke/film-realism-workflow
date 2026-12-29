# 工具使用与复现

完整项目从 [制作接口](../references/API.md) 进入。以下是保留的单项工具和测试台。低层命令与正式成片的默认编码设置各自独立。

[首页](../README.md) · [工作流](WORKFLOW.md) · [验收](QC.md)

**只想把流程发给 AI**　使用 [AI 入口](../AI_START.md)，或下载 [离线填写页](../BRIEF.html) 后在浏览器打开。下面的命令都可跳过。填写页的复制按钮受浏览器权限影响时，直接保存 Markdown。填写页不保存草稿。

## 可选的圆弧分段估算

用 Python 标准库运行 python tools/curve_budget.py 450 --current 72 --multiple 8 可估算半径为 450 像素的整圆。参数、局限与逐帧检查方法见[特写曲面](GEOMETRY.md)。该工具不会读取或修改工程文件。

## 1　准备

命令从解压后的仓库根目录运行。示例输出放在仓库外一层。Windows 可将 `python` 替换为本机的 `py -3`，可执行文件不在 PATH 时使用其实际位置。路径含空格时加引号。中文终端编码异常可改用 `python -X utf8`。先用自己的空目录测试。

| 用途 | 所需组件 | 本版验证环境 |
|---|---|---|
| 建项目、组装制作单、查帧表与序列 | Python 3.10+ 标准库 | Python 3.12 |
| 媒体流检查 | ffprobe | FFmpeg 7.1.6 同套工具 |
| 完整解码 / PNG 静音审片 | FFmpeg，编码需 libx264 | FFmpeg 7.1.6 |
| 三维测试工程与辅助出帧 | Blender 及其内置 Python | Blender 4.3.2、Cycles CPU |
| 测试填写页数据逻辑 | Node.js，可选 | Node.js 24 |

对不同软件版本先做单帧测试。只在已核验的本地素材与可信代码上运行命令。未知工程先单独检查依赖和脚本。以下 Blender 命令用后台进程，关闭工程脚本自动执行。显式指定的 Python 文件仍然会执行。

## 2　不渲染也能使用的功能

```sh
python tools/film.py --help
python tools/film.py check examples/service
python tools/film.py packet examples/service ../my-pilot.md --notes examples/service/NOTES.md
```

第三条命令会把实际分镜、补充资料、核心工作流、指定题材合成一个可直接上传给 AI 的 Markdown。只添加你明确选择的附记。工程、图片、音频和视频需要另外提供。

新建私有项目，示例为 15 秒 4K60 故事。

```sh
python tools/film.py init ../my-film --title "下一班" --story "维修机放回接头，舱门外亮起一盏灯。" --seconds 15 --fps 60 --size 3840x2160 --module industrial --module scifi --target source --audio required
python tools/film.py check ../my-film --sec-per-frame 20 --mib-per-frame 38
```

初始化会创建单镜草案和八份制作模板，拒绝覆盖已有目录。根据实际叙事细分 `project.json`，参考 [示例](../examples/service/project.json)。第二条中的 20 秒和 38 MiB 均为演算示例，换成实测值。估算不包括烘焙、后期、备份和返工。

| 字段 | 规则 |
|---|---|
| schema / title / story | 数字 1，项目名，一句话故事 |
| target | plan 文字，pilot 样片，film 成片，source 成片与工程 |
| audio | required 需要音轨，optional 可有可无，silent 无音轨。它不判断音轨内容是否可听 |
| size / fps | 编码像素如 3840x2160，24、60 或 "24000/1001" 等准确帧率 |
| first / frames | 第一帧编号从 0 或任意非负整数开始，frames 是正整数总帧数。初始化按最近整帧取值 |
| modules | 从 [模块表](../modules/README.md) 选代号，可留空数组 |
| shots | 按播放顺序列 id、in、out、action、camera、end、test。镜号可用英文字母、数字、下划线和短横线 |
| in / out | 总帧号，含 in 不含 out。总帧段无空洞无重叠，实拍余量、溶解重叠和变速另列 |

填写连续性和交接，再打包。不要传入无关的私人说明。

```sh
python tools/film.py packet ../my-film ../my-film/brief-v01.md --notes ../my-film/SERIES.md --notes ../my-film/HANDOFF.md
```

## 3　先看测试工程

[Optics.blend](../blender/Optics.blend) 是独立的光学测试台。自带模型、材质、机位、灯组、关键帧和 1–96 的时间线。它可以直接打开，或用生成器重新建立。查看 F18、F34、F56、F96 的镜片反光、涂层亮度、橡胶和支座。按需要从副本中取材质或灯光，匹配实际尺寸重新测试。它不包含任何系列角色。

```sh
blender -b -Y blender/Optics.blend --python-exit-code 1 -P blender/run.py
```

输出 `SCENE_AUDIT`，包括场景、引擎、相机、帧范围、帧率、渲染尺寸、部分外部依赖、是否有活动剪辑条带和文件输出节点。它只检查常规图像、视频贴图和链接库，未覆盖序列、UDIM、声音、字体、插件、模拟缓存和所有自定义依赖。需人工检查外部渲染与合成入口。

重建仅在独立工厂启动的后台进程中执行，指定新的输出文件。

```sh
blender -b --factory-startup -Y --python-exit-code 1 -P blender/build_lab.py -- ../MyOptics.blend
```

## 4　低成本跑通 96 帧

以下命令会新建一个专用的 320×180 测试项目，渲染 4 秒静音小样。两次采样仅用于验证流程，画面噪点正常。请预留时间并检查磁盘。每次重试换新目录。

```sh
python tools/film.py init ../optics-test --title "光学测试" --story "镜片转动并停稳" --seconds 4 --fps 24 --size 320x180 --module industrial --audio silent --target pilot
blender -b -Y blender/Optics.blend --python-exit-code 1 -P blender/run.py -- --project ../optics-test --start 1 --stop 97 --samples 2 --out ../optics-test/png
python tools/film.py frames ../optics-test ../optics-test/png
python tools/film.py review ../optics-test ../optics-test/png ../optics-test/review.mp4
python tools/film.py probe ../optics-test ../optics-test/review.mp4 --decode
```

**预期**　96 张 `frame_000001.png` 到 `frame_000096.png`，一份 job.json 和一段 24 fps、320×180、无音轨的 4 秒视频。技术检查通过后仍要观看内容。

单独出一帧多层 EXR。使用上一步的低分辨率项目，取 F23。单帧测试无法通过要求 96 帧齐全的完整序列检查，这是预期行为。

```sh
blender -b -Y blender/Optics.blend --python-exit-code 1 -P blender/run.py -- --project ../optics-test --start 23 --stop 24 --samples 2 --exr --out ../optics-test/exr-sample
ffmpeg -v error -layer ViewLayer.Combined -i ../optics-test/exr-sample/frame_000023.exr -f null -
```

第二条仅解码该场景的 Combined 层。其他工程需更换实际层名。完整 EXR 序列按项目帧表检查时使用 `python tools/film.py frames ../my-film ../my-film/exr --ext exr`。

## 5　换成自己的三维镜头

先复制工程，确认可独立复现。三维出帧脚本专用于已有相机的场景，保留原有材质、光照、引擎和时间设置。脚本不会自动把文字生成为模型或影片。实际工程时间线与 JSON 必须已对齐，脚本按同一编号取帧。多场景指定 `--scene`。项目不允许自动重定时或改变宽高比。输出分辨率会在内存中按项目设置，几何细节仍取决于源资产。渲染会消耗实际算力与存储。

```sh
blender -b -Y blender/Optics.blend --python-exit-code 1 -P blender/run.py -- --scene Optics --project blender/lab.json --start 23 --stop 24 --samples 32 --out ../optics-1080-test
```

- 每次指定新目录，写入 `job.json`。磁盘上的源工程不另存。正常退出时会打印 DONE 和本批帧数。中断后保留已写帧，补帧到新目录。核对渲染参数一致后，将有效帧汇总到一个版本文件夹。
- 交接时记录 `--stop` 为不含的出帧号。Blender 的 timeline end 是最后一张可见帧，故 F1 到 F96 对应 `--start 1 --stop 97`。
- 有代理条带、合成 File Output 节点、渲染区域裁剪或多视图时，脚本会提示改走项目专用流程。动态模拟先单独预热、烘焙和验证。需要自动执行驱动的工程先在可信环境检查。保留原工程的外部合成与色彩路径。
- 默认 PNG 为 sRGB 显示设备、8 位 RGB、无透明背景的审片路径。`--exr` 选多层、ZIP、16 位设置，并为可用图层请求额外通道。使用相机运动模糊、不同引擎或合成节点时，核实实际通道、有效数据与精度。需要高精度深度和 ID 的项目单独检查。
- 对白、混声、字幕和最终调色在原剪辑或合成系统中完成。`review` 只处理已经正确显示转换的 sRGB PNG，输出静音 H.264、8 位 4:2:0，显式标记 BT.709 原色与矩阵、sRGB 传递和有限范围。不要用它替代高位深母版或直接处理线性 EXR。

## 6　核对交付文件

```sh
python tools/film.py probe ../my-film ../my-film/master.mov --decode
```

- `check` 仅验证帧表结构与合计。`frames` 读取单一目录的一种扩展名。PNG 检文件头、宽高和结尾。常规单部件扫描线 EXR 检数据区尺寸，ZIP 另检查偏移和末块边界。完整内容仍需解码。不同编号的画面重复、运动闪烁与坏像素不能靠命名识别。
- `probe` 读取本地成片单一主视频流，比较编码尺寸、平均帧率、解码帧数、音轨要求与可用的时长信息。`--decode` 再解码音视频，建议最终交付时使用。`--silent-review` 只用于审核有声项目的无声审片。不同审片尺寸需提供独立审片清单。
- 工具返回非零时查看首个异常。即使返回零，也要查看 warnings、实际色彩和像素格式，人工判断时间戳间隔、音画偏移、内容与声场。可变帧率素材先核对时间基，再按制作方案处理。
- 修改入口或模块后从仓库根运行以下命令。缺少 FFmpeg 或 Node 时，对应测试可能被跳过。

```sh
python tools/build_brief.py
python -m unittest discover -s tests -v
```
