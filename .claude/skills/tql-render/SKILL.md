---
name: tql-render
description: 用户发来复古小动物图片后，用标准模版 v2 出德语 (9:16) 和中文 (3:4) 视频并自检。收到新图、重做某条视频时使用。
---

# 出视频（模版 v2，2026-12-18 定为以后所有德语和中文视频的标准）

## 步骤
1. 存图：`vintage-animals/images/NN_week <周一>/vNNN_<动物>.png`（名字和 scenes.json 的 video 一致）。图里如果有字/水印，先 `tools/clean_images.py` 去掉（images/ 里的图应该都是干净的）。
2. 依赖：ffmpeg、Pillow、`pip install rembg onnxruntime rapidocr_onnxruntime`。
3. 每周的渲染参数在 `video/batches/render_<周一>.py`（J 字典：text_src_y、ambient、fx、head/pivot/body/eye）。新的一周照上一周的脚本复制一份，从 `weekly/<周一>.json` 读文字。
4. 预览：`cd video && V2_PREVIEW=1 python3 batches/v2.py batches/render_<周一>.py de <seq...>`，看 `/tmp/v2prev` 的眼睛位置检查图，眼睛坐标不对就改 `batches/v2_overrides.py`。
5. 正式出片：`python3 batches/v2.py batches/render_<周一>.py de` 和 `... zh`。
   输出：`Video_DE/NN_week <周一>/vNNN_<动物>.mp4 + .png`（封面），`Video_CN/...` 同名。
6. 自检（每条抽 0.0 s、1.0 s、3.0 s 三帧，拼一张图自己看）：
   - 文字完整、在动物上方的干净背景里，德语最多 3 行，没有出框
   - 整张原图清晰，没有模糊块；背景不跟着动物动
   - 睁眼的动物都在眨（0.02、1、2、3、4 s），两只眼睛圈一样大；大眼睛的用 `blink="warp"`
   - @handle 在动物旁边的空处
   - 文件约 4.8 MB（8 Mbps）；IG 上传报 ProcessingFailedError 时改 4 Mbps
7. 给用户看成片（德语和中文一起出、一起给）。自检拼图只在发现问题时才发给用户（用户 2026-12-18），没问题就不发。用户点头再进 `tql-queue`。

## 单条修正（v2_overrides.py）
- `nohead`：头不动；`nohead` + `nobreath`：只眨眼；`dy`：文字上下微调（负数往上）
- `eye` / `eye2`：原图比例坐标 "x,y,r"，`None` = 没有这只眼；`blink: "warp"`
- 画面里有两只或更多动物：动作区域（body）要把所有动物都框进去，否则其他动物不会眨眼（眨眼只画在动作区域里）
- 文字位置不用自动选位（V2_AUTOPOS 不开，用户 2026-12-18 决定），保持动物上方的默认规则
- 方形原图的中文视频：`frame_y_zh` 约 0.115，自动值会把第一行推出画面
- 以后的新规则直接改 v2.py 默认值，同时更新 template.md「视频模版 v2」
