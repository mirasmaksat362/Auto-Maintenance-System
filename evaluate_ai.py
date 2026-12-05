import csv
import time
from pathlib import Path
from ai_module import analyze_fault

BASE_DIR = Path(__file__).resolve().parent

DATA_FILE = BASE_DIR / "data" / "ai_test_cases.csv"

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)

RESULT_FILE = REPORT_DIR / "ai_evaluation_results.csv"
SUMMARY_FILE = REPORT_DIR / "ai_evaluation_summary.txt"

results = []

category_correct = 0
risk_correct = 0
both_correct = 0
error_count = 0

total_time = 0

with open(DATA_FILE, encoding="utf-8-sig") as file:
    test_cases = list(csv.DictReader(file))

total = len(test_cases)

if total == 0:
    raise ValueError("Датасет бос!")

print("=" * 60)
print("ЖАСАНДЫ ИНТЕЛЛЕКТІНІ БАҒАЛАУ")
print("=" * 60)
print(f"Сынақ мысалдарының саны: {total}")

for case in test_cases:

    print("\n" + "-" * 60)
    print(f"Сынақ №{case['id']} / {total}")
    print(f"Автокөлік: {case['vehicle']}")
    print(f"Ақау: {case['description']}")

    start_time = time.perf_counter()

    result, error = analyze_fault(
        case["vehicle"],
        case["description"]
    )

    elapsed = time.perf_counter() - start_time
    total_time += elapsed

    if error or result is None:

        error_count += 1

        predicted_category = "Қате"
        predicted_risk = "Қате"

        category_match = False
        risk_match = False

        print(f"Қате: {error}")

    else:

        predicted_category = result["category"]
        predicted_risk = result["risk"]

        category_match = (
            predicted_category ==
            case["expected_category"]
        )

        risk_match = (
            predicted_risk ==
            case["expected_risk"]
        )

        category_correct += int(category_match)
        risk_correct += int(risk_match)

        both_correct += int(
            category_match and risk_match
        )

    print(
        "Күтілетін санат:",
        case["expected_category"]
    )

    print(
        "Анықталған санат:",
        predicted_category
    )

    print(
        "Санат нәтижесі:",
        "Дұрыс" if category_match else "Қате"
    )

    print(
        "Күтілетін қауіп:",
        case["expected_risk"]
    )

    print(
        "Анықталған қауіп:",
        predicted_risk
    )

    print(
        "Қауіп нәтижесі:",
        "Дұрыс" if risk_match else "Қате"
    )

    print(f"Жауап беру уақыты: {elapsed:.2f} сек")

    results.append({

        "id": case["id"],

        "vehicle": case["vehicle"],

        "description": case["description"],

        "expected_category":
            case["expected_category"],

        "predicted_category":
            predicted_category,

        "category_correct":
            int(category_match),

        "expected_risk":
            case["expected_risk"],

        "predicted_risk":
            predicted_risk,

        "risk_correct":
            int(risk_match),

        "both_correct":
            int(category_match and risk_match),

        "response_time":
            round(elapsed, 2),

        "cause":
            result.get("cause", "") if result else "",

        "recommendation":
            result.get("recommendation", "") if result else "",

        "error": error or ""

    })


category_accuracy = (
    category_correct / total * 100
)

risk_accuracy = (
    risk_correct / total * 100
)

overall_accuracy = (
    both_correct / total * 100
)

average_time = total_time / total

success_rate = (
    (total - error_count) / total * 100
)

summary = f"""
==================================================
ЖИ МОДЕЛІН БАҒАЛАУ НӘТИЖЕСІ
==================================================

Модель: Qwen 2.5:3b
Әдіс: ЖИ + ережелер (гибридті)

Барлық сынақтар: {total}

Дұрыс анықталған санаттар: {category_correct}
Қате анықталған санаттар: {total - category_correct}

Санат дәлдігі: {category_accuracy:.2f}%

Дұрыс қауіп деңгейлері: {risk_correct}
Қате қауіп деңгейлері: {total - risk_correct}

Қауіп деңгейінің дәлдігі: {risk_accuracy:.2f}%

Екі параметрі де дұрыс: {both_correct}
Жалпы дәлдік: {overall_accuracy:.2f}%

API немесе өңдеу қателері: {error_count}
Сәтті жауаптар үлесі: {success_rate:.2f}%

Жалпы уақыт: {total_time:.2f} секунд
Орташа жауап беру уақыты: {average_time:.2f} секунд

==================================================
"""

print(summary)

with open(
    RESULT_FILE,
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(results[0].keys())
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
