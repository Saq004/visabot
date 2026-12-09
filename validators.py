"""Input checks for typed answers: names, cities, e-mail, phone. Pure functions, no Telegram."""
import re

VOWELS = set("aeiouyAEIOUY" "аеёиоуыэюяіАЕЁИОУЫЭЮЯІ" "աեէըիոօԱԵԷԸԻՈՕ")
# keyboard-mash fragments (lower-case); a name containing one is rejected
MASH = ["asdf", "sdfg", "dfgh", "fghj", "ghjk", "hjkl", "qwer", "wert", "erty", "rtyu", "zxcv", "xcvb", "cvbn",
        "йцук", "цуке", "уке", "фыва", "ывап", "вапр", "апро", "прол", "ролд", "олдж", "ячсм", "чсми",
        "ասդֆ", "սդֆգ", "քվեր", "վերտ", "զխծվ", "ֆգհջ"]
MASH = [m for m in MASH if len(m) >= 4]
WORD = re.compile(r"^[A-Za-zЀ-ӿԱ-և]+(?:['’\-][A-Za-zЀ-ӿԱ-և]+)*\.?$")


def _script(ch):
    o = ord(ch)
    if 0x0531 <= o <= 0x0587:
        return "hy"
    if 0x0400 <= o <= 0x04FF:
        return "ru"
    return "en"


def _word_ok(w):
    if not WORD.match(w):
        return False
    letters = [c for c in w if c.isalpha()]
    if len(letters) < 2 or len({_script(c) for c in letters}) > 1:
        return False
    if not any(c in VOWELS for c in letters):
        return False
    low = "".join(letters).lower()
    if any(low[i] == low[i + 1] == low[i + 2] for i in range(len(low) - 2)):
        return False
    return not any(m in low for m in MASH)


def clean_name(text):
    """Return a tidy name (first letter of each part capitalised) or None if it looks like junk."""
    t = " ".join(text.split())
    if not 2 <= len(t) <= 40:
        return None
    words = t.split(" ")
    if len(words) > 3 or not all(_word_ok(w) for w in words):
        return None
    return " ".join("-".join(p[:1].upper() + p[1:] for p in w.split("-")) for w in words)


def clean_city(text):
    t = " ".join(text.split())
    if not 2 <= len(t) <= 50 or any(c.isdigit() for c in t):
        return None
    words = t.replace(",", " ").split()
    return t if words and all(_word_ok(w) for w in words) else None


EMAIL = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")


def clean_email(text):
    t = text.strip().lower()
    return t if len(t) <= 100 and EMAIL.match(t) else None


def clean_phone(text, dial=None):
    """Normalise to +<digits>. `dial` = country calling code (e.g. '374') to complete local numbers."""
    t = text.strip()
    if re.search(r"[A-Za-zЀ-ӿԱ-և]", t) or not re.fullmatch(r"[+\d\s()\-.]+", t):
        return None
    d = re.sub(r"\D", "", t)
    if t.startswith("+"):
        pass
    elif d.startswith("00"):
        d = d[2:]
    elif dial and d.startswith(dial) and len(d) >= len(dial) + 7:
        pass
    elif dial == "7" and len(d) == 11 and d[0] == "8":
        d = "7" + d[1:]
    elif dial and 7 <= len(d.lstrip("0")) <= 10 and d.startswith("0"):
        d = dial + d.lstrip("0")
    elif dial and 7 <= len(d) <= 10:
        d = dial + d
    else:
        return None
    if not 9 <= len(d) <= 15 or len(set(d)) < 3:
        return None
    return "+" + d
