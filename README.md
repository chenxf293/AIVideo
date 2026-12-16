# AIVideo

使用 VS Code、Copilot 和 ComfyUI-MiniMaxH3-Easy 管理短视频项目资料、编写 H3 分镜并记录生成结果。项目通用规则以 [`.github/copilot-instructions.md`](.github/copilot-instructions.md) 为准；分镜专用模板和参数见 [`.github/skills/h3-storyboard/SKILL.md`](.github/skills/h3-storyboard/SKILL.md)。

## 分工

- **线上 AI**：根据项目资料生成大纲、章节和故事。
- **Copilot**：准备线上 AI 提示词、归档用户确认的结果、编写与审核分镜，并更新项目进度和视频记录。
- **用户**：确认故事、分镜和生成视频等关键阶段；已确认版本不覆盖。

## 开始使用

1. 在 VS Code 中打开本仓库，查看 `.github/copilot-instructions.md`，并按任务查阅相应技能文件。
2. 确定主题、目标时长及是否包含转场；建立 `topics/<日期-主题>/` 项目资料目录。
3. 需要大纲、章节或故事时，让 Copilot 根据 `prompts-template/` 和 `.github/skills/screenwriter/SKILL.md` 准备提示词，再交给线上 AI 生成。Copilot 默认不代写故事。
4. 将线上 AI 的完整结果保存到项目对应文件，按规范审核并确认故事。
5. 确认故事、人物设定和所需素材后，一次编写一个分镜。先自查，再审核并等待用户确认。
6. 用户生成视频后，确认是否通过；通过后记录实际参数和视频路径，再继续下一镜。

## 路径约定

- **仓库根目录基准**：`.github/`、`prompts-template/`、`tools/`、`workflows/`、`assets/` 和 `videos/<日期-主题>/`。
- **项目资料基准**：`topics/<日期-主题>/` 下的 `progress.md`、`bible.md`、`outline/`、`chapters/`、`prompts/` 和 `chXX/`。
- 素材集中保存在仓库根目录 `assets/`，按类别建索引；尾帧保存在 `assets/frames/<日期-主题>/`。项目目录树和索引规则见 [项目规范](.github/copilot-instructions.md#项目目录状态与版本)。
- 各镜头使用 `shot-YY` 编号。初稿 `shot-YY.md` 的版本标识为 `v1`；用户确认后冻结，修改另存为新的 `shot-YY-vN.md`。
- `progress.md` 是项目进度的唯一状态来源；`approved.md` 和 `rework.md` 采用追加记录。

## 常用工作流

工作流 JSON 位于仓库根目录 `workflows/`。根据任务目标选择并核对实际节点输入，不要只按文件名推断：

1. `1.MiniMax_H3_Easy.json`：普通生成。
2. `2.MiniMax_H3_Easy_Selected_Video_Refine.json`：修订指定视频。
3. `3.MiniMax_H3_Easy_Context_Segments.json`：上下文分段生成。
4. `4.MiniMax_H3_Easy_Context_Segments_Refine.json`：修订上下文分段视频。
5. `5.MiniMax_H3_Easy_Context_Segments_Control.json`：在分段组中续接并保留已有前段。

## 项目工具

- `python tools/h3log.py -shot shot-YY -o <记录文件> "<视频路径>"`：提取 ComfyUI 生成参数及可读取的视频模式、分辨率和时长。
- `python tools/extract_last_frame.py -chapter chXX -shot shot-YY-vN "<已通过视频路径>" -o assets/frames/<日期-主题>/chXX-shot-YY-vN.png`：从用户确认通过的视频提取尾帧。
- `python tools/concat_approved_videos.py topics/<日期-主题>/chXX/approved.md`：按镜头顺序拼接每镜头最新的已通过版本；在每个接缝前后各 1.5 秒范围内，用缩小后的 RGB 平均绝对差寻找最相似帧对，并裁到该接点。保留源帧顺序、不合成过渡帧，输出至 `final-videos/<日期-主题>/<日期-主题>-final.mp4`；不会覆盖已有输出。需要 `ffmpeg` 和 `ffprobe`，可用 `--output` 指定另存路径。

使用工具前确认目标路径和版本；不要覆盖已确认内容或已有记录。
