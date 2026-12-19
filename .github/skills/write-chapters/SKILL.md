---
name: write-chapters
description: 用户开始创建、完善或修改短片章节表时调用，包括直接使用本技能；默认线上 AI 撰写并审核，Copilot 准备提示词。用户明确指定 Copilot 时才由 Copilot 撰写或审核。
---

# 章节表任务

按[总规范](../../copilot-instructions.md)的分工、流程和版本规则执行。以前置已确认大纲为依据。

## 产物

每章列固定编号、标题、梗概、本章目的、承上启下和预计时长。章节覆盖大纲，核对人物目标、时间线和信息揭示。按总规范分别核算剧情、转场和合计。

另整理中文设定表供 bible.md 使用，区分人物稳定外观、分场服装和场景可见特征。未知信息标待补充，已确认设定的变更须按总规范审批。

## 执行

- 线上 AI 撰写时，按最新 `prompts-template/02-章节.md` 准备提示词并附已确认大纲和必要设定。结果归档至项目 `chapters/chapters.md`，随后调用 review-script。
- 用户指定 Copilot 撰写时，读取已确认大纲和必要设定，直接写入上述文件并更新进度。

## 辅助技能

确有需要时最多选两份。章节结构可选 sw-story-structure 或 sw-series-structure，类型节拍可选 sw-genre-anatomy，场景设计可选 sw-scene-craft。线上路径按总规范实际附上所选文件。
