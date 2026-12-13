#!/usr/bin/env python3
"""Publish queued Reels whose Berlin-time slot has arrived.

Queue layout: queue/YYYY-MM-DD/HH.mp4 + queue/YYYY-MM-DD/HH.json ({"caption": "..."}).
Only approved videos are ever committed to queue/. Posted items are logged in posted.json.
Env: IG_TOKEN (Unified login token), IG_USER_ID (Instagram account id), PAGES_BASE (public URL of this repo's GitHub Pages).
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

API = os.environ.get("IG_API", "https://graph.facebook.com/v25.0")  # Unified login host
TOKEN = os.environ["IG_TOKEN"]
BASE = os.environ["PAGES_BASE"].rstrip("/")
LATE_LIMIT_H = 2  # skip a slot that is more than 2 h overdue instead of posting it late


def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error {e.code} on {path}: {e.read().decode()[:500]}")


def publish(video_url, caption):
    ig = os.environ.get("IG_USER_ID") or call("GET", "me", fields="user_id")["user_id"]
    c = call("POST", f"{ig}/media", media_type="REELS", video_url=video_url,
             caption=caption, share_to_feed="true")["id"]
    for _ in range(30):  # up to ~10 min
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
    log = json.load(open("posted.json")) if os.path.exists("posted.json") else {}
    folder = os.path.join("queue", day)
    if not os.path.isdir(folder):
        print("nothing queued for", day); return
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".mp4"):
            continue
        hh = int(f[:2]); key = f"{day}/{f}"
        if key in log or hh > now.hour:
            continue
        if now.hour - hh > LATE_LIMIT_H:
            print("skipping overdue", key); log[key] = "skipped-overdue"; continue
        meta = json.load(open(os.path.join(folder, f[:-4] + ".json"), encoding="utf-8"))
        url = f"{BASE}/queue/{day}/{f}"
        print("publishing", key, url)
        log[key] = publish(url, meta["caption"])
        print("published media id", log[key])
        json.dump(log, open("posted.json", "w"), indent=1)
    json.dump(log, open("posted.json", "w"), indent=1)


if __name__ == "__main__":
    main()
