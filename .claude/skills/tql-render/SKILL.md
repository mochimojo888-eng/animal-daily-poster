---
name: tql-render
description: 用户发来复古小动物图片后，用标准模版 v2 出德语和中文视频（都是 1:1, 1080×1080）并自检。收到新图、重做某条视频时使用。
---

# 出视频（模版 v2，2026-12-18 定为以后所有德语和中文视频的标准）

## 步骤
1. 存图：`vintage-animals/images/NN_week <周一>/vNNN_<动物>.png`（名字和 scenes.json 的 video 一致）。图里如果有字/水印，先 `tools/clean_images.py` 去掉（images/ 里的图应该都是干净的）。
2. 依赖：ffmpeg、Pillow、`pip install rembg onnxruntime rapidocr_onnxruntime`。
3. 参数：所有周共用一个脚本 `video/batches/render_week.py`，每周只有一个参数文件 `weekly/<周一>.render.json`（每张图的 head/pivot/body/eye/eye2 坐标、ambient、fx、可选 music、lines_de/lines_zh、week）。不再复制每周的渲染脚本。
   - **手动标坐标**（用户 2026-12-19：自动起草 `--init` 的框不准，动起来会变形，不再使用）。看原图，逐个写进 render.json（都是原图比例 0–1）：
     - head：头的圆心 + 半径 "x,y,r"；pivot：脖子转动的支点 "x,y"
     - body：动作区域 "x0,y0,x1,y1"，**只框小动物的身体**，所有动物都要在框里，不要框背景和周边物品（用户 2026-12-19）
     - 道具（凳子、碗、杯子、纸、面包、秤……）挡在框里或被 rembg 当成前景时，在 v2_overrides.py 加 `cut`（矩形列表，原图比例），把它们从会动的区域里挖掉
   - 动作框核对：`python3 video/batches/body_check.py <周一> [视频名]` → `/tmp/body_check/<周一>.jpg`：绿框 = body，红色 = 真正会动的部分（rembg 动物轮廓 ∩ 框 − cut），紫框 = cut，黄圈 = 头，青点 = 支点。红色只能落在动物身上，每只动物都要有红色；不对就改了再看
     - eye / eye2：睁着的眼睛 "x,y,r"，闭眼的不标
   - **眼睛必须精准**（用户 2026-12-19）：`python3 video/batches/eye_check.py <周一> [视频名]` 出放大 6 倍的眼睛核对图 `/tmp/eye_check/<周一>.jpg`（红圈 = 眨眼范围，绿十字 = 圆心）。十字要在瞳孔正中，红圈正好盖住整只眼睛，不能偏到毛上或眼角。偏了就改坐标再出一次核对图，对准了才出片。成片再抽眨眼前后几帧（0.9–1.1 s）放大看一次
   - 核对：`V2_PREVIEW=1 python3 video/batches/render_week.py <周一> de <编号>`，看 `/tmp/v2prev/*_eye.jpg`（眼睛圈）和预览视频（头和身体动得自然、不拉扯帽子/道具）。头上有高帽子、头贴着别的动物或道具时，用 `nohead`
4. 正式出片：`python3 video/batches/render_week.py <周一> de` 然后 `... zh`（可加编号或视频名只出几条）。替换/加帖也写进它所在周的 render.json（`week` 字段指向原来的周文件夹）。
   输出：`Video_DE/NN_week <周一>/vNNN_<动物>.mp4 + .png`（封面），`Video_CN/...` 同名。
   德语和中文默认都是 1:1（1080×1080；德语 Mali 42 号，中文站酷快乐体 46 号，用户 2026-12-19）。旧版：德语 9:16 加 `V2_FORMAT=tall`（输出 `_916.mp4`），中文 3:4 加 `V2_ZH_FORMAT=tall`。
5. 旧的 `render_<周一>.py` 只留着备查；前四周的参数已经转进各周的 render.json（第 4 周已验证出的命令完全一致）。
6. 自检（每条抽 0.0 s、1.0 s、3.0 s 三帧，拼一张图自己看）：
   - 文字完整、在动物上方的干净背景里，德语最多 3 行，没有出框
   - 整张原图清晰，没有模糊块；背景不跟着动物动
   - 睁眼的动物都在眨（0.02、1、2、3、4 s），眨眼正好落在眼睛上（eye_check.py 核对图），两只眼睛圈一样大；大眼睛的用 `blink="warp"`
   - @handle 在动物旁边的空处
   - 文件约 4.8 MB（8 Mbps）；IG 上传报 ProcessingFailedError 时改 4 Mbps
7. 给用户看成片（德语和中文一起出、一起给）。自检拼图只在发现问题时才发给用户（用户 2026-12-18），没问题就不发。用户点头再进 `tql-queue`。

## 单条修正（v2_overrides.py）
- `nohead`：头不动；`nohead` + `nobreath`：只眨眼；`dy`：文字上下微调（负数往上）
- `eye` / `eye2`：原图比例坐标 "x,y,r"，`None` = 没有这只眼；`blink: "warp"`
- 画面里有两只或更多动物：动作区域（body）要把所有动物都框进去，否则其他动物不会眨眼（眨眼只画在动作区域里）
- 文字位置不用自动选位（V2_AUTOPOS 不开，用户 2026-12-18 决定），保持动物上方的默认规则
- `frame_y_zh` 只对旧的 3:4 中文版有用，1:1 时忽略
- 以后的新规则直接改 v2.py 默认值，同时更新 template.md「视频模版 v2」
