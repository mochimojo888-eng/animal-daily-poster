---
name: tql-replace
description: 临时替换或加一条已排好的复古小动物帖子（换场景、换图、加帖）：构思查重、prompt、出视频、换队列、更新日历一条龙。用户说"把某天某条换掉/再加一条"时使用。
---

# 换场景 / 加帖

## 步骤
1. 找到要换的那条：`tql/queue/<日期>/<HHMM>.json` 的 source，和 `weekly/<周一>.scenes.json` 里同一个 video。
2. 新点子：用 `tql-ideas` 的查重（`idea_bank.py check`），也先看 `list --status backlog`，有已经做好视频的备用可以直接用。
3. 写 prompt：写进当周的 update 文档 `Prompts/NNx_update <日期>.md`（如 02b_update、02c_update），同时改 scenes.json：
   - 替换：保留原编号，video 名改成新动物（v009_puppy → v009_mouse）
   - 加帖：`seq_label` 如 006b，不占全局编号
4. 用户出图后按 `tql-render` 出 DE + ZH，给用户看。
5. 用户确认后按 `tql-queue` 换队列文件（同一个 PR 里只动相关时段）。
6. 被换下来的旧视频不要删：在点子库里 `idea_bank.py set <id> backlog --note "被 vNNN 替换，视频已做好未发"`；template.md 的已用场景不用手写（点子库就是记录）。
7. 刷新发布日历（`tql-status`）。
