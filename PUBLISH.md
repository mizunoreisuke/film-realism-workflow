# 发布与复用

## 上传自己的 GitHub

1. 将发布包完整解压。进入能看到 README.md、AGENTS.md、shoot.py 的 film-realism-workflow 目录。开启隐藏文件显示，核实 `.agents/skills/film-realism-workflow/SKILL.md` 和 `.github/workflows/check.yml` 存在。仓库根目录直接放这些内容。只上传 ZIP 时，客户端无法在仓库里直接读取制作入口。
2. 首次发布用全新的本地目录和空仓库，避免和已有项目或历史文件混合。检查 [展示素材](showcase/README.md)、所有源文件和授权。原版资料没有在本包中自动授予开源许可。发布者应根据实际权利补充 LICENSE、署名和示例资产使用说明，确定是否允许复制、修改和商用。单独的故事、商标、角色或第三方模型也要核实可用范围。
3. 本地运行 `python check.py --doctor`。如有本地 Git 客户端，可按下方方式核对待发布的文件。也可以用 GitHub Desktop 导入此文件夹。为防隐藏文件漏传，发布后在仓库文件树里直接打开制作入口，确认能看到正文和 agents/openai.yaml。

~~~sh
git init -b main
git add .agents .github .gitignore .gitattributes AGENTS.md README.md PUBLISH.md requirements.txt check.py shoot.py showcase
git status --short
git ls-files .agents/skills/film-realism-workflow/SKILL.md .agents/skills/film-realism-workflow/blender/Optics.blend showcase/snow-pilot.mp4
~~~

确认上面三项都已跟踪。根据自己选定的许可单独添加授权文件。将以下占位 URL 换成自己的空仓库地址再执行。

~~~sh
git commit -m "Release film-realism-workflow 2.0.0-beta.1"
git remote add origin https://github.com/OWNER/REPO.git
git push -u origin main
~~~

若已有仓库，保留原来的分支和远端，先比较差异。不要强制覆盖。CI 执行基础检查，不调用模型、不做云渲染。FFmpeg 或 Node 不可用时，对应可选测试会显示跳过。使用运行器要留意账户配额。发布包的 SHA256SUMS 用于解压后离线校验，Linux 可执行 `sha256sum -c SHA256SUMS`。它对应此版下载快照，修改后无需将旧清单提交到仓库。

## 让别人复用

- 保留整个仓库，直接在支持本地技能的代理中打开。使用已配置的 Codex CLI 时，运行 `python shoot.py` 后输入故事。先在本机安装工具与渲染依赖。
- 嵌入其他项目时，复制 `.agents/skills/film-realism-workflow/` 整个目录到新项目相同位置。用户级安装可将这一个目录放入 `~/.agents/skills/`，避免同时保留同名的两个版本。只拷贝 SKILL.md 会丢失程序、预设和示例。可选启动器 shoot.py 假设其旁边有项目级 .agents 目录。
- 对话中可输入 `$film-realism-workflow` 加故事。若目标支持读取项目和执行命令，但没有自动发现本工作流，明确要求其读取项目内对应的 SKILL.md。若只能聊天，使用原开工说明制作文字方案，实际出片需要渲染环境。

## 维护时

在根目录运行 `python check.py`。修改离线说明后执行 `python .agents/skills/film-realism-workflow/tools/build_brief.py`。验证 34 种材质、带骨骼 GLB 导出与导入可运行以下命令，输出目录须是新路径。

~~~sh
blender -b --factory-startup -Y --python-exit-code 1 -P .agents/skills/film-realism-workflow/tests/blender_assets.py -- projects/asset-check-01
~~~

真实用户项目应保留在受控目录。projects 默认为 Git 忽略路径。上传前核对未跟踪与已暂存文件，特别是故事、人物参考、缓存、环境变量、模型和音频。
