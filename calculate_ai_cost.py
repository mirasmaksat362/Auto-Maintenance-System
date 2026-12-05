import csv
import math
import statistics
from pathlib import Path
from unittest.mock import patch

import tiktoken
import ai_module


# 1. Файлдардың орналасуы

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "data" / "ai_test_cases.csv"

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)


# 2. API тарифтері (USD)

API_MODEL = "Gemini 2.5 Flash-Lite"

INPUT_PRICE = 0.10

OUTPUT_PRICE = 0.40

PRICE_DATE = "06.12.2026"

PRICE_SOURCE = (
    "https://ai.google.dev/gemini-api/docs/pricing"
)


# 3. Жүктеме сценарийлері

REQUESTS_NORMAL = 10000

REQUESTS_GROWTH = 100000


# 4. Self-hosted болжамды шығындары

HARDWARE_MONTHLY_USD = 20.0

MAINTENANCE_MONTHLY_USD = 10.0

POWER_KW = 0.1

ELECTRICITY_USD_KWH = 0.05

RESPONSE_TIME = 2.10


# 5. Токенизатор

encoder = tiktoken.get_encoding("cl100k_base")


def count_tokens(text):

    return len(encoder.encode(text))


# 6. Датасетті оқу

with open(DATA_FILE, encoding="utf-8-sig") as file:

    cases = list(csv.DictReader(file))


def get_value(row, names):

    for name in names:

        if name in row:

            return row[name].strip()

    raise KeyError(
        f"Баған табылмады: {names}"
    )


# 7. Ollama сұранысы мен жауабын өлшеу

original_post = ai_module.requests.post

measurements = []


def measured_post(*args, **kwargs):

    payload = kwargs["json"]

    response = original_post(*args, **kwargs)

    response.raise_for_status()

    data = response.json()

    input_text = payload["prompt"]

    output_text = data.get("response", "")

    measurements.append({

        "input_tokens": count_tokens(input_text),

        "output_tokens": count_tokens(output_text),

        "ollama_input_tokens":
            data.get("prompt_eval_count"),

        "ollama_output_tokens":
            data.get("eval_count")
    })

    return response


print("=" * 60)

print("ЖИ ИНФЕРЕНС ҚҰНЫН ЕСЕПТЕУ")

print("=" * 60)


for index, row in enumerate(cases, start=1):

    vehicle = get_value(row, [
        "vehicle",
        "car",
        "Автокөлік"
    ])

    description = get_value(row, [
        "description",
        "symptom",
        "symptoms",
        "fault",
        "Ақау"
    ])

    with patch.object(
        ai_module.requests,
        "post",
        side_effect=measured_post
    ):

        ai_module.analyze_fault(
            vehicle,
            description
        )

    print(
        f"Сынақ {index}/{len(cases)} өңделді"
    )


if not measurements:

    raise RuntimeError(
        "Ollama жауаптары алынбады."
    )


# 8. Орташа токендер саны

avg_input = statistics.mean(
    item["input_tokens"]
    for item in measurements
)

avg_output = statistics.mean(
    item["output_tokens"]
    for item in measurements
)


# 9. API құнын есептеу

def api_cost(requests_count):

    return requests_count * (

        avg_input * INPUT_PRICE

        + avg_output * OUTPUT_PRICE

    ) / 1_000_000


# 10. Жергілікті модельдің құны

fixed_cost = (

    HARDWARE_MONTHLY_USD

    + MAINTENANCE_MONTHLY_USD
)


electricity_per_request = (

    POWER_KW

    * RESPONSE_TIME / 3600

    * ELECTRICITY_USD_KWH
)


def local_cost(requests_count):

    return (

        fixed_cost

        + requests_count

        * electricity_per_request
    )


# 11. Екі сценарийді есептеу

api_normal = api_cost(REQUESTS_NORMAL)

api_growth = api_cost(REQUESTS_GROWTH)

local_normal = local_cost(REQUESTS_NORMAL)

local_growth = local_cost(REQUESTS_GROWTH)


# 12. Тиімділік нүктесі

api_per_request = api_cost(1)

difference = (

    api_per_request

    - electricity_per_request
)


if difference > 0:

    break_even = math.ceil(
        fixed_cost / difference
    )

    break_even_text = (
        f"{break_even:,} сұраныс/ай"
    )

else:

    break_even_text = (
        "Берілген шарттарда теңесу нүктесі жоқ"
    )


# 13. Қорытынды есеп

summary = f"""
==================================================
ЖИ ИНФЕРЕНС ҚҰНЫНЫҢ ЕСЕБІ
==================================================

Жоба: AutoService

Жергілікті модель: Qwen 2.5:3b

Салыстырылатын API: {API_MODEL}

Тариф күні: {PRICE_DATE}

Дереккөз: {PRICE_SOURCE}

Токенизатор: cl100k_base

Өлшенген жауаптар: {len(measurements)}

Орташа кіріс токендері: {avg_input:.2f}

Орташа шығыс токендері: {avg_output:.2f}

1 млн кіріс токені: ${INPUT_PRICE:.2f}

1 млн шығыс токені: ${OUTPUT_PRICE:.2f}

--------------------------------------------------
1-СЦЕНАРИЙ: 10 000 СҰРАНЫС/АЙ
--------------------------------------------------

API құны: ${api_normal:.4f}

Жергілікті модель: ${local_normal:.4f}

--------------------------------------------------
2-СЦЕНАРИЙ: 100 000 СҰРАНЫС/АЙ
--------------------------------------------------

API құны: ${api_growth:.4f}

Жергілікті модель: ${local_growth:.4f}

--------------------------------------------------
ТИІМДІЛІК НҮКТЕСІ
--------------------------------------------------

Теңесу нүктесі: {break_even_text}

Жабдықтың айлық есептік шығыны:
${HARDWARE_MONTHLY_USD:.2f}

Техникалық қолдау:
${MAINTENANCE_MONTHLY_USD:.2f}

Болжамды қуат: {POWER_KW} кВт

Электр энергиясының есептік тарифі:
${ELECTRICITY_USD_KWH}/кВт*сағ

Орташа өңдеу уақыты:
{RESPONSE_TIME} секунд

--------------------------------------------------
ШЕКТЕУЛЕР
--------------------------------------------------

Токендер tiktoken арқылы бағаланды.
Gemini моделінің нақты токенизациясы
өзгеше болуы мүмкін.

Жергілікті шығындар болжамды.
Нақты электр тұтынуы өлшенген жоқ.

Бос тұру кезіндегі энергия шығыны,
қосымша серверлер және масштабтау
шығындары есептелген жоқ.

API қолданудың ақылы тарифі есептелді.
Нақты API сұраныстары жіберілген жоқ.

==================================================
"""

print(summary)


# 14. TXT есебін сақтау

summary_path = REPORT_DIR / "ai_cost_summary.txt"

summary_path.write_text(
    summary,
    encoding="utf-8"
)


# 15. CSV есебін сақтау

csv_path = REPORT_DIR / "ai_cost_comparison.csv"

with open(
    csv_path,
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "Сценарий",
        "Сұраныстар саны",
        "API құны USD",
        "Жергілікті модель USD"
    ])

    writer.writerow([
        "Қалыпты",
        REQUESTS_NORMAL,
        round(api_normal, 4),
        round(local_normal, 4)
    ])

    writer.writerow([
        "10 есе өсу",
        REQUESTS_GROWTH,
        round(api_growth, 4),
        round(local_growth, 4)
    ])


# 16. Токен өлшемдерін сақтау

token_path = REPORT_DIR / "ai_token_measurements.csv"

with open(
    token_path,
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=measurements[0].keys()
    )

    writer.writeheader()

    writer.writerows(measurements)


print("Есептер сақталды:")

print(summary_path)

print(csv_path)

print(token_path)