#!/usr/bin/env python3
"""Snapshot @tiny_quiet_life Reel stats for the reviews (Jan 4, then monthly).

Writes tql/insights/YYYY-MM-DD.json: one row per Reel we posted (from tql/posted.json) with the queue key
(date/slot), source video, like/comment counts and, if the token has instagram_manage_insights,
views, reach, saves, shares, total interactions and average watch time. Read-only: never posts anything.
Env: IG_TOKEN, IG_USER_ID (same secrets as post_due.py).
"""
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

API = "https://graph.facebook.com/v25.0"
HERE = os.path.dirname(os.path.abspath(__file__))
METRICS = "views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time"


def get(path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    try:
        with urllib.request.urlopen(f"{API}/{path}?{urllib.parse.urlencode(params)}", timeout=60) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        return None, f"{e.code}: {e.read().decode()[:300]}"


def main():
    me, err = get(os.environ["IG_USER_ID"], fields="username,followers_count,media_count")
    if err:
        sys.exit("account lookup failed " + err)
    if me.get("username") != "tiny_quiet_life":
        sys.exit("ABORT: wrong account " + str(me.get("username")))
    posted = json.load(open(os.path.join(HERE, "posted.json")))
    rows = []
    for key, v in sorted(posted.items()):
        if not isinstance(v, dict) or not v.get("id"):
            continue
        day, f = key.split("/")
        src = {}
        qj = os.path.join(HERE, "queue", day, f[:-4] + ".json")
        if os.path.exists(qj):
            src = json.load(open(qj, encoding="utf-8"))
        row = {"key": key, "posted_at": v.get("at"), "source": src.get("source"),
               "line": (src.get("caption") or "").split("\n")[0], "id": v["id"]}
        m, err = get(v["id"], fields="permalink,like_count,comments_count,timestamp")
        row.update(m or {"error": err})
        ins, err = get(f"{v['id']}/insights", metric=METRICS)
        if ins:
            for d in ins.get("data", []):
                row[d["name"]] = (d.get("values") or [{}])[0].get("value")
        else:
            row["insights_error"] = err
        rows.append(row)
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    out = {"taken": now.isoformat(), "followers": me.get("followers_count"),
           "media_count": me.get("media_count"), "reels": rows}
    os.makedirs(os.path.join(HERE, "insights"), exist_ok=True)
    p = os.path.join(HERE, "insights", now.strftime("%Y-%m-%d") + ".json")
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
    print("wrote", p, len(rows), "reels")


if __name__ == "__main__":
    main()
