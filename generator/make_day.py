#!/usr/bin/env python3
"""Render one day's 8 Reels for review: make_day.py YYYY-MM-DD OUT_DIR [USED_JSON]
Writes OUT_DIR/HH.mp4 + HH.json for slots 08..22 and skips knowledge questions already used."""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_quiz as mq

SLOTS = [8, 10, 12, 14, 16, 18, 20, 22]
day, out = sys.argv[1], sys.argv[2]
used_p = sys.argv[3] if len(sys.argv) > 3 else os.path.join(out, "..", "used_wissen.json")
used = set(json.load(open(used_p))) if os.path.exists(used_p) else set()
fresh = [w for w in mq.WISSEN if w[1] not in used] or mq.WISSEN
mq.WISSEN[:] = fresh
r = random.Random(day)
order = [mq.gen_wissen, mq.gen_math, mq.gen_picmem, mq.gen_logic, mq.gen_wissen, mq.gen_diff, mq.gen_memory, mq.gen_math]
start = r.randrange(len(order)); os.makedirs(out, exist_ok=True)
for i, hh in enumerate(SLOTS):
    g = order[(start + i) % len(order)]
    q = g(r)
    if q["kind"] == "wissen":
        mq.WISSEN[:] = [w for w in mq.WISSEN if w[1] != q["q"][0]] or fresh
        used.add(q["q"][0])
    mq.render(q, os.path.join(out, f"{hh:02d}.mp4"))
    json.dump({"caption": mq.caption(q), **q}, open(os.path.join(out, f"{hh:02d}.json"), "w"), ensure_ascii=False, indent=1)
json.dump(sorted(used), open(used_p, "w"), ensure_ascii=False, indent=0)
