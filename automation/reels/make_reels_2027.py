"""Серии Reels на 2027 год (с 26.12.2026, по анализу конкурентов в Instagram).

Запуск:  python3 automation/reels/make_reels_2027.py [--series birthday|signs|moon] [--only KEY] [--queue]

  • birthday — RU, 9 роликов «Родились 5, 14 или 23 числа? Ваш 2027» (@kamila_astrolog), 19:30 МСК с 27.12.
  • signs    — EN, 12 роликов «<Sign>, save these dates for 2027» (@kamila.ai.astrologer), 18:30 ET с 28.12.
  • moon     — EN, ролики к новолуниям и полнолуниям в стиле The Pattern, утром в день события, 09:00 ET.

Ролики рисует make_reels.py (те же сцены, фон и эмбиент). Даты Луны и Венеры считаются здесь же по Swiss Ephemeris.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import swisseph as swe

import make_reels as mr

ET = ZoneInfo("America/New_York")
RU_HANDLE, EN_HANDLE = "@kamila_astrolog", "@kamila.ai.astrologer"

# ---------------- RU: число дня рождения × год 2027 (11/2) ----------------
# Те же правила, что у рубрики «Рейтинг 2027» в боте: группы 1-5-7, 2-4-8, 3-6-9; число года 2027 = 2.

DAY = {   # число рождения: (образ, описание, отношение к году 2, что делать в 2027, слово-ключ)
    1: ("Лидер", "Вы привыкли решать сами и идти первым.",
        "Год-учитель", "2027 учит не тянуть всё одному. Лучшие результаты — в паре и в команде.",
        "Делегируйте и договаривайтесь"),
    2: ("Дипломат", "Вы чувствуете людей и умеете мирить.",
        "Ваш год", "Фон 2027 совпадает с вашим числом: люди сами идут навстречу, союзы складываются легко.",
        "Не растворяйтесь в чужих делах"),
    3: ("Творец", "Вы зажигаете идеями и словами.",
        "Год союзников", "Общение приводит нужных людей, но год просит доводить начатое до конца.",
        "Одна идея — один надёжный партнёр"),
    4: ("Строитель", "Вы надёжны и любите порядок.",
        "Год в гармонии", "2 и 4 из одной группы: договоры, совместные покупки, долгие союзы.",
        "Оформляйте договорённости письменно"),
    5: ("Искатель свободы", "Вам нужны движение и новые люди.",
        "Год-учитель", "Год тише, чем вы любите. Свобода приходит через партнёров: общие поездки и проекты.",
        "Не рвите связи на эмоциях"),
    6: ("Хранитель", "Вы держите семью и заботитесь о близких.",
        "Год любви", "Год 2 поддерживает отношения: хорошо мириться, съезжаться, укреплять семью.",
        "Заботьтесь и о себе"),
    7: ("Мыслитель", "Вам нужны тишина и смысл.",
        "Год-учитель", "Год зовёт к людям. Один глубокий разговор даст больше, чем десять знакомств.",
        "Выбирайте своих людей"),
    8: ("Стратег", "Вы умеете зарабатывать и управлять.",
        "Год в гармонии", "2 и 8 из одной группы: деньги через партнёрство и совместные проекты.",
        "Выбирайте партнёров по делам, а не по словам"),
    9: ("Мудрец", "Вы отдаёте много и чувствуете чужую боль.",
        "Год-учитель", "Год просит отпустить то, что держится только на вас, и принять помощь.",
        "Учитесь брать, а не только отдавать"),
}
MONTHS_GEN = ["январе", "феврале", "марте", "апреле", "мае", "июне", "июле", "августе", "сентябре",
              "октябре", "ноябре", "декабре"]


def birth_days(n: int) -> list:
    return [x for x in range(1, 32) if (x - 1) % 9 + 1 == n]


def strong_months(n: int) -> list:
    """Месяцы 2027, чьё универсальное число (2 + номер месяца → одна цифра) совпадает с числом рождения."""
    return [MONTHS_GEN[m - 1] for m in range(1, 13) if mr.r9(2 + m) == n]


def birthday_items() -> list:
    out = []
    start = date(2026, 12, 27)
    order = [5, 1, 8, 6, 3, 9, 2, 7, 4]   # сначала самые «комментируемые» числа
    for i, n in enumerate(order):
        days = birth_days(n)
        ds = ", ".join(map(str, days[:-1])) + " или " + str(days[-1])
        img, desc, rel, year, tip = DAY[n]
        months = strong_months(n)
        m_txt = " и ".join(months)
        m_nom = " и ".join(mr.MONTHS[MONTHS_GEN.index(m)] for m in months).capitalize()
        m_lab = "Сильные месяцы" if len(months) > 1 else "Сильный месяц"
        scenes = [
            {"label": "Нумерология 2027", "big": f"Родились {ds} числа?", "big_size": 140, "big_lines": 3,
             "accent": "вот каким будет ваш 2027", "dur": 2.8},
            {"label": f"Число рождения {n}", "title": img, "text": desc, "dur": 3.0},
            {"label": rel, "text": year, "dur": 4.0},
            {"label": "Сохраните", "rows": [(m_lab, m_nom), ("Совет года", tip)], "dur": 4.4},
            {"label": "А ваш личный год?", "title": "Напишите дату рождения в комментариях",
             "accent": "или посчитайте бесплатно — ссылка в профиле", "dur": 3.2},
        ]
        caption = (f"Родились {ds} числа? Ваш 2027 ✨\n\n"
                   f"Число рождения {n} — {img.lower()}. {desc}\n\n{year}\n\n"
                   f"{m_lab}: в {m_txt} — универсальное число месяца совпадает с вашим.\n"
                   f"Совет года: {tip.lower()}.\n\n"
                   "Это общий фон по дню рождения. Личный год считается по полной дате — напишите её в комментариях "
                   "или посчитайте бесплатно, ссылка в профиле 👇\n\n"
                   "#нумерология #2027 #прогнозна2027 #датарождения #числорождения #астрология")
        out.append((f"birthday-{n}", (start + timedelta(i)).isoformat(), scenes, caption))
    return out


# ---------------- EN: эфемериды ----------------

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn",
         "Aquarius", "Pisces"]
GLYPH = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"]


def _lon(jd, p):
    return swe.calc_ut(jd, p)[0][0]


def _lat(jd, p):
    return swe.calc_ut(jd, p)[0][1]


def _dt(jd) -> datetime:
    y, m, d, h = swe.revjul(jd)
    return (datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)).astimezone(ET)


def lunations(y0=2026, m0=12, d0=20, y1=2028) -> list:
    """[(New|Full, datetime ET, знак Луны, eclipse: bool)]"""
    jd, end = swe.julday(y0, m0, d0), swe.julday(y1, 1, 1)
    ph = lambda j: (_lon(j, swe.MOON) - _lon(j, swe.SUN)) % 360
    rel = lambda j, t: (ph(j) - t + 180) % 360 - 180
    out = []
    while jd < end:
        j2 = jd + 0.25
        for t in (0, 180):
            if rel(jd, t) < 0 <= rel(j2, t):
                lo, hi = jd, j2
                for _ in range(40):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if rel(mid, t) < 0 else (lo, mid)
                lat = abs(_lat(lo, swe.MOON))
                ecl = lat < (1.5 if t == 0 else 0.9)
                out.append(("New" if t == 0 else "Full", _dt(lo), SIGNS[int(_lon(lo, swe.MOON) // 30)], ecl))
        jd = j2
    return out


def venus_windows(year=2027) -> dict:
    """Знак → (вход, выход) Венеры, пересекающиеся с годом."""
    jd, end = swe.julday(year - 1, 10, 1), swe.julday(year + 1, 3, 1)
    s, since, out = int(_lon(jd, swe.VENUS) // 30), None, {}
    while jd < end:
        jd += 0.25
        s2 = int(_lon(jd, swe.VENUS) // 30)
        if s2 != s:
            t = _dt(jd)
            if since and (since.year == year or t.year == year):
                out.setdefault(SIGNS[s], []).append((since, t))
            s, since = s2, t
    return out


def fmt(d: datetime) -> str:
    return f"{d:%b} {d.day}"


def signs_items() -> list:
    lun = [l for l in lunations() if l[1].year == 2027]
    ven = venus_windows()
    out = []
    start = date(2026, 12, 28)
    order = list(range(9, 12)) + list(range(0, 9))   # с Козерога — сейчас его сезон
    for i, si in enumerate(order):
        sign = SIGNS[si]
        nm = next((l for l in lun if l[0] == "New" and l[2] == sign), None)
        fm = next((l for l in lun if l[0] == "Full" and l[2] == sign), None)
        vw = [w for w in ven.get(sign, []) if w[1].year >= 2027 and w[0].year <= 2027]
        rows = []
        cap_rows = []
        if nm:
            lab = "Solar eclipse" if nm[3] else "New Moon"
            rows.append((f"{lab} in {sign}", fmt(nm[1])))
            cap_rows.append(f"🌑 {lab} in {sign} — {fmt(nm[1])}: set intentions, start the thing")
        if fm:
            lab = "Lunar eclipse" if fm[3] else "Full Moon"
            rows.append((f"{lab} in {sign}", fmt(fm[1])))
            cap_rows.append(f"🌕 {lab} in {sign} — {fmt(fm[1])}: results, release, let it go")
        for a, b in vw[:1]:
            a2 = max(a, datetime(2027, 1, 1, tzinfo=ET))
            rows.append((f"Venus in {sign}", f"{fmt(a2)} – {fmt(b)}"))
            cap_rows.append(f"💗 Venus in {sign} — {fmt(a2)} to {fmt(b)}: your glow-up and love window")
        scenes = [
            {"label": "2027 · save this", "big": f"{sign},", "big_size": 170, "big_lines": 1,
             "accent": "save these dates for 2027", "dur": 2.8},
            {"label": f"{sign} · 2027", "rows": rows[:2], "dur": 4.4},
        ]
        if len(rows) > 2:
            scenes.append({"label": "Your love window", "rows": rows[2:],
                           "dur": 3.6})
        scenes.append({"label": "Go deeper", "title": "Your full 2027 by birth date",
                       "accent": "free reading — link in bio", "dur": 3.0})
        caption = (f"{sign} {GLYPH[si]} save these dates for 2027\n\n" + "\n".join(cap_rows) +
                   f"\n\nThese sky dates are the same for every {sign} Sun — your rising sign and birth chart add the "
                   "personal layer. Free reading by your birth date: link in bio.\n\n"
                   "Send this to your favorite " + sign + " 💫\n\n"
                   "For entertainment and self-reflection · Kamila is an AI astrologer.\n\n"
                   f"#{sign.lower()} #{sign.lower()}2027 #astrology2027 #horoscope #zodiac #newmoon #fullmoon #astrology")
        out.append((f"save-{sign.lower()}", (start + timedelta(i)).isoformat(), scenes, caption))
    return out


MOON_TEXT = {   # знак → (тема, «что делать»)
    "Capricorn": ("ambition, structure, the long game", "Write one 12-month goal. Then the first boring step."),
    "Leo": ("heart, play, being seen", "Say the thing you've been rehearsing. Wear the outfit."),
    "Aquarius": ("friends, future, freedom", "Unfollow what drains you. Text the friend who gets you."),
    "Virgo": ("body, routines, details", "Clear one drawer, one inbox, one habit that isn't working."),
    "Pisces": ("dreams, intuition, rest", "Sleep more. Journal the dream. Trust the quiet yes."),
    "Libra": ("relationships, balance, fairness", "Notice where you give more than you get. Rebalance gently."),
    "Aries": ("courage, new starts", "Start before you feel ready."),
    "Cancer": ("home, family, feelings", "Call home. Cook something slow. Feel it fully."),
}


def moon_items(limit=4) -> list:
    now = datetime(2026, 12, 27, tzinfo=ET)
    lun = [l for l in lunations() if l[1] > now][:limit]
    out = []
    for kind, t, sign, ecl in lun:
        theme, todo = MOON_TEXT.get(sign, ("", ""))
        what = (("Solar eclipse" if kind == "New" else "Lunar eclipse") if ecl else f"{kind} Moon")
        mood = ("Plant the seed." if kind == "New" else "Something comes to light.")
        scenes = [
            {"label": f"{fmt(t)} · {t:%-I:%M %p} ET", "big": what, "big_size": 150, "big_lines": 2,
             "accent": f"in {sign}", "dur": 2.8},
            {"label": "The energy", "title": mood, "text": f"This lunation is about {theme}.", "dur": 3.4},
            {"label": "Try this", "accent": todo, "dur": 3.6},
            {"label": "Every sign feels it differently", "title": "Your house, your story",
             "accent": "free birth chart — link in bio", "dur": 3.0},
        ]
        caption = (f"{what} in {sign} — {fmt(t)}, {t:%-I:%M %p} ET {'🌑' if kind == 'New' else '🌕'}\n\n"
                   f"{mood} This lunation is about {theme}.\n\nTry this: {todo}\n\n"
                   "Where it lands in your chart decides where you'll feel it most. Free birth chart: link in bio.\n\n"
                   "For entertainment and self-reflection · Kamila is an AI astrologer.\n\n"
                   f"#{kind.lower()}moon #{sign.lower()} #moonphases #astrology #lunarenergy #moonritual")
        out.append((f"moon-{t:%Y%m%d}-{kind.lower()}-{sign.lower()}", t.date().isoformat(), scenes, caption))
    return out


SERIES = {
    "birthday": dict(folder="2027-01-birthday", handle=RU_HANDLE, account=None, tz="+03:00", time="19:30",
                     items=birthday_items),
    "signs": dict(folder="2027-01-signs-en", handle=EN_HANDLE, account="en", tz="ET", time="18:30",
                  items=signs_items),
    "moon": dict(folder="2027-01-moon-en", handle=EN_HANDLE, account="en", tz="ET", time="09:00",
                 items=moon_items),
}


def when(cfg: dict, day: str) -> str:
    if cfg["tz"] == "ET":
        d = datetime.fromisoformat(f"{day}T{cfg['time']}").replace(tzinfo=ET)
        return d.isoformat(timespec="minutes")
    return f"{day}T{cfg['time']}{cfg['tz']}"


def queue(name: str, items: list):
    cfg = SERIES[name]
    qdir = mr.ROOT / "captions" / cfg["folder"]
    qdir.mkdir(parents=True, exist_ok=True)
    jobs = []
    for key, day, _, caption in items:
        media = [f"images/reels/{cfg['folder']}/{key}.mp4"]
        t = when(cfg, day)
        base = {"account": cfg["account"]} if cfg["account"] else {}
        jobs.append({"key": f"reel-{key}-ig", **base, "network": "instagram", "type": "REEL", "date": t,
                     "media": media, "text": caption})
        jobs.append({"key": f"reel-{key}-fb", **base, "network": "facebook", "type": "POST", "date": t,
                     "media": media, "text": caption.split("\n\n#")[0]})
    (qdir / "queue.json").write_text(json.dumps({"publisher": "github", "jobs": jobs}, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    print(f"очередь: captions/{cfg['folder']}/queue.json, заданий {len(jobs)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", choices=list(SERIES), required=True)
    ap.add_argument("--only")
    ap.add_argument("--queue", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    cfg = SERIES[a.series]
    items = cfg["items"]()
    if a.list:
        for key, day, scenes, caption in items:
            print(f"== {key} {when(cfg, day)}\n{json.dumps(scenes, ensure_ascii=False)}\n{caption}\n")
        raise SystemExit
    mr.HANDLE = cfg["handle"]
    mr.OUT = mr.ROOT / "images" / "reels" / cfg["folder"]
    for i, (key, _, scenes, _) in enumerate(items):
        if a.only and key != a.only:
            continue
        p = mr.render(key, scenes, seed=3000 + i + 100 * list(SERIES).index(a.series))
        print(f"🎬 {p.relative_to(mr.ROOT)}  {p.stat().st_size // 1024} КБ")
    if a.queue:
        queue(a.series, items)
