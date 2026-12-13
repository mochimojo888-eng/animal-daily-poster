#!/usr/bin/env python3
"""Render one day's Reels in German and Chinese: make_day.py YYYY-MM-DD OUT_DIR [USED_WISSEN_JSON]
Writes OUT_DIR/HH_de.mp4, HH_zh.mp4 and HH.json (quiz + caption_de + caption_zh) for each slot.
Never repeats a quiz: every quiz's content signature is logged in generator/used_sigs.json,
and knowledge questions in used_wissen.json; a repeat is regenerated, and when the knowledge
bank is used up its slot gets another quiz type instead of a repeat."""
import datetime, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_quiz as mq

SLOTS = [8, 13, 20]          # Berlin posting times
day, out = sys.argv[1], sys.argv[2]
used_p = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "used_wissen.json")
sigs_p = os.path.join(HERE, "used_sigs.json")
caps_p = os.path.join(HERE, "used_captions.json")
caps_used = set(json.load(open(caps_p, encoding="utf-8"))) if os.path.exists(caps_p) else set()
used = set(json.load(open(used_p, encoding="utf-8"))) if os.path.exists(used_p) else set()
sigs = set(json.load(open(sigs_p, encoding="utf-8"))) if os.path.exists(sigs_p) else set()
mq.WISSEN[:] = [w for w in mq.WISSEN if w[1] not in used and len(w) > 5]   # only questions with a Chinese version

def sig(q):
    keys = ("kind", "q", "show", "grid", "grid2", "mark")
    return json.dumps({k: q[k] for k in keys if k in q}, ensure_ascii=False, sort_keys=True)

r = random.Random(day)
order = [mq.gen_wissen, mq.gen_math, mq.gen_picmem, mq.gen_logic, mq.gen_wissen, mq.gen_diff, mq.gen_memory,
         mq.gen_wissen, mq.gen_logic]
fallback = [mq.gen_math, mq.gen_picmem, mq.gen_logic, mq.gen_diff, mq.gen_memory]
start = datetime.date.fromisoformat(day).toordinal() * len(SLOTS)
hooks = r.sample(mq.HOOKS, len(SLOTS)); ctas = r.sample(["comment", "share", "save", "follow"], len(SLOTS) - 1) + ["final"]
os.makedirs(out, exist_ok=True)
for i, hh in enumerate(SLOTS):
    g = order[(start + i) % len(order)]
    for _ in range(500):
        gen = g if not (g is mq.gen_wissen and not mq.WISSEN) else r.choice(fallback)
        q = gen(r)
        if sig(q) not in sigs:
            break
    else:
        sys.exit(f"could not find a new quiz for slot {hh}")
    sigs.add(sig(q))
    q.update(day_i=i + 1, day_n=len(SLOTS), hook=hooks[i], cta=ctas[i])
    if q["kind"] == "wissen":
        used.add(q["q"][0]); mq.WISSEN[:] = [w for w in mq.WISSEN if w[1] != q["q"][0]]
    caps = {}
    for salt in range(200):   # captions never repeat an earlier day's text (tags aside)
        c = {lang: (mq.set_lang(lang), mq.caption(q, salt))[1] for lang in ("de", "zh")}
        if not any(v.split("\n\n")[0] in caps_used for v in c.values()):
            break
    q["cap_salt"] = salt
    for lang in ("de", "zh"):
        mq.set_lang(lang)
        mq.render(q, os.path.join(out, f"{hh:02d}_{lang}.mp4"))
        caps[f"caption_{lang}"] = c[lang]; caps_used.add(c[lang].split("\n\n")[0])
    mq.set_lang("de")
    json.dump({**caps, **q}, open(os.path.join(out, f"{hh:02d}.json"), "w"), ensure_ascii=False, indent=1)
json.dump(sorted(used), open(used_p, "w"), ensure_ascii=False, indent=0)
json.dump(sorted(sigs), open(sigs_p, "w"), ensure_ascii=False, indent=0)
json.dump(sorted(caps_used), open(caps_p, "w"), ensure_ascii=False, indent=0)
