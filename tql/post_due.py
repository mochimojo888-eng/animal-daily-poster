#!/usr/bin/env python3
"""Publish queued @tiny_quiet_life Reels whose Berlin-time slot has arrived.

Queue: tql/queue/YYYY-MM-DD/HHMM.mp4 + HHMM.json ({"caption": "..."}).
Only videos the owner approved are committed to the queue. Posted items are logged in tql/posted.json.
Every Reel is published with Meta's AI label (is_ai_generated=true).
Upload uses the resumable endpoint, so no public hosting of the video is needed.
Env: IG_TOKEN (Unified-login access token for the account), IG_USER_ID (Instagram account id).
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

VER = "v25.0"
API = f"https://graph.facebook.com/{VER}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{VER}"
HERE = os.path.dirname(os.path.abspath(__file__))
LATE_LIMIT_MIN = 120  # a slot more than 2 h overdue is skipped instead of posted late


def call(method, path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    req = urllib.request.Request(url + "?" + data.decode()) if method == "GET" else \
        urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error {e.code} on {path}: {e.read().decode()[:500]}")


def publish(path, caption):
    ig = os.environ["IG_USER_ID"]
    c = call("POST", f"{ig}/media", media_type="REELS", upload_type="resumable",
             caption=caption, share_to_feed="true", is_ai_generated="true")["id"]
    body = open(path, "rb").read()
    req = urllib.request.Request(f"{RUPLOAD}/{c}", data=body, method="POST", headers={
        "Authorization": f"OAuth {os.environ['IG_TOKEN']}", "offset": "0", "file_size": str(len(body))})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            print("upload:", r.read().decode()[:200])
    except urllib.error.HTTPError as e:
        sys.exit(f"upload error {e.code}: {e.read().decode()[:500]}")
    for _ in range(30):  # up to ~10 min of processing
        time.sleep(20)
        st = call("GET", c, fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit(f"container {c} failed: {st}")
    else:
        sys.exit(f"container {c} not ready in time")
    return call("POST", f"{ig}/media_publish", creation_id=c)["id"]


def main():
    now = datetime.now(ZoneInfo("Europe/Berlin"))
    day = now.strftime("%Y-%m-%d")
    folder = os.path.join(HERE, "queue", day)
    if not os.path.isdir(folder):
        print("nothing queued for", day); return
    logp = os.path.join(HERE, "posted.json")
    log = json.load(open(logp)) if os.path.exists(logp) else {}
    mins_now = now.hour * 60 + now.minute
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".mp4"):
            continue
        key = f"{day}/{f}"
        slot = int(f[:2]) * 60 + int(f[2:4])
        if key in log or slot > mins_now:
            continue
        if mins_now - slot > LATE_LIMIT_MIN:
            print("skipping overdue", key); log[key] = "skipped-overdue"; continue
        meta = json.load(open(os.path.join(folder, f[:-4] + ".json"), encoding="utf-8"))
        print("publishing", key)
        log[key] = publish(os.path.join(folder, f), meta["caption"])
        print("published media id", log[key])
        json.dump(log, open(logp, "w"), indent=1)
    json.dump(log, open(logp, "w"), indent=1)


if __name__ == "__main__":
    main()
