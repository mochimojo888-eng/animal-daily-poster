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
_LOGO = {}
def logo(px):
    if px not in _LOGO:
        im = Image.open(LOGO_PATH).convert("RGBA").resize((px, px), Image.LANCZOS)
        m = Image.new("L", (px * 4, px * 4), 0); ImageDraw.Draw(m).ellipse((0, 0, px * 4, px * 4), fill=255)
        im.putalpha(m.resize((px, px), Image.LANCZOS)); _LOGO[px] = im
    return _LOGO[px]
THEMES = {"math": ((24, 32, 72), (255, 196, 0)),
          "logic": ((18, 70, 60), (120, 255, 200)),
          "memory": ((70, 20, 70), (255, 130, 220)),
          "picmem": ((90, 30, 20), (255, 160, 90)),
          "diff": ((20, 50, 90), (110, 200, 255)),
          "wissen": ((15, 75, 95), (255, 215, 80))}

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
        return {"kind": "picmem", "grid": grid, "t": target, "q": [f"Wie viele {PLURAL[target]} waren es?"],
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
    w = r.choice(WISSEN); e, q, opts, k, why = w[:5]
    return {"kind": "wissen", "emoji": e, "q": [q], "opts": opts, "ci": k, "a": opts[k],
            "why": why, "think": 7, "ans": 6, "zh": w[5] if len(w) > 5 else None}

def is_cjk(text): return any(ord(c) >= 0x2E80 for c in str(text))

def latin(text, f):
    """Digits/Latin-only text always uses the Latin hand font (the Chinese font's Latin glyphs are odd)."""
    return FONT_DE if not is_cjk(text) else f

def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in (list(text) if is_cjk(text) else text.split()):
        t = (cur + w) if is_cjk(text) else (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    for i in range(1, len(lines)):   # Chinese: never start a line with punctuation
        while lines[i] and lines[i][0] in "？，。！：、）%":
            lines[i - 1] += lines[i][0]; lines[i] = lines[i][1:]
    return [l for l in lines if l]

# ---- "Karoheft" look: German squared school paper, marker highlighter, pencil timer, red teacher pen ----
FHEAD = os.path.join(HERE, "fonts", "PatrickHand.ttf")  # one hand-written family everywhere
FHAND = os.path.join(HERE, "fonts", "PatrickHand.ttf")
FNOTE = FHEAD
PAPER, GRIDC, MARGIN, INK, RED = (248, 246, 238), (199, 216, 233), (232, 128, 128), (28, 35, 64), (208, 36, 36)
HIGHLIGHT = {"math": (255, 226, 70), "logic": (140, 230, 160), "memory": (255, 160, 205),
             "picmem": (255, 186, 110), "diff": (140, 205, 255), "wissen": (200, 180, 255)}
LABEL = {"math": "Kopfrechnen", "logic": "Logik", "memory": "Zahlengedächtnis", "picmem": "Bildgedächtnis",
         "diff": "Finde den Unterschied", "wissen": "Alltagswissen"}
_BASE = {}

def jitter_line(d, pts, fill, width, seed, amp=3):
    r = random.Random(seed); out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        for t in range(9):
            f = t / 8
            out.append((x1 + (x2 - x1) * f + r.uniform(-amp, amp), y1 + (y2 - y1) * f + r.uniform(-amp, amp)))
    d.line(out, fill=fill, width=width, joint="curve")

def hand_box(d, box, fill, width, seed):
    x1, y1, x2, y2 = box
    jitter_line(d, [(x1 - 4, y1), (x2 + 3, y1 + 2), (x2, y2 + 4), (x1 + 2, y2 - 1), (x1, y1 - 5)], fill, width, seed, 2)

def hand_ring(d, box, fill, width, seed):
    import math
    r = random.Random(seed); x1, y1, x2, y2 = box
    cx, cy, rx, ry = (x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) / 2, (y2 - y1) / 2
    pts = []
    for k in range(64):
        a = -1.2 + 2 * math.pi * 1.12 * k / 63; g = 1 + r.uniform(-0.025, 0.025) + 0.05 * k / 63
        pts.append((cx + rx * g * math.cos(a), cy + ry * g * math.sin(a)))
    d.line(pts, fill=fill, width=width, joint="curve")

def tick(d, x, y, s, fill=RED, width=14):
    jitter_line(d, [(x, y), (x + s * .35, y + s * .4), (x + s, y - s * .55)], fill, width, int(x + y), 1)

def marker(im, box, color, seed):
    r = random.Random(seed); x1, y1, x2, y2 = box
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.polygon([(x1 + r.uniform(-6, 6), y1 + 6), (x2 + r.uniform(-6, 6), y1 + r.uniform(-4, 4)),
                (x2 + r.uniform(-6, 6), y2 - 4), (x1 + r.uniform(-6, 6), y2 + r.uniform(-4, 4))], fill=color + (150,))
    im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))

def base(kind):
    if (LANG, kind) not in _BASE:
        im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
        for x in range(0, W, 45): d.line((x, 0, x, H), fill=GRIDC, width=2)
        for y in range(0, H, 45): d.line((0, y, W, y), fill=GRIDC, width=2)
        d.line((92, 0, 92, H), fill=MARGIN, width=4); d.line((W - 92, 0, W - 92, H), fill=MARGIN, width=4)
        bf = font(FONT_DE, 42); lp = 62; x0 = 118   # brand, small, top left inside the margin
        im.paste(logo(lp), (x0, 78), logo(lp))
        if LANG == "zh": bf = font(FONT_ZH, 40)   # Chinese set (Xiaohongshu account)
        d.text((x0 + lp + 12, 109), "@补脑日记" if LANG == "zh" else "Brain Quiz", font=bf, fill=INK, anchor="lm")
        lab = (LABEL_ZH if LANG == "zh" else LABEL)[kind]
        lf = font(FHAND, 64); lw = d.textlength(lab, font=lf)
        marker(im, (W / 2 - lw / 2 - 26, 238, W / 2 + lw / 2 + 26, 318), HIGHLIGHT[kind], len(kind))
        d = ImageDraw.Draw(im)
        d.text((W // 2, 278), lab, font=lf, fill=INK, anchor="mm")
        if LANG != "zh": d.text((W // 2, 1856), HANDLE, font=font(FONT_DE, 44), fill=RED, anchor="mm")
        _BASE[(LANG, kind)] = im
    return _BASE[(LANG, kind)].copy(), HIGHLIGHT[kind]

def centered(d, lines, y, size, fill=INK, f=None):
    for i, ln in enumerate(lines):
        fp = latin(ln, f or FHAND); sz = size; ff = font(fp, sz)
        while d.textlength(ln, font=ff) > W - 230: sz -= 4; ff = font(fp, sz)
        d.text((W // 2, y + i * int(size * 1.25)), ln, font=ff, fill=fill, anchor="mm")

def pencil(d, cy, frac, n):
    """Pencil timer: the pencil gets shorter every second; the seconds are written next to it."""
    full = 490; body = max(40, int(full * frac)); x0 = W // 2 - full // 2 - 140
    d.rounded_rectangle((x0, cy - 26, x0 + 46, cy + 26), 10, fill=(240, 140, 160))           # eraser
    d.rectangle((x0 + 46, cy - 26, x0 + 66, cy + 26), fill=(170, 170, 178))                   # ferrule
    d.rectangle((x0 + 66, cy - 26, x0 + 66 + body, cy + 26), fill=(255, 200, 40))             # wood body
    d.line((x0 + 66, cy, x0 + 66 + body, cy), fill=(230, 170, 20), width=4)
    tx = x0 + 66 + body
    d.polygon([(tx, cy - 26), (tx + 70, cy), (tx, cy + 26)], fill=(238, 205, 160))
    d.polygon([(tx + 46, cy - 9), (tx + 70, cy), (tx + 46, cy + 9)], fill=INK)
    d.text((W // 2 + full // 2 + 100, cy), str(n), font=font(FONT_DE, 104), fill=INK, anchor="mm")

def draw_grid(im, grid, cols, x0, y0, cell, mark=None, hide=False, ring=None, seed=0):
    d = ImageDraw.Draw(im); px = int(cell * 0.70)
    for i, e in enumerate(grid):
        x, y = x0 + (i % cols) * cell, y0 + (i // cols) * cell
        d.rectangle((x + 8, y + 8, x + cell - 8, y + cell - 8), fill=(255, 255, 255))
        hand_box(d, (x + 8, y + 8, x + cell - 8, y + cell - 8), INK, 4 if i != mark else 9, seed + i)
        if hide:
            if i == mark: d.text((x + cell // 2, y + cell // 2), "?", font=font(FHEAD, int(cell * .55)), fill=RED, anchor="mm")
        else:
            im.paste(emoji(e, px), (x + (cell - px) // 2, y + (cell - px) // 2), emoji(e, px))
        if i == ring:
            hand_ring(d, (x - 14, y - 14, x + cell + 14, y + cell + 14), RED, 11, seed + i)

def answer_note(d, text, cy, size=120):
    FA = latin(text, FHEAD)
    f = font(FA, size); w = d.textlength(text, font=f)
    while w > 700: size -= 8; f = font(FA, size); w = d.textlength(text, font=f)
    d.text((W // 2, cy), text, font=f, fill=RED, anchor="mm")
    hand_ring(d, (W / 2 - w / 2 - 70, cy - size * .75, W / 2 + w / 2 + 70, cy + size * .75), RED, 9, len(text))
    tick(d, int(W / 2 + w / 2 + 70), int(cy - size * .55), 80)

def frame(q, phase, n=None):
    im, hl = base(q["kind"]); d = ImageDraw.Draw(im); T = q.get("think", 5)
    if q["kind"] == "diff":
        centered(d, q["q"], 450, 86)
        ring = q["pos"] if phase == "answer" else None
        draw_grid(im, q["grid"], 4, 290, 510, 125, ring=ring, seed=1)
        draw_grid(im, q["grid2"], 4, 290, 1055, 125, ring=ring, seed=2)
        d = ImageDraw.Draw(im)
        if phase == "think": pencil(d, 1665, n / T, n)
        else: d.text((W // 2, 1660), q["a"], font=font(FHEAD, 64), fill=RED, anchor="mm")
        return im
    if q["kind"] == "wissen":
        e = emoji(q["emoji"], 250); im.paste(e, (W // 2 - 125, 430), e)
        f = font(FHAND, 86 if LANG == "de" else 72); lines = wrap(d, q["q"][0], f, W - 240)
        for j, ln in enumerate(lines):
            d.text((W // 2, 780 + j * 96), ln, font=f, fill=INK, anchor="mm")
        y0 = 780 + len(lines) * 96 + 10
        for j, o in enumerate(q["opts"]):
            y = y0 + j * 140; ok = phase == "answer" and j == q["ci"]
            dim = phase == "answer" and not ok
            if ok: marker(im, (170, y + 10, 910, y + 110), hl, j); d = ImageDraw.Draw(im)
            op = latin(o, FHAND); of = font(op, 74 if op == FONT_DE else 64); sz = of.size
            while d.textlength(o, font=of) > 600: sz -= 3; of = font(op, sz)
            col = (178, 182, 192) if dim else INK
            d.text((190, y + 60), f"{'ABC'[j]})", font=font(FONT_DE, 74), fill=col, anchor="lm")
            d.text((280, y + 60), o, font=of, fill=col, anchor="lm")
            if ok: tick(d, 850, y + 55, 70)
        if phase == "think":
            pencil(d, y0 + 3 * 140 + 80, n / T, n)
        else:
            wf = font(FNOTE, 62 if LANG == "de" else 52)
            for j, ln in enumerate(wrap(d, q["why"], wf, W - 260)):
                d.text((W // 2, y0 + 3 * 140 + 55 + j * 66), ln, font=wf, fill=RED, anchor="mm")
        return im
    if q["kind"] == "picmem":
        if phase == "memo":
            centered(d, ["记住这些图片！" if LANG == "zh" else "Merk dir die Bilder!"], 480, 90)
            draw_grid(im, q["grid"], 3, 165, 580, 250, seed=3)
            pencil(ImageDraw.Draw(im), 1460, n / q["memo"], n)
            return im
        centered(d, q["q"], 480, 86)
        if phase == "think":
            draw_grid(im, q["grid"], 3, 165, 580, 250, mark=q.get("mark"), hide=True, seed=3)
            pencil(ImageDraw.Draw(im), 1460, n / T, n)
        else:
            draw_grid(im, q["grid"], 3, 165, 580, 250, mark=q.get("mark"), seed=3)
            answer_note(ImageDraw.Draw(im), q["a"], 1470, 100)
        return im
    if phase == "memo":
        centered(d, ["记住这些数字！" if LANG == "zh" else "Merk dir die Zahlen!"], 700, 90)
        centered(d, [q["show"]], 900, 170)
        pencil(d, 1180, n / q["memo"], n)
    else:
        centered(d, q["q"], 860 - 70 * (len(q["q"]) - 1), 120 if q["kind"] == "math" else 100, f=None)
        if phase == "think": pencil(d, 1180, n / T, n)
        else: answer_note(d, q["a"], 1180)
    return im

# ---- language layer: quizzes are generated once (German data) and rendered in "de" or "zh" ----
LANG = "de"
FONT_DE = FHEAD
FONT_ZH = os.path.join(HERE, "fonts", "ZCOOLKuaiLe.ttf")
LABEL_ZH = {"math": "心算", "logic": "逻辑推理", "memory": "数字记忆", "picmem": "图片记忆",
            "diff": "找不同", "wissen": "生活常识"}
EMOJI_ZH = {"🍎": "苹果", "🍌": "香蕉", "🍇": "葡萄", "🍓": "草莓", "🐶": "小狗", "🐱": "小猫", "🐸": "青蛙",
            "🦊": "狐狸", "🚗": "汽车", "🚲": "自行车", "⚽": "足球", "🎸": "吉他", "🌙": "月亮", "⭐": "星星",
            "🔑": "钥匙", "🎈": "气球", "🍕": "披萨", "🌵": "仙人掌", "🐢": "乌龟", "🍋": "柠檬"}
LEVEL_ZH = {"leicht": "简单", "mittel": "中等", "Genie": "天才"}
CTAS_ZH = {"comment": ("你的答案？写在评论区！", "你的答案是？写在评论区 👇"),
           "share": ("转给一个答不出来的朋友！", "转给一个答不出来的朋友 😏"),
           "save": ("收藏起来，过会儿再测一次！", "收藏起来，过会儿再测一次 📌"),
           "follow": ("关注我，每天都有新挑战！", "关注@补脑日记，每天都有新挑战 🧩"),
           "final": ("今天 {n} 题你答对了几题？", "今天的 {n} 题挑战结束！你答对了几题？写在评论区 👇")}

def set_lang(lang):
    global LANG, FHEAD, FHAND, FNOTE
    LANG = lang; FHEAD = FHAND = FNOTE = FONT_ZH if lang == "zh" else FONT_DE

def localize(q):
    """Return the quiz with its visible text in the current language."""
    if LANG != "zh": return q
    import re
    z = dict(q); k = q["kind"]; t = q["q"][0]
    if k == "logic": z["q"] = ["下一个数是？"] + q["q"][1:]
    elif k == "memory":
        m = re.findall(r"\d+", t)
        z["q"] = [f"第 {m[0]} 位和第 {m[1]} 位数字之和是？"] if t.startswith("Summe") else [f"第 {m[0]} 位数字是几？"]
    elif k == "picmem":
        if "t" in q: z["q"] = [f"刚才有几个{EMOJI_ZH[q['t']]}？"]
        else: z["q"] = ["标记的格子里是什么？"]; z["a"] = EMOJI_ZH[q["a_emoji"]]
    elif k == "diff":
        r_, c_ = re.findall(r"\d+", q["a"]); z["q"] = ["哪一格不一样？"]; z["a"] = f"第 {r_} 行，第 {c_} 列"
    elif k == "wissen" and q.get("zh"):
        zz = q["zh"]; z.update(q=[zz["q"]], opts=zz["opts"], a=zz["opts"][q["ci"]], why=zz["why"])
    return z

HOOKS = ["Schaffst du das in {t} Sekunden?", "Nur für schnelle Köpfe!", "Kurz das Hirn einschalten …",
         "Bist du heute hellwach?", "Gar nicht so leicht …", "Zeig, was du kannst!", "Bereit? Los geht's!",
         "Na, wie fit ist dein Kopf heute?"]
CTAS = {"comment": ("Deine Antwort? Ab in die Kommentare!", "Deine Antwort? Ab in die Kommentare 👇"),
        "share": ("Schick das jemandem, der das nicht schafft!", "Schick das jemandem, der das nicht schafft 😏"),
        "save": ("Speichern und später nochmal testen!", "Speicher dir das für später 📌"),
        "follow": ("Folge für die tägliche Challenge!", "Folge @brain_quizzzz für die tägliche Challenge 🧩"),
        "final": ("Wie viele von {n} hattest du heute richtig?",
                  "Das war Challenge {n}/{n}! Wie viele hattest du heute richtig? Schreib's in die Kommentare 👇")}

def level(q):
    if q["kind"] in ("picmem", "diff"): return "leicht"
    if q["kind"] == "memory" and q["q"][0].startswith("Summe"): return "Genie"
    if q["kind"] == "logic" and len(q["q"]) > 1 and q["q"][1].count("·") >= 2 and int(q["a"]) > 60: return "Genie"
    return "mittel"

def overlay(im, q, k):
    """Hook for the first 2 seconds, then the daily-challenge tag; rotating call to action at the bottom."""
    d = ImageDraw.Draw(im)
    if LANG == "zh":   # Chinese set: no hook line, just the challenge tag
        if "day_i" in q:
            d.text((W // 2, 362), f"每日挑战 {q['day_i']}/{q['day_n']}  ·  难度：{LEVEL_ZH[level(q)]}",
                   font=font(FHAND, 44), fill=(90, 96, 115), anchor="mm")
        d.text((W // 2, 1790), CTAS_ZH[q.get("cta", "comment")][0].format(n=q.get("day_n", 3)),
               font=font(FHAND, 54), fill=INK, anchor="mm")
        return im
    if k < 2:
        d.text((W // 2, 362), q.get("hook", HOOKS[0]).format(t=q.get("think", 5)), font=font(FHEAD, 52), fill=RED, anchor="mm")
    elif "day_i" in q:
        d.text((W // 2, 362), f"Tages-Challenge {q['day_i']}/{q['day_n']}  ·  Level: {level(q)}",
               font=font(FHAND, 44), fill=(90, 96, 115), anchor="mm")
    d.text((W // 2, 1790), CTAS[q.get("cta", "comment")][0].format(n=q.get("day_n", 3)), font=font(FHAND, 54), fill=INK, anchor="mm")
    return im

def render(q, out):
    q = localize(q)
    tmp = tempfile.mkdtemp(); segs = []
    def add(im, dur):
        overlay(im, q, len(segs))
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

# ---- captions: composed from phrase banks so no two days read the same (make_day logs them) ----
CAP_DE = {
 "head": ["🧠 Tages-Challenge {i}/{n} · Level: {lvl}", "Challenge {i} von {n} – Level {lvl} 🧠",
          "Rätsel {i}/{n} für heute · {lvl} 🧩", "Heute {i}/{n} · Schwierigkeit: {lvl} 🔥",
          "Runde {i} von {n} · Level {lvl} ⚡", "Kopf-Check {i}/{n} ({lvl}) 🧠"],
 "teaser": {
  "math": ["Nur im Kopf rechnen – kein Handy, kein Taschenrechner!", "Kopfrechnen unter Zeitdruck: Wie schnell bist du?",
           "Mathe-Moment: Schaffst du's vor dem Bleistift?", "Zahlen-Sprint! Bist du schneller als die Uhr?",
           "Einmal kurz rechnen, bitte 😅", "Wie fit ist dein Kopfrechnen heute?"],
  "logic": ["Erkennst du das Muster?", "Welche Regel steckt dahinter? 🤔", "Logik-Check: Was kommt als Nächstes?",
            "Muster finden, Zahl nennen – los!", "Nur für Leute, die gerne knobeln 🧩", "Die Reihe hat ein Geheimnis …"],
  "memory": ["Wie gut ist dein Zahlengedächtnis?", "3 Sekunden merken – dann zählt's!", "Gedächtnis-Test: Bleiben die Zahlen hängen?",
             "Kurz hinschauen, lange merken 👀", "Ziffern merken wie ein Profi?", "Dein Kurzzeitgedächtnis gegen die Uhr!"],
  "picmem": ["Fotografisches Gedächtnis? Beweis es! 📸", "Gut aufpassen – die Bilder verschwinden gleich!", "Wie viel merkst du dir in 4 Sekunden?",
             "Bilder-Gedächtnis-Test 👀", "Augen auf und merken!", "Hast du dir alles gemerkt?"],
  "diff": ["Finde den Unterschied – schneller als der Bleistift!", "Ein Feld ist anders. Welches? 👀", "Adleraugen gefragt 🦅",
           "Suchbild-Zeit! Wer findet's zuerst?", "Genau hinschauen lohnt sich 🔍", "Nur ein kleiner Unterschied …"],
  "wissen": ["Wusstest du das? 🤓", "Alltagswissen-Check: A, B oder C?", "Klingt einfach – ist es aber nicht!",
             "Hättest du's gewusst?", "Kleines Wissen, großer Aha-Effekt 💡", "Die Antwort überrascht viele!"]},
 "cta": {"comment": ["Deine Antwort? Ab in die Kommentare 👇", "Schreib deine Lösung in die Kommentare ✍️", "Kommentier deine Antwort, bevor du sie siehst 👇", "Was hast du? Sag's uns unten 👇"],
         "share": ["Schick das jemandem, der das nicht schafft 😏", "Teil das mit deinem schlausten Freund 🧠", "Markier jemanden, der das sofort weiß 👀", "Schick's an deine Rätsel-Buddys 📲"],
         "save": ["Speicher dir das für später 📌", "Speichern und morgen nochmal testen 📌", "Zum Merken: einfach speichern 📌", "Speichern, um Freunde später zu testen 📌"],
         "follow": ["Folge @brain_quizzzz für die tägliche Challenge 🧩", "Jeden Tag neue Rätsel – folg @brain_quizzzz 🧩", "Mehr davon? Folge @brain_quizzzz ✨", "Folge für dein tägliches Gehirnjogging 🧠"],
         "final": ["Das war Challenge {n}/{n}! Wie viele hattest du richtig? 👇", "Letzte Runde für heute – wie viele von {n} hast du geschafft? 👇",
                   "Finale! Schreib dein Ergebnis von heute: _/{n} 👇", "{n} von {n}? Verrat uns deinen Score 👇"]},
 "follow": ["Jeden Tag {n} neue Rätsel auf @brain_quizzzz 🧩", "Morgen gibt's neue Rätsel – folg @brain_quizzzz!", "Täglich frisches Gehirnjogging auf @brain_quizzzz 🧠",
            "Mehr Rätsel? @brain_quizzzz 🧩"],
 "tags": "#fyp #foryou #fürdich #viral #reels #quiz #rätsel #denksport #gehirnjogging #brainquiz",
 "kind_tags": {"math": "#kopfrechnen #mathe", "logic": "#logikrätsel #iqtest", "memory": "#gedächtnistraining",
               "picmem": "#gedächtnistraining", "diff": "#findedenfehler #suchbild", "wissen": "#allgemeinwissen #wusstestdu"}}
CAP_ZH = {
 "head": ["🧠 每日挑战 {i}/{n} · 难度：{lvl}", "今日第 {i}/{n} 题 · {lvl} 🧩", "补脑时间到！第 {i} 题（{lvl}）⏰",
          "今天的第 {i} 道题来啦 · 难度{lvl} ✨", "第 {i}/{n} 关 · {lvl}难度 🔥", "每日补脑 {i}/{n} · {lvl} 🧠"],
 "teaser": {
  "math": ["不许用计算器，心算挑战开始！", "数学好的朋友进来试试 🤔", "铅笔变短之前，你能算出来吗？", "口算速度大考验 ⏱️", "看看你的心算还在线吗？", "算对了算你厉害 😎"],
  "logic": ["找到规律了吗？🤔", "下一个数字是多少？", "这个规律有点意思…", "考验逻辑的时刻到了 🧩", "能看出门道的都是高手", "一眼看出规律算我输"],
  "memory": ["你的记忆力有多好？", "只看三秒，能记住吗？👀", "数字记忆小测试", "金鱼记忆还是过目不忘？🐟", "考考你的短时记忆", "记住这串数字再说！"],
  "picmem": ["过目不忘的人请举手 🙋", "图片马上消失，记住了吗？", "四秒钟能记住多少？", "看图记忆大挑战 👀", "眼睛和脑子都别偷懒！", "你能全部记住吗？"],
  "diff": ["找不同！比铅笔快才算赢", "有一格不一样，你发现了吗？👀", "火眼金睛来挑战 🔍", "眼力好的进来试试", "仔细看，差别很小哦", "找不同小游戏，开始！"],
  "wissen": ["这个你知道吗？🤓", "生活小常识，A、B 还是 C？", "看着简单，其实很多人答错", "涨知识的时候到了 💡", "答对了算你厉害！", "这个答案有点意外…"]},
 "cta": {"comment": ["你的答案是？评论区见 👇", "先别看答案，评论区写下你的选择 ✍️", "答案写在评论区，看看谁最快 👇", "你选的是哪个？评论告诉我 👇"],
         "share": ["转给一个答不出来的朋友 😏", "分享给你最聪明的朋友试试 🧠", "@一个肯定答错的朋友 👀", "发给闺蜜/兄弟一起挑战 📲"],
         "save": ["收藏起来，过会儿再测一次 📌", "先收藏，明天再考自己 📌", "收藏下来考考家人 📌", "码住，下次再挑战 📌"],
         "follow": ["关注@补脑日记，每天都有新挑战 🧩", "每天三道补脑题，记得关注我 ✨", "想要更多？关注@补脑日记 🧠", "关注我，一起每天补补脑 💪"],
         "final": ["今天的 {n} 题挑战结束！你答对了几题？👇", "最后一题啦～评论区晒出你的成绩 _/{n} 👇", "今日挑战完成！{n} 题你对了几道？👇", "收官题！你今天得了几分？👇"]},
 "follow": ["每天 {n} 道新题，关注@补脑日记 🧩", "明天还有新题，记得来哦 ✨", "每天补一补，脑子更灵光 🧠", "关注@补脑日记，一起每天动动脑"],
 "tags": "#解压 #烧脑 #记录 #知识以一种奇怪的方式入脑 #开心 #娱乐 #生活 #游戏 #脑洞大开",
 "kind_tags": {}}

def caption(q, salt=None):
    import hashlib
    n = q.get("day_n", 3); B = CAP_ZH if LANG == "zh" else CAP_DE
    salt = q.get("cap_salt", 0) if salt is None else salt
    seed = hashlib.sha256((LANG + json.dumps(q.get("q")) + str(q.get("day_i")) + str(salt)).encode()).hexdigest()
    r = random.Random(seed)
    lvl = LEVEL_ZH[level(q)] if LANG == "zh" else level(q)
    lines = []
    if "day_i" in q: lines.append(r.choice(B["head"]).format(i=q["day_i"], n=n, lvl=lvl))
    lines.append(r.choice(B["teaser"][q["kind"]]))
    lines.append(r.choice(B["cta"][q.get("cta", "comment")]).format(n=n))
    if q.get("cta") != "follow": lines.append(r.choice(B["follow"]).format(n=n))
    tags = " ".join(t for t in (B["kind_tags"].get(q["kind"], ""), B["tags"]) if t)
    return "\n".join(lines) + "\n\n" + tags

if __name__ == "__main__":
    out, n = sys.argv[1], int(sys.argv[2])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else None
    r = random.Random(seed); os.makedirs(out, exist_ok=True)
    gens = [gen_wissen, gen_math, gen_picmem, gen_logic, gen_wissen, gen_diff, gen_memory]; man = []
    for i in range(n):
        q = gens[i % len(gens)](r); fn = f"{i+1:03d}.mp4"
        render(q, os.path.join(out, fn)); man.append({"file": fn, "caption": caption(q), **q})
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), ensure_ascii=False, indent=2)
