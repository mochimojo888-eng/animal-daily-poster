#!/usr/bin/env python3
"""Build the manual-upload pack for one day (German + Chinese).
build_pack.py YYYY-MM-DD PAGE_DIR [--rerender]
Renders daily/DATE/HH_de.mp4, HH_zh.mp4, HH.json and captions_de.txt / captions_zh.txt in this repo,
and writes PAGE_DIR/index.html (review page: videos side by side, times, answers, copy buttons, download links).
--rerender: keep the day's quizzes (HH.json) and only render them again in the current style."""
import html, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "generator"))
day, page = sys.argv[1], sys.argv[2]
out = os.path.join(ROOT, "daily", day)
if "--rerender" in sys.argv:
    import make_quiz as mq
    for f in sorted(os.listdir(out)):
        if f.endswith(".json"):
            q = json.load(open(os.path.join(out, f), encoding="utf-8"))
            q = {k: v for k, v in q.items() if not k.startswith("caption")}
            caps = {}
            for lang in ("de", "zh"):
                mq.set_lang(lang); mq.render(q, os.path.join(out, f"{f[:2]}_{lang}.mp4")); caps[f"caption_{lang}"] = mq.caption(q)
            mq.set_lang("de")
            json.dump({**caps, **q}, open(os.path.join(out, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
else:
    subprocess.run([sys.executable, os.path.join(ROOT, "generator", "make_day.py"), day, out,
                    os.path.join(ROOT, "generator", "used_wissen.json")], check=True)
import make_quiz as mq
names = {"math": "心算", "logic": "逻辑", "memory": "数字记忆", "picmem": "图片记忆", "diff": "找不同", "wissen": "生活常识"}
items = [(f[:2], json.load(open(os.path.join(out, f), encoding="utf-8"))) for f in sorted(os.listdir(out)) if f.endswith(".json")]
for lang in ("de", "zh"):
    with open(os.path.join(out, f"captions_{lang}.txt"), "w", encoding="utf-8") as t:
        for hh, m in items:
            t.write(f"===== {hh}:00 · {hh}_{lang}.mp4 · {names[m['kind']]} =====\n{m['caption_' + lang]}\n\n")
os.makedirs(page, exist_ok=True)
for f in os.listdir(page):
    if f.endswith(".mp4"): os.remove(os.path.join(page, f))
raw = f"https://github.com/mochimojo888-eng/brain-quiz-reels/raw/main/daily/{day}"
rows = []
for i, (hh, m) in enumerate(items):
    cols = []
    for lang, title in (("de", "德语版"), ("zh", "中文版")):
        fn = f"{hh}_{lang}.mp4"; shutil.copy(os.path.join(out, fn), os.path.join(page, fn))
        mq.set_lang(lang); ans = mq.localize(m)["a"]; mq.set_lang("de")
        cols.append(f'''<div class="v"><h3>{title}</h3><video src="{fn}" controls playsinline preload="metadata"></video>
<p class="ans">答案：{html.escape(str(ans))}</p>
<textarea id="c{i}{lang}" readonly rows="6">{html.escape(m["caption_" + lang])}</textarea>
<div class="row"><button data-t="c{i}{lang}">复制文案</button><a href="{raw}/{fn}">下载视频</a></div></div>''')
    rows.append(f'<section><h2>{hh}:00 <span>{names[m["kind"]]} · 第 {i + 1}/{len(items)} 题</span></h2><div class="pair">{"".join(cols)}</div></section>')
open(os.path.join(page, "index.html"), "w", encoding="utf-8").write(f'''<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Brain Quiz 每日发帖包</title>
<meta name="claude:search" content="A daily posting pack for an Instagram quiz account: three short vertical quiz videos, each in a German and a Chinese version, with posting times, answers, copy-caption buttons and download links.">
<style>:root{{color-scheme:light dark;--bg:light-dark(#f3f5fb,#10131c);--card:light-dark(#fff,#1a1f2c);--ink:light-dark(#141824,#e9ecf3);--mut:light-dark(#5a6275,#a3abbd);--acc:#ffc400;--navy:#1a2046}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}}
header{{background:var(--navy);color:#fff;padding:24px 16px}}header div,main{{max-width:1240px;margin:auto}}
h1{{margin:0;font-size:34px;line-height:1.1}}header p{{margin:8px 0 0;color:#cfd5ea;max-width:70ch}}
main{{padding:20px 16px;display:grid;gap:22px}}section{{background:var(--card);border-radius:16px;padding:16px}}
h2{{margin:0 0 12px;font-size:24px}}h2 span{{font-size:15px;color:var(--mut);font-weight:500}}h3{{margin:0 0 8px;font-size:16px;color:var(--mut)}}
.pair{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:18px}}
video{{width:100%;max-width:340px;aspect-ratio:9/16;border-radius:12px;background:#000;display:block}}.ans{{margin:8px 0;color:var(--mut);font-size:14px}}
textarea{{width:100%;font:14px/1.4 system-ui,sans-serif;border-radius:10px;border:1px solid light-dark(#d5d9e4,#333a4d);padding:8px;background:transparent;color:inherit;resize:vertical}}
.row{{display:flex;gap:10px;margin-top:8px;flex-wrap:wrap}}button,.row a{{min-height:44px;padding:0 16px;border-radius:10px;border:0;font:600 15px system-ui,sans-serif;display:inline-flex;align-items:center;text-decoration:none;cursor:pointer}}
button{{background:var(--acc);color:#1a2046}}.row a{{background:light-dark(#e7eaf3,#262d40);color:inherit}}button:focus-visible,.row a:focus-visible{{outline:3px solid var(--acc);outline-offset:2px}}</style></head>
<body><header><div><h1>Brain Quiz · {day} 发帖包</h1>
<p>今天 {len(items)} 题，每题有德语版和中文版。点“复制文案”，再“下载视频”上传；在 Instagram 里可以用“高级设置 → 安排时间”一次排好全天。</p></div></header>
<main>{"".join(rows)}</main>
<script>{{document.querySelectorAll("button[data-t]").forEach(b=>b.addEventListener("click",async()=>{{const t=document.getElementById(b.dataset.t);try{{await navigator.clipboard.writeText(t.value);b.textContent="已复制 ✓"}}catch(e){{t.select();b.textContent="已选中，按 ⌘C"}}setTimeout(()=>b.textContent="复制文案",2000)}}))}}</script></body></html>''')
print("pack ready", out, page)
