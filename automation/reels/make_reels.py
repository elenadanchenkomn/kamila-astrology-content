"""Reels Камилы: вертикальные ролики 1080×1920 из текстовых сцен.

Запуск:  python3 automation/reels/make_reels.py [--only KEY] [--queue]
  • рисует ролики в images/reels/<серия>/<key>.mp4 (видео H.264 + тихий эмбиент, сгенерированный кодом);
  • с --queue пишет задания в captions/<серия>/queue.json для публикатора (Instagram Reels + Facebook).

Все числа считаются здесь же, по тем же правилам, что numerology.py бота:
  персональный год = r9(сумма цифр дня + сумма цифр месяца + сумма цифр года); персональный месяц = r9(год + месяц).
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = Path(__file__).parent / "fonts"
SERIES = "2026-12-reels"
OUT = ROOT / "images" / "reels" / SERIES
W, H, FPS = 1080, 1920, 30

NAVY = (13, 21, 46)
NAVY2 = (28, 40, 82)
GOLD = (226, 194, 124)
CREAM = (244, 236, 218)
SOFT = (214, 204, 184)
HANDLE = "@kamila_astrolog"

MONTHS = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август",
          "сентябрь", "октябрь", "ноябрь", "декабрь"]


# ---------------- нумерология (как в numerology.py) ----------------

def dsum(n) -> int:
    return sum(int(c) for c in str(n) if c.isdigit())


def r9(n: int) -> int:
    while n > 9:
        n = dsum(n)
    return n


def months_of(py: int) -> dict:
    """Персональные месяцы 2027 для персонального года py → {число месяца: [названия]}."""
    out: dict = {}
    for m in range(1, 13):
        out.setdefault(r9(py + m), []).append(MONTHS[m - 1])
    return out


YEAR = {   # тема персонального года (как на /ru/2027)
    1: ("Год начал", "Стартует новый девятилетний цикл. То, что начнёте сейчас, будет расти девять лет."),
    2: ("Год партнёрства", "Результаты приходят через людей рядом — через союз, а не натиск."),
    3: ("Год самовыражения", "Общение, творчество и видимость. Хорошо заявлять о себе и учиться."),
    4: ("Год фундамента", "Работа, порядок, режим. Скучные дела дадут опору на годы вперёд."),
    5: ("Год перемен", "Свобода, поездки, новые люди. Главный навык года — гибкость."),
    6: ("Год семьи", "Дом, любовь и забота о близких. В центре — отношения."),
    7: ("Год глубины", "Учёба, анализ и отдых. Меньше суеты, больше смысла."),
    8: ("Год результата", "Карьера и деньги. Приходят плоды прежних усилий."),
    9: ("Год завершений", "Итоги и расчистка. Освобождается место для нового цикла."),
}


# ---------------- рисование ----------------

_fc: dict = {}


def font(kind: str, size: int, weight: str = "Regular"):
    key = (kind, size, weight)
    if key not in _fc:
        f = ImageFont.truetype(str(FONTS / {"serif": "PlayfairDisplay.ttf", "italic": "PlayfairDisplay-Italic.ttf",
                                              "sans": "Montserrat.ttf"}[kind]), size)
        try:
            f.set_variation_by_name(weight)
        except Exception:  # noqa: BLE001
            pass
        _fc[key] = f
    return _fc[key]


def wrap(d: ImageDraw.ImageDraw, text: str, f, width: int) -> list:
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            t = f"{cur} {w}".strip()
            if d.textlength(t, font=f) <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def background(seed: int) -> np.ndarray:
    """Звёздное небо чуть больше кадра — для медленного сдвига. BGR uint8."""
    bw, bh = W + 120, H + 200
    y = np.linspace(0, 1, bh, dtype=np.float32)[:, None]
    top, bot = np.array(NAVY2[::-1], np.float32), np.array(NAVY[::-1], np.float32)
    img = (top * (1 - y)[..., None] + bot * y[..., None]).repeat(bw, axis=1).astype(np.uint8)
    rnd = random.Random(seed)
    stars = np.zeros_like(img)
    for _ in range(int(bw * bh / 3800)):
        x, yy = rnd.randrange(bw), rnd.randrange(bh)
        r = rnd.choice([1, 1, 1, 2, 2, 3])
        a = rnd.uniform(0.35, 0.95)
        cv2.circle(stars, (x, yy), r, tuple(int(c * a) for c in GOLD[::-1]), -1, lineType=cv2.LINE_AA)
    glow = cv2.GaussianBlur(cv2.resize(stars, (bw // 4, bh // 4)), (0, 0), 3)
    glow = cv2.resize(glow, (bw, bh))
    img = cv2.add(img, stars)
    img = cv2.addWeighted(img, 1.0, glow, 0.8, 0)
    # тонкая орбита
    ov = img.copy()
    cv2.circle(ov, (bw // 2, int(bh * 0.40)), 430, GOLD[::-1], 2, lineType=cv2.LINE_AA)
    cv2.circle(ov, (bw // 2, int(bh * 0.40)), 330, GOLD[::-1], 1, lineType=cv2.LINE_AA)
    return cv2.addWeighted(ov, 0.22, img, 0.78, 0)


def scene_layer(sc: dict) -> np.ndarray:
    """Сцена → RGBA-слой с текстом (premultiplied не нужен: смешиваем по альфе)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, width = 100, W - 200
    blocks = []   # (lines, font, colour, line_height, gap_after)
    if sc.get("label"):
        f = font("sans", 36, "Medium")
        blocks.append(([sc["label"].upper()], f, GOLD, 50, 40))
    if sc.get("huge"):
        f = font("serif", 420)
        blocks.append(([sc["huge"]], f, GOLD, 430, 30))
    if sc.get("big"):
        size = sc.get("big_size", 150)
        f = font("serif", size)
        while True:
            lines = wrap(d, sc["big"], f, width)
            if len(lines) <= sc.get("big_lines", 3) or size <= 80:
                break
            size -= 8
            f = font("serif", size)
        blocks.append((lines, f, CREAM, int(size * 1.12), 40))
    if sc.get("title"):
        f = font("serif", 84)
        blocks.append((wrap(d, sc["title"], f, width), f, CREAM, 100, 36))
    if sc.get("accent"):
        f = font("italic", 62)
        blocks.append((wrap(d, sc["accent"], f, width), f, GOLD, 80, 36))
    if sc.get("text"):
        f = font("sans", 50)
        blocks.append((wrap(d, sc["text"], f, width), f, SOFT, 72, 30))
    if sc.get("rows"):
        f1, f2 = font("sans", 42, "Medium"), font("serif", 70)
        rows = []
        for k, v in sc["rows"]:
            rows.append(([k.upper()], f1, GOLD, 58, 4))
            rows.append((wrap(d, v, f2, width), f2, CREAM, 86, 34))
        blocks += rows
    total = sum(len(b[0]) * b[3] + b[4] for b in blocks)
    y = max(260, int(H * 0.44 - total / 2))
    for lines, f, col, lh, gap in blocks:
        for ln in lines:
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, y), ln, font=f, fill=col + (255,))
            y += lh
        y += gap
    # подпись внизу (в безопасной зоне, выше подписи Instagram)
    f = font("sans", 34, "Medium")
    tw = d.textlength(HANDLE, font=f)
    d.text(((W - tw) / 2, H - 470), HANDLE, font=f, fill=GOLD + (200,))
    return np.array(im)


def ambient(seconds: float, path: Path, seed: int):
    """Тихий эмбиент: мягкий аккорд с медленным дыханием. 44,1 кГц, стерео."""
    sr = 44100
    t = np.arange(int(seconds * sr)) / sr
    rnd = random.Random(seed)
    root = rnd.choice([110.0, 116.54, 123.47, 130.81])
    ratios = [1, 1.5, 2, 2.4, 3, 4.5]
    sig = np.zeros_like(t)
    for i, r in enumerate(ratios):
        lfo = 0.55 + 0.45 * np.sin(2 * math.pi * (0.07 + 0.03 * i) * t + rnd.random() * 6)
        sig += np.sin(2 * math.pi * root * r * t + rnd.random() * 6) * lfo / (1 + i * 0.6)
    # «искры»: редкие тихие колокольчики
    for k in range(int(seconds / 2.5)):
        st = rnd.uniform(0.5, seconds - 1.5)
        f0 = root * rnd.choice([4, 4.5, 6, 8])
        env = np.where(t >= st, np.exp(-(t - st) * 2.2), 0)
        sig += 0.35 * np.sin(2 * math.pi * f0 * t) * env
    fade = np.minimum(1, np.minimum(t / 1.2, (seconds - t) / 1.2))
    sig = sig / np.max(np.abs(sig)) * 0.22 * fade
    left = sig
    right = np.roll(sig, int(0.012 * sr))
    pcm = (np.stack([left, right], 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def render(key: str, scenes: list, seed: int) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{key}.mp4"
    bg = background(seed)
    layers = [scene_layer(s) for s in scenes]
    durs = [s.get("dur", 3.0) for s in scenes]
    total = sum(durs)
    nframes = int(total * FPS)
    wav = OUT / f"{key}.wav"
    ambient(total, wav, seed)
    starts = np.cumsum([0] + durs[:-1])
    proc = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)
    alphas = [(l[..., 3:4].astype(np.float32) / 255.0) for l in layers]
    rgbs = [l[..., :3][..., ::-1].astype(np.float32) for l in layers]
    for i in range(nframes):
        t = i / FPS
        # медленный дрейф неба
        px = int(60 + 50 * math.sin(t * 0.25))
        py = int(200 * t / total)
        frame = bg[py:py + H, px:px + W].astype(np.float32)
        for k, st in enumerate(starts):
            d = durs[k]
            local = t - st
            if local < -0.01 or local > d + 0.35:
                continue
            a_in = min(1.0, max(0.0, local / 0.45))
            a_out = 1.0 if k == len(starts) - 1 else min(1.0, max(0.0, (d + 0.35 - local) / 0.35))
            a = a_in * a_out
            if a <= 0:
                continue
            shift = int((1 - a_in) * 24)
            al = alphas[k] * a
            rgb = rgbs[k]
            if shift:
                al = np.roll(al, shift, axis=0)
                rgb = np.roll(rgb, shift, axis=0)
            frame = frame * (1 - al) + rgb * al
        proc.stdin.write(frame.astype(np.uint8).tobytes())
    proc.stdin.close()
    proc.wait()
    wav.unlink(missing_ok=True)
    return out


# ---------------- серия ----------------

CTA = {"label": "Ваш год — бесплатно", "title": "Посчитайте свой персональный год по дате рождения",
       "accent": "ссылка в профиле", "dur": 3.2}


def year_reel(n: int) -> list:
    mo = months_of(n)
    head, desc = YEAR[n]
    love = sorted(set(mo.get(2, []) + mo.get(6, [])), key=MONTHS.index)
    return [
        {"label": "Персональный год 2027", "huge": str(n), "title": f"Ваш год — {n}?", "text": "Сохраните: здесь ваши лучшие месяцы", "dur": 2.8},
        {"label": f"Персональный год {n}", "title": head, "text": desc, "dur": 3.6},
        {"label": "Ваши месяцы 2027", "rows": [("Старт нового", ", ".join(mo.get(1, []))),
                                               ("Деньги и решения", ", ".join(mo.get(8, []))),
                                               ("Любовь и союзы", ", ".join(love))], "dur": 4.6},
        CTA,
    ]


def build() -> list:
    """(key, дата публикации МСК, сцены, подпись)."""
    tags = "#нумерология #персональныйгод #2027 #прогнозна2027 #матрицасудьбы #астрология"
    items = []
    items.append(("howto-personal-year", "2026-12-15", [
        {"label": "Нумерология", "big": "Ваш 2027 год за 10 секунд", "big_size": 130, "dur": 2.6},
        {"label": "Шаг 1", "title": "Сложите цифры дня и месяца рождения", "accent": "14.08 → 1 + 4 + 8 = 13", "dur": 3.4},
        {"label": "Шаг 2", "title": "Прибавьте цифры года", "accent": "13 + 2 + 0 + 2 + 7 = 24", "dur": 3.2},
        {"label": "Шаг 3", "title": "Сведите к одной цифре", "accent": "2 + 4 = 6 — год семьи", "dur": 3.2},
        {"label": "Какой год у вас?", "title": "Напишите свою цифру в комментариях", "accent": "а значение — в следующих роликах", "dur": 3.0},
    ], "Как посчитать свой персональный год 2027 за 10 секунд ✨\n\nСложите цифры дня и месяца рождения, прибавьте 2+0+2+7 и сведите к одной цифре. Например, 14.08: 1+4+8 = 13, 13+11 = 24, 2+4 = 6 — год семьи.\n\nКакая цифра получилась у вас? Пишите в комментариях 👇\nПодробный год по месяцам — бесплатно, ссылка в профиле.\n\n" + tags))
    items.append(("gift-2027", "2026-12-16", [
        {"label": "Подарок на Новый год", "big": "Не знаете, что подарить?", "big_size": 130, "dur": 2.6},
        {"label": "Идея", "title": "Личный прогноз на 2027 год", "text": "по дате рождения близкого человека — месяц за месяцем", "dur": 3.4},
        {"label": "В подарке", "rows": [("Разбор", "лучшие месяцы для денег, любви и новых начинаний"),
                                        ("Открытка", "с именем: для мессенджера и для печати")], "dur": 4.2},
        {"label": "Успеете к 31 декабря", "title": "Приходит на почту обычно за час", "accent": "ссылка в профиле", "dur": 3.2},
    ], "Подарок, к которому возвращаются весь год 🎁\n\nЛичный прогноз на 2027 по дате рождения близкого человека: тема года, лучшие месяцы для денег, любви и новых начинаний. И открытка с его именем — картинка для мессенджера и PDF для печати.\n\nНужна только дата рождения. Приходит на почту обычно в течение часа — успеете даже 31 декабря.\nСсылка в профиле.\n\n#подарокнановыйгод #чтоподарить #прогнозна2027 #нумерология #астрология"))
    for i, n in enumerate(range(1, 10)):
        day = 17 + i
        head = YEAR[n][0]
        items.append((f"year-{n}", f"2026-12-{day:02d}", year_reel(n),
                      f"Персональный год {n} в 2027: {head.lower()} ✨\n\n{YEAR[n][1]}\n\n"
                      f"Ваши месяцы: старт нового — {', '.join(months_of(n).get(1, []))}; деньги и решения — "
                      f"{', '.join(months_of(n).get(8, []))}.\n\nСохраните, чтобы не потерять. Не знаете свой год? "
                      f"Посчитайте бесплатно по дате рождения — ссылка в профиле.\n\n{tags}"))
    items.append(("universal-2027", "2026-12-26", [
        {"label": "Нумерология", "big": "2027 — год 11/2", "big_size": 140, "dur": 2.6},
        {"label": "Почему", "title": "2 + 0 + 2 + 7 = 11", "accent": "мастер-число, которое сводится к 2", "dur": 3.2},
        {"label": "Общий фон года", "rows": [("Тема", "союзы, доверие, договорённости"),
                                             ("Сила", "интуиция и командная работа")], "dur": 4.0},
        {"label": "А ваш год?", "title": "У каждого он свой — по дате рождения", "accent": "посчитать бесплатно: ссылка в профиле", "dur": 3.2},
    ], "2027 — универсальный год 11/2 ✨\n\n2+0+2+7 = 11 — мастер-число, которое сводится к 2. Общий фон года — союзы, доверие, договорённости, интуиция и командная работа.\n\nНо у каждого свой персональный год — он считается по дате рождения. Посчитать бесплатно — ссылка в профиле.\n\n" + tags))
    return items


def queue(items: list):
    qdir = ROOT / "captions" / SERIES
    qdir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for key, day, _, caption in items:
        media = [f"images/reels/{SERIES}/{key}.mp4"]
        when = f"{day}T19:30+03:00"
        jobs.append({"key": f"reel-{key}-ig", "network": "instagram", "type": "REEL", "date": when,
                     "media": media, "text": caption})
        jobs.append({"key": f"reel-{key}-fb", "network": "facebook", "type": "POST", "date": when,
                     "media": media, "text": caption.split("\n\n#")[0]})
    (qdir / "queue.json").write_text(json.dumps({"publisher": "github", "account": "main",
                                                 "jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"очередь: {qdir.relative_to(ROOT)}/queue.json, заданий {len(jobs)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--queue", action="store_true")
    a = ap.parse_args()
    items = build()
    for i, (key, _, scenes, _) in enumerate(items):
        if a.only and key != a.only:
            continue
        p = render(key, scenes, seed=1000 + i)
        print(f"🎬 {p.relative_to(ROOT)}  {p.stat().st_size // 1024} КБ")
    if a.queue:
        queue(items)
