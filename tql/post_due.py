#!/usr/bin/env python3
"""Publish queued @tiny_quiet_life Reels whose Berlin-time slot has arrived.

Queue: tql/queue/YYYY-MM-DD/HHMM.mp4 + HHMM.json ({"caption": "..."}).
Only videos the owner approved are committed to the queue. Posted items are logged in tql/posted.json.
Every Reel is published with Meta's AI label (is_ai_generated=true).
Upload uses the resumable endpoint, so no public hosting of the video is needed.
Safety (anti-spam): at most ONE post per run, at least MIN_GAP_H hours after the previous post, no catch-up
bursts (a missed slot is skipped, not posted later), every file is identified by its SHA-256 and never posted
twice, transient API errors retry with exponential backoff, and the container is created only at publish time.
Env: IG_TOKEN (Unified-login access token for the account), IG_USER_ID (Instagram account id).
"""
import hashlib, json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

VER = "v25.0"
API = f"https://graph.facebook.com/{VER}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{VER}"
HERE = os.path.dirname(os.path.abspath(__file__))
EXPECTED_USERNAME = "tiny_quiet_life"  # hard whitelist: never post to any other account
LATE_LIMIT_MIN = 90   # a slot more than 90 min overdue is skipped, never posted late
MIN_GAP_H = 3         # never two posts closer than this


def call(method, path, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    req = urllib.request.Request(url + "?" + data.decode()) if method == "GET" else \
        urllib.request.Request(url, data=data, method="POST")
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode()[:500]
            if e.code < 500 and e.code != 429:
                sys.exit(f"API error {e.code} on {path}: {body}")  # client error: retrying won't help
            print(f"transient {e.code} on {path}, retry {attempt + 1}")
        except urllib.error.URLError as e:
            print(f"network error on {path}: {e}, retry {attempt + 1}")
        time.sleep(15 * 2 ** attempt)  # 15, 30, 60, 120, 240 s
    sys.exit(f"giving up on {path}")


def check_account():
    ig = os.environ["IG_USER_ID"]
    name = call("GET", ig, fields="username").get("username")
    if name != EXPECTED_USERNAME:
        sys.exit(f"ABORT: IG_USER_ID {ig} is @{name}, not @{EXPECTED_USERNAME}; nothing posted")
    return ig


def publish(ig, path, caption):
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
    posted_hashes = {v["sha256"] for v in log.values() if isinstance(v, dict) and "sha256" in v}
    last = max((v["at"] for v in log.values() if isinstance(v, dict) and "at" in v), default=None)
    if last and (now - datetime.fromisoformat(last)).total_seconds() < MIN_GAP_H * 3600:
        print("last post was less than", MIN_GAP_H, "h ago; waiting"); return
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".mp4"):
            continue
        key = f"{day}/{f}"
        slot = int(f[:2]) * 60 + int(f[2:4])
        if key in log or slot > mins_now:
            continue
        if mins_now - slot > LATE_LIMIT_MIN:
            print("skipping overdue", key); log[key] = "skipped-overdue"; continue
        path = os.path.join(folder, f)
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if digest in posted_hashes:
            print("already posted this exact file, skipping", key); log[key] = {"skipped": "duplicate", "sha256": digest}; continue
        meta = json.load(open(os.path.join(folder, f[:-4] + ".json"), encoding="utf-8"))
        ig = check_account()  # verify the account before anything is locked or uploaded
        # lock before publishing, so a crash or retry can never post the same video twice
        log[key] = {"sha256": digest, "status": "publishing", "at": now.isoformat()}
        json.dump(log, open(logp, "w"), indent=1)
        print("publishing", key)
        log[key]["id"] = publish(ig, path, meta["caption"]); log[key]["status"] = "published"
        print("published media id", log[key]["id"])
        break  # one post per run, never a burst
    json.dump(log, open(logp, "w"), indent=1)


if __name__ == "__main__":
    main()
