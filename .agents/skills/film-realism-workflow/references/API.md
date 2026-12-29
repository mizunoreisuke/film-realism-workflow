# 让新故事进入渲染器

S 是含 SKILL.md 的目录，P 是本片项目目录。以下命令在 S 内示意。外部调用使用绝对路径。首次输出使用新目录，续跑使用同一目录及 --resume。运行时需要 Python 3.10 或更高版本、NumPy、Blender 4.3+ 含 Cycles、FFmpeg 和 FFprobe。测试版本见仓库首页。不同 Blender 大版本的节点和动画接口有差异。

本页记录 studio.py 自由创作入口。直接给故事出片见 [V3 使用指南](V3.md)。对固定装配件使用 `a.ids.keep("hero", root, rigid=True)`，需要运动的关节用 `release={"Hinge":"开盖"}` 登记精确名称与原因。前后段匹配核对子节点、骨骼和形态键的相对姿态，常规单段默认允许表演动作。审查 continuity.json 的 issues 和 contacts。

## 谁来做什么

创作者只给故事。代理读懂叙事，填帧表、创作模型和动作，写入项目，运行并审片。脚本提供场景接口、几何、材质、摄影、连续性检查、渲染和复测。单独运行 start 会得到待编排的项目，不会自行理解剧情。

1. `python scripts/studio.py start --story-file story.txt --out P --seconds 15 --fps 60 --module nature`。按实际内容选择或省略题材，可重复 --module。首次写出 project.json、assets 和原模板。支持 --title、--first、--target plan/pilot/film/source、--audio optional/required/silent、--size 3840x2160。
2. 按 [帧表示例](../examples/dew/project.json) 填写具体分镜。总帧数为时长乘帧率、四舍五入。每镜 id 唯一，由 ASCII 字母、数字、下划线和短横线组成。in 含，out 不含。帧号和场景完全一致。运行 `python tools/film.py check P`。
3. 新建下面两种输入之一。不要将用户的原始文字作为 Python 代码执行。项目里的资产、代码和缓存需要提前审阅。-Y 关闭 Blender 文件自动执行，明确调用的脚本仍有本机执行权限。
4. `python scripts/studio.py run P --out BUILD --build-only --python-scene`。检查 BUILD/stage/continuity.json 后在新目录试拍。若为声明式工程则全程去掉 --python-scene。无需单独 build 时，run 会自动先构建。场景名、相机标记、逐镜检查、日志和输入摘要会一同保存。
5. `python scripts/studio.py run P --out TEST --python-scene --pilot 1 25 --size 640x360 --samples 16 --retries 1`。区间根据本片调整，同画幅不可放大。成片去掉 --pilot 和 --size，使用实际需要的采样，必要时加 --mix P/mix.wav。看 [验收流程](QC.md)。测试 target=pilot 必须带 --pilot。输出依赖帧率和总帧数。混音用与时间线误差不超过 1 毫秒的单轨 WAV/FLAC，封装为 AAC 双声道 48 kHz。静音片不得混入音轨。

## A　自由建模与动画

P/scene.py 接收一个对象 a。a.p 是项目字典，a.folder 是 Path，a.scene 是 bpy 当前场景，a.first、a.end 分别是首帧和最后一帧，a.fps 为有理数，a.t(0..1) 换算为实际帧。单位用米，Z 朝上。角度传弧度，特别注明的除外。构建器提供动态模糊、AgX、正方形像素和 Cycles。按项目设置采样、快门、曝光、是否使用当前构建支持的降噪器。默认 AUTO，显式 --device CPU 可固定处理器，设备和驱动要在渲染机上实际验证。

下面是单镜接口示范，假设帧表只有 S010，时长超过一帧。实际创作请按故事建立完整世界和动态关系。

~~~python
def compose(a):
    g = a.g
    table = g.box("table", (0, 0, -.026), (2, 1, .052), a.mat("oak"), .005)
    a.ids.keep("room", table, traits={"top": "oak"})
    root = g.group("keepsake", (0, 0, 0))
    g.disc("case", (0, 0, .012), .075, .024, a.mat("brass"), .003, parent=root)
    g.disc("face", (0, 0, .0245), .069, .002, a.mat("enamel"), .0004, parent=root)
    hand = g.group("pivot", (0, 0, .026), root)
    g.box("needle", (.022, 0, .001), (.073, .004, .002), a.mat("lacquer"), .0004, hand)
    g.key(hand, a.first, rotation=(0, 0, -.8))
    g.key(hand, a.end, rotation=(0, 0, .4))
    a.ids.keep("compass", root, traits={"rim": "brass"})
    a.ids.travel("compass", step=.0001)
    a.lens.rig("window", center=(0, 0, .03), radius=.36)
    a.cut("S010", (.15, -.32, .41), (0, 0, .02), preset="table", arc=9, focus=hand)
~~~

### 可用接口

| 模块 | 用法 |
|---|---|
| [材质](../scripts/materials.py) | `a.mat(stock, color="b67851", rough=.5, tint=.04, grain=.7, mm=90, wet=0, footprint=.00025, seed=1)`。仅传需调整的项。颜色为六位 sRGB 或线性三元组。mm 是大尺度变化长度，footprint 是目标表面每像素覆盖米数。贴图用 maps 字典，键为 color、roughness、normal、metallic，值为 a.local("file.png")。指定的图会打包，模型需有正确 UV。发光用 emission 和 power。 |
| [建模](../scripts/geometry.py) | `g.group(name,at,parent)`、`g.box(name,at,size,mat,edge,parent)`、`g.disc(name,at,radius,height,mat,edge,pixels=...,parent=...)`、`g.ellipsoid(name,at,radii,mat)`。at 为局部中心，size 为全长，radii 为半轴。edge 为米制倒角。 |
| 曲面 | `g.lathe(name,at,profile,mat,pixels=...)` 从底到顶旋转 (半径,高度) 点列。用内外两套轮廓给器物壁厚。`g.tube(name,points,radius,mat)` 可传逐点半径。`g.grid(name,at,size,steps,mat,fn)` 接收 fn(u,v) 返回高度或局部 xyz。另有 leaf、surface、instance。pixels 传最大投影半径，默认弦误差约 0.12 像素，倒角与轴向剖面需独立细分。 |
| 动画 | `g.key(o,frame,at=...,rotation=...,scale=...)` 按需传入，旋转为欧拉弧度。`a.lens.follow(o,[(frame,at),...],linear_move=True)` 用于匀速位移。生物、布料、毛发、海面和烟火需要专用绑定或模拟。 |
| [摄影](../scripts/optics.py) | 每镜执行 `a.cut(sid, eye, look, preset="spatial", end_eye=..., end_look=..., lens=(50,60), stop=4, focus=2, end_focus=1.5)`。未指定距离时对准 look，也可给 focus 物体。arc 环绕与 end_eye 二选一。arc、roll 用度。shift 是垂直偏移。默认软启停，easing="linear" 匀速。 |
| 灯光 | `a.lens.rig(preset,center=(0,0,0),radius=1,yaw=0,strength=1)` 按范围缩放面积灯和功率。yaw 是度。支持 window、workshop、gallery、dusk、overcast、moon、rain、forest。天光用 sky，太阳用 sun(direction, strength=..., angle=...)，direction 指向光源，angle 为角直径度数。另可单独放 panel。 |
| [连续性](../scripts/match.py) | `a.ids.keep("actor", root, traits={...}, initial="dry", final="wet")`。至少一个主角或环境锚点。用 `a.ids.travel("actor",step=.08,rotation=15,frames=(1,25))` 限制每帧米数和转角度数。为手和把手各放局部空物体，用 `a.ids.touch(left,right,1,25,distance=.001)` 检查接触。 |

镜头预设有 detail、spatial、contact、release、portrait、long、wide、interior、macro、table、vista、hand。材质预设见 [参数表](catalog.md)。数值都是起点。按制造工艺、表面方向和受光调整。

### 人物、动物和复杂资产

经授权的本地 GLB 放入 P/assets，所有图像与缓冲区嵌入文件。用 `actor=a.asset("lead.glb", name="Lead", at=(0,0,0))` 获取根节点，遍历 actor.children_recursive 找 ARMATURE 和网格。导入后核对单位、轴向、骨骼、动作片段及起止，按表演目标编辑姿势和表情。限制脚滑和接触点，检查骨骼权重。导入不会自动产生演技、布料或口型。外部贴图需用可迁移的相对路径或嵌入。没有角色资产时先评估能否为本片从头制作。无法满足要求时明确缺少什么以及当前验证到哪一步。

### 续拍

同一时间线只建一次主角并复用，避免逐镜重生。在独立的下段 run 命令加 --previous PREV/stage/continuity.json。主体 id、物件名、层级和构建顺序要稳定。相邻段的初末状态、位置、朝向和缩放应接上，容差通过 keep 的 tolerance 调整。合理换装用 change="剧情中的原因"，合理跳时用 jump="原因"，离场用 a.ids.leave("id","原因")。不要为了通过测试虚构原因。重算同一段时用它的上游段，不能把这次重算直接当续集。

## B　声明式场景

见 [完整 JSON](../examples/still/world.json)。light、materials、objects、cameras 必填。exposure、sun、travel、contacts 可选。每物体 id 唯一，kind 可为 group、box、ellipsoid、tube、leaf、disc、lathe、glb。params 接对应函数去掉 name、mat、parent 后的关键字。parent、mat、rotation、keys、identity 在物体顶层。先定义父级。glb 用顶层 file，贴图路径与 file 都相对 P/assets。keys 各项按 g.key 的关键字填写。identity 是 keep 的可选参数字典，至少给一个物体设置。cameras 各项按 a.cut 关键字填写，focus 可填物体 id。contacts 的 left 和 right 也使用物体 id。

## 现场声与动作声

优先使用与场景一致的已授权录音和适用的声音工具。没有现成素材时，可为短片编排简单的合成效果，见 [雨后电车事件表](../examples/tram/foley.json) 和 [水滴事件表](../examples/dew/foley.json)。本地合成器处理气流 air、雨声 rain、低频滚动 roll、布料 cloth、触碰 tap、水花 splash 和单滴 drop。按事件起帧定位。seconds 为秒数，默认延续至片尾。pan 从 -1 到 1，peak_db 范围 -80 到 0。seed 用于复现。事件不得越界。

仅当项目允许声音、没有显式 --mix、项目目录下有 foley.json 并且输出正式成片时才自动生成 stage/effects.wav。最多处理 180 秒。复核与环境的匹配、声像、起落和音量后再采用。可独立运行 `python scripts/foley.py P --out test.wav`。这些声音为原始合成效果，不具备对白、音乐、拟真生物或真实现场录音能力。更精细的声场用正式混音替换。

## C　接手已有工程

用副本工作，确认帧率、标记、外链、模拟缓存和焦点。已有可信动画可走 `python tools/film_studio.py --project P --blend P/scene.blend --out NEW`，多场景用 --scene 指定名字。此低层入口执行渲染、编码和规格检查，跳过自动建模与身份注册。要使用完整检查，转成可重建的 compose(a)，或另行核验身份和画面。核对源片时优先读取实际工程和逐帧画面。

## 可复现交接

stage 中包含 scene.blend、输入摘要、project.json、构建入口和连续性报告。另将 P/assets、额外 Python 模块、模拟依赖、合法可交付的声音及来源清单加入交接包。保留选版的 decision、qc、visual、参数、实际帧号和样片。不要假定 stage 已自动拷贝全部原始资产和缓存。
