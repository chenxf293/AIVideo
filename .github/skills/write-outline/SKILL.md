---
name: write-outline
description: 用户开始创建、完善或修改短片大纲时调用，包括直接使用本技能；默认线上 AI 撰写并审核，Copilot 准备提示词。用户明确指定 Copilot 时才由 Copilot 撰写或审核。
---

# 大纲任务

按[总规范](../../copilot-instructions.md)的分工、流程和版本规则执行。

## 产物

标题、类型、目标时长及口径、一句话梗概、整体起承转合、主要人物的目标与阻碍及关系、主要场景、预计章节数。形成可拍摄且因果清楚的故事构想。

## 执行

- 线上 AI 撰写时，按最新 `prompts-template/01-大纲.md` 准备提示词，结果归档至项目 `outline/outline.md`。收到结果后调用 review-script。
- 用户指定 Copilot 撰写时，依据已知主题和设定直接写入上述文件，报告缺项并更新进度。

## 辅助技能

确有需要时最多选两份。主题可选 sw-premise-theme，结构可选 sw-story-structure 或 sw-truby-anatomy，类型节拍可选 sw-genre-anatomy，人物冲突可选 sw-character-conflict。线上路径按总规范实际附上所选文件。
