"""Pre-written insights (strengths / risks) with advice, in hy / ru / en.

The AI never writes free text for the user. It only picks ids from this list, so
the wording is always correct in every language. p = priority (higher shows first).
"""

# id: (kind, priority, statement (hy, ru, en), advice (hy, ru, en) or None, english hint for the AI)
INSIGHTS = {
    # ---------------- risks
    "overstay": ("risk", 100,
        ("Նախկինում խախտվել է կացության ժամկետը", "Ранее был нарушен срок пребывания", "A previous overstay"),
        ("Սա ամենածանր գործոններից է. նախքան դիմելը խորհրդակցեք իրավաբանի կամ դեսպանատան հետ։",
         "Это один из самых тяжёлых факторов: перед подачей проконсультируйтесь с юристом или консульством.",
         "This is one of the heaviest factors: consult a lawyer or the consulate before applying."),
        "applicant overstayed before"),
    "ban": ("risk", 100,
        ("Արտաքսում կամ մուտքի արգելք", "Депортация или запрет на въезд", "Deportation or an entry ban"),
        ("Հարցը պարզեք դեսպանատանը նախքան դիմելը. արգելքի դեպքում վիզան սովորաբար չի տրվում։",
         "Уточните вопрос в консульстве до подачи: при запрете на въезд виза обычно не выдаётся.",
         "Clarify this with the consulate before applying: with an entry ban a visa is normally refused."),
        "deported or banned"),
    "prev_refusal": ("risk", 90,
        ("Նախկինում վիզայի մերժում է եղել", "Ранее был отказ в визе", "A previous visa refusal"),
        ("Վերացրեք մերժման պատճառը և նոր դիմումում հստակ բացատրեք, թե ինչն է փոխվել՝ կցելով նոր ապացույցներ։",
         "Устраните причину отказа и в новой заявке чётко объясните, что изменилось, приложив новые подтверждения.",
         "Fix the reason for the refusal and explain clearly in the new application what changed, with new evidence."),
        "previously refused a visa"),
    "unemployed": ("risk", 80,
        ("Կայուն աշխատանք չկա", "Нет стабильной работы", "No stable employment"),
        ("Ցույց տվեք այլ կապեր հայրենիքի հետ՝ ընտանիք, սեփականություն, ուսում կամ կայուն եկամտի աղբյուր։",
         "Покажите другие связи с родиной: семья, собственность, учёба или стабильный источник дохода.",
         "Show other ties to your home country: family, property, studies or a stable source of income."),
        "no job"),
    "funds_low": ("risk", 75,
        ("Ֆինանսական միջոցները թույլ են", "Финансовых средств недостаточно", "Limited financial means"),
        ("Կցեք բանկային քաղվածք առնվազն 3–6 ամսվա համար և համոզվեք, որ միջոցները բավարարում են ուղևորության ծախսերին։",
         "Приложите выписку со счёта минимум за 3–6 месяцев и убедитесь, что средств хватает на расходы поездки.",
         "Attach a bank statement for at least 3–6 months and make sure the funds cover the trip costs."),
        "funds look too low for the trip"),
    "income_undocumented": ("risk", 70,
        ("Եկամուտը պաշտոնապես չի հաստատվում", "Доход не подтверждается официально", "Income is not officially documented"),
        ("Հավաքեք եկամուտը հաստատող փաստաթղթեր՝ աշխատավայրի տեղեկանք, հարկային փաստաթղթեր, բանկային քաղվածք։",
         "Соберите документы, подтверждающие доход: справку с работы, налоговые документы, выписку со счёта.",
         "Gather documents that prove income: an employer letter, tax records, a bank statement."),
        "income not documented officially"),
    "ties_weak": ("risk", 70,
        ("Կապերը հայրենիքի հետ թույլ են երևում", "Связи с родиной выглядят слабыми", "Ties to the home country look weak"),
        ("Ցույց տվեք վերադառնալու պատճառները՝ աշխատանք, ընտանիք, սեփականություն, ուսում։",
         "Покажите причины вернуться: работа, семья, собственность, учёба.",
         "Show your reasons to return: job, family, property, studies."),
        "weak ties to the home country"),
    "sponsor_weak": ("risk", 65,
        ("Ուղևորությունը վճարում է մեկ ուրիշը, բայց նրա եկամուտը չի հաստատվում", "Поездку оплачивает другой человек, но его доход не подтверждён", "Someone else pays, but their income is not documented"),
        ("Կցեք հովանավորի նամակը, նրա եկամտի և ձեզ հետ կապի փաստաթղթերը։",
         "Приложите письмо спонсора, документы о его доходе и о вашей связи с ним.",
         "Attach the sponsor's letter plus documents on their income and their relation to you."),
        "sponsor without documented income"),
    "purpose_work": ("risk", 65,
        ("Նպատակը աշխատանքն է", "Цель поездки — работа", "The stated purpose is work"),
        ("Կարճաժամկետ Շենգենյան վիզան սովորաբար թույլ չի տալիս աշխատել. ստուգեք՝ արդյոք Ձեզ պետք է աշխատանքային (D) վիզա։",
         "Краткосрочная шенгенская виза обычно не позволяет работать: проверьте, не нужна ли вам рабочая виза (D).",
         "A short-stay Schengen visa normally does not allow work: check whether you need a work (D) visa."),
        "purpose is work"),
    "no_travel": ("risk", 55,
        ("Ճամփորդական փորձը քիչ է", "Мало опыта поездок", "Little travel history"),
        ("Սկսեք կարճ, հստակ պլանավորված ուղևորությունից. նախորդ ճամփորդությունները մեծացնում են վստահությունը։",
         "Начните с короткой, чётко спланированной поездки: прошлые поездки повышают доверие.",
         "Start with a short, well-planned trip: previous travel builds trust."),
        "little or no travel history"),
    "no_booking": ("risk", 50,
        ("Ամրագրումներ չկան", "Нет бронирований", "No bookings yet"),
        ("Ամրագրեք վերադարձի տոմսեր և կացարան՝ հնարավորության դեպքում չեղարկվող պայմանով։",
         "Забронируйте обратные билеты и жильё, по возможности с бесплатной отменой.",
         "Book return flights and accommodation, ideally with free cancellation."),
        "no flight or hotel bookings"),
    "no_insurance": ("risk", 45,
        ("Ապահովագրություն չկա", "Нет страховки", "No travel insurance"),
        ("Ձեռք բերեք Շենգենի պահանջներին համապատասխան ապահովագրություն (ծածկույթ առնվազն 30 000 եվրո)։",
         "Оформите страховку, соответствующую требованиям Шенгена (покрытие не менее 30 000 евро).",
         "Get insurance that meets Schengen rules (coverage of at least 30,000 euros)."),
        "no insurance"),
    "no_itinerary": ("risk", 40,
        ("Ուղևորության հստակ ծրագիր չկա", "Нет чёткого плана поездки", "No clear itinerary"),
        ("Կազմեք օրավարի ծրագիր՝ քաղաքներ, կացարան, ամսաթվեր։",
         "Составьте план по дням: города, жильё, даты.",
         "Write a day-by-day plan: cities, accommodation, dates."),
        "no clear itinerary"),
    "docs_incomplete": ("risk", 60,
        ("Փաստաթղթերը լրիվ պատրաստ չեն", "Документы подготовлены не полностью", "Documents are not fully ready"),
        ("Անցեք դեսպանատան փաստաթղթերի ցանկով և լրացրեք բացակայողները նախքան դիմելը։",
         "Пройдите по списку документов консульства и дополните недостающие до подачи.",
         "Go through the consulate's document list and complete what's missing before applying."),
        "documents incomplete"),
    "short_notice": ("risk", 35,
        ("Մեկնումը շատ մոտ է", "Выезд очень скоро", "Departure is very soon"),
        ("Դիմեք ավելի շուտ. քննությունը սովորաբար տևում է մինչև 15 օր, երբեմն ավելի։",
         "Подайте заявку раньше: рассмотрение обычно занимает до 15 дней, иногда дольше.",
         "Apply earlier: processing usually takes up to 15 days, sometimes longer."),
        "travel date too close"),
    "applying_third": ("risk", 30,
        ("Դիմում եք ոչ Ձեր երկրում", "Подача не в вашей стране", "Applying outside your home country"),
        ("Ստուգեք՝ արդյոք ունեք օրինական կացություն այդ երկրում և կարող եք արդյոք այնտեղ դիմել։",
         "Проверьте, есть ли у вас законное пребывание в этой стране и можно ли подавать там.",
         "Check that you legally reside there and are allowed to apply in that country."),
        "applying in a third country"),
    # ---------------- strengths
    "clean_record": ("strength", 95,
        ("Մաքուր պատմություն՝ առանց մերժումների և խախտումների", "Чистая история: без отказов и нарушений", "Clean record: no refusals or violations"), None,
        "no refusals and no violations"),
    "prior_schengen": ("strength", 90,
        ("Նախկինում ունեցել եք Շենգենյան վիզա", "Ранее была шенгенская виза", "You have held a Schengen visa before"), None,
        "had Schengen visa"),
    "prior_western": ("strength", 85,
        ("Ունեք ԱՄՆ/ՄԲ/այլ երկրների վիզա", "Есть визы США/Великобритании/других стран", "You hold a US/UK/other visa"), None,
        "has US/UK/Canada/Japan/Australia visa"),
    "stable_job": ("strength", 80,
        ("Կայուն աշխատանք կամ բիզնես", "Стабильная работа или бизнес", "Stable job or business"), None,
        "stable job or business"),
    "funds_good": ("strength", 75,
        ("Բավարար ֆինանսական միջոցներ", "Достаточные финансовые средства", "Sufficient financial means"), None,
        "good funds"),
    "ties_strong": ("strength", 70,
        ("Ամուր կապեր հայրենիքի հետ", "Прочные связи с родиной", "Strong ties to the home country"), None,
        "strong ties to the home country"),
    "strong_travel": ("strength", 65,
        ("Հարուստ ճամփորդական փորձ", "Богатый опыт поездок", "Rich travel history"), None,
        "lots of travel history"),
    "docs_ready": ("strength", 60,
        ("Փաստաթղթերը և ամրագրումները պատրաստ են", "Документы и бронирования готовы", "Documents and bookings are ready"), None,
        "documents and bookings ready"),
    "clear_purpose": ("strength", 55,
        ("Հստակ նպատակ և ծրագիր", "Чёткая цель и план", "Clear purpose and plan"), None,
        "clear purpose and plan"),
}


def lab(ans, qbyid, qid):
    i = ans.get(qid)
    return qbyid[qid]["o"][i][2] if i is not None and i >= 0 and qbyid[qid]["o"] else None


def detect(ans, qbyid):
    """Deterministic insights from the answers (no AI involved)."""
    L = lambda q: lab(ans, qbyid, q)
    ids = []
    add = lambda c, i: ids.append(i) if c else None
    add(ans.get("20") == 0, "overstay")
    add(ans.get("21") == 0, "ban")
    add(L("15") == "Yes", "prev_refusal")
    add(L("24") == "Unemployed", "unemployed")
    add(L("33") in ("under 500", "500–1500") or L("38") == "No", "funds_low")
    add(L("32") == "No" or L("26") == "No", "income_undocumented")
    add(L("43") == "No" and L("45") == "No", "ties_weak")
    add(L("35") in ("A sponsor", "The host") and L("37") == "No", "sponsor_weak")
    add(L("6") == "Work", "purpose_work")
    add(L("18") == "0" or (L("19") == "None" and L("9") == "No"), "no_travel")
    add(L("46") == "No" and L("47") == "No", "no_booking")
    add(L("48") == "No", "no_insurance")
    add(L("50") == "No", "no_itinerary")
    add(L("51") == "Few", "docs_incomplete")
    add(L("8") == "within 2 weeks", "short_notice")
    add(L("5") == "In another country", "applying_third")
    clean = L("20") == "No" and L("21") == "No" and L("15") == "No"
    add(clean, "clean_record")
    add(L("9") == "Yes", "prior_schengen")
    add("Yes" in (L("12"), L("13"), L("14")), "prior_western")
    add(L("24") in ("Employed", "Business owner") and L("25") in ("1–3 years", "over 3 years"), "stable_job")
    add(L("33") in ("1500–4000", "over 4000") and L("38") != "No", "funds_good")
    add((L("43") == "Yes" and L("45") == "Yes") or (L("40") == "Married" and L("42") == "Yes"), "ties_strong")
    add(L("18") in ("4–10", "more than 10") and L("22") != "No", "strong_travel")
    add(L("51") == "All ready" and L("46") == "Yes", "docs_ready")
    add(L("50") == "Yes" and L("47") == "Yes", "clear_purpose")
    return ids


def pick(ids, kind, n):
    seen, out = set(), []
    for i in sorted((x for x in ids if x in INSIGHTS and INSIGHTS[x][0] == kind), key=lambda x: -INSIGHTS[x][1]):
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out[:n]


# Which questions decide each id. If the user answered any of them with a button,
# the rules already know the truth and the AI may not add or contradict that id.
DEPENDS = {
    "overstay": ("20",), "ban": ("21",), "prev_refusal": ("15",), "prior_schengen": ("9",),
    "prior_western": ("12", "13", "14"), "stable_job": ("24", "25"), "unemployed": ("24",),
    "funds_low": ("33", "38"), "funds_good": ("33", "38"), "income_undocumented": ("32", "26"),
    "ties_weak": ("43", "45"), "ties_strong": ("43", "45"), "sponsor_weak": ("35", "37"),
    "purpose_work": ("6",), "no_travel": ("18", "19"), "strong_travel": ("18", "22"),
    "no_booking": ("46", "47"), "no_insurance": ("48",), "no_itinerary": ("50",),
    "docs_incomplete": ("51",), "docs_ready": ("51", "46"), "short_notice": ("8",),
    "applying_third": ("5",), "clean_record": ("20", "21", "15"), "clear_purpose": ("50", "47"),
}


def allowed_from_ai(ids, ans):
    """Keep AI-suggested ids only where no governing question was answered with a button."""
    return [i for i in ids if i in INSIGHTS and not any(ans.get(q, -1) >= 0 for q in DEPENDS.get(i, ()))]
