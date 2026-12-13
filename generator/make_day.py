#!/usr/bin/env python3
"""Render one day's 8 Reels: make_day.py YYYY-MM-DD OUT_DIR [USED_WISSEN_JSON]
Never repeats a quiz: every quiz's content signature is logged in generator/used_sigs.json,
and knowledge questions in used_wissen.json; a repeat is regenerated, and when the knowledge
bank is used up its slots get another quiz type instead of a repeat."""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_quiz as mq

SLOTS = [8, 10, 12, 14, 16, 18, 20, 22]
day, out = sys.argv[1], sys.argv[2]
used_p = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "used_wissen.json")
sigs_p = os.path.join(HERE, "used_sigs.json")
used = set(json.load(open(used_p, encoding="utf-8"))) if os.path.exists(used_p) else set()
sigs = set(json.load(open(sigs_p, encoding="utf-8"))) if os.path.exists(sigs_p) else set()
mq.WISSEN[:] = [w for w in mq.WISSEN if w[1] not in used]

def sig(q):
    keys = ("kind", "q", "show", "grid", "grid2", "mark")
    return json.dumps({k: q[k] for k in keys if k in q}, ensure_ascii=False, sort_keys=True)

r = random.Random(day)
order = [mq.gen_wissen, mq.gen_math, mq.gen_picmem, mq.gen_logic, mq.gen_wissen, mq.gen_diff, mq.gen_memory, mq.gen_math]
fallback = [mq.gen_math, mq.gen_picmem, mq.gen_logic, mq.gen_diff, mq.gen_memory]
start = r.randrange(len(order)); os.makedirs(out, exist_ok=True)
hooks = r.sample(mq.HOOKS, len(SLOTS))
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
    q.update(day_i=i + 1, day_n=len(SLOTS), hook=hooks[i],
             cta="final" if i == len(SLOTS) - 1 else ["comment", "share", "save", "follow"][(start + i) % 4])
    if q["kind"] == "wissen":
        used.add(q["q"][0]); mq.WISSEN[:] = [w for w in mq.WISSEN if w[1] != q["q"][0]]
    mq.render(q, os.path.join(out, f"{hh:02d}.mp4"))
    json.dump({"caption": mq.caption(q), **q}, open(os.path.join(out, f"{hh:02d}.json"), "w"), ensure_ascii=False, indent=1)
json.dump(sorted(used), open(used_p, "w"), ensure_ascii=False, indent=0)
json.dump(sorted(sigs), open(sigs_p, "w"), ensure_ascii=False, indent=0)
