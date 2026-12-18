---
name: tql-week-posts
description: 把用户确认的点子写成一周的 post：Midjourney prompt、画面文字、IG 和中文文案、标签、编号、时间，生成 Prompts/NN_week 文档。每周六或用户要下周 prompt 时使用。
---

# 写周提示词（设计 post）

前提：这周的点子已经用 `tql-ideas` 和用户确认过（点子库里 status = approved）。没有就先跑 `tql-ideas`。
所有规则以 `/mnt/project-files/vintage-animals/template.md` 为准，下面只列步骤和最常出错的点。

## 步骤
1. 已经有 `weekly/<周一>.scenes.json` 或 `Prompts/NN_week <周一>.md` 的周不要重写（除非用户要求）。
2. 写 `weekly/<周一>.scenes.json`：`title`、`monday`、`intro`、`scenes`[]。每个场景字段照上一周的文件：
   day, weekday, slot, zh_title, animal, short, fur, outfit, scene, setting, light, space, zh, de, en, desc_de, desc_zh, tag5, extra_tags, extra_tags_zh, emoji, ig, video_fx, video（`vNNN_<动物>`）。
   两只动物等复杂场景用 `prompt_body` + light + space；后加的帖子用 `seq_label`（如 006b），不占全局编号。
3. 生成：`python3 weekly/make_week.py weekly/<周一>.scenes.json Prompts/<NN_week 周一>.md`（自动算周数和全局编号）。
4. 把用到的点子在点子库里标成 used：`idea_bank.py sync`。
5. 发文档链接给用户，提醒出图后发回来（下一步 `tql-render`）。

## 最常出错的点
- prompt 开头 "a realistic, cute, chubby, fluffy baby [ANIMAL]"；小动物是拟人的；衣服随季节和场景变，以短款为主（如 "a [color] cropped knit sweater"），可以加帽子、围巾等配饰（用户 2026-12-18）；颜色一周内轮换，不要总是白/奶油
- 不写 simple、super、Kodak/Portra、pale wall；[SPACE] 写具体真实背景
- 每条只写一个 prompt：德语版（水印 @tiny_quiet_life，右边靠近右下）；中文视频用同一张图，@咪酱 由视频加（用户 2026-12-18）。图里不放文字
- 视频文字：德语不超过 20 个词（make_week.py 超了会报 WARNING）；中文一句约 15–20 字。文案中文、德语都写
- IG 文案：emoji 在句首的德语行 / 空行 / 英语行 / 空行 / 俏皮的德语描述句（陈述、提问、思考，不要平铺"Ein kleines X macht Y"）/ 空行 / `#glücksmomente #goodvibesonly #guteLaune #tierliebe` + 最近流行的 tag 或节日 tag（scenes.json 的 `tag5` + `extra_tags`，用构思时查到的热点）
- 中文文案：emoji 中文行 + 中文描述句 + 固定 `#可爱动物 #可爱 #记录美好 #记录 #搞笑日常 #快乐瞬间 #娱乐 #开心 #生活在诗中流淌 #小动物` + 最近流行或节日 tag（`extra_tags_zh`，小红书/抖音热点）
- 时段：见 template.md「IG 发帖时间」，主帖 18:42 固定；非 IG 那条 07:10 只做中文
