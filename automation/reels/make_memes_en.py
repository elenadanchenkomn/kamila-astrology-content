"""EN-мемы в стиле Co–Star (с 26.12.2026): чёрный фон, белый текст, сухой юмор. По субботам 11:00 ET.
Запуск: python3 automation/reels/make_memes_en.py [--queue]"""
import argparse, json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
F = Path(__file__).parent / "fonts"
FOLDER = "2027-01-memes-en"
MEMES = [
    ("2027-is-a-2", "2027-01-02", ["2027 is a 2 year.", "", "Translation:", "you'll need other people.", "", "Sorry."],
     "2027 = 2+0+2+7 = 11 → 2. The year of partnerships, patience and teamwork. Lone wolves, we see you 🐺\n\nWhat's your personal year? Free numerology reading by birth date — link in bio."),
    ("capricorn-season", "2027-01-09", ["Capricorn season:", "", "color-coding the planner", "instead of using it."],
     "Sun in Capricorn until Jan 20. Tag the friend whose planner has a planner 📒\n\nFree birth chart — link in bio."),
    ("saturn-aries", "2027-01-16", ["Saturn in Aries:", "", "no shortcuts.", "", "Not even the one", "you're thinking of."],
     "Saturn stays in Aries into 2028: courage, but with homework. Which sign feels it most? Aries, Libra, Cancer, Capricorn — be honest 👀\n\nFree birth chart — link in bio."),
    ("aquarius-season", "2027-01-23", ["Aquarius season:", "", "detaching emotionally", "is now a personality."],
     "Sun in Aquarius from Jan 20 to Feb 18. Send this to your Aquarius (they'll reply in 3–5 business days) 💫\n\nFree birth chart — link in bio."),
]
TAIL = "\n\nFor entertainment and self-reflection · Kamila is an AI astrologer.\n\n#astrologymemes #zodiacmemes #astrology #horoscope #zodiac #costar"


def render(key, lines):
    W, H = 1080, 1350
    im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(F / "PlayfairDisplay.ttf"), 64)
    lh = 86; y = (H - lh * len(lines)) // 2 - 20
    for ln in lines:
        d.text((110, y), ln, font=f, fill=(245, 245, 245)); y += lh
    s = ImageFont.truetype(str(F / "Montserrat.ttf"), 30)
    d.text((110, H - 120), "@kamila.ai.astrologer", font=s, fill=(150, 150, 150))
    out = ROOT / "images" / "memes" / FOLDER / f"{key}.jpg"; out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=92); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--queue", action="store_true"); a = ap.parse_args()
    jobs = []
    for key, day, lines, cap in MEMES:
        p = render(key, lines); print(p.relative_to(ROOT))
        t = datetime.fromisoformat(f"{day}T11:00").replace(tzinfo=ZoneInfo("America/New_York")).isoformat(timespec="minutes")
        media = [str(p.relative_to(ROOT))]
        jobs.append({"key": f"meme-{key}-ig", "account": "en", "network": "instagram", "type": "POST", "date": t, "media": media, "text": cap + TAIL})
        jobs.append({"key": f"meme-{key}-fb", "account": "en", "network": "facebook", "type": "POST", "date": t, "media": media, "text": cap})
    if a.queue:
        q = ROOT / "captions" / FOLDER; q.mkdir(parents=True, exist_ok=True)
        (q / "queue.json").write_text(json.dumps({"publisher": "github", "jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("queued", len(jobs))
