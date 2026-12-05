import json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageFilter, ImageEnhance

WEB = Path("/home/claude/kamila-astrology-web"); OUT = Path("/home/claude/kamila-astrology-content")
pins = json.loads((WEB/"src/data/pins.json").read_text())
boards = ["2027", "tarot", "numerology", "birth-chart", "love"]
by = {b: [p for p in pins if p["board"] == b] for b in boards}
order = []
while any(by.values()):
    for b in boards:
        if by[b]: order.append(by[b].pop(0))
extra = {"2027": "#horoscope #zodiac #astrology2027", "tarot": "#tarot #tarotreading #tarotcards",
         "numerology": "#numerology #lifepathnumber #spirituality", "birth-chart": "#birthchart #natalchart #astrology",
         "love": "#loveastrology #compatibility #zodiacsigns"}
NY = ZoneInfo("America/New_York"); start = date(2026, 12, 6)

def fit(img, W, H):
    bg = img.copy(); s = max(W/img.width, H/img.height)
    bg = bg.resize((round(img.width*s), round(img.height*s))).crop((0, 0, W, H)) if False else bg.resize((round(img.width*s), round(img.height*s)))
    l, t = (bg.width-W)//2, (bg.height-H)//2; bg = bg.crop((l, t, l+W, t+H))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(28))).enhance(0.45)
    s2 = min(W/img.width, H/img.height); fg = img.resize((round(img.width*s2), round(img.height*s2)), Image.LANCZOS)
    bg.paste(fg, ((W-fg.width)//2, (H-fg.height)//2)); return bg

jobs = []
for i, p in enumerate(order):
    d = start + timedelta(days=i); slug = p["slug"]
    img = Image.open(WEB/"public"/p["image"].lstrip("/")).convert("RGB")
    od = OUT/"images/en"/slug; od.mkdir(parents=True, exist_ok=True)
    fit(img, 1080, 1350).save(od/"feed.jpg", "JPEG", quality=88, optimize=True)
    fit(img, 1080, 1920).save(od/"story.jpg", "JPEG", quality=88, optimize=True)
    tags = " ".join(re.findall(r"#\w+", p["desc"])); body = re.sub(r"\s*#\w+", "", p["desc"]).strip()
    hashtags = " ".join(dict.fromkeys((tags + " " + extra[p["board"]] + " #kamilaastrologer").split()))
    url = f"https://astrologkamila.com/en/{p['path']}?utm_source={{src}}&utm_medium=social&utm_campaign=en_organic&utm_content={slug}"
    disc = "For entertainment and self-reflection · Kamila is an AI astrologer."
    when = datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY).isoformat(timespec="minutes")
    story_when = datetime(d.year, d.month, d.day, 12, 30, tzinfo=NY).isoformat(timespec="minutes")
    jobs += [
      {"key": f"{d}-{slug}-ig", "network": "instagram", "type": "POST", "date": when, "media": [f"images/en/{slug}/feed.jpg"],
       "text": f"{p['pin_title']} ✨\n\n{body}\n\n🔮 Free Tarot card of the day & personal readings — link in bio.\n\n{disc}\n\n{hashtags}"},
      {"key": f"{d}-{slug}-ig-story", "network": "instagram", "type": "STORY", "date": story_when, "media": [f"images/en/{slug}/story.jpg"], "text": ""},
      {"key": f"{d}-{slug}-fb", "network": "facebook", "type": "POST", "date": when, "media": [f"images/en/{slug}/feed.jpg"],
       "text": f"{p['pin_title']} ✨\n\n{body}\n\n👉 {url.format(src='facebook')}\n\n{disc}"},
    ]
q = {"publisher": "github", "account": "en", "media_dir": "images/en",
     "note": "Английская Камила: 1 пост в день в IG+FB в 9:30 по Нью-Йорку и сторис в 12:30. Картинки — пины с сайта, переложенные в 4:5 и 9:16.",
     "jobs": jobs}
qd = OUT/"captions/en-2026-12-plan"; qd.mkdir(parents=True, exist_ok=True)
(qd/"queue.json").write_text(json.dumps(q, ensure_ascii=False, indent=1))
print(len(order), "days, last", start + timedelta(days=len(order)-1))
