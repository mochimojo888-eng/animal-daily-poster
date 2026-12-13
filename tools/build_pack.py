#!/usr/bin/env python3
"""Build the manual-upload pack for one day.
build_pack.py YYYY-MM-DD PAGE_DIR [--rerender]
Renders daily/DATE/HH.mp4 + HH.json + captions.txt in this repo, and writes PAGE_DIR/index.html
(review page with videos, posting times, captions with Copy buttons, download links)."""
import html, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
day, page = sys.argv[1], sys.argv[2]
out = os.path.join(ROOT, "daily", day)
if "--rerender" in sys.argv:  # same quizzes, current visual style (for a pack that is not posted yet)
    sys.path.insert(0, os.path.join(ROOT, "generator")); import make_quiz as mq
    for f in sorted(os.listdir(out)):
        if f.endswith(".json"):
            q = json.load(open(os.path.join(out, f), encoding="utf-8")); q.pop("caption", None)
            mq.render(q, os.path.join(out, f[:-5] + ".mp4"))
            json.dump({"caption": mq.caption(q), **q}, open(os.path.join(out, f), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
else:
    subprocess.run([sys.executable, os.path.join(ROOT, "generator", "make_day.py"), day, out,
                    os.path.join(ROOT, "generator", "used_wissen.json")], check=True)
names = {"math": "Kopfrechnen", "logic": "Logik", "memory": "Zahlengedächtnis", "picmem": "Bildgedächtnis",
         "diff": "Finde den Unterschied", "wissen": "Alltagswissen"}
items = []
for f in sorted(os.listdir(out)):
    if f.endswith(".json"):
        items.append((f[:2], json.load(open(os.path.join(out, f), encoding="utf-8"))))
with open(os.path.join(out, "captions.txt"), "w", encoding="utf-8") as t:
    for hh, m in items:
        t.write(f"===== {hh}:00 · {hh}.mp4 · {names[m['kind']]} =====\n{m['caption']}\n\n")
os.makedirs(page, exist_ok=True)
for f in os.listdir(page):
    if f.endswith(".mp4"): os.remove(os.path.join(page, f))
raw = f"https://github.com/mochimojo888-eng/brain-quiz-reels/raw/main/daily/{day}"
cards = []
for i, (hh, m) in enumerate(items):
    shutil.copy(os.path.join(out, f"{hh}.mp4"), os.path.join(page, f"{hh}.mp4"))
    cap = html.escape(m["caption"])
    cards.append(f'''<article><h2>{hh}:00 <span>{names[m["kind"]]}</span></h2>
<video src="{hh}.mp4" controls playsinline preload="metadata"></video>
<p class="ans">答案：{html.escape(str(m["a"]))}</p>
<textarea id="c{i}" readonly rows="6">{cap}</textarea>
<div class="row"><button data-t="c{i}">复制文案</button><a href="{raw}/{hh}.mp4">下载视频</a></div></article>''')
open(os.path.join(page, "index.html"), "w", encoding="utf-8").write(f'''<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Brain Quiz 每日发帖包</title>
<meta name="claude:search" content="A daily posting pack for an Instagram quiz account: eight short vertical German quiz videos with their posting times, answers and captions, each with a copy-caption button and a download link.">
<style>:root{{color-scheme:light dark;--bg:light-dark(#f3f5fb,#10131c);--card:light-dark(#fff,#1a1f2c);--ink:light-dark(#141824,#e9ecf3);--mut:light-dark(#5a6275,#a3abbd);--acc:#ffc400;--navy:#1a2046}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}}
header{{background:var(--navy);color:#fff;padding:24px 16px}}header div,main{{max-width:1240px;margin:auto}}
h1{{margin:0;font-size:34px;line-height:1.1}}header p{{margin:8px 0 0;color:#cfd5ea;max-width:70ch}}
main{{padding:20px 16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:18px}}
article{{background:var(--card);border-radius:16px;padding:14px}}h2{{margin:0 0 10px;font-size:22px}}h2 span{{font-size:14px;color:var(--mut);font-weight:500}}
video{{width:100%;aspect-ratio:9/16;border-radius:12px;background:#000;display:block}}.ans{{margin:8px 0;color:var(--mut);font-size:14px}}
textarea{{width:100%;font:14px/1.4 system-ui,sans-serif;border-radius:10px;border:1px solid light-dark(#d5d9e4,#333a4d);padding:8px;background:transparent;color:inherit;resize:vertical}}
.row{{display:flex;gap:10px;margin-top:8px;flex-wrap:wrap}}button,.row a{{min-height:44px;padding:0 16px;border-radius:10px;border:0;font:600 15px system-ui,sans-serif;display:inline-flex;align-items:center;text-decoration:none;cursor:pointer}}
button{{background:var(--acc);color:#1a2046}}.row a{{background:light-dark(#e7eaf3,#262d40);color:inherit}}button:focus-visible,.row a:focus-visible{{outline:3px solid var(--acc);outline-offset:2px}}</style></head>
<body><header><div><h1>Brain Quiz · {day} 发帖包</h1>
<p>8 条视频按时间排好。每条点“复制文案”，再“下载视频”上传到 Instagram。在 Instagram 里可以用“高级设置 → 安排时间”一次性排好全天。</p></div></header>
<main>{"".join(cards)}</main>
<script>{{document.querySelectorAll("button[data-t]").forEach(b=>b.addEventListener("click",async()=>{{const t=document.getElementById(b.dataset.t);try{{await navigator.clipboard.writeText(t.value);b.textContent="已复制 ✓"}}catch(e){{t.select();b.textContent="已选中，按 ⌘C"}}setTimeout(()=>b.textContent="复制文案",2000)}}))}}</script></body></html>''')
print("pack ready", out, page)
