"""Builds the paid PDF report (A4, drawn with Pillow so no extra dependency is needed)."""
import datetime
from io import BytesIO

from PIL import Image, ImageDraw

from card import BG, MUTED, WHITE, _color, _find_font, _font, make_card

T = {
    "title": {"hy": "Վիզայի հավանականության հաշվետվություն", "ru": "Отчёт о вероятности визы", "en": "Visa chance report"},
    "for": {"hy": "Պատրաստված է՝", "ru": "Подготовлено для:", "en": "Prepared for:"},
    "strengths": {"hy": "Ուժեղ կողմեր", "ru": "Сильные стороны", "en": "Strengths"},
    "risks": {"hy": "Ռիսկեր", "ru": "Риски", "en": "Risks"},
    "advice": {"hy": "Խորհուրդներ", "ru": "Советы", "en": "Advice"},
    "docs": {"hy": "Փաստաթղթերի ստուգացուցակ", "ru": "Чек-лист документов", "en": "Document checklist"},
    "none": {"hy": "Նշանակալի կետեր չեն հայտնաբերվել։", "ru": "Значимых пунктов не выявлено.", "en": "No significant items found."},
    "note": {
        "hy": "Պահանջները կարող են տարբերվել դեսպանատան/հյուպատոսարանի համաձայն. ստուգեք պաշտոնական ցանկը։",
        "ru": "Требования могут отличаться в зависимости от консульства: сверяйтесь с официальным списком.",
        "en": "Requirements vary by consulate: always check the official list.",
    },
    "disc": {
        "hy": "Սա գնահատական է, ոչ թե երաշխիք։ Վերջնական որոշումը ընդունում է դեսպանատունը։",
        "ru": "Это оценка, а не гарантия. Окончательное решение принимает консульство.",
        "en": "This is an estimate, not a guarantee. The final decision is made by the consulate.",
    },
    "rules": {"hy": "Կանոններ", "ru": "Правила", "en": "Rules"},
}
DOCS = [
    ("Վավեր անձնագիր (վերջին 10 տարում տրված, վերադարձից հետո առնվազն 3 ամիս վավեր, 2 ազատ էջ)",
     "Действующий загранпаспорт (выдан не более 10 лет назад, действителен ещё 3+ месяца после поездки, 2 чистые страницы)",
     "Valid passport (issued within 10 years, valid 3+ months after your trip, 2 blank pages)"),
    ("Լրացված և ստորագրված դիմումաձև + լուսանկար", "Заполненная и подписанная анкета + фотография", "Completed, signed application form + photo"),
    ("Ճանապարհորդական բժշկական ապահովագրություն (առնվազն 30 000 €)", "Медицинская страховка на поездку (минимум 30 000 €)", "Travel medical insurance (at least €30,000)"),
    ("Ավիատոմսի ամրագրում (գնալ-գալ)", "Бронь авиабилетов (туда и обратно)", "Round-trip flight reservation"),
    ("Կացության հաստատում ամբողջ ժամանակահատվածի համար", "Подтверждение проживания на весь срок", "Accommodation confirmation for the whole stay"),
    ("Բանկային քաղվածք վերջին 3–6 ամսվա համար (միջոցների ապացույց)", "Банковская выписка за последние 3–6 месяцев (подтверждение средств)", "Bank statements for the last 3–6 months (proof of funds)"),
    ("Աշխատանքի տեղեկանք / գործարար գրանցում / ուսանողական տեղեկանք", "Справка с работы / регистрация бизнеса / справка об учёбе", "Employment letter / business registration / student certificate"),
    ("Երկրի հետ կապերի ապացույց (ընտանիք, գույք)", "Подтверждение связей с родиной (семья, имущество)", "Proof of ties to your home country (family, property)"),
    ("Նախորդ վիզաների պատճենները (եթե կան)", "Копии прежних виз (если были)", "Copies of previous visas (if any)"),
]
LI = {"hy": 0, "ru": 1, "en": 2}


def make_pdf(lang, final, rule, ai, strengths, risks, advice, name=None):
    """strengths/risks/advice: lists of already-translated strings. Returns PDF bytes."""
    sample = "".join(T["title"][lang] + T["for"][lang] + T["strengths"][lang] + T["risks"][lang] + T["advice"][lang]
                     + T["docs"][lang] + T["none"][lang] + T["note"][lang] + T["disc"][lang]) + "".join(d[LI[lang]] for d in DOCS)
    sample += "".join(strengths + risks + advice) + (name or "")
    fp = _find_font(sample)
    if fp is None:      # no font for this language on this machine -> English
        lang, strengths, risks, advice = "en", [], [], []
        fp = _find_font("".join(T["title"]["en"] + "".join(d[2] for d in DOCS)))
    W, H, M = 1240, 1754, 90                     # A4 at 150 dpi
    pages, state = [], {}

    def new_page():
        im = Image.new("RGB", (W, H), "white")
        pages.append(im)
        state["d"], state["y"] = ImageDraw.Draw(im), M
        return state["d"]

    def wrap(text, font, width):
        lines, cur = [], ""
        for w in text.split():
            t = f"{cur} {w}".strip()
            if font.getlength(t) <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        return lines + [cur] if cur else lines

    def need(h):
        if state["y"] + h > H - M - 40:
            new_page()

    def heading(text, color=(15, 23, 42)):
        need(220)   # keep a heading together with its first items
        state["y"] += 20
        state["d"].text((M, state["y"]), text, font=_font(40, fp), fill=color)
        state["d"].line((M, state["y"] + 56, W - M, state["y"] + 56), fill=(203, 213, 225), width=2)
        state["y"] += 76

    def bullets(items, mark="•", color=(30, 41, 59)):
        f = _font(30, fp)
        for it in items:
            lines = wrap(it, f, W - 2 * M - 50)
            need(len(lines) * 42 + 14)
            state["d"].text((M, state["y"]), mark, font=f, fill=color)
            for ln in lines:
                state["d"].text((M + 50, state["y"]), ln, font=f, fill=(30, 41, 59))
                state["y"] += 42
            state["y"] += 14

    d = new_page()
    d.rectangle((0, 0, W, 190), fill=BG)
    d.text((M, 70), "Visa Chance", font=_font(54, fp), fill=WHITE, anchor="lm")
    d.text((M, 130), T["title"][lang], font=_font(32, fp), fill=MUTED, anchor="lm")
    d.text((W - M, 70), datetime.date.today().strftime("%d.%m.%Y"), font=_font(28, fp), fill=MUTED, anchor="rm")
    state["y"] = 230
    if name:
        d.text((M, state["y"]), f"{T['for'][lang]} {name}", font=_font(32, fp), fill=(71, 85, 105))
        state["y"] += 60
    card = Image.open(BytesIO(make_card(final, rule, ai, lang))).convert("RGB")
    cw = W - 2 * M
    card = card.resize((cw, int(card.height * cw / card.width)), Image.LANCZOS)
    pages[0].paste(card, (M, state["y"]))
    state["y"] += card.height + 10

    heading(T["strengths"][lang], (15, 118, 85))
    bullets(strengths or [T["none"][lang]], "✓")
    heading(T["risks"][lang], (185, 28, 28))
    bullets(risks or [T["none"][lang]], "!")
    heading(T["advice"][lang], (180, 100, 0))
    bullets(advice or [T["none"][lang]], "→")
    heading(T["docs"][lang])
    bullets([d_[LI[lang]] for d_ in DOCS], "☐")
    need(120)
    f = _font(26, fp)
    for t in (T["note"][lang], T["disc"][lang]):
        for ln in wrap(t, f, W - 2 * M):
            state["d"].text((M, state["y"]), ln, font=f, fill=(100, 116, 139))
            state["y"] += 36
        state["y"] += 8
    buf = BytesIO()
    pages[0].save(buf, "PDF", save_all=True, append_images=pages[1:], resolution=150)
    return buf.getvalue()
