# MiniMax H3 工作流指南

本目录保存项目使用的 ComfyUI 工作流。写分镜时先按生成目标选择工作流，再核对实际 JSON 的节点、连接和启用状态。节点参数可按镜头需要在 ComfyUI 中设置并记录在分镜里。仅修改参数值时无需改动工作流 JSON；新增或删除节点、改变连线或流程时才修改工作流文件。

## 工作流选择

| 工作流 | 特点与适用场景 | 输入及注意事项 |
|---|---|---|
| [1. Easy](1.MiniMax_H3_Easy.json) | 普通单段生成。可选择图生或首尾帧、参考生视频、数字人，也可无媒体文生视频。 | Easy 节点决定模式，Media Loader 管理素材。图生模式最多两张图，参考模式按需引用媒体。适合单镜头试稿和常规生成。 |
| [2. Selected Video Refine](2.MiniMax_H3_Easy_Selected_Video_Refine.json) | 以 Load Video 载入已生成的候选视频，建立修订计划，再采样、二采和解码。适合保留已有视频内容并提高画面质量。 | 需要已有视频、原提示词及必要参考素材。可处理整段，也可按秒或按 24 FPS 帧号切分；切点递增，每段至少 5 帧。Motion Context 会将内部切点对齐到潜空间网格，可能移动最多 8 帧，过近的切点会报错。整段模式使用一个提示词块，切分时每段对应一个块。 |
| [3. Context Segments](3.MiniMax_H3_Easy_Context_Segments.json) | 从提示词生成连续分段长镜头。每段有独立提示词和素材，上段上下文传给下段。 | 用独立一行 `---` 分隔提示词，填写对应的 Segment seconds，例如 `5,5`。通过 Segment Sample 和 Segment Decode 输出完整视频。常规采样每次排队都会重新执行。 |
| [4. Context Segments Refine](4.MiniMax_H3_Easy_Context_Segments_Refine.json) | 上下文分段第一采后逐段二采，保留各段提示词和参考，并传递二采后的连续性信息。 | 使用 Context Segments 规划及第一采结果。提供 Pixel Resize 和 Latent Upscale 分组，可按需切换；Latent Upscale 需要对应的 3D latent 放大模型。可保存第一采和二采结果。 |
| [5. Context Segments Control](5.MiniMax_H3_Easy_Context_Segments_Control.json) | 逐段控制生成，便于调整单段 Seed 或覆盖该段提示词。未变化的前置分段可通过 ComfyUI 缓存复用。 | 第一个 Segment Step 接 Sample Setup，后续只接 Previous segment，最后接 Segment Collect 和 Decode。示例有 3 个 Step，数量应与计划段数一致。未连接 Prompt override 时使用 Context Segments 中该段的提示词和引用。修改前段会影响后续连续性。 |

## 参数与输入限制

### 模式和媒体

- 图生或首尾帧模式仅接受图片，最多两张。单图可设为首帧或尾帧，双图按首尾优先设置确定顺序。无图时走文生路径。首尾帧按目标画布中心裁切。
- 工作流 1 中，首帧图后再放人物参考图会将第二张图作为尾帧。需要固定首帧时，只加载包含目标人物的首帧图。需要独立身份参考时，可改用参考生视频，在提示词中分别说明开场和身份参考的用途；该模式无法硬性锁定首帧。
- 参考生视频可同时加载上一镜尾帧和人物原始身份图。尾帧参考场景、站位、姿态和光线；身份图参考面部和发型。提示词分别标注用途，参考图不硬性锁定开场帧。
- 参考生视频每次最多 9 张图片、3 个视频、3 条独立音频，合计最多 15 个资源。代码要求参考输入非空。按插件说明，实际参考生成应提供至少一张图片或一个视频；无任何媒体时可走文生路径。参考视频重采样至模型帧率后至少需 5 帧。
- 数字人模式需要视觉参考和恰好一条驱动音频，音频作为锁定的驱动轨；没有音频时回退到普通参考生成。分段数字人的驱动音频须覆盖整条时间线。
- Context Segments 的共享媒体库最多 27 张图、9 个视频、9 条音频，合计 45 个资源。每段只使用本段 `@` 明确引用的素材，仍受单次 9 / 3 / 3 和合计 15 的限制。同一素材用于多段时须逐段引用。数字人驱动音频单独从媒体库提取。
- 图片、视频、音频各自编号。建议用 Media Loader 和节点内 `@` 选择器插入引用，核对顺序。参考图尺寸可选匹配画布、约 1K / 1.5K / 2K 面积或原始尺寸；该设置与输出分辨率分别控制。

### 时长、画布和连续性

- 普通 Easy 的 Seconds 范围为 0.2–30 秒，FPS 输入范围为 1–120，默认 24。模型帧数会按内部网格取整，实际时长以输出为准。
- Context Segments 最多 30 段，每段 0.2–30 秒。Segment seconds 以逗号分隔，数量须与提示词块一致，合计最高 900 秒。总 Seconds 是界面汇总值，以 Segment seconds 为准。分段 FPS 固定为 24。
- Motion Context 和 RGB Guide 的 Context frames 只能取 `5 / 22 / 39 / 56 / 73`。Soft AV Prefix 和 Hard AV Prefix 只能取 `39 / 90 / 141`。Motion Context 传递视频 latent；RGB Guide 通过尾帧重新编码；AV Prefix 还传递音频前缀。重视声音连续性时可考虑 AV Prefix 或明确音频参考。
- 画幅支持 `1:1 / 2:3 / 3:2 / 3:4 / 4:3 / 9:16 / 16:9 / 21:9`。分辨率可选 360P 至 1080P 的预设档位或自定义尺寸。自定义宽高会对齐模型画布网格，界面以 32 像素为步长。核对实际输出尺寸。
- 项目常用 5–15 秒剧情镜头、10 秒以内优先单段；是否分段取决于连续镜头需求。项目分镜策略与节点硬限制分别记录。分段时每块独立写明人物、场景、动作及引用，段间保持画面和声音连续。

### 二采与采样

- Pixel Resize 先解码缩放再编码，无需 latent 放大模型。Latent Upscale 需要 H3 3D latent 放大模型，Scale 范围 1.0–4.0，可选择 CPU / CUDA 及 fp32 / fp16 / bf16。
- 低显存切块二采会增加耗时。Tile width、height、overlap、fade 均须为 32 的倍数，overlap 小于宽和高，fade 不大于 overlap。默认示例为 512 / 512 / 128 / 32。
- Seed、采样器、Sigma、步数、LoRA 和目标尺寸以实际启用节点为准。示例工作流中的模型文件、LoRA 和默认值可能需要按本机安装情况选择。分段二采可设置统一或逐段 Seed；核对目标尺寸与画幅。普通分段解码需要 FFmpeg。
- 提示词自动优化可选。项目编写分镜时建议关闭运行时自动优化，避免实际提示词被改写。音乐可由模型生成或后期配置，具体以实际输出和提示词为准。

## 源码核对

本指南依据本机插件 `D:\Comfy-Desktop\ComfyUI-Installs\ComfyUI\ComfyUI\custom_nodes\ComfyUI-MiniMaxH3-Easy` 的 `nodes.py`、`README_CN.md` 及本目录 JSON 整理。遇到未覆盖的信息或插件更新时，查阅该目录中的节点 `INPUT_TYPES`、生成函数、校验逻辑和 `prompt_guides/`。运行时限制以本机实际版本为准。需要更新流程结构时再修改 JSON，参数调整记录在分镜设置和实际生成记录中。
