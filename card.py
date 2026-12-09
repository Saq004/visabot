"""Draws the result card (PNG) with a gauge. Latin text only, so no special fonts needed."""
import math
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

# Fonts that cover Armenian + Cyrillic + Latin come first. If none is installed, the
# card falls back to English labels, so you never get empty boxes instead of letters.
FONTS = [
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
LABELS = {
    "hy": ("Շենգենյան գնահատական", "վերջնական", "Կանոններ", "AI"),
    "ru": ("Оценка шенгена", "итог", "Правила", "AI"),
    "en": ("Schengen estimate", "final", "Rules", "AI"),
}
BG, PANEL, TRACK = (15, 23, 42), (24, 34, 56), (51, 65, 92)
WHITE, MUTED = (241, 245, 249), (148, 163, 184)


def _covers(font, text):
    """True if the font has a real glyph for every character (not the 'missing' box)."""
    def render(ch):
        im = Image.new("L", (70, 70), 0)
        ImageDraw.Draw(im).text((8, 8), ch, font=font, fill=255)
        return im.tobytes()

    try:
        missing = render("\uffff")
        return all(ch == " " or render(ch) != missing for ch in text)
    except Exception:
        return False


def _find_font(text):
    for p in FONTS:
        try:
            f = ImageFont.truetype(p, 40)
        except OSError:
            continue
        if _covers(f, text):
            return p
    return None


def _font(size, path=None):
    for p in ([path] if path else []) + FONTS:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _color(p):
    return (226, 75, 74) if p < 40 else (239, 159, 39) if p < 65 else (29, 158, 117)


def make_card(final, rule=None, ai=None, lang="en"):
    labels = LABELS.get(lang, LABELS["en"])
    fp = _find_font("".join(labels))
    if fp is None:  # no font for this language: use English labels
        labels = LABELS["en"]
        fp = _find_font("".join(labels))
    F = lambda size: _font(size, fp)
    S = 2
    W, H = 900 * S, 560 * S
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((30 * S, 30 * S, W - 30 * S, H - 30 * S), radius=36 * S, fill=PANEL)
    d.text((70 * S, 70 * S), "Visa Chance", font=F(34 * S), fill=WHITE, anchor="lm")
    d.text((W - 70 * S, 70 * S), labels[0], font=F(24 * S), fill=MUTED, anchor="rm")

    cx, cy, r, w = 450 * S, 268 * S, 160 * S, 26 * S
    box = (cx - r, cy - r, cx + r, cy + r)
    mid = r - w / 2
    col = _color(final)
    d.arc(box, 135, 405, fill=TRACK, width=w)
    d.arc(box, 135, 135 + 270 * final / 100, fill=col, width=w)
    for deg, c in ((135, col), (135 + 270 * final / 100, col), (405, TRACK)):
        x, y = cx + mid * math.cos(math.radians(deg)), cy + mid * math.sin(math.radians(deg))
        if deg == 405 and final >= 99:
            continue
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=c)

    d.text((cx, cy - 8 * S), f"{final}%", font=F(84 * S), fill=WHITE, anchor="mm")
    d.text((cx, cy + 62 * S), labels[1], font=F(22 * S), fill=MUTED, anchor="mm")

    def pill(x, label, val):
        d.rounded_rectangle((x, 455 * S, x + 250 * S, 505 * S), radius=25 * S, fill=TRACK)
        d.text((x + 125 * S, 480 * S), f"{label}  {val}", font=F(24 * S), fill=WHITE, anchor="mm")

    if rule is not None:
        pill(70 * S if ai is not None else 325 * S, labels[2], f"{rule}%")
    if ai is not None:
        pill(580 * S, labels[3], f"{ai}%")

    img = img.resize((900, 560), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()
