# Questions, options (hy / ru / en) and weights for the visa-chance bot.
# Option tuple: (hy, ru, en, weight). Weights are STARTING VALUES -- tune them
# (or replace with a trained model) once real outcomes are collected.

# code, hy, ru, en
COUNTRIES = [
    ("am", "Հայաստան", "Армения", "Armenia"),
    ("ge", "Վրաստան", "Грузия", "Georgia"),
    ("az", "Ադրբեջան", "Азербайджан", "Azerbaijan"),
    ("ru", "Ռուսաստան", "Россия", "Russia"),
    ("ua", "Ուկրաինա", "Украина", "Ukraine"),
    ("by", "Բելառուս", "Беларусь", "Belarus"),
    ("kz", "Ղազախստան", "Казахстан", "Kazakhstan"),
    ("uz", "Ուզբեկստան", "Узбекистан", "Uzbekistan"),
    ("kg", "Ղրղզստան", "Кыргызстан", "Kyrgyzstan"),
    ("tj", "Տաջիկստան", "Таджикистан", "Tajikistan"),
    ("md", "Մոլդովա", "Молдова", "Moldova"),
    ("tm", "Թուրքմենստան", "Туркменистан", "Turkmenistan"),
    ("other", "Այլ երկիր", "Другая страна", "Other country"),
]

# Citizens of these may enter Schengen visa-free with a biometric passport.
# VERIFY against the current EU rules before launch.
VISA_FREE = {"ge", "md", "ua"}

# Starting approval rate (%) per country. PLACEHOLDERS: replace with real
# numbers from the EU Schengen visa statistics (approval = 100 - refusal rate).
BASE = {"default": 70}

# Answers that cap the result no matter what else: {question_id: option_index}
HARD = {"20": 0, "21": 0}
HARD_CAP = 15

# Max POSITIVE points per question group. Many good answers in one area are correlated
# (a person with a job usually also has a letter, leave, stable income...), so they must
# not pile up and drown out a serious red flag. Negatives are never capped.
GROUP_CAP = {"profile": 3, "basic": 6, "visas": 18, "travel": 10, "work": 14,
             "money": 14, "ties": 10, "docs": 10, "contact": 0, "notes": 0}


def YN(y=0, n=0):
    return [("Այո", "Да", "Yes", y), ("Ոչ", "Нет", "No", n)]


NA = ("Չի վերաբերում", "Не применимо", "Not applicable", 0)


# kind: "choice" (buttons), "text" (typed, validated by `check`: name/city/email), "number" (typed, min/max), "phone" (contact button or typed)
# free: choice question that also lets the user type their own answer
REQUIRED = {"n1", "n2", "1", "3"}  # no "skip" button
GROUPS = {
    "profile": ("Ձեր մասին", "О вас", "About you"),
    "basic": ("Ուղևորություն", "Поездка", "The trip"),
    "visas": ("Վիզաների պատմություն", "История виз", "Visa history"),
    "travel": ("Ճամփորդական փորձ", "Опыт поездок", "Travel record"),
    "work": ("Աշխատանք և ուսում", "Работа и учёба", "Work and study"),
    "money": ("Ֆինանսներ", "Финансы", "Finances"),
    "ties": ("Կապեր հայրենիքի հետ", "Связи с родиной", "Ties to home"),
    "docs": ("Փաստաթղթեր", "Документы", "Documents"),
    "contact": ("Կապ", "Контакты", "Contact"),
    "notes": ("Լրացուցիչ", "Дополнительно", "Anything else"),
}


def Q(qid, group, t, o, cond=None, kind="choice", free=False, lo=None, hi=None, check=None):
    return {"id": qid, "group": group, "t": t, "o": o, "cond": cond,
            "kind": kind, "free": free, "lo": lo, "hi": hi, "check": check}


def age_weight(a):
    if a < 18:
        return -2
    if a <= 25:
        return -3
    if a <= 35:
        return 0
    return 3


QUESTIONS = [
    # ---- About you
    Q("n1", "profile", ("Ձեր անունը", "Ваше имя", "Your first name"), [], kind="text", check="name"),
    Q("n2", "profile", ("Ձեր ազգանունը", "Ваша фамилия", "Your last name"), [], kind="text", check="name"),
    Q("n2p", "profile", ("Ձեր հայրանունը", "Ваше отчество", "Your patronymic (middle name)"), [], kind="text", check="name"),
    Q("n3", "profile", ("Ձեր սեռը", "Ваш пол", "Your sex"),
      [("Արական", "Мужской", "Male", 0), ("Իգական", "Женский", "Female", 0),
       ("Նախընտրում եմ չասել", "Не указывать", "Prefer not to say", 0)]),
    Q("3", "profile", ("Ձեր տարիքը (թվով, օրինակ՝ 34)", "Ваш возраст (числом, например 34)", "Your age (a number, e.g. 34)"), [], kind="number", lo=14, hi=100),
    # ---- Basics
    Q("1", "basic", ("Ո՞ր երկրի քաղաքացի եք", "Гражданином какой страны вы являетесь?", "Which country are you a citizen of?"),
      [(c[1], c[2], c[3], 0) for c in COUNTRIES]),
    Q("n4", "profile", ("Ձեր հեռախոսահամարը (կարող եք ուղարկել կոճակով)", "Ваш номер телефона (можно отправить кнопкой)", "Your phone number (you can send it with the button)"), [], kind="phone"),
    Q("2", "basic", ("Ունե՞ք կենսաչափական (բիոմետրիկ) արտասահմանյան անձնագիր", "Есть ли у вас биометрический загранпаспорт?", "Do you have a biometric passport?"),
      YN(0, 0), cond={"country": ["ge", "md", "ua"]}),
    Q("4", "basic", ("Ո՞ր երկիր եք գնալու (հիմնական նպատակակետ)", "В какую страну вы едете (основная цель)?", "What is your main destination?"),
      [("Գերմանիա", "Германия", "Germany", 0), ("Ֆրանսիա", "Франция", "France", 0), ("Իտալիա", "Италия", "Italy", 0),
       ("Իսպանիա", "Испания", "Spain", 0), ("Չեխիա / Լեհաստան", "Чехия / Польша", "Czechia / Poland", 0),
       ("Այլ Շենգենյան երկիր", "Другая страна Шенгена", "Other Schengen country", 0)]),
    Q("5", "basic", ("Որտեղի՞ց եք դիմում", "Где вы подаёте документы?", "Where are you applying?"),
      [("Իմ երկրում", "В своей стране", "In my home country", 0), ("Այլ երկրում", "В другой стране", "In another country", -3)]),
    Q("6", "basic", ("Ուղևորության նպատակը", "Цель поездки", "Purpose of the trip"),
      [("Զբոսաշրջություն", "Туризм", "Tourism", 3), ("Հարազատների/ընկերների այց", "Визит к родственникам/друзьям", "Visiting relatives/friends", 0),
       ("Գործուղում", "Командировка", "Business trip", 1), ("Աշխատանք", "Работа", "Work", -8),
       ("Ուսում", "Учёба", "Study", -2), ("Բուժում", "Лечение", "Medical", -3)]),
    Q("7", "basic", ("Ուղևորության տևողությունը", "Продолжительность поездки", "Trip length"),
      [("մինչև 7 օր", "до 7 дней", "up to 7 days", 2), ("8–14 օր", "8–14 дней", "8–14 days", 2),
       ("15–30 օր", "15–30 дней", "15–30 days", 0), ("31–90 օր", "31–90 дней", "31–90 days", -3)]),
    Q("8", "basic", ("Երբ եք նախատեսում մեկնել", "Когда вы планируете выехать", "When do you plan to travel"),
      [("2 շաբաթվա ընթացքում", "в течение 2 недель", "within 2 weeks", -3), ("2–4 շաբաթից", "через 2–4 недели", "in 2–4 weeks", 0),
       ("1–3 ամսից", "через 1–3 месяца", "in 1–3 months", 2), ("3 ամսից ավելի հետո", "позже чем через 3 месяца", "later than 3 months", 1)]),
    # ---- Previous visas
    Q("9", "visas", ("Նախկինում ունեցե՞լ եք Շենգենյան վիզա", "Была ли у вас ранее шенгенская виза?", "Have you had a Schengen visa before?"), YN(10, 0)),
    Q("10", "visas", ("Քանի՞ անգամ", "Сколько раз?", "How many times?"),
      [("1", "1", "1", 2), ("2–3", "2–3", "2–3", 5), ("4 և ավելի", "4 и более", "4+", 8)], cond={"q": "9", "in": [0]}),
    Q("11", "visas", ("Վերջին վիզայի տեսակը", "Тип последней визы", "Type of your last visa"),
      [("Մեկ մուտքի", "Однократная", "Single entry", 1), ("Բազմակի մուտքի", "Многократная", "Multiple entry", 4)], cond={"q": "9", "in": [0]}),
    Q("12", "visas", ("Ունե՞ք կամ ունեցե՞լ եք ԱՄՆ վիզա", "Есть или была виза США?", "Do you have or have you had a US visa?"), YN(8, 0)),
    Q("13", "visas", ("Ունե՞ք կամ ունեցե՞լ եք Մեծ Բրիտանիայի վիզա", "Есть или была виза Великобритании?", "Do you have or have you had a UK visa?"), YN(6, 0)),
    Q("14", "visas", ("Ունե՞ք Կանադայի, Ճապոնիայի կամ Ավստրալիայի վիզա", "Есть виза Канады, Японии или Австралии?", "Do you have a Canada, Japan or Australia visa?"), YN(5, 0)),
    Q("15", "visas", ("Երբևէ մերժվե՞լ եք որևէ երկրի վիզայից", "Вам когда-либо отказывали в визе (любой страны)?", "Have you ever been refused a visa (any country)?"), YN(-15, 2)),
    Q("16", "visas", ("Քանի՞ անգամ", "Сколько раз?", "How many times?"),
      [("1", "1", "1", -3), ("2–3", "2–3", "2–3", -8), ("4 և ավելի", "4 и более", "4+", -12)], cond={"q": "15", "in": [0]}),
    Q("17", "visas", ("Վերջին մերժման հիմնական պատճառը", "Основная причина последнего отказа", "Main reason for the last refusal"),
      [("Անբավարար միջոցներ", "Недостаточно средств", "Insufficient funds", -4), ("Անհասկանալի նպատակ", "Неясная цель", "Unclear purpose", -4),
       ("Վերադառնալու կասկած", "Сомнения в возвращении", "Doubt about return", -6), ("Փաստաթղթերի խնդիր", "Проблемы с документами", "Document problem", -3),
       ("Չգիտեմ", "Не знаю", "Don't know", 0)], cond={"q": "15", "in": [0]}),
    # ---- Travel history
    Q("18", "travel", ("Քանի՞ երկիր եք այցելել", "Сколько стран вы посетили?", "How many countries have you visited?"),
      [("0", "0", "0", -5), ("1–3", "1–3", "1–3", 0), ("4–10", "4–10", "4–10", 4), ("10-ից ավելի", "более 10", "more than 10", 7)]),
    Q("19", "travel", ("Վերջին 3 տարում քանի՞ արտերկրյա ուղևորություն եք ունեցել", "Сколько зарубежных поездок за последние 3 года?", "How many trips abroad in the last 3 years?"),
      [("Ոչ մեկը", "Ни одной", "None", -4), ("1–2", "1–2", "1–2", 0), ("3 և ավելի", "3 и более", "3+", 4)]),
    Q("20", "travel", ("Երբևէ խախտե՞լ եք կացության ժամկետը որևէ երկրում", "Нарушали ли вы когда-либо срок пребывания в какой-либо стране?", "Have you ever overstayed in any country?"), YN(-30, 0)),
    Q("21", "travel", ("Արտաքսվե՞լ եք կամ ունե՞ք մուտքի արգելք", "Были ли вы депортированы или есть запрет на въезд?", "Have you been deported or banned from entry?"), YN(-30, 0)),
    Q("22", "travel", ("Նախորդ ուղևորություններից ժամանակին վերադարձե՞լ եք", "Возвращались ли вы вовремя из прошлых поездок?", "Did you return on time from previous trips?"),
      [("Այո, միշտ", "Да, всегда", "Yes, always", 3), ("Ոչ", "Нет", "No", -10), ("Ուղևորություններ չեմ ունեցել", "Поездок не было", "No previous trips", 0)]),
    Q("23", "travel", ("Ունե՞ք որևէ երկրի կացության թույլտվություն", "Есть ли у вас вид на жительство в какой-либо стране?", "Do you hold a residence permit in any country?"), YN(4, 0)),
    # ---- Work / study
    Q("24", "work", ("Ձեր զբաղվածությունը", "Ваша занятость", "Your employment"),
      [("Աշխատում եմ", "Работаю по найму", "Employed", 10), ("Ինքնազբաղված եմ", "Самозанятый", "Self-employed", 4),
       ("Բիզնեսի սեփականատեր", "Владелец бизнеса", "Business owner", 6), ("Ուսանող/աշակերտ", "Студент/школьник", "Student", -1),
       ("Թոշակառու", "Пенсионер", "Retired", 4), ("Չեմ աշխատում", "Не работаю", "Unemployed", -14), ("Տնային տնտեսուհի/տնտեսավար", "Домохозяйка/домохозяин", "Homemaker", -6)]),
    Q("25", "work", ("Ստաժը ներկայիս աշխատանքի/բիզնեսի վայրում", "Стаж на текущем месте работы/в бизнесе", "Time at current job/business"),
      [("3 ամսից պակաս", "менее 3 месяцев", "under 3 months", -4), ("3–12 ամիս", "3–12 месяцев", "3–12 months", 0),
       ("1–3 տարի", "1–3 года", "1–3 years", 4), ("3 տարուց ավելի", "более 3 лет", "over 3 years", 7)], cond={"q": "24", "in": [0, 1, 2]}),
    Q("26", "work", ("Աշխատանքը պաշտոնապե՞ս է ձևակերպված", "Работа оформлена официально?", "Is your work officially registered?"), YN(5, -5), cond={"q": "24", "in": [0, 1, 2]}),
    Q("27", "work", ("Կարո՞ղ եք ներկայացնել աշխատանքի տեղեկանք", "Можете предоставить справку с работы?", "Can you provide an employer letter?"), YN(5, -5), cond={"q": "24", "in": [0, 1, 2]}),
    Q("28", "work", ("Արձակուրդը/ազատումը համաձայնեցվա՞ծ է", "Отпуск согласован?", "Is your leave approved?"), YN(3, -3) + [NA], cond={"q": "24", "in": [0, 1, 2]}),
    Q("29", "work", ("Բիզնեսը պաշտոնապե՞ս գրանցված է", "Бизнес официально зарегистрирован?", "Is your business officially registered?"), YN(4, 0) + [NA], cond={"q": "24", "in": [1, 2]}),
    Q("30", "work", ("Կրթական մակարդակը", "Уровень образования", "Education level"),
      [("Դպրոց", "Школа", "School", 0), ("Քոլեջ", "Колледж", "College", 1), ("Բակալավր", "Бакалавр", "Bachelor", 2), ("Մագիստրոս և ավելի", "Магистр и выше", "Master or higher", 3)]),
    # ---- Finances
    Q("31", "money", ("Ամսական եկամուտը (դոլարով)", "Ежемесячный доход (в долларах)", "Monthly income (USD)"),
      [("300-ից պակաս", "менее 300", "under 300", -6), ("300–700", "300–700", "300–700", -2), ("700–1500", "700–1500", "700–1500", 3), ("1500-ից ավելի", "более 1500", "over 1500", 6)]),
    Q("32", "money", ("Եկամուտը պաշտոնապե՞ս է հաստատվում", "Доход подтверждается официально?", "Is your income officially documented?"),
      [("Այո, ամբողջությամբ", "Да, полностью", "Yes, fully", 4), ("Մասամբ", "Частично", "Partly", -1), ("Ոչ", "Нет", "No", -6)]),
    Q("33", "money", ("Բանկային հաշվի մնացորդը (դոլարով)", "Остаток на счёте (в долларах)", "Bank balance (USD)"),
      [("500-ից պակաս", "менее 500", "under 500", -8), ("500–1500", "500–1500", "500–1500", -2), ("1500–4000", "1500–4000", "1500–4000", 3), ("4000-ից ավելի", "более 4000", "over 4000", 6)]),
    Q("34", "money", ("Հաշվի վրա վերջին 6 ամսում կան կանոնավոր շարժեր", "На счёте есть регулярные движения за последние 6 месяцев", "Regular account activity for the last 6 months"), YN(4, -5)),
    Q("35", "money", ("Ո՞վ է վճարում ուղևորության համար", "Кто оплачивает поездку?", "Who pays for the trip?"),
      [("Ես ինքս", "Я сам(а)", "Myself", 3), ("Հովանավոր", "Спонсор", "A sponsor", -2), ("Հրավիրող կողմը", "Принимающая сторона", "The host", -1), ("Գործատուն", "Работодатель", "My employer", 2)]),
    Q("36", "money", ("Հովանավորի կապը ձեզ հետ", "Кем вам приходится спонсор?", "Sponsor's relation to you"),
      [("Մերձավոր ազգական", "Близкий родственник", "Close relative", 0), ("Ընկեր/ծանոթ", "Друг/знакомый", "Friend/acquaintance", -3), ("Ընկերություն", "Компания", "Company", 0)], cond={"q": "35", "in": [1]}),
    Q("37", "money", ("Հովանավորի եկամուտը փաստաթղթավորվա՞ծ է", "Доход спонсора подтверждён документами?", "Is the sponsor's income documented?"), YN(2, -2), cond={"q": "35", "in": [1]}),
    Q("38", "money", ("Միջոցները բավարա՞ր են ուղևորության բյուջեի համար", "Хватает ли средств на бюджет поездки?", "Are your funds enough for the trip budget?"),
      [("Այո, ապահովությամբ", "Да, с запасом", "Yes, with margin", 4), ("Հազիվ", "Едва хватает", "Barely", 0), ("Ոչ", "Нет", "No", -8)]),
    Q("39", "money", ("Վերջին 12 ամսում կայուն եկամուտ ունե՞ք", "Есть ли у вас стабильный доход последние 12 месяцев?", "Stable income over the last 12 months?"), YN(3, -3)),
    # ---- Ties to home
    Q("40", "ties", ("Ընտանեկան կարգավիճակը", "Семейное положение", "Marital status"),
      [("Ամուսնացած/ա", "Женат/замужем", "Married", 4), ("Միայնակ", "Не в браке", "Single", 0), ("Ամուսնալուծված", "Разведён/разведена", "Divorced", 0), ("Այրի", "Вдова/вдовец", "Widowed", 1)]),
    Q("41", "ties", ("Երեխաներ ունե՞ք", "Есть ли у вас дети?", "Do you have children?"), YN(3, 0)),
    Q("42", "ties", ("Երեխաները մնու՞մ են հայրենիքում", "Остаются ли дети дома?", "Do the children stay at home?"), YN(3, -4), cond={"q": "41", "in": [0]}),
    Q("43", "ties", ("Սեփական կամ ընտանիքի բնակարան ունե՞ք", "Есть ли своё жильё (или жильё семьи)?", "Do you own (or your family owns) housing?"), YN(5, 0)),
    Q("44", "ties", ("Սեփական մեքենա ունե՞ք", "Есть ли своя машина?", "Do you own a car?"), YN(2, 0)),
    Q("45", "ties", ("Մերձավոր ընտանիքը մնու՞մ է հայրենիքում", "Остаётся ли близкая семья на родине?", "Does your close family remain at home?"), YN(3, -2)),
    # ---- Documents and plan
    Q("46", "docs", ("Ավիատոմսերը (վերադարձի հետ) ամրագրվա՞ծ են", "Авиабилеты (туда-обратно) забронированы?", "Are return flights booked?"), YN(3, 0)),
    Q("47", "docs", ("Հյուրանոցը/կացարանը ամրագրվա՞ծ է", "Жильё/отель забронированы?", "Is accommodation booked?"), YN(3, 0)),
    Q("48", "docs", ("Ունե՞ք ճանապարհորդական ապահովագրություն", "Есть ли туристическая страховка?", "Do you have travel insurance?"), YN(2, 0)),
    Q("49", "docs", ("Ունե՞ք հրավերի նամակ", "Есть ли письмо-приглашение?", "Do you have an invitation letter?"), YN(4, 0) + [NA]),
    Q("50", "docs", ("Ունե՞ք ուղևորության մանրամասն ծրագիր", "Есть ли подробный план поездки?", "Do you have a detailed itinerary?"), YN(4, -2)),
    Q("51", "docs", ("Փաստաթղթերի պատրաստվածությունը", "Готовность документов", "Document readiness"),
      [("Բոլորը պատրաստ են", "Все готово", "All ready", 5), ("Մեծ մասը", "Большая часть", "Most of them", 1), ("Քիչը", "Мало", "Few", -6)]),
    # ---- Contact (useful to the bot owner)
    Q("c1", "contact", ("Ո՞ր քաղաքում եք ապրում", "В каком городе вы живёте?", "Which city do you live in?"), [], kind="text", check="city"),
    Q("c2", "contact", ("Ձեր էլ. փոստը (ցանկության դեպքում)", "Ваш e-mail (по желанию)", "Your e-mail (optional)"), [], kind="text", check="email"),
    Q("c3", "contact", ("Կարո՞ղ ենք 2–3 ամսից հարցնել՝ ինչպես ավարտվեց Ձեր դիմումը (սա օգնում է բարելավել գնահատականը)", "Можно ли спросить вас через 2–3 месяца, чем закончилась подача (это помогает улучшить оценку)?", "May we ask you in 2–3 months how your application ended (this helps improve the estimate)?"), YN(0, 0)),
    Q("c4", "contact", ("Ցանկանո՞ւմ եք, որ կապնվենք Ձեզ հետ՝ դիմումի պատրաստման հարցում օգնելու համար", "Хотите, чтобы мы связались с вами и помогли с подготовкой заявки?", "Would you like us to contact you to help prepare your application?"), YN(0, 0)),
    Q("c5", "contact", ("Ինչպե՞ս իմացաք այս բոտի մասին", "Как вы узнали об этом боте?", "How did you hear about this bot?"),
      [("Instagram", "Instagram", "Instagram", 0), ("Facebook", "Facebook", "Facebook", 0), ("Telegram", "Telegram", "Telegram", 0),
       ("Ընկերոջից", "От друга", "From a friend", 0)], free=True),
    Q("52", "notes", ("Կա՞ ևս մի բան, որ կարևոր եք համարում (հատուկ հանգամանքներ, հարցեր)", "Есть ли ещё что-то важное (особые обстоятельства, вопросы)?", "Anything else that matters (special circumstances, questions)?"), [], kind="text"),
]

QBY = {q["id"]: q for q in QUESTIONS}
for _qid in ("6", "17", "24", "35", "c5"):
    QBY[_qid]["free"] = True


# dial codes used to complete local phone numbers
DIAL = {"am": "374", "ge": "995", "az": "994", "ru": "7", "ua": "380", "by": "375", "kz": "7",
        "uz": "998", "kg": "996", "tj": "992", "md": "373", "tm": "993"}
