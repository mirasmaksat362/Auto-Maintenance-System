import csv
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


# 14-зертханалық жұмыста берілген бағалар

initiatives = [

    ["Көлік карточкасы", 9, 9, 8, 3],

    ["Еске салу", 9, 8, 8, 3],

    ["Резервтік көшіру", 7, 8, 10, 3],

    ["Тіркеу", 8, 8, 5, 3],

    ["ТО жоспарлау", 10, 10, 9, 5],

    ["Рөлдер және құқықтар", 9, 8, 10, 5],

    ["Қызмет тарихы", 8, 6, 6, 5],

    ["Экспорт", 5, 3, 3, 3],

    ["Аналитика", 6, 4, 4, 5],

    ["ЖИ жіктеу", 6, 4, 5, 8]

]


results = []


for name, bv, tc, rr, js in initiatives:

    cost_of_delay = bv + tc + rr

    wsjf = cost_of_delay / js

    results.append({

        "Бастама": name,

        "Бизнес құндылығы": bv,

        "Шұғылдық": tc,

        "Тәуекелді азайту": rr,

        "Жұмыс көлемі": js,

        "Кешігу құны": cost_of_delay,

        "WSJF": wsjf

    })


results.sort(
    key=lambda item: item["WSJF"],
    reverse=True
)


for index, item in enumerate(results, start=1):

    item["Рейтинг"] = index


print("=" * 75)

print("AUTOSERVICE — WSJF БОЙЫНША БАҒАЛАУ")

print("=" * 75)


print(
    f"{'№':<4}"
    f"{'Бастама':<28}"
    f"{'BV':>5}"
    f"{'TC':>5}"
    f"{'RR':>5}"
    f"{'JS':>5}"
    f"{'WSJF':>10}"
)

print("-" * 75)


for item in results:

    print(
        f"{item['Рейтинг']:<4}"
        f"{item['Бастама']:<28}"
        f"{item['Бизнес құндылығы']:>5}"
        f"{item['Шұғылдық']:>5}"
        f"{item['Тәуекелді азайту']:>5}"
        f"{item['Жұмыс көлемі']:>5}"
        f"{item['WSJF']:>10.2f}"
    )


print("\nТОП-3 БАСТАМА")

print("-" * 75)


reasons = {

    "Көлік карточкасы":
        "Жүйенің негізгі деректер көзін қалыптастырады.",

    "Еске салу":
        "Техникалық қызмет көрсету мерзімін өткізіп "
        "алмауға көмектеседі.",

    "Резервтік көшіру":
        "Маңызды деректердің жоғалу қаупін азайтады."

}


for item in results[:3]:

    name = item["Бастама"]

    print(
        f"{item['Рейтинг']}. "
        f"{name}: {item['WSJF']:.2f}"
    )

    print(reasons.get(name, ""))


csv_path = REPORT_DIR / "wsjf_results.csv"


fields = [

    "Рейтинг",

    "Бастама",

    "Бизнес құндылығы",

    "Шұғылдық",

    "Тәуекелді азайту",

    "Жұмыс көлемі",

    "Кешігу құны",

    "WSJF"

]


with open(
    csv_path,
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fields
    )

    writer.writeheader()

    for item in results:

        row = item.copy()

        row["WSJF"] = round(
            row["WSJF"], 2
        )

        writer.writerow(row)


summary = """# WSJF бойынша қорытынды

Жоба: AutoService.

Зертханалық жұмыс: №14.

Бағаланған бастамалар саны: 10.

Бағалар бұрынғы зертханалық есептен алынды.
Олар шартты эксперттік бағалар болып табылады.

Формула:
WSJF = (BV + TC + RR) / JS

## Топ-3 бастама

1. Көлік карточкасы — 8.67.
Жүйенің негізгі деректер көзі.

2. Еске салу — 8.33.
Техникалық қызмет мерзімін бақылау.

3. Резервтік көшіру — 8.33.
Деректерді жоғалту қаупін азайту.

Еске салу және резервтік көшіру
бірдей WSJF ұпайына ие.

Еске салу модулі ТО жоспарлау
модуліне тәуелді. Сондықтан нақты
орындау реті тәуелділіктерге
сәйкес түзетіледі.

Рейтинг жобаның бастапқы
бастамаларын бағалайды.
Орындалған тапсырмаларды қайта
орындау талап етілмейді.

Негізі: 14-дәріс, 35-слайд.
"""


summary_path = REPORT_DIR / "wsjf_summary.md"

summary_path.write_text(
    summary,
    encoding="utf-8"
)


print("\n" + "=" * 75)

print("Есептер сақталды:")

print(csv_path)

print(summary_path)