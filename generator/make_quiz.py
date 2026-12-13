#!/usr/bin/env python3
"""Generate brain-quiz Reels (1080x1920 MP4) with countdown + answer reveal.
Usage: make_quiz.py OUT_DIR N [--seed S]
Writes OUT_DIR/NNN.mp4 and OUT_DIR/manifest.json (caption per video)."""
import json, os, random, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FBRAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Fredoka.ttf")
HERE = os.path.dirname(os.path.abspath(__file__))
HANDLE = os.environ.get("IG_HANDLE", "@brain_quizzzz")
LOGO_PATH = os.environ.get("IG_LOGO", os.path.join(HERE, "assets", "logo.png"))
_LOGO = None
def logo(px):
    global _LOGO
    if _LOGO is None:
        im = Image.open(LOGO_PATH).convert("RGBA").resize((px, px), Image.LANCZOS)
        m = Image.new("L", (px * 4, px * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, px * 4, px * 4), fill=255)
        im.putalpha(m.resize((px, px), Image.LANCZOS)); _LOGO = im
    return _LOGO
THEMES = {"math": ((24, 32, 72), (255, 196, 0)),
          "logic": ((18, 70, 60), (120, 255, 200)),
          "memory": ((70, 20, 70), (255, 130, 220)),
          "picmem": ((90, 30, 20), (255, 160, 90)),
          "diff": ((20, 50, 90), (110, 200, 255)),
          "wissen": ((15, 75, 95), (255, 215, 80))}
LABEL = {"math": "KOPFRECHNEN", "logic": "LOGIK", "memory": "GEDÄCHTNIS", "picmem": "BILDGEDÄCHTNIS", "diff": "FINDE DEN UNTERSCHIED", "wissen": "ALLTAGSWISSEN"}

def font(p, s): return ImageFont.truetype(p, s)

def gen_math(r):
    t = r.choice(["mul_sub", "two_mul", "div"])
    if t == "mul_sub":
        a, b = r.randint(12, 29), r.randint(4, 9); c = r.randint(15, min(60, a * b - 5))
        op = r.choice(["+", "-"]); ans = a * b + c if op == "+" else a * b - c
        q = f"{a} × {b} {op} {c} = ?"
    elif t == "two_mul":
        a, b, c, d = r.randint(6, 15), r.randint(4, 9), r.randint(3, 9), r.randint(3, 9)
        if a * b < c * d: a, b, c, d = c, d, a, b
        ans = a * b - c * d; q = f"{a} × {b} − {c} × {d} = ?"
    else:
        b, k, c = r.randint(3, 9), r.randint(6, 25), r.randint(10, 40)
        ans = k + c; q = f"{b * k} ÷ {b} + {c} = ?"
    return {"kind": "math", "q": [q], "a": str(ans), "think": 6}

def gen_logic(r):
    t = r.choice(["incdiff", "sqplus", "dbl_plus", "alt", "interleave", "fib"])
    if t == "incdiff":
        s, d, k = r.randint(1, 10), r.randint(1, 4), r.randint(2, 3)
        seq = [s]
        for i in range(5): seq.append(seq[-1] + d + i * k)
    elif t == "sqplus":
        k, c = r.randint(2, 5), r.choice([-1, 1, 2, 3])
        seq = [(k + i) ** 2 + c for i in range(6)]
    elif t == "dbl_plus":
        s, c = r.randint(1, 4), r.choice([1, 2, 3, -1])
        seq = [s]
        for _ in range(5): seq.append(seq[-1] * 2 + c)
    elif t == "alt":
        s, a, b = r.randint(2, 9), r.randint(2, 4), r.randint(3, 9)
        seq = [s]
        for i in range(5): seq.append(seq[-1] * a if i % 2 == 0 else seq[-1] - b)
    elif t == "interleave":
        a, da, b, db = r.randint(1, 9), r.randint(2, 5), r.randint(20, 40), -r.randint(2, 4)
        seq = [a + (i // 2) * da if i % 2 == 0 else b + (i // 2) * db for i in range(7)]
    else:
        a, b = r.randint(2, 5), r.randint(3, 7); seq = [a, b]
        while len(seq) < 7: seq.append(seq[-1] + seq[-2])
    shown = seq[:-1][-6:]
    return {"kind": "logic", "q": ["Was kommt als Nächstes?", "  ·  ".join(map(str, shown[:3])),
            "  ·  ".join(map(str, shown[3:])) + "  ·  ?"], "a": str(seq[-1]), "think": 7}

def gen_memory(r):
    digits = [str(r.randint(0, 9)) for _ in range(7)]
    if r.random() < 0.5:
        p1, p2 = sorted(r.sample(range(1, 8), 2))
        q = [f"Summe der {p1}. und {p2}. Ziffer?"]; ans = int(digits[p1-1]) + int(digits[p2-1])
    else:
        pos = r.randint(2, 6); q = [f"Welche Ziffer stand an Stelle {pos}?"]; ans = digits[pos-1]
    return {"kind": "memory", "show": " ".join(digits), "q": q, "a": str(ans), "think": 5, "memo": 3}

EMOJI = {"🍎": "Apfel", "🍌": "Banane", "🍇": "Trauben", "🍓": "Erdbeere", "🐶": "Hund",
         "🐱": "Katze", "🐸": "Frosch", "🦊": "Fuchs", "🚗": "Auto", "🚲": "Fahrrad",
         "⚽": "Ball", "🎸": "Gitarre", "🌙": "Mond", "⭐": "Stern", "🔑": "Schlüssel",
         "🎈": "Ballon", "🍕": "Pizza", "🌵": "Kaktus", "🐢": "Schildkröte", "🍋": "Zitrone"}
PLURAL = {"🍎": "Äpfel", "🍌": "Bananen", "🍓": "Erdbeeren", "🐶": "Hunde", "🐱": "Katzen",
          "🐸": "Frösche", "🚗": "Autos", "⭐": "Sterne", "🎈": "Ballons", "🍋": "Zitronen"}
_EC = {}
def emoji(ch, px):
    if (ch, px) not in _EC:
        im = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((70, 70), ch.replace("\ufe0f", ""), font=ImageFont.truetype(
            "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109), embedded_color=True, anchor="mm")
        _EC[(ch, px)] = im.resize((px, px), Image.LANCZOS)
    return _EC[(ch, px)]

def gen_picmem(r):
    if r.random() < 0.5:
        target = r.choice(list(PLURAL)); n = r.randint(2, 4)
        others = r.sample([e for e in EMOJI if e != target], 9 - n)
        grid = [target] * n + others; r.shuffle(grid)
        return {"kind": "picmem", "grid": grid, "q": [f"Wie viele {PLURAL[target]} waren es?"],
                "a": str(n), "think": 5, "memo": 4}
    grid = r.sample(list(EMOJI), 9); pos = r.randrange(9)
    return {"kind": "picmem", "grid": grid, "mark": pos, "q": ["Was war im markierten Feld?"],
            "a": EMOJI[grid[pos]], "a_emoji": grid[pos], "think": 5, "memo": 4}

def gen_diff(r):
    pool = r.sample(list(EMOJI), 4)
    grid = [r.choice(pool) for _ in range(16)]; pos = r.randrange(16)
    g2 = grid[:]; g2[pos] = r.choice([e for e in pool if e != grid[pos]])
    row, col = pos // 4 + 1, pos % 4 + 1
    return {"kind": "diff", "grid": grid, "grid2": g2, "pos": pos, "q": ["Welches Feld ist anders?"],
            "a": f"Reihe {row}, Spalte {col}", "think": 8}

WISSEN = json.load(open(os.path.join(HERE, "wissen.json"), encoding="utf-8"))
def gen_wissen(r):
    e, q, opts, k, why = r.choice(WISSEN)
    return {"kind": "wissen", "emoji": e, "q": [q], "opts": opts, "ci": k, "a": opts[k],
            "why": why, "think": 7, "ans": 6}

def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]

def draw_grid(im, grid, cols, x0, y0, cell, acc, mark=None, hide=False, ring=None):
    d = ImageDraw.Draw(im); px = int(cell * 0.72)
    for i, e in enumerate(grid):
        x, y = x0 + (i % cols) * cell, y0 + (i // cols) * cell
        d.rounded_rectangle((x + 6, y + 6, x + cell - 6, y + cell - 6), 24,
                            fill=tuple(min(255, c + 25) for c in im.getpixel((5, 5))))
        if i == mark:
            d.rounded_rectangle((x + 6, y + 6, x + cell - 6, y + cell - 6), 24, outline=acc, width=10)
        if hide:
            if i == mark: d.text((x + cell // 2, y + cell // 2), "?", font=font(FB, int(cell * .5)), fill=acc, anchor="mm")
        else:
            im.paste(emoji(e, px), (x + (cell - px) // 2, y + (cell - px) // 2), emoji(e, px))
        if i == ring:
            d.ellipse((x - 4, y - 4, x + cell + 4, y + cell + 4), outline=(255, 60, 60), width=12)

def base(kind):
    bg, acc = THEMES[kind]
    im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    bf = font(FBRAND, 64); tw = d.textlength("Brain Quiz", font=bf); lp = 100
    x0 = int(W / 2 - (lp + 24 + tw) / 2)
    im.paste(logo(lp), (x0, 100), logo(lp))
    d.text((x0 + lp + 24, 150), "Brain Quiz", font=bf, fill=(255, 255, 255), anchor="lm")
    d.text((W // 2, 1855), HANDLE, font=font(FBRAND, 46), fill=acc, anchor="mm")
    pw = d.textlength(LABEL[kind], font=font(FB, 60)) / 2 + 70
    d.rounded_rectangle((W // 2 - pw, 230, W // 2 + pw, 330), 50, fill=acc)
    d.text((W // 2, 280), LABEL[kind], font=font(FB, 56), fill=bg, anchor="mm")
    d.text((W // 2, 1790), "Schreib deine Antwort in die Kommentare!", font=font(FR, 38),
           fill=(230, 230, 230), anchor="mm")
    return im, acc

def centered(d, lines, y, size, fill):
    for i, ln in enumerate(lines):
        sz = size; f = font(FB, sz)
        while d.textlength(ln, font=f) > W - 120: sz -= 4; f = font(FB, sz)
        d.text((W // 2, y + i * int(size * 1.4)), ln, font=f, fill=fill, anchor="mm")

def frame(q, phase, n=None):
    im, acc = base(q["kind"]); d = ImageDraw.Draw(im)
    if q["kind"] == "diff":
        bg = THEMES["diff"][0]
        centered(d, q["q"], 430, 80, (255, 255, 255))
        ring = q["pos"] if phase == "answer" else None
        draw_grid(im, q["grid"], 4, 290, 510, 125, acc, ring=ring)
        draw_grid(im, q["grid2"], 4, 290, 1060, 125, acc, ring=ring)
        if phase == "think":
            d.text((W // 2, 1670), str(n), font=font(FB, 90), fill=acc, anchor="mm")
        else:
            d.rounded_rectangle((240, 1620, 840, 1730), 40, fill=acc)
            d.text((W // 2, 1675), q["a"], font=font(FB, 54), fill=bg, anchor="mm")
        return im
    if q["kind"] == "wissen":
        bg = THEMES["wissen"][0]
        e = emoji(q["emoji"], 260); im.paste(e, (W // 2 - 130, 400), e)
        f = font(FB, 66); lines = wrap(d, q["q"][0], f, W - 140)
        for j, ln in enumerate(lines):
            d.text((W // 2, 760 + j * 84), ln, font=f, fill=(255, 255, 255), anchor="mm")
        y0 = 760 + len(lines) * 84 + 40
        for j, o in enumerate(q["opts"]):
            y = y0 + j * 150; ok = phase == "answer" and j == q["ci"]
            dim = phase == "answer" and not ok
            fill = acc if ok else tuple(min(255, c + (12 if dim else 30)) for c in bg)
            d.rounded_rectangle((140, y, 940, y + 120), 36, fill=fill)
            col = bg if ok else ((150, 170, 180) if dim else (255, 255, 255))
            d.text((200, y + 60), "ABC"[j], font=font(FB, 56), fill=acc if not ok else bg, anchor="mm")
            of = font(FB, 52); sz = 52
            while d.textlength(o, font=of) > 650: sz -= 3; of = font(FB, sz)
            d.text((260, y + 60), o, font=of, fill=col, anchor="lm")
        if phase == "think":
            d.text((W // 2, y0 + 3 * 150 + 70), str(n), font=font(FB, 100), fill=acc, anchor="mm")
        else:
            wf = font(FR, 42)
            for j, ln in enumerate(wrap(d, q["why"], wf, W - 200)):
                d.text((W // 2, y0 + 3 * 150 + 40 + j * 56), ln, font=wf, fill=(235, 240, 245), anchor="mm")
        return im
    if q["kind"] == "picmem":
        bg = THEMES["picmem"][0]
        if phase == "memo":
            centered(d, ["Merk dir die Bilder!"], 470, 80, (255, 255, 255))
            draw_grid(im, q["grid"], 3, 165, 580, 250, acc)
            d.text((W // 2, 1450), str(n), font=font(FB, 120), fill=(255, 255, 255), anchor="mm")
            return im
        centered(d, q["q"], 470, 80, (255, 255, 255))
        if phase == "think":
            draw_grid(im, q["grid"], 3, 165, 580, 250, acc, mark=q.get("mark"), hide=True)
            d.ellipse((W//2-100, 1370, W//2+100, 1570), outline=acc, width=12)
            d.text((W // 2, 1470), str(n), font=font(FB, 110), fill=acc, anchor="mm")
        else:
            draw_grid(im, q["grid"], 3, 165, 580, 250, acc, mark=q.get("mark"))
            d.rounded_rectangle((240, 1380, 840, 1580), 50, fill=acc)
            d.text((W // 2, 1430), "LÖSUNG", font=font(FB, 44), fill=bg, anchor="mm")
            d.text((W // 2, 1515), q["a"], font=font(FB, 80), fill=bg, anchor="mm")
        return im
    if phase == "memo":
        centered(d, ["Merk dir die Zahlen!"], 600, 80, (255, 255, 255))
        centered(d, [q["show"]], 900, 150, acc)
        centered(d, [str(n)], 1350, 140, (255, 255, 255))
    else:
        centered(d, q["q"], 800 - 70 * (len(q["q"]) - 1), 100, (255, 255, 255))
        if phase == "think":
            d.ellipse((W//2-130, 1200, W//2+130, 1460), outline=acc, width=14)
            d.text((W // 2, 1330), str(n), font=font(FB, 150), fill=acc, anchor="mm")
        else:
            d.rounded_rectangle((190, 1180, 890, 1480), 60, fill=acc)
            d.text((W // 2, 1250), "LÖSUNG", font=font(FB, 50), fill=THEMES[q["kind"]][0], anchor="mm")
            d.text((W // 2, 1380), q["a"], font=font(FB, 140), fill=THEMES[q["kind"]][0], anchor="mm")
    return im

def render(q, out):
    tmp = tempfile.mkdtemp(); segs = []
    def add(im, dur):
        p = os.path.join(tmp, f"{len(segs):03d}.png"); im.save(p); segs.append((p, dur))
    if "memo" in q:
        for n in range(q["memo"], 0, -1): add(frame(q, "memo", n), 1)
    for n in range(q["think"], 0, -1): add(frame(q, "think", n), 1)
    ad = q.get("ans", 3); add(frame(q, "answer"), ad)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for p, dur in segs: f.write(f"file '{p}'\nduration {dur}\n")
        f.write(f"file '{segs[-1][0]}'\n")
    total = sum(d for _, d in segs); ans_t = total - ad
    # audio: tick each second, chime at reveal
    ticks = "+".join(f"sin(2*PI*1000*t)*between(t,{i},{i}+0.06)" for i in range(int(ans_t)))
    aexpr = f"0.3*({ticks})+0.4*sin(2*PI*880*t)*between(t,{ans_t},{ans_t}+0.5)*exp(-3*(t-{ans_t}))"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
        "-f", "lavfi", "-i", f"aevalsrc='{aexpr}':s=44100:d={total}",
        "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k", "-t", str(total), "-movflags", "+faststart", out], check=True)

def caption(q):
    tags = {"math": "#kopfrechnen #mathe", "logic": "#logikrätsel #iqtest",
            "memory": "#gedächtnistraining #merkfähigkeit",
            "picmem": "#gedächtnistraining #bilderrätsel",
            "diff": "#findedenfehler #suchbild",
            "wissen": "#allgemeinwissen #wusstestdu"}[q["kind"]]
    return f"Schaffst du es, bevor die Zeit abläuft? 🧠⏱️ Schreib deine Antwort in die Kommentare 👇\nFolge @brain_quizzzz für tägliche Rätsel! 🧩\n\n{tags} #brainquiz #gehirnjogging #denksport #rätsel #quiz"

if __name__ == "__main__":
    out, n = sys.argv[1], int(sys.argv[2])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else None
    r = random.Random(seed); os.makedirs(out, exist_ok=True)
    gens = [gen_wissen, gen_math, gen_picmem, gen_logic, gen_wissen, gen_diff, gen_memory]; man = []
    for i in range(n):
        q = gens[i % len(gens)](r); fn = f"{i+1:03d}.mp4"
        render(q, os.path.join(out, fn)); man.append({"file": fn, "caption": caption(q), **q})
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), ensure_ascii=False, indent=2)
