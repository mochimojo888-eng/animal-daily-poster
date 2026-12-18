---
name: tql-housekeeping
description: 整理 Creator Videos 项目：把项目记忆、template.md、脚本说明精简成"只写当前有效的规则"，旧决定和旧文件挪进 archive。用户要求整理，或规则改动多到互相矛盾时使用。
---

# 整理项目记忆、template.md 和归档

目标：任何新 thread 只读一遍就知道**现在**的规则，不用自己判断哪条被覆盖了。

## 原则
- 只删重复和已被覆盖的内容，不删用户的决定本身：每条现行规则保留"谁、什么时候定的"（如"用户 2026-12-18"）。
- 被覆盖的旧规则不丢：移到 `vintage-animals/archive/rules_history.md`（按日期追加），而不是直接删除。
- 文件先移动不删除：挪到 `archive/<YYYY-MM-DD>/`（日期 = 挪进去的那天）。archive 就是一个 30 天的回收站（用户 2026-12-19）：每月盘点时，`archive/<日期>/` 里挪进去已满 30 天、期间没有被用到（没被拿回来、没被任何脚本/文档引用）的，直接删除，并在报告里列出删了什么。
- 只删 archive/ 里的东西；images/、Video_DE/、Video_CN/、Prompts/、weekly/、ideas/、仓库队列、TODO.md、项目记忆里的现行内容，永远不在整理时删除。
- 改之前先备份：`archive/<日期>/template.md.bak`、记忆文件内容也存一份。
- 发现两条规则冲突、又看不出哪条更新时，问用户，不要自己挑。

## 什么时候跑
每月一次（定时任务，每月 2 号 10:17 柏林），用户要求时也可以随时跑。

## 步骤
0. **清回收站**：列出 `archive/` 下各个日期文件夹；满 30 天的，先 `grep -rl` 查有没有被 template.md、skills、脚本、TODO.md 引用，没有就删除；有引用就挪回原处并在报告里说明。旧的没有日期的 archive 内容（2026-12-19 之前的）第一次盘点时先移进 `archive/2026-12-19/`，从那天起算。
1. **盘点**：读 `/channel_private/` 所有记忆文件、`vintage-animals/template.md`、`video/README.md`、`video/batches/v2.py` 文件头、`weekly/make_week.py` 文件头，列出：现行规则 / 已被覆盖 / 冲突待问。
2. **template.md** 改成只有现行规则，固定章节：
   Prompt 模版 · 构思与场景规则 · 画面文字与文案 · 发帖时间 · 视频模版（v2）· 编码与上传 · 文件夹和命名 · 工作流程（指向各 skill）。
   "已用场景"清单改成一句话指向点子库（`ideas/bank.json`）。
3. **项目记忆**：
   - `MEMORY.md` 索引只放指针和极少的当前状态（每行一句）
   - 每个主题一个文件、< 4 KB，只写现行事实 + 指针（规则细节在 template.md，不在记忆里重复）
   - 停掉的项目（Brain Quiz、数字可视化、玩偶）压成几行状态
4. **脚本说明**：文件头里过时的描述（如 v2.py 里还写 Fredoka）改成现状。
5. **归档**：`preview_v*`、`fonts_compare`、`textpos_compare`、一次性检查图、被替换的旧版视频 → `archive/<今天>/`；用户正在看的东西先问。
6. 给用户一份变更清单：改了哪些文件、移走了什么、删了什么（回收站满 30 天的）、哪些冲突需要用户决定。
