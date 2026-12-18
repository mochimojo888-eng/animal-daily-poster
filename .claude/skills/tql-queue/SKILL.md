---
name: tql-queue
description: 把用户确认过的德语视频排进 @tiny_quiet_life 的 Instagram 发布队列（tql/queue），开 PR 等用户合并。视频做好并被用户确认后使用。
---

# 排进发布队列

队列只放用户确认过的视频。账号只能是 @tiny_quiet_life（post_due.py 会校验用户名）；绝不碰用户的商业账号或其他 Portfolio。

## 步骤
每周的视频一次全部排进去（用户 2026-12-18），不分批。
1. 在仓库 `mochimojo888-eng/animal-daily-poster` 的开发分支上工作（不直接推 main）。
2. 每个 IG 时段放两个文件：
   - `tql/queue/YYYY-MM-DD/HHMM.mp4` ← `Video_DE/NN_week <周一>/vNNN_<动物>.mp4`
   - `tql/queue/YYYY-MM-DD/HHMM.json`：`{"caption": "...", "source": "vNNN_<动物>"}`，caption 来自 `weekly/<周一>.json`
   - `tql/queue/YYYY-MM-DD/HHMM_5m.mp4`：同一视频的 5 Mbps 备用版（用户 2026-12-18），8 Mbps 上传失败时 post_due.py 自动改用它，快拍直接用它：
     `ffmpeg -i HHMM.mp4 -c:v libx264 -profile:v high -b:v 4800k -maxrate 5M -bufsize 10M -r 30 -pix_fmt yuv420p -c:a copy -movflags +faststart HHMM_5m.mp4`
   - 可选：`"story": false`（不分享快拍）、`"reel": false`（只发快拍，如跨年倒计时）、`"cover_ms": 3000`（封面帧）
3. 检查：时间和 template.md「IG 发帖时间」一致；同一天两条间隔 ≥ 3 h；每个 mp4 < 5 MB 左右（太大上传失败）；source 和视频对得上。
4. 开 PR（正文第一行写项目要求的 attribution），附**一张总览图**（每个时段一格：日期时间 + 封面 + 编号，用户 2026-12-18）并写清哪些时段放了/换了什么；请用户合并（Claude 不自己合并）。
5. 合并后：用 `tql-status` 刷新发布日历；点子库 `idea_bank.py sync`。

## 现在的发帖方式（2026-12-17 起）
GitHub 自动发帖已暂停（post-tql.yml 停用），用户在自己 Mac 上到点运行 `~/ig-post/run_post.sh`，它从 main 下载当天队列。所以要发的内容必须在 main 上。以后用户要求恢复自动发帖或换到固定 IP 服务器时，再改。
