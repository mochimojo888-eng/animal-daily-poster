---
name: tql-ideas
description: 给 Tiny Quiet Life 复古小动物账号构思新内容（周主题、场景点子、单条加帖/替换），并查重、记进点子库。写周提示词之前、或用户只想要点子时使用。
---

# 构思（复古小动物 @tiny_quiet_life / @咪酱）

产出：一页短的点子清单给用户挑，确认后的点子记进点子库。这一步**不写 prompt**；写 prompt 用 `tql-week-posts`。

## 资料
- 点子库：`/mnt/project-files/vintage-animals/ideas/bank.json`，工具 `ideas/idea_bank.py`（用法见文件头）
  - status：`used` 已发/已排、`approved` 用户点头未用、`backlog` 备用、`dropped` 用户否决
  - `backlog` 里有已经做好视频但被替换下来的（看 note），可直接复用
- 用户自己的点子：`vintage-animals/inspiration/`（用户的点子清单永远优先）
- 规则：`vintage-animals/template.md`（风格、受众、发帖时间）

## 步骤
1. `python3 ideas/idea_bank.py sync` 把最新 weekly/*.scenes.json 记成 used。
2. 看 `idea_bank.py themes`、`list --status approved`、`list --status backlog` 和 inspiration/，先用这些。
3. 定主题：看日历（节日、季节、开工/周末、月初月末），`idea_bank.py check --theme "<主题>"` 查最近有没有用过同一主题。
4. 写点子，每条：`animal`（英文短名）、`zh`（一句中文标题）、`scene`（英文：动作 + 地点）、`hook`（第一帧的笑点/动作）、`theme`、`season`，可选 `de`/`zh_line` 画面文字草稿。
5. 查重：点子写成 JSON 列表，`python3 ideas/idea_bank.py check ideas.json`。
   - ❌ 重复 / 文案相似：换掉；⚠️ 场景相似 / 同动物近似 / 主题用过：自己判断，有意保留就在清单里注明理由
6. 给用户看清单（表格：编号、日期时段、动物、场景一句话、第一帧、查重结果），等用户挑。
7. 用户确认后：`idea_bank.py add ideas.json --status approved`；否决的 `--status dropped`（以后不再提）；没选上但用户觉得以后可用的记 `backlog`。

## 构思规则
- 生活化场景：诗意 / 小哲理 / 呆萌搞笑；第一帧就是动作或笑点，不要静止摆拍
- IG（德语+英语）观众是欧美：用西方/德国习俗（Silvester、Neujahrsbrezel、Weihnachtsmarkt），不要灯笼、春节、熊猫这类亚洲元素；只发中文的那条可以用
- 节日要有家人朋友团聚感；动物要毛茸茸，常出现新动物（鹦鹉、蜥蜴、豹子、大象、老虎……）
- 同一天几条：动物、场景、动作、镜头（远景/中景/俯拍）、时段光线都不一样；不要同一场景只换动物
- 每个场景带一个会动的自然元素（雨、雪、光、水面、蒸汽、灰尘）
- 两只同种动物抱在一起/母子同框容易出怪图，没把握就一只
- 不抄 @Elowenn 的画面；不写"点赞关注"式引导
- 每周 21 个场景（每天 3 个）：IG 时段的 `ig: true`，其余是 07:10 只发中文
