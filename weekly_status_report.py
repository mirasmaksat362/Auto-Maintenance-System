import os
import json
import requests

from pathlib import Path
from datetime import datetime
from collections import Counter


# 1. Негізгі параметрлер

BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

PROJECT_ID = "PVT_kwHOD87KTc4BuwJc"

GITHUB_URL = "https://api.github.com/graphql"

OLLAMA_URL = "http://localhost:11434/api/generate"

MODEL_NAME = "qwen2.5:3b"


if not GITHUB_TOKEN:

    raise RuntimeError(
        "GITHUB_TOKEN табылмады. "
        "Токенді PowerShell ортасына енгізіңіз."
    )


# 2. GitHub API сұранысы

QUERY = """
query($id: ID!, $cursor: String) {
  node(id: $id) {
    ... on ProjectV2 {
      title
      items(first: 100, after: $cursor) {
        totalCount
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          content {
            ... on Issue {
              title
            }
            ... on DraftIssue {
              title
            }
            ... on PullRequest {
              title
            }
          }
          fieldValues(first: 20) {
            nodes {
              ... on ProjectV2ItemFieldSingleSelectValue {
                name
                field {
                  ... on ProjectV2SingleSelectField {
                    name
                  }
                }
              }
              ... on ProjectV2ItemFieldIterationValue {
                title
                field {
                  ... on ProjectV2IterationField {
                    name
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def get_project_data():

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Content-Type": "application/json"
    }

    all_items = []

    cursor = None

    while True:

        response = requests.post(
            GITHUB_URL,
            headers=headers,
            json={
                "query": QUERY,
                "variables": {
                    "id": PROJECT_ID,
                    "cursor": cursor
                }
            },
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if data.get("errors"):

            raise RuntimeError(data["errors"])

        project = data["data"]["node"]

        items = project["items"]

        all_items.extend(items["nodes"])

        if not items["pageInfo"]["hasNextPage"]:

            break

        cursor = items["pageInfo"]["endCursor"]

    return project["title"], all_items


# 3. Тапсырмаларды өңдеу

def normalize_items(items):

    tasks = []

    for item in items:

        content = item.get("content") or {}

        task = {
            "title": content.get(
                "title",
                "Атауы қолжетімсіз"
            ),
            "status": "Белгіленбеген",
            "priority": "Белгіленбеген",
            "sprint": "Белгіленбеген"
        }

        for value in item["fieldValues"]["nodes"]:

            if not value:

                continue

            field = value.get("field") or {}

            field_name = field.get("name")

            field_value = (
                value.get("title")
                or value.get("name")
            )

            if not field_value:

                continue

            if field_name == "Status":

                task["status"] = field_value

            elif field_name == "Priority":

                task["priority"] = field_value

            elif field_name == "Sprint":

                task["sprint"] = field_value

        tasks.append(task)

    return tasks


# 4. Статистиканы есептеу

def calculate_statistics(tasks):

    total = len(tasks)

    statuses = Counter(
        task["status"]
        for task in tasks
    )

    done = statuses.get("Done", 0)

    progress = (
        done / total * 100
        if total else 0
    )

    sprints = {}

    sprint_names = sorted({
        task["sprint"]
        for task in tasks
    })

    for sprint in sprint_names:

        sprint_tasks = [
            task for task in tasks
            if task["sprint"] == sprint
        ]

        sprint_total = len(sprint_tasks)

        sprint_done = sum(
            task["status"] == "Done"
            for task in sprint_tasks
        )

        sprints[sprint] = {
            "total": sprint_total,
            "done": sprint_done,
            "remaining": sprint_total - sprint_done,
            "progress": round(
                sprint_done / sprint_total * 100,
                2
            )
        }

    return {
        "total": total,
        "done": done,
        "remaining": total - done,
        "progress": round(progress, 2),
        "statuses": dict(statuses),
        "sprints": sprints,
        "remaining_tasks": [
            task for task in tasks
            if task["status"] != "Done"
        ]
    }


# 5. Ollama үшін промпт

def generate_ai_report(statistics):

    prompt = f"""
Сен АТ-жобаларды басқару менеджерінің көмекшісісің.

AutoService жобасының берілген статистикасы
бойынша қазақ тілінде қысқа статус-есеп дайында.

Есеп келесі бөлімдерден тұрсын:

1. Жобаның жалпы жағдайы.
2. Sprint 1 және Sprint 2 нәтижелері.
3. Аяқталмаған тапсырмалар.
4. Ықтимал тәуекелдер.
5. Келесі аптаға ұсыныстар.

Тек берілген деректерді пайдалан.
Сандарды өзгертпе.
Жоқ тапсырмаларды ойдан шығарма.
Тәуекелдерді болжам ретінде көрсет.
Тарихи деректер берілмегенін ескер.
Ағымдағы статистиканы апталық өсім деп көрсетпе.

Деректер:

{json.dumps(
    statistics,
    ensure_ascii=False,
    indent=2
)}
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1
            }
        },
        timeout=180
    )

    response.raise_for_status()

    report = response.json().get(
        "response", ""
    ).strip()

    if not report:

        raise RuntimeError(
            "Ollama бос жауап қайтарды."
        )

    return report


# 6. Негізгі бағдарлама

def main():

    start_time = datetime.now()

    print("=" * 60)

    print("АПТАЛЫҚ СТАТУС-ЕСЕП")

    print("=" * 60)

    print("GitHub деректері алынуда...")

    project_title, items = get_project_data()

    tasks = normalize_items(items)

    stats = calculate_statistics(tasks)

    print(f"Жоба: {project_title}")

    print(f"Барлық тапсырма: {stats['total']}")

    print(f"Орындалды: {stats['done']}")

    print(f"Қалды: {stats['remaining']}")

    print(f"Прогресс: {stats['progress']:.2f}%")

    for sprint, values in stats["sprints"].items():

        print(
            f"{sprint}: "
            f"{values['done']}/{values['total']} "
            f"({values['progress']:.2f}%)"
        )

    # Нақты деректерді сақтау

    snapshot = {
        "generated_at":
            datetime.now().isoformat(),
        "project": project_title,
        "statistics": stats,
        "tasks": tasks
    }

    data_path = (
        REPORT_DIR
        / "pm_project_snapshot.json"
    )

    data_path.write_text(
        json.dumps(
            snapshot,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\nOllama есеп дайындауда...")

    ai_report = generate_ai_report(stats)

    elapsed = (
        datetime.now() - start_time
    ).total_seconds()

    report_date = datetime.now().strftime(
        "%d.%m.%Y %H:%M"
    )

    report_lines = [
        "# AutoService апталық статус-есебі",
        "",
        f"Күні: {report_date}",
        "",
        "Мәртебесі: менеджер тексермеген жоба",
        "",
        "## Нақты есептелген көрсеткіштер",
        "",
        f"- Барлық тапсырма: {stats['total']}",
        f"- Орындалды: {stats['done']}",
        f"- Қалды: {stats['remaining']}",
        f"- Орындалу пайызы: {stats['progress']:.2f}%",
        "",
        "## Спринттер"
    ]

    for sprint, values in stats["sprints"].items():

        report_lines.append(
            f"- {sprint}: "
            f"{values['done']}/{values['total']} "
            f"({values['progress']:.2f}%)"
        )

    report_lines.extend([
        "",
        "## Аяқталмаған тапсырмалар",
        ""
    ])

    for task in stats["remaining_tasks"]:

        report_lines.append(
            f"- {task['title']} "
            f"({task['priority']})"
        )

    report_lines.extend([
        "",
        "## ЖИ дайындаған есеп",
        "",
        ai_report,
        "",
        "## Есепті дайындау уақыты",
        "",
        f"Автоматты өңдеу: {elapsed:.2f} секунд.",
        "",
        "Дереккөз: GitHub Projects API.",
        "",
        "Модель: Qwen 2.5:3b, Ollama.",
        "",
        "Ескерту: есеп тақтаның ағымдағы "
        "жағдайын көрсетеді. Апталық өзгерістер "
        "тарихы өлшенген жоқ."
    ])

    report_text = "\n".join(report_lines)

    report_path = (
        REPORT_DIR
        / "weekly_status_report.md"
    )

    report_path.write_text(
        report_text,
        encoding="utf-8"
    )

    print("\n" + "=" * 60)

    print(report_text)

    print("=" * 60)

    print("\nЕсептер сақталды:")

    print(data_path)

    print(report_path)


if __name__ == "__main__":

    main()