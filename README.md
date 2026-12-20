# AIVideo

使用 VS Code、Copilot 和 ComfyUI-MiniMaxH3-Easy 管理短视频项目资料、编写 H3 分镜并记录生成结果。项目通用规则以 [`.github/copilot-instructions.md`](.github/copilot-instructions.md) 为准；分镜专用模板和参数见 [`.github/skills/h3-storyboard/SKILL.md`](.github/skills/h3-storyboard/SKILL.md)。

## 分工

- **线上 AI**：根据项目资料生成并审核大纲、章节和故事。
- **Copilot**：调用对应技能准备交给线上 AI 的生成与初始审核提示词、归档结果；默认编写分镜并交给 reviewer 子智能体评审、按反馈修改，同时更新项目进度和视频记录。
- **用户**：确认故事和生成视频等关键阶段；已通过视频对应版本不覆盖。

## 开始使用

1. 在 VS Code 中打开本仓库，查看 `.github/copilot-instructions.md`，并按任务查阅相应技能文件。
2. 确定主题、目标时长及是否包含转场；建立 `topics/<日期-主题>/` 项目资料目录。
3. 创建、完善或修改大纲、章节、故事，或审核这些内容时，Copilot 调用 `.github/skills/write-outline/SKILL.md`、`.github/skills/write-chapters/SKILL.md`、`.github/skills/write-story/SKILL.md` 或 `.github/skills/review-script/SKILL.md` 中的对应技能。默认由线上 AI 撰写并审核，Copilot 按最新 `prompts-template/` 准备提示词；用户明确指定 Copilot 时，才由 Copilot 直接撰写或审核。
4. 将线上 AI 的结果保存至对应项目文件。线上 AI 审核时，Copilot 只提供一次初始审核提示词，后续由用户在同一对话中继续；指定 Copilot 审核时，直接调用 reviewer 智能体评审并根据意见修改、复审，最多 3 轮。
5. 确认故事、人物设定和所需素材后，由 Copilot 一次编写一个分镜，写完直接交给 reviewer 子智能体评审；根据返回意见修改并复审，最多 3 轮，审核通过后分镜状态为“等待视频生成和用户确认”；视频通过后标记“分镜已确认”，无需单独维护视频状态。用户反馈视频有问题时进入返工，提示词不变且需提取视频信息时再索取路径。生成前用户可提出修改意见。
6. 用户生成视频后，确认是否通过；通过后记录实际参数和视频路径，再继续下一镜。

## 路径约定

- **仓库根目录基准**：`.github/`、`prompts-template/`、`tools/`、`workflows/`、`assets/` 和 `videos/<日期-主题>/`。
- **项目资料基准**：`topics/<日期-主题>/` 下的 `progress.md`、`bible.md`、`outline/`、`chapters/`、`prompts/` 和 `chXX/`。
- 素材集中保存在仓库根目录 `assets/`，按类别建索引；尾帧保存在 `assets/frames/<日期-主题>/`。项目目录树和索引规则见 [项目规范](.github/copilot-instructions.md#项目目录状态与版本)。
- 各镜头使用 `shot-YY` 编号。初稿 `shot-YY.md` 的版本标识为 `v1`；评审及视频通过前直接修订当前稿；用户确认视频通过后返工修改时另存为新的 `shot-YY-vN.md`。视频通过后只保留对应分镜版本，删除同一镜头其他分镜文件。
- `progress.md` 是项目进度的唯一状态来源；`approved.md` 和 `rework.md` 采用追加记录。

## 常用工作流

工作流 JSON 位于仓库根目录 `workflows/`。各工作流特点和参数限制见[工作流指南](workflows/README.md)。根据任务目标选择并核对实际节点输入，不要只按文件名推断：

1. `1.MiniMax_H3_Easy.json`：普通生成。
2. `2.MiniMax_H3_Easy_Selected_Video_Refine.json`：修订指定视频。
3. `3.MiniMax_H3_Easy_Context_Segments.json`：上下文分段生成。
4. `4.MiniMax_H3_Easy_Context_Segments_Refine.json`：修订上下文分段视频。
5. `5.MiniMax_H3_Easy_Context_Segments_Control.json`：在分段组中续接并保留已有前段。

## 项目工具

- `python tools/h3log.py -shot shot-YY -o <记录文件> "<视频路径>"`：提取 ComfyUI 生成参数及可读取的视频模式、分辨率和时长。
- `python tools/extract_last_frame.py -chapter chXX -shot shot-YY-vN "<已通过视频路径>" -o assets/frames/<日期-主题>/chXX-shot-YY-vN.png`：从用户确认通过的视频提取尾帧。
- `python tools/concat_approved_videos.py topics/<日期-主题>/chXX/approved.md`：按镜头顺序拼接每镜头最新的已通过版本；在每个接缝前后各 1.5 秒范围内，用缩小后的 RGB 平均绝对差寻找最相似帧对，并裁到该接点。保留源帧顺序、不合成过渡帧，输出至 `final-videos/<日期-主题>/<日期-主题>-final.mp4`；不会覆盖已有输出。需要 `ffmpeg` 和 `ffprobe`，可用 `--output` 指定另存路径。

使用工具前确认目标路径和版本；遵循总规范的版本规则，不覆盖已通过视频对应分镜或已有记录。
