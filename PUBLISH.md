# 发布 v3.0.0-beta.1

## 更新原仓库

1. 完整解压。进入直接包含 README.md、shoot.py 和 Start.cmd 的目录。开启隐藏文件显示，确认 .agents 和 .github 都在。Linux 可在首次运行前执行 `sha256sum -c SHA256SUMS`。摘要对应当前发布包，换行转换或修改代码后应重新生成。
2. 已有仓库先保存自己的改动，基于当前主分支新建升级分支。将解压目录里的内容合并到仓库根目录，包含隐藏文件。对照现有改动，不要把整个外层目录再嵌套一遍。仅上传 ZIP 供下载时，助手无法直接从文件树发现入口。若网页上传忽略隐藏文件或限制数量，用 GitHub Desktop 或本地 Git。
3. 在项目根运行 `python setup_studio.py --install-tools` 和 `python check.py --doctor`。离线已有环境可用 `python setup_studio.py --system`。建议先跑一次 [快速试拍](README.md#快速安装)，再按 [验证记录](.agents/skills/film-realism-workflow/docs/VALIDATION.md) 做双版本测试。
4. 在本地已有仓库中核对发布范围。全新项目先初始化并设置自己的远端。确认自己的上传权限、示例授权和所需许可。此包沿用原有权利信息，没有擅自新增开源授权。

~~~sh
git add .agents .github .gitignore .gitattributes AGENTS.md README.md PUBLISH.md requirements.txt check.py shoot.py console.py setup_studio.py runtime_paths.py Start.cmd Start.command showcase SHA256SUMS
git update-index --chmod=+x Start.command
git status --short
git diff --cached --stat
git ls-files .agents/skills/film-realism-workflow/SKILL.md .agents/skills/film-realism-workflow/blender/Optics.blend .github/workflows/check.yml showcase/aperture-test.mp4
~~~

最后一条应列出四个路径。检查暂存区无用户故事、项目、模型库、缓存、密钥、临时日志及虚拟环境。SHA256SUMS 仅对应发布快照，可随 Release 附件保留。确认后在自己的分支提交，再推送和发起合并请求。

~~~sh
git commit -m "Release Film Realism Workflow 3.0.0-beta.1"
git push -u origin HEAD
~~~

发布后检查仓库根页、.agents/skills/film-realism-workflow/SKILL.md、agents/openai.yaml 与 .github/workflows/check.yml，再创建版本标签和发行页。自动检查会下载 Blender，运行离线测试和短片渲染，消耗运行器时间。无需模型或 API 密钥。

## 给使用者

保留完整目录即可运行桌面启动器。仅复用代理功能时，将整个 `.agents/skills/film-realism-workflow` 复制到目标项目同一位置，避免同名多版本。对话中写 `$film-realism-workflow` 加故事。若助手无法自动发现，告诉它读取该目录下的 SKILL.md。需要实际出片时，请提供能运行 Blender 和 FFmpeg 的环境。若只想获得文字策划，可单独使用 [AI_START.md](.agents/skills/film-realism-workflow/AI_START.md)。

## 维护者

修改离线开工说明或题材卡后，先运行 `python .agents/skills/film-realism-workflow/tools/build_brief.py`，再执行测试。每个自动化集成测试使用一个新工程目录。已有的旧版场景继续走 [原工程接口](.agents/skills/film-realism-workflow/references/API.md)。已渲染项目保留原环境，不在版本切换后混用帧缓存。
