# Brain Quiz Reels

Approved quiz videos go to `queue/YYYY-MM-DD/HH.mp4` (+ `HH.json` caption).
`Post due Reels` runs hourly and publishes each video at its Berlin-time slot (08, 10, … 22).
Videos are served publicly through GitHub Pages because the Instagram API fetches them by URL.

Secrets: `IG_TOKEN` (token from App Dashboard > API setup with Unified login), `IG_USER_ID` (the Instagram account id shown there). Optional `GH_PAT` for the manual token-refresh workflow.
Pages URL: https://mochimojo888-eng.github.io/brain-quiz-reels (set in post.yml).

## Generator
`python generator/make_day.py YYYY-MM-DD queue/YYYY-MM-DD generator/used_wissen.json` renders a day's 8 videos (needs ffmpeg + Pillow).
