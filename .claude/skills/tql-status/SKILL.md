---
name: tql-status
description: 记录 @tiny_quiet_life 的发布结果（把用户 Mac 上 run_post.sh 的输出同步进 tql/posted.json）、刷新发布日历、排查 Meta 发帖报错。用户贴发帖输出、问发没发、或要看日历时使用。
---

# 发布状态和日历

## 发帖结果怎么回到 GitHub（用户 2026-12-18 选定）
- 用户 Mac 上的 `~/ig-post/run_post.sh`（副本 `/mnt/project-files/meta-app/run_post.sh`）每次发完，用 `~/ig-check/.env` 里的 GH_TOKEN（只管这个仓库、Contents 读写的 fine-grained token）把本地 posted.json 合并进 main 的 `tql/posted.json`，并写 `tql/mac_last_run.txt`。只有变化时才提交。
- 定时任务「IG 发布检查 @tiny_quiet_life（只读 GitHub）」（trig_013R5feU4ZZLW5XSt7vwSi4R，柏林 8:37/11:37/12:37/16:37/18:37/19:37/23:37）检查刚过 40–130 分钟的时段，推送 ✅/⚠️/❌，并刷新日历。**云端绝不调用 Meta API**。
- 发帖时间表变了，要同步改这个任务的检查时间。
- 用户手动贴来输出时：照旧把 Reel id / Story id 写进 `tql/posted.json`（键 `YYYY-MM-DD/HHMM.mp4`，值 sha256/status/at/id/story_id）。

## 发布日历
- 页面源文件：`/mnt/project-files/vintage-animals/calendar/index.html`（ITEMS 是快照）
- 每次有变化就自动刷新（用户 2026-12-18）：队列 PR 合并后、记录发帖结果后、每次定时检查后都重建并重新发布
- 刷新：`python3 calendar/build.py <仓库目录> [--names names.json]`（新时段的英文短名用 --names 给，格子里只显示剩余时间 + 编号 + 英文名，不写星期）
- 然后用 artifact 工具把 index.html 发布到同一个日历 artifact（slug 见项目记忆），绿 = 已发，红 = 时段过 2 小时没有记录，黄 = 计划中

## Meta 报错排查
- `OAuthException code 200 subcode 5258005 "API access blocked"`：之前只在 GitHub Actions 的机房 IP 出现，会自己恢复；在 Mac 上没出现过。不要频繁重试，等一会儿再手动跑一次。
- 上传 `ProcessingFailedError`：文件太大/上传太慢（约 35–40 秒超时）。8 Mbps (~4.8 MB) 临界；post_due.py 会自动改用队列里的 5 Mbps 备用版 `HHMM_5m.mp4` 再试一次（用户 2026-12-18）；快拍直接用 5 Mbps 版，确保 Reel 和快拍都发出去。两次都失败才报错。
- Story 失败不影响 Reel；漏掉的时段超过 90 分钟不会补发（防 spam 规则，不要绕开）。
- 任何时候都只用 @tiny_quiet_life 自己的 Portfolio 和 token。
