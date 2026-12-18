#!/bin/bash
# Post today's due @tiny_quiet_life Reel (+ Story) from this Mac, using the same post_due.py as GitHub.
# Downloads only today's queue files. Keeps its own posted.json in ~/ig-post/tql (never posts the same slot twice).
# 2026-12-18: after each run, merges the local posted.json into the repo's tql/posted.json (only when something changed),
# plus the run's output in tql/mac_last_run.txt, so the cloud check can see what happened without calling Meta.
# Needs GH_TOKEN in ~/ig-check/.env: a fine-grained GitHub token for mochimojo888-eng/animal-daily-poster only,
# permission "Contents: Read and write".
set -e
R=mochimojo888-eng/animal-daily-poster
RAW=https://raw.githubusercontent.com/$R/main/tql
D=$(TZ=Europe/Berlin date +%F)
W=~/ig-post/tql; mkdir -p "$W/queue/$D"; cd "$W"
curl -sfL -o post_due.py "$RAW/post_due.py"
[ -f posted.json ] || curl -sfL -o posted.json "$RAW/posted.json"
for f in $(curl -sf "https://api.github.com/repos/$R/contents/tql/queue/$D" | grep '"name"' | cut -d'"' -f4); do
  [ -f "queue/$D/$f" ] || { echo "downloading $f"; curl -sfL -o "queue/$D/$f" "$RAW/queue/$D/$f"; }
done
source ~/ig-check/.env
echo "== $(date '+%F %H:%M') =="
set +e
python3 post_due.py 2>&1 | tee last_run.txt
RC=${PIPESTATUS[0]}
set -e
if [ -n "$GH_TOKEN" ]; then
  GH_TOKEN="$GH_TOKEN" REPO="$R" python3 - <<'PY' || echo "sync to GitHub failed (posting itself is not affected)"
import base64, json, os, urllib.request
api = f"https://api.github.com/repos/{os.environ['REPO']}/contents/tql/"
H = {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Accept": "application/vnd.github+json", "User-Agent": "tql-mac"}
def get(name):
    try:
        with urllib.request.urlopen(urllib.request.Request(api + name + "?ref=main", headers=H), timeout=30) as r:
            j = json.load(r); return base64.b64decode(j["content"]).decode(), j["sha"]
    except urllib.error.HTTPError as e:
        if e.code == 404: return None, None
        raise
def put(name, text, sha, msg):
    body = {"message": msg, "content": base64.b64encode(text.encode()).decode(), "branch": "main"}
    if sha: body["sha"] = sha
    urllib.request.urlopen(urllib.request.Request(api + name, data=json.dumps(body).encode(), headers=H, method="PUT"), timeout=30)
local = json.load(open("posted.json"))
text, sha = get("posted.json"); remote = json.loads(text) if text else {}
merged = {**remote, **local}
if merged != remote:
    put("posted.json", json.dumps(dict(sorted(merged.items())), indent=1, ensure_ascii=False) + "\n", sha, "Mac post log")
    _, sha2 = get("mac_last_run.txt")
    put("mac_last_run.txt", open("last_run.txt").read(), sha2, "Mac last run output")
    print("synced posted.json to GitHub")
PY
fi
exit $RC
