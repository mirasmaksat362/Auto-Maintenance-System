import csv
import time
from pathlib import Path
from ai_module import fallback_analysis


BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "data" / "ai_test_cases.csv"

REPORT_DIR = BASE_DIR / "reports" / "rule_based"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

RESULT_FILE = REPORT_DIR / "baseline_results.csv"

SUMMARY_FILE = REPORT_DIR / "baseline_summary.txt"


with open(DATA_FILE, encoding="utf-8-sig") as file:

    reader = csv.DictReader(file)

    cases = list(reader)


def get_value(row, names):

    for name in names:

        if name in row:

            return row[name].strip()

    raise KeyError(
        f"Баған табылмады: {names}. "
        f"Қолжетімді бағандар: {list(row.keys())}"
    )


results = []

category_correct = 0

risk_correct = 0

both_correct = 0

errors = 0

total_time = 0


print("=" * 60)

print("ЖИ-СЫЗ БАЗАЛЫҚ АЛГОРИТМДІ БАҒАЛАУ")

print("=" * 60)

print(f"Сынақ саны: {len(cases)}")


for index, row in enumerate(cases, start=1):

    description = get_value(row, [
        "description",
        "symptom",
        "symptoms",
        "fault",
        "Ақау"
    ])

    expected_category = get_value(row, [
        "expected_category",
        "category",
        "Күтілетін санат"
    ])

    expected_risk = get_value(row, [
        "expected_risk",
        "risk",
        "Күтілетін қауіп"
    ])

    start = time.perf_counter()

    result, error = fallback_analysis(description)

    elapsed = time.perf_counter() - start

    total_time += elapsed

    if error or not result:

        errors += 1

        predicted_category = "Қате"

        predicted_risk = "Қате"

    else:

        predicted_category = result["category"]

        predicted_risk = result["risk"]

    category_ok = (
        predicted_category == expected_category
    )

    risk_ok = (
        predicted_risk == expected_risk
    )

    both_ok = category_ok and risk_ok

    category_correct += int(category_ok)

    risk_correct += int(risk_ok)

    both_correct += int(both_ok)

    results.append({

        "id": index,

        "description": description,

        "expected_category": expected_category,

        "predicted_category": predicted_category,

        "expected_risk": expected_risk,

        "predicted_risk": predicted_risk,

        "category_correct": int(category_ok),

        "risk_correct": int(risk_ok),

        "both_correct": int(both_ok),

        "response_time": round(elapsed, 6),

        "method": "Rule-based"
    })

    print("-" * 60)

    print(f"Сынақ №{index}")

    print(f"Ақау: {description}")

    print(f"Күтілетін санат: {expected_category}")

    print(f"Анықталған санат: {predicted_category}")

    print(f"Күтілетін қауіп: {expected_risk}")

    print(f"Анықталған қауіп: {predicted_risk}")

    print(
        "Нәтиже:",
        "Дұрыс" if both_ok else "Қате"
    )


total = len(cases)

if total == 0:

    raise ValueError("Датасет бос!")


category_accuracy = category_correct / total * 100

risk_accuracy = risk_correct / total * 100

overall_accuracy = both_correct / total * 100

average_time = total_time / total


summary = f"""
==================================================
ЖИ-СЫЗ БАЗАЛЫҚ АЛГОРИТМ НӘТИЖЕСІ
==================================================

Әдіс: Python ережелері

Ollama қолданылған жоқ.

Барлық сынақтар: {total}

Дұрыс санаттар: {category_correct}

Санат дәлдігі: {category_accuracy:.2f}%

Дұрыс қауіп деңгейлері: {risk_correct}

Қауіп деңгейінің дәлдігі: {risk_accuracy:.2f}%

Екі параметрі де дұрыс: {both_correct}

Жалпы дәлдік: {overall_accuracy:.2f}%

Өңдеу қателері: {errors}

Жалпы уақыт: {total_time:.6f} секунд

Орташа уақыт: {average_time:.6f} секунд

==================================================
"""

print(summary)


with open(
    RESULT_FILE,
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=results[0].keys()
    )

    writer.writeheader()

    writer.writerows(results)


with open(
    SUMMARY_FILE,
    "w",
    encoding="utf-8"
) as file:

    file.write(summary)


print("Нәтижелер сақталды:")

print(RESULT_FILE)

print(SUMMARY_FILE)