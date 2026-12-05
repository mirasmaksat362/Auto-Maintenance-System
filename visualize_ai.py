import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

df = pd.read_csv(
    REPORT_DIR / "ai_evaluation_results.csv"
)

plt.rcParams["font.family"] = "DejaVu Sans"

# 1. Дәлдік көрсеткіштері

labels = [
    "Ақау санаты",
    "Қауіп деңгейі",
    "Жалпы дәлдік",
    "Сәтті жауаптар"
]

values = [
    df["category_correct"].mean() * 100,
    df["risk_correct"].mean() * 100,
    df["both_correct"].mean() * 100,
    df["error"].isna().mean() * 100
]

plt.figure(figsize=(10, 6))

bars = plt.bar(
    labels,
    values,
    color=["#2563eb", "#16a34a",
           "#eab308", "#64748b"]
)

for bar, value in zip(bars, values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        value + 1,
        f"{value:.2f}%",
        ha="center"
    )

plt.title("ЖИ жүйесінің дәлдік көрсеткіштері")
plt.ylabel("Дәлдік (%)")
plt.ylim(0, 115)
plt.grid(axis="y", alpha=0.2)
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "ai_accuracy.png",
    dpi=300
)

plt.close()

# 2. Дұрыс және қате жауаптар

correct = [
    df["category_correct"].sum(),
    df["risk_correct"].sum(),
    df["both_correct"].sum()
]

incorrect = [
    len(df) - value
    for value in correct
]

names = [
    "Ақау санаты",
    "Қауіп деңгейі",
    "Жалпы нәтиже"
]

plt.figure(figsize=(10, 6))

plt.bar(
    names,
    correct,
    label="Дұрыс",
    color="#16a34a"
)

plt.bar(
    names,
    incorrect,
    bottom=correct,
    label="Қате",
    color="#dc2626"
)

plt.title("Дұрыс және қате жауаптар")
plt.ylabel("Сынақ саны")
plt.legend()
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "ai_correct_errors.png",
    dpi=300
)

plt.close()

# 3. Жауап беру уақыты

plt.figure(figsize=(12, 6))

plt.plot(
    df["id"],
    df["response_time"],
    marker="o",
    color="#2563eb"
)

plt.axhline(
    df["response_time"].mean(),
    color="#dc2626",
    linestyle="--",
    label="Орташа уақыт"
)

plt.title("ЖИ моделінің жауап беру уақыты")
plt.xlabel("Сынақ нөмірі")
plt.ylabel("Уақыт (секунд)")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    REPORT_DIR / "ai_response_time.png",
    dpi=300
)

plt.close()

print("Үш диаграмма сәтті құрылды!")
print(REPORT_DIR)
