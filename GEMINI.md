# AIVideo · Gemini 任务入口

开始任务时，先读取 `.github/copilot-instructions.md`，将其作为项目总规范。按任务读取对应技能和项目资料，不必加载全部技能。

## 技能入口

- 大纲 `.github/skills/write-outline/SKILL.md`
- 章节表 `.github/skills/write-chapters/SKILL.md`
- 单章故事 `.github/skills/write-story/SKILL.md`
- H3 分镜 `.github/skills/h3-storyboard/SKILL.md`
- 大纲、章节和故事审核 `.github/skills/review-script/SKILL.md`
- 审核视角和检查要求 `.github/agents/reviewer.agent.md`

以上路径均相对仓库根目录。提示词模板位于 `prompts-template/`。编写分镜时按技能查阅 `workflows/README.md`，信息不足时查阅指南中列出的本机插件源码。

## 桌面任务模式适配

- 总规范和技能中的 Copilot 指执行本地任务的助手。在本入口下，由 Gemini 承担该角色。按总规范区分线上 AI 准备提示词与用户明确要求的直接创作、审核。
- 按任务权限读取和写入本地文件。遵守总规范中的素材读取范围、版本保留、用户确认和进度记录规则。只查看已获准的尾帧图片，其他媒体按总规范处理。
- 审核时读取 reviewer 文件并使用其中适用于稿件类型的标准。若当前环境支持独立评审智能体，交其评审；若不支持，明确说明限制，可准备供独立会话使用的评审材料。自行复查时不得称为独立智能体评审。
- 按总规范执行最多三轮的审核修改。未解决项交用户决定。分镜评审和视频通过前直接修订当前稿；用户确认视频通过后的返工修改才另存分镜版本。
- 不覆盖已通过视频对应的分镜和追加式记录。按总规范在分镜中记录生成设置，视频通过或返工后将实际参数和路径写入对应记录。

如桌面任务未自动读取本文件，请先在任务中要求 Gemini 读取仓库根目录的 `GEMINI.md`，再执行具体任务。
