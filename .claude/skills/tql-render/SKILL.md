---
name: tql-render
description: 用户发来复古小动物图片后，用标准模版 v2 出德语 (1:1, 1080×1080) 和中文 (3:4) 视频并自检。收到新图、重做某条视频时使用。
---

# 出视频（模版 v2，2026-12-18 定为以后所有德语和中文视频的标准）

## 步骤
1. 存图：`vintage-animals/images/NN_week <周一>/vNNN_<动物>.png`（名字和 scenes.json 的 video 一致）。图里如果有字/水印，先 `tools/clean_images.py` 去掉（images/ 里的图应该都是干净的）。
2. 依赖：ffmpeg、Pillow、`pip install rembg onnxruntime rapidocr_onnxruntime`。
3. 参数：所有周共用一个脚本 `video/batches/render_week.py`，每周只有一个参数文件 `weekly/<周一>.render.json`（每张图的 head/pivot/body/eye/eye2 坐标、ambient、fx、可选 music、lines_de/lines_zh、week）。不再复制每周的渲染脚本。
   - 先自动起草：`python3 video/batches/render_week.py <周一> --init`（用 rembg 估身体框和头；文字从 weekly/<周一>.json 来；背景动态按 video_fx 的关键词）
   - 看 `/tmp/render_check/*.jpg`：绿框 = 身体（必须框住所有动物），红圈 = 头。背景杂（车、器材、家具）时自动框常常不准，要手动改
   - 眼睛不会自动标：`V2_PREVIEW=1 python3 video/batches/render_week.py <周一> de <编号>` 出预览和 `/tmp/v2prev/*_eye.jpg`，核对后写进 render.json，最后删掉 "auto"
4. 正式出片：`python3 video/batches/render_week.py <周一> de` 然后 `... zh`（可加编号或视频名只出几条）。替换/加帖也写进它所在周的 render.json（`week` 字段指向原来的周文件夹）。
   输出：`Video_DE/NN_week <周一>/vNNN_<动物>.mp4 + .png`（封面），`Video_CN/...` 同名。
   德语默认 1:1（1080×1080，字号 42，用户 2026-12-19）；只有要旧的竖版时才加 `V2_FORMAT=tall`（输出 `_916.mp4`）。
5. 旧的 `render_<周一>.py` 只留着备查；前四周的参数已经转进各周的 render.json（第 4 周已验证出的命令完全一致）。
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
