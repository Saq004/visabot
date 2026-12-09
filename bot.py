"""Visa-chance Telegram bot v2.

Flow: language -> consent -> profile (name, sex, age) -> ~50 questions (buttons,
plus typed answers where useful) -> TWO assessments:
  1) rule score from weights in questions.py
  2) AI analysis by a local Ollama model (qwen2.5) using the user's answers,
     their typed text and a web search about consulate practice
Final result = blend of the two, shown as an image card + details.

Run:  BOT_TOKEN=... python bot.py
Env:  OLLAMA_URL (http://localhost:11434), OLLAMA_MODEL (qwen2.5), DB_PATH (visa.db)
"""
import asyncio
import html
import json
import logging
import math
import os
import sqlite3
import time

import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (BufferedInputFile, LabeledPrice, PreCheckoutQuery, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                           Message, ReplyKeyboardMarkup, ReplyKeyboardRemove)

from card import make_card
from report import make_pdf
from insights import INSIGHTS, allowed_from_ai, detect, pick
from questions import (BASE, COUNTRIES, GROUP_CAP, GROUPS, HARD, HARD_CAP, QBY, QUESTIONS, REQUIRED,
                       VISA_FREE, DIAL, age_weight)
from validators import clean_city, clean_email, clean_name, clean_phone

BOT_TOKEN = os.environ["BOT_TOKEN"]
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5")
DB_PATH = os.getenv("DB_PATH", "visa.db")
PDF_STARS = int(os.getenv("PDF_STARS", "10"))   # price of the PDF report in Telegram Stars

CENTER, SCALE = 30, 35      # rule-score logistic mapping (tune with real outcomes)
W_RULE = 0.6                # final = W_RULE * rules + (1 - W_RULE) * AI
LI = {"hy": 0, "ru": 1, "en": 2}
LANG_NAME = {"hy": "Armenian", "ru": "Russian", "en": "English"}
PROFILE_COLS = {"n1": "first_name", "n2": "last_name", "n2p": "patronymic", "3": "age",
                "n4": "phone", "c1": "city", "c2": "email"}
CHOICE_COLS = {"c3": "followup", "c4": "help_interest", "c5": "source"}   # store the English label (or typed text)
NOT_FOR_AI = {"n1", "n2", "n2p", "n4", "c1", "c2", "c3", "c4", "c5"}       # personal / contact data never goes to the AI
CHECKS = {"name": clean_name, "city": clean_city, "email": clean_email}

UI = {
    "welcome": {
        "hy": "Բարև։ Ես կգնահատեմ Շենգենյան վիզա ստանալու ձեր հավանականությունը։\n\nԿտամ մոտ 50 հարց. մեծ մասին կպատասխանեք կոճակով, իսկ որոշ հարցերում կարող եք գրել նաև ձեր սեփական պատասխանը։ Տևում է մոտ 7 րոպե։\n\nԱրդյունքը հիմնված է երկու բանի վրա՝ ձեր պատասխանների կանոնային գնահատականի և AI վերլուծության (ներառյալ համացանցի որոնում)։ Սա գնահատական է, ոչ թե երաշխիք։",
        "ru": "Здравствуйте! Я оценю вашу вероятность получить шенгенскую визу.\n\nЯ задам около 50 вопросов: на большинство можно ответить кнопкой, а в некоторых можно написать свой ответ. Это займёт около 7 минут.\n\nРезультат основан на двух вещах: правилах оценки ваших ответов и AI-анализе (включая поиск в интернете). Это оценка, а не гарантия.",
        "en": "Hello! I'll estimate your chance of getting a Schengen visa.\n\nI'll ask about 50 questions: most are buttons, and some let you type your own answer. It takes about 7 minutes.\n\nThe result rests on two things: a rule-based score of your answers and an AI analysis (including a web search). It's an estimate, not a guarantee.",
    },
    "consent": {
        "hy": "Շարունակելով՝ համաձայնում եք, որ ձեր անունը և պատասխանները պահվեն բոտի տերոջ սերվերում՝ գնահատականը հաշվելու և ծառայությունը բարելավելու համար։ Ջնջելու համար՝ /delete։",
        "ru": "Продолжая, вы соглашаетесь, что ваше имя и ответы хранятся на сервере владельца бота для расчёта оценки и улучшения сервиса. Удалить данные: /delete.",
        "en": "By continuing you agree that your name and answers are stored on the bot owner's server to compute the estimate and improve the service. To erase them: /delete.",
    },
    "agree": {"hy": "Համաձայն եմ, սկսել", "ru": "Согласен, начать", "en": "I agree, start"},
    "write": {"hy": "✍️ Գրել իմ պատասխանը", "ru": "✍️ Написать свой ответ", "en": "✍️ Write my own"},
    "write_prompt": {"hy": "Գրեք ձեր պատասխանը հաղորդագրությամբ ↓", "ru": "Напишите ответ сообщением ↓", "en": "Type your answer as a message ↓"},
    "type_hint": {"hy": "Գրեք պատասխանը հաղորդագրությամբ ↓", "ru": "Напишите ответ сообщением ↓", "en": "Type your answer as a message ↓"},
    "err_name": {
        "hy": "Խնդրում եմ գրեք ճիշտ՝ միայն տառերով (օրինակ՝ Արթուր)։ Սա անվան նման չէ։",
        "ru": "Пожалуйста, напишите правильно, только буквами (например: Артур). Это не похоже на имя.",
        "en": "Please type it correctly, using letters only (for example: Arthur). That doesn't look like a name.",
    },
    "err_city": {"hy": "Խնդրում եմ գրեք քաղաքի անունը տառերով (օրինակ՝ Երևան)։", "ru": "Пожалуйста, напишите название города буквами (например: Ереван).", "en": "Please type the city name using letters (for example: Yerevan)."},
    "err_email": {"hy": "Էլ. փոստը ճիշտ չէ։ Օրինակ՝ name@gmail.com, կամ սեղմեք «Բաց թողնել»։", "ru": "E-mail указан неверно. Пример: name@gmail.com, либо нажмите «Пропустить».", "en": "That e-mail doesn't look right. Example: name@gmail.com, or press Skip."},
    "err_phone": {
        "hy": "Համարը ճիշտ չէ։ Գրեք միջազգային ձևաչափով, օրինակ՝ +374 91 123456, կամ սեղմեք կոճակը։",
        "ru": "Номер указан неверно. Напишите в международном формате, например +374 91 123456, или нажмите кнопку.",
        "en": "That number doesn't look right. Use the international format, e.g. +374 91 123456, or press the button.",
    },
    "err_contact": {"hy": "Խնդրում եմ ուղարկեք ձեր սեփական համարը։", "ru": "Пожалуйста, отправьте свой собственный номер.", "en": "Please send your own number."},
    "use_buttons": {"hy": "Այս հարցին պատասխանեք կոճակներից մեկով ↑", "ru": "На этот вопрос ответьте одной из кнопок ↑", "en": "Please answer this question with one of the buttons ↑"},
    "share": {"hy": "📱 Ուղարկել իմ համարը", "ru": "📱 Отправить мой номер", "en": "📱 Share my number"},
    "phone_hint": {
        "hy": "Սեղմեք կոճակը կամ գրեք համարը (+374 91 123456)։ Համարը տեսնում է միայն բոտի տերը։",
        "ru": "Нажмите кнопку или напишите номер (+374 91 123456). Номер видит только владелец бота.",
        "en": "Press the button or type the number (+374 91 123456). Only the bot owner sees it.",
    },
    "back": {"hy": "◀ Հետ", "ru": "◀ Назад", "en": "◀ Back"},
    "restart": {"hy": "🔄 Սկսել սկզբից", "ru": "🔄 Начать сначала", "en": "🔄 Restart"},
    "cancel": {"hy": "↩ Հետ", "ru": "↩ Назад", "en": "↩ Back"},
    "skip": {"hy": "Բաց թողնել", "ru": "Пропустить", "en": "Skip"},
    "question": {"hy": "Հարց", "ru": "Вопрос", "en": "Question"},
    "err_number": {"hy": "Մուտքագրեք թիվ {a}–{b}", "ru": "Введите число от {a} до {b}", "en": "Enter a number from {a} to {b}"},
    "err_long": {"hy": "Շատ երկար է (առավելագույնը {n} նիշ)", "ru": "Слишком длинно (максимум {n} символов)", "en": "Too long (max {n} characters)"},
    "thinking": {
        "hy": "Վերլուծում եմ… AI-ն նաև որոնում է համացանցում, սա կարող է տևել մինչև 1–2 րոպե։",
        "ru": "Анализирую… AI также ищет в интернете, это может занять до 1–2 минут.",
        "en": "Analysing… the AI also searches the web, this can take up to 1–2 minutes.",
    },
    "final": {"hy": "Վերջնական գնահատական", "ru": "Итоговая оценка", "en": "Final estimate"},
    "rules": {"hy": "Կանոններ", "ru": "Правила", "en": "Rules"},
    "ai": {"hy": "AI վերլուծություն", "ru": "AI-анализ", "en": "AI analysis"},
    "strengths": {"hy": "Ուժեղ կողմեր", "ru": "Сильные стороны", "en": "Strengths"},
    "risks": {"hy": "Ռիսկեր", "ru": "Риски", "en": "Risks"},
    "advice": {"hy": "Խորհուրդներ", "ru": "Советы", "en": "Advice"},
    "no_ai": {
        "hy": "AI վերլուծությունը հասանելի չէր, արդյունքը միայն կանոններով է։",
        "ru": "AI-анализ был недоступен, результат только по правилам.",
        "en": "The AI analysis was unavailable, so this result uses the rules only.",
    },
    "web_used": {"hy": "AI-ն օգտագործել է նաև համացանցի որոնում։", "ru": "AI также использовал поиск в интернете.", "en": "The AI also used a web search."},
    "disclaimer": {
        "hy": "Սա գնահատական է. վերջնական որոշումը ընդունում է դեսպանատունը։",
        "ru": "Это оценка. Окончательное решение принимает консульство.",
        "en": "This is an estimate. The final decision is made by the consulate.",
    },
    "pdf_btn": {"hy": "📄 PDF հաշվետվություն — {n} ⭐", "ru": "📄 PDF-отчёт — {n} ⭐", "en": "📄 PDF report — {n} ⭐"},
    "pdf_get": {"hy": "📄 Ստանալ PDF-ը (արդեն վճարված է)", "ru": "📄 Получить PDF (уже оплачено)", "en": "📄 Get the PDF (already paid)"},
    "pdf_title": {"hy": "PDF հաշվետվություն", "ru": "PDF-отчёт", "en": "PDF report"},
    "pdf_desc": {
        "hy": "Գեղեցիկ PDF՝ ձեր տոկոսով, ուժեղ կողմերով, ռիսկերով, խորհուրդներով և փաստաթղթերի ստուգացուցակով։ Պահեք հեռախոսում։",
        "ru": "Красивый PDF с вашим процентом, сильными сторонами, рисками, советами и чек-листом документов. Сохраните в телефоне.",
        "en": "A nicely designed PDF with your percentage, strengths, risks, advice and a document checklist. Keep it on your phone.",
    },
    "pdf_thanks": {"hy": "Շնորհակալություն։ Ահա ձեր հաշվետվությունը 👇", "ru": "Спасибо! Вот ваш отчёт 👇", "en": "Thank you! Here is your report 👇"},
    "pdf_fail": {
        "hy": "Վճարումը ստացվեց, բայց PDF-ը չստացվեց ստեղծել։ Գրեք բոտի տիրոջը, գումարը կվերադարձվի։",
        "ru": "Оплата получена, но PDF создать не удалось. Напишите владельцу бота, деньги вернут.",
        "en": "Payment received, but the PDF could not be created. Contact the bot owner for a refund.",
    },
    "again": {"hy": "Սկսել նորից", "ru": "Начать заново", "en": "Start over"},
    "deleted": {"hy": "Ձեր տվյալները ջնջված են։ Նորից սկսելու համար՝ /start։", "ru": "Ваши данные удалены. Чтобы начать заново: /start.", "en": "Your data has been deleted. Start again with /start."},
    "visafree": {
        "hy": "Կենսաչափական անձնագրով Ձեզ վիզա պետք չէ կարճ կացության համար (մինչև 90 օր 180-ում)։ Ստուգեք ընթացիկ կանոնները մեկնելուց առաջ։",
        "ru": "С биометрическим паспортом виза для краткосрочного пребывания (до 90 дней в течение 180) вам не нужна. Проверьте актуальные правила перед поездкой.",
        "en": "With a biometric passport you don't need a visa for short stays (up to 90 days in any 180). Check the current rules before you travel.",
    },
}

# ---------------------------------------------------------------- database
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.executescript(
    """
CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, lang TEXT, created_at INTEGER);
CREATE TABLE IF NOT EXISTS answers(
  user_id INTEGER, qid TEXT, idx INTEGER, ts INTEGER, PRIMARY KEY(user_id, qid));
CREATE TABLE IF NOT EXISTS results(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, country TEXT, pct INTEGER,
  answers_json TEXT, explanation TEXT, created_at INTEGER,
  outcome TEXT);  -- 'approved' / 'refused' / NULL: filled in later, used for training
CREATE TABLE IF NOT EXISTS payments(
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, result_id INTEGER, stars INTEGER,
  charge_id TEXT, created_at INTEGER);
"""
)


def _add_col(table, col, typ):
    if col not in [r[1] for r in db.execute(f"PRAGMA table_info({table})")]:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")


for _t, _c, _ty in [("users", "phone", "TEXT"), ("users", "city", "TEXT"), ("users", "email", "TEXT"), ("users", "username", "TEXT"),
                    ("users", "followup", "TEXT"), ("users", "help_interest", "TEXT"), ("users", "source", "TEXT"),
                    ("users", "first_name", "TEXT"), ("users", "last_name", "TEXT"), ("users", "patronymic", "TEXT"), ("users", "sex", "TEXT"),
                    ("users", "age", "INTEGER"), ("users", "consent", "INTEGER"), ("users", "awaiting", "TEXT"),
                    ("users", "qmsg", "INTEGER"), ("answers", "text", "TEXT"),
                    ("results", "rule_pct", "INTEGER"), ("results", "ai_pct", "INTEGER"), ("results", "ai_json", "TEXT")]:
    _add_col(_t, _c, _ty)
db.commit()


def set_user(uid, **kw):
    db.execute("INSERT OR IGNORE INTO users(user_id, created_at) VALUES(?,?)", (uid, int(time.time())))
    if kw:
        db.execute(f"UPDATE users SET {', '.join(k + '=?' for k in kw)} WHERE user_id=?", (*kw.values(), uid))
    db.commit()


def get_user(uid):
    cur = db.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    row = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], row)) if row else {}


def get_state(uid):
    ans, texts = {}, {}
    for qid, idx, text in db.execute("SELECT qid, idx, text FROM answers WHERE user_id=?", (uid,)):
        ans[qid] = idx
        if text is not None:
            texts[qid] = text
    return ans, texts


def save_answer(uid, qid, idx, text=None):
    """idx: option index, -1 skipped, -2 typed text."""
    db.execute("INSERT OR REPLACE INTO answers(user_id,qid,idx,ts,text) VALUES(?,?,?,?,?)",
               (uid, qid, idx, int(time.time()), text))
    q = QBY[qid]
    if qid in PROFILE_COLS and text is not None:
        val = int(text) if qid == "3" else text
        set_user(uid, **{PROFILE_COLS[qid]: val})
    elif qid == "n3" and idx >= 0:
        set_user(uid, sex=q["o"][idx][2])
    elif qid in CHOICE_COLS and idx != -1:
        set_user(uid, **{CHOICE_COLS[qid]: q["o"][idx][2] if idx >= 0 else text})
    db.commit()


def reset_answers(uid):
    db.execute("DELETE FROM answers WHERE user_id=?", (uid,))
    set_user(uid, awaiting=None)


def delete_everything(uid):
    for t in ("answers", "results", "users"):
        db.execute(f"DELETE FROM {t} WHERE user_id=?", (uid,))
    db.commit()


# ------------------------------------------------------------- flow + score
def country_code(ans):
    i = ans.get("1")
    return COUNTRIES[i][0] if i is not None and i >= 0 else None


def is_active(q, ans):
    c = q["cond"]
    if not c:
        return True
    if "country" in c:
        return country_code(ans) in c["country"]
    parent = ans.get(c["q"])
    return parent is not None and parent in c["in"]


def next_question(ans):
    return next((q for q in QUESTIONS if q["id"] not in ans and is_active(q, ans)), None)


def progress(ans):
    return len(ans) + 1, len([q for q in QUESTIONS if is_active(q, ans) or q["id"] in ans])


def rule_score(ans, texts):
    pos, neg, factors = {}, 0, []  # factors: (weight, question_en, answer_en)
    for q in QUESTIONS:
        i = ans.get(q["id"])
        if i is None or i == -1 or not is_active(q, ans):
            continue
        if q["id"] == "3" and q["id"] in texts:
            w, a = age_weight(int(texts["3"])), texts["3"]
        elif i >= 0 and q["kind"] == "choice":
            w, a = q["o"][i][3], q["o"][i][2]
        else:
            continue
        if w > 0:
            pos[q["group"]] = pos.get(q["group"], 0) + w
        else:
            neg += w
        if w:
            factors.append((w, q["t"][2], a))
    raw = neg + sum(min(v, GROUP_CAP.get(g, 0)) for g, v in pos.items())
    base = BASE.get(country_code(ans), BASE["default"]) / 100
    z = math.log(base / (1 - base)) + (raw - CENTER) / SCALE
    pct = max(5, min(95, round(100 / (1 + math.exp(-z)))))
    capped = any(ans.get(k) == v for k, v in HARD.items())
    if capped:
        pct = min(pct, HARD_CAP)
    return pct, capped, factors


def qa_lines(ans, texts):
    """Readable English Q&A for the AI. The user's name is never included."""
    out = []
    for q in QUESTIONS:
        if q["id"] in NOT_FOR_AI or q["id"] not in ans or ans[q["id"]] == -1:
            continue
        i = ans[q["id"]]
        a = texts.get(q["id"]) if i == -2 else q["o"][i][2]
        if a:
            out.append(f"- {q['t'][2]}: {a}")
    return out


# --------------------------------------------------------- web search + AI
def _search(query):
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS
        with DDGS() as d:
            return [f"{r.get('title', '')}: {r.get('body', '')}" for r in d.text(query, max_results=4)]
    except Exception:
        logging.exception("web search failed")
        return []


def _label(ans, qid):
    i = ans.get(qid)
    q = QBY[qid]
    return q["o"][i][2] if i is not None and i >= 0 else None


async def web_context(ans, texts):
    """Queries contain only the country / destination / purpose, never personal data."""
    country = next(c[3] for c in COUNTRIES if c[0] == country_code(ans))
    dest = _label(ans, "4") or "Schengen"
    purpose = _label(ans, "6") or texts.get("6") or "tourism"
    queries = [f"Schengen visa refusal reasons applicants from {country}",
               f"{dest} Schengen visa {purpose} requirements documents {country} citizens"]
    found = await asyncio.gather(*[asyncio.to_thread(_search, q) for q in queries])
    return "\n".join(s for r in found for s in r)[:2500]


async def ai_assess(lang, ans, texts, rule_pct, web, found):
    """The AI returns only a score and ids from INSIGHTS, never free text for the user."""
    user = get_user_profile(ans, texts)
    catalog = "\n".join(f"{i}: {v[4]}" for i, v in INSIGHTS.items())
    prompt = (
        f"Applicant: {user}\n\nAnswers:\n" + "\n".join(qa_lines(ans, texts)) +
        f"\n\nRule-based score: {rule_pct}%. Already detected: {', '.join(found) or 'none'}.\n"
        f"Web search notes (may be noisy):\n{web or 'none'}\n\n"
        "Task: independently estimate the probability (5-95) that this person gets a Schengen short-stay visa. "
        "Judge purpose clarity, financial means, ties to the home country, travel and visa history, document readiness. "
        "Read the applicant's typed text carefully (it may be in Armenian, Russian or English).\n"
        f"Then list which of these factor ids apply, including ones that the typed text reveals:\n{catalog}\n\n"
        'Reply with JSON only: {"ai_score": <int>, "risks": [<ids>], "strengths": [<ids>]}. Use ONLY ids from the list.'
    )
    body = {"model": OLLAMA_MODEL, "stream": False, "format": "json", "options": {"temperature": 0.1},
            "messages": [{"role": "system", "content": "You are a careful Schengen visa application analyst. Answer with JSON only."},
                         {"role": "user", "content": prompt}]}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=240)) as s:
            async with s.post(f"{OLLAMA_URL}/api/chat", json=body) as r:
                r.raise_for_status()
                data = json.loads((await r.json())["message"]["content"])
        ids = [i for k in ("risks", "strengths") for i in (data.get(k) or []) if isinstance(i, str) and i in INSIGHTS]
        return {"ai_score": max(5, min(95, int(round(float(data["ai_score"]))))), "ids": ids}
    except Exception:
        logging.exception("ollama failed")
        return None


def get_user_profile(ans, texts):
    sex = _label(ans, "n3") or "unspecified"
    country = next((c[3] for c in COUNTRIES if c[0] == country_code(ans)), "unknown")
    return f"{texts.get('3', '?')} years old, sex: {sex}, citizen of {country}"


async def assess(lang, ans, texts):
    rule, capped, _ = rule_score(ans, texts)
    found = detect(ans, QBY)
    web = await web_context(ans, texts)
    ai = await ai_assess(lang, ans, texts, rule, web, found)
    final = round(W_RULE * rule + (1 - W_RULE) * ai["ai_score"]) if ai else rule
    if capped:
        final = min(final, HARD_CAP)
    ids = found + (allowed_from_ai(ai["ids"], ans) if ai else [])
    return {"final": max(5, min(95, final)), "rule": rule, "ai": ai, "web": bool(web),
            "risks": pick(ids, "risk", 4), "strengths": pick(ids, "strength", 3)}


# ------------------------------------------------------------------ telegram
dp = Dispatcher()


def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def btn(text, data):
    return InlineKeyboardButton(text=text, callback_data=data)


def render_question(lang, ans, q):
    li = LI[lang]
    n, total = progress(ans)
    filled = max(1, round(10 * n / total))
    head = f"<b>{html.escape(GROUPS[q['group']][li])}</b>  ·  {UI['question'][lang]} {n}/{total}\n{'▰' * filled}{'▱' * (10 - filled)}"
    text = f"{head}\n\n<b>{html.escape(q['t'][li])}</b>"
    rows = []
    if q["kind"] == "choice":
        btns = [btn(o[li], f"a:{q['id']}:{i}") for i, o in enumerate(q["o"])]
        step = 2 if all(len(o[li]) <= 14 for o in q["o"]) and len(btns) <= 4 else 1
        rows = [btns[i:i + step] for i in range(0, len(btns), step)]
        if q["free"]:
            rows.append([btn(UI["write"][lang], f"w:{q['id']}")])
    elif q["kind"] == "phone":
        text += f"\n\n<i>{UI['phone_hint'][lang]}</i>"
    else:
        text += f"\n\n<i>{UI['type_hint'][lang]}</i>"
    if q["id"] not in REQUIRED and q["kind"] != "phone":
        rows.append([btn(UI["skip"][lang], f"a:{q['id']}:-1")])
    if ans:   # not on the very first question
        rows.append(nav_row(lang))
    return text, kb(rows)


def nav_row(lang):
    return [btn(UI["back"][lang], "b"), btn(UI["restart"][lang], "r")]


def undo_last(uid):
    """Remove the most recent answer so that question is asked again."""
    db.execute("DELETE FROM answers WHERE rowid = (SELECT MAX(rowid) FROM answers WHERE user_id=?)", (uid,))
    set_user(uid, awaiting=None)
    db.commit()


@dp.callback_query(F.data == "b")
async def on_back(cb: CallbackQuery):
    await cb.answer()
    undo_last(cb.from_user.id)
    await advance(cb.bot, cb.message.chat.id, cb.from_user.id, edit=cb.message)


@dp.callback_query(F.data == "r")
async def on_restart(cb: CallbackQuery):
    await cb.answer()
    reset_answers(cb.from_user.id)
    await advance(cb.bot, cb.message.chat.id, cb.from_user.id, edit=cb.message)


async def send_or_edit(bot, chat_id, uid, text, markup, edit=None):
    if edit:
        await edit.edit_text(text, reply_markup=markup)
        set_user(uid, qmsg=edit.message_id)
    else:
        m = await bot.send_message(chat_id, text, reply_markup=markup)
        set_user(uid, qmsg=m.message_id)
    return edit


@dp.message(CommandStart())
async def cmd_start(m: Message):
    reset_answers(m.from_user.id)
    row = [btn("Հայերեն", "l:hy"), btn("Русский", "l:ru"), btn("English", "l:en")]
    await m.answer("Ընտրեք լեզուն / Выберите язык / Choose your language", reply_markup=kb([row]))


@dp.message(Command("delete"))
async def cmd_delete(m: Message):
    lang = get_user(m.from_user.id).get("lang") or "en"
    delete_everything(m.from_user.id)
    await m.answer(UI["deleted"][lang])


@dp.callback_query(F.data.startswith("l:"))
async def on_lang(cb: CallbackQuery):
    lang = cb.data.split(":")[1]
    set_user(cb.from_user.id, lang=lang)
    text = f"{UI['welcome'][lang]}\n\n<i>{UI['consent'][lang]}</i>"
    await cb.message.edit_text(text, reply_markup=kb([[btn(UI["agree"][lang], "go")]]))
    await cb.answer()


@dp.callback_query(F.data == "go")
async def on_go(cb: CallbackQuery):
    uid = cb.from_user.id
    reset_answers(uid)
    set_user(uid, consent=1, username=cb.from_user.username)
    await cb.answer()
    await advance(cb.bot, cb.message.chat.id, uid, edit=cb.message)


@dp.callback_query(F.data.startswith("a:"))
async def on_answer(cb: CallbackQuery):
    uid = cb.from_user.id
    _, qid, idx = cb.data.split(":")
    ans, _t = get_state(uid)
    q = QBY.get(qid)
    await cb.answer()
    if not q or qid in ans or not is_active(q, ans):
        return  # double tap / stale button
    save_answer(uid, qid, int(idx))
    set_user(uid, awaiting=None)
    await advance(cb.bot, cb.message.chat.id, uid, edit=cb.message)


@dp.callback_query(F.data.startswith("w:"))
async def on_write(cb: CallbackQuery):
    uid, qid = cb.from_user.id, cb.data.split(":")[1]
    lang = get_user(uid).get("lang") or "en"
    set_user(uid, awaiting=qid)
    q = QBY[qid]
    text = f"<b>{html.escape(q['t'][LI[lang]])}</b>\n\n<i>{UI['write_prompt'][lang]}</i>"
    await cb.message.edit_text(text, reply_markup=kb([[btn(UI["cancel"][lang], f"c:{qid}")]]))
    await cb.answer()


@dp.callback_query(F.data.startswith("c:"))
async def on_cancel(cb: CallbackQuery):
    uid = cb.from_user.id
    set_user(uid, awaiting=None)
    await cb.answer()
    await advance(cb.bot, cb.message.chat.id, uid, edit=cb.message)


async def _accept(m, u, q, text):
    """Save a validated typed answer, clear the old keyboard and move on."""
    uid = m.from_user.id
    save_answer(uid, q["id"], -2, text)
    set_user(uid, awaiting=None)
    if q["kind"] == "phone":   # remove the reply keyboard (a message that is deleted right away)
        try:
            tmp = await m.answer("👍", reply_markup=ReplyKeyboardRemove())
            await tmp.delete()
        except Exception:
            pass
    elif u.get("qmsg"):
        try:
            await m.bot.edit_message_reply_markup(m.chat.id, u["qmsg"], reply_markup=None)
        except Exception:
            pass
    await advance(m.bot, m.chat.id, uid)


async def _phone_or_none(m, lang, ans, raw):
    ph = clean_phone(raw, DIAL.get(country_code(ans)))
    if not ph:
        await m.answer(UI["err_phone"][lang])
    return ph


@dp.message(F.contact)
async def on_contact(m: Message):
    uid = m.from_user.id
    u = get_user(uid)
    lang = u.get("lang") or "en"
    ans, _t = get_state(uid)
    q = next_question(ans)
    if not q or q["kind"] != "phone":
        return
    if m.contact.user_id != uid:       # only the user's own contact, not someone else's
        await m.answer(UI["err_contact"][lang])
        return
    ph = await _phone_or_none(m, lang, ans, m.contact.phone_number if m.contact.phone_number.startswith("+") else "+" + m.contact.phone_number)
    if ph:
        await _accept(m, u, q, ph)


@dp.message(F.text & ~F.text.startswith("/"))
async def on_text(m: Message):
    uid = m.from_user.id
    u = get_user(uid)
    lang = u.get("lang") or "en"
    ans, _t = get_state(uid)
    qid = u.get("awaiting")
    q = QBY[qid] if qid else next_question(ans)
    if not q or q["id"] in ans:
        return
    if not qid and q["kind"] == "choice":
        await m.answer(UI["use_buttons"][lang])     # typed text where only buttons make sense
        return
    text = " ".join(m.text.split())
    if q["kind"] == "phone" and text in [UI[k][l] for k in ("back", "restart") for l in LI]:
        tmp = await m.answer("👍", reply_markup=ReplyKeyboardRemove())
        await tmp.delete()
        if text in [UI["back"][l] for l in LI]:
            undo_last(uid)
        else:
            reset_answers(uid)
        await advance(m.bot, m.chat.id, uid)
        return
    if q["kind"] == "phone":
        if text in (UI["skip"]["hy"], UI["skip"]["ru"], UI["skip"]["en"]):
            save_answer(uid, q["id"], -1)
            tmp = await m.answer("👍", reply_markup=ReplyKeyboardRemove())
            await tmp.delete()
            await advance(m.bot, m.chat.id, uid)
            return
        ph = await _phone_or_none(m, lang, ans, text)
        if ph:
            await _accept(m, u, q, ph)
        return
    if q["kind"] == "number":
        if not text.isdigit() or not (q["lo"] <= int(text) <= q["hi"]):
            await m.answer(UI["err_number"][lang].format(a=q["lo"], b=q["hi"]))
            return
        text = str(int(text))
    elif q["check"]:
        text = CHECKS[q["check"]](text)
        if not text:
            await m.answer(UI["err_" + q["check"]][lang])
            return
    elif len(text) > 500:
        await m.answer(UI["err_long"][lang].format(n=500))
        return
    await _accept(m, u, q, text)


async def advance(bot, chat_id, uid, edit=None):
    lang = get_user(uid).get("lang") or "en"
    ans, texts = get_state(uid)
    if ans.get("2") == 0 and country_code(ans) in VISA_FREE:
        await send_or_edit(bot, chat_id, uid, UI["visafree"][lang], None, edit)
        return
    q = next_question(ans)
    if q:
        text, markup = render_question(lang, ans, q)
        if q["kind"] == "phone":    # a reply keyboard (contact button) cannot be attached by editing
            if edit:
                try:
                    await edit.delete()
                except Exception:
                    pass
            markup = ReplyKeyboardMarkup(
                keyboard=[[KeyboardButton(text=UI["share"][lang], request_contact=True)], [KeyboardButton(text=UI["skip"][lang])],
                          [KeyboardButton(text=UI["back"][lang]), KeyboardButton(text=UI["restart"][lang])]],
                resize_keyboard=True, one_time_keyboard=True)
            edit = None
        await send_or_edit(bot, chat_id, uid, text, markup, edit)
        return
    await finish(bot, chat_id, uid, lang, ans, texts, edit)


def section(icon, title, items):
    return f"<b>{icon} {title}</b>\n" + "\n".join(f"▫️ {html.escape(i)}" for i in items) if items else ""


async def finish(bot, chat_id, uid, lang, ans, texts, edit):
    thinking = await send_or_edit(bot, chat_id, uid, UI["thinking"][lang], None, edit)
    res = await assess(lang, ans, texts)
    ai, li = res["ai"], LI[lang]
    db.execute(
        "INSERT INTO results(user_id,country,pct,answers_json,explanation,created_at,rule_pct,ai_pct,ai_json) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (uid, country_code(ans), res["final"], json.dumps({"ans": ans, "texts": texts}, ensure_ascii=False),
         None, int(time.time()), res["rule"], ai["ai_score"] if ai else None,
         json.dumps({"risks": res["risks"], "strengths": res["strengths"]}) if ai else None))
    rid = db.execute("SELECT MAX(id) FROM results WHERE user_id=?", (uid,)).fetchone()[0]
    db.commit()
    if thinking:
        try:
            await thinking.delete()
        except Exception:
            pass
    caption = f"<b>{UI['final'][lang]}: {res['final']}%</b>\n{UI['rules'][lang]} {res['rule']}%" + \
              (f"  ·  {UI['ai'][lang]} {ai['ai_score']}%" if ai else "")
    png = make_card(res["final"], res["rule"], ai["ai_score"] if ai else None, lang)
    await bot.send_photo(chat_id, BufferedInputFile(png, "result.png"), caption=caption)
    advice = [INSIGHTS[i][3][li] for i in res["risks"] if INSIGHTS[i][3]]
    parts = [section("✅", UI["strengths"][lang], [INSIGHTS[i][2][li] for i in res["strengths"]]),
             section("⚠️", UI["risks"][lang], [INSIGHTS[i][2][li] for i in res["risks"]]),
             section("💡", UI["advice"][lang], advice)]
    foot = [] if ai else [f"<i>{UI['no_ai'][lang]}</i>"]
    if ai and res["web"]:
        foot.append(f"<i>{UI['web_used'][lang]}</i>")
    foot.append(f"<i>{UI['disclaimer'][lang]}</i>")
    body = "\n\n".join(p for p in parts + foot if p)
    await bot.send_message(chat_id, body, reply_markup=kb([[btn(UI["pdf_btn"][lang].format(n=PDF_STARS), f"pdf:{rid}")],
                                                                [btn(UI["again"][lang], "go")]]))


def paid(uid, rid):
    return db.execute("SELECT 1 FROM payments WHERE user_id=? AND result_id=?", (uid, rid)).fetchone() is not None


def build_pdf(uid, rid, lang):
    row = db.execute("SELECT pct, rule_pct, ai_pct, ai_json FROM results WHERE id=? AND user_id=?", (rid, uid)).fetchone()
    if not row:
        return None
    pct, rule, ai, aj = row
    ids = json.loads(aj) if aj else {"risks": [], "strengths": []}
    li = LI[lang]
    u = get_user(uid)
    name = " ".join(x for x in (u.get("first_name"), u.get("last_name")) if x) or None
    return make_pdf(lang, pct, rule, ai,
                    [INSIGHTS[i][2][li] for i in ids["strengths"] if i in INSIGHTS],
                    [INSIGHTS[i][2][li] for i in ids["risks"] if i in INSIGHTS],
                    [INSIGHTS[i][3][li] for i in ids["risks"] if i in INSIGHTS and INSIGHTS[i][3]], name)


@dp.callback_query(F.data.startswith("pdf:"))
async def on_pdf(cb: CallbackQuery):
    uid = cb.from_user.id
    lang = get_user(uid).get("lang") or "en"
    rid = int(cb.data.split(":")[1])
    await cb.answer()
    if paid(uid, rid):   # already paid: just send it again
        data = build_pdf(uid, rid, lang)
        if data:
            await cb.bot.send_document(cb.message.chat.id, BufferedInputFile(data, "visa-chance-report.pdf"))
        return
    await cb.bot.send_invoice(cb.message.chat.id, title=UI["pdf_title"][lang], description=UI["pdf_desc"][lang],
                              payload=f"pdf:{rid}", currency="XTR", provider_token="",
                              prices=[LabeledPrice(label=UI["pdf_title"][lang], amount=PDF_STARS)])


@dp.pre_checkout_query()
async def on_pre_checkout(q: PreCheckoutQuery):
    ok = q.invoice_payload.startswith("pdf:") and q.total_amount == PDF_STARS
    await q.answer(ok=ok, error_message=None if ok else "Invalid order")


@dp.message(F.successful_payment)
async def on_paid(m: Message):
    uid, sp = m.from_user.id, m.successful_payment
    lang = get_user(uid).get("lang") or "en"
    rid = int(sp.invoice_payload.split(":")[1])
    db.execute("INSERT INTO payments(user_id,result_id,stars,charge_id,created_at) VALUES(?,?,?,?,?)",
               (uid, rid, sp.total_amount, sp.telegram_payment_charge_id, int(time.time())))
    db.commit()
    try:
        data = build_pdf(uid, rid, lang)
        if not data:
            raise ValueError("result not found")
        await m.answer(UI["pdf_thanks"][lang])
        await m.bot.send_document(m.chat.id, BufferedInputFile(data, "visa-chance-report.pdf"))
    except Exception:
        logging.exception("PDF failed for charge %s", sp.telegram_payment_charge_id)
        await m.answer(UI["pdf_fail"][lang])


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
