import requests
import json
import os

# Ollama байланысының параметрлері

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434/api/generate"
)

MODEL_NAME = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:3b"
)


# Ақау санаттары

CATEGORIES = [
    "Тежегіш жүйесі",
    "Қозғалтқыш",
    "Салқындату жүйесі",
    "Электр жүйесі",
    "Аккумулятор",
    "Аспа жүйесі",
    "Беріліс қорабы",
    "Шиналар",
    "Рульдік басқару",
    "Жанармай жүйесі",
    "Жоспарлы техникалық қызмет",
    "Белгісіз ақау"
]


# Қауіпті ақау санаттары

CRITICAL_CATEGORIES = {
    "Тежегіш жүйесі",
    "Салқындату жүйесі",
    "Рульдік басқару",
    "Жанармай жүйесі"
}


# Жасанды интеллект арқылы ақауды талдау

def analyze_fault(vehicle, description):

    vehicle = vehicle.strip()
    description = description.strip()

    if not vehicle or not description:
        return None, "Барлық мәліметтерді енгізіңіз."

    if len(vehicle) > 200 or len(description) > 3000:
        return None, "Енгізілген мәтін тым ұзын."

    prompt = f"""
You are a vehicle maintenance classification assistant.

Classify the symptoms using exactly one category
from the following list:

{json.dumps(CATEGORIES, ensure_ascii=False)}

Vehicle: {vehicle}
Symptoms: {description}

Return a JSON object containing:
category, cause, risk, recommendation.

Write all values in clear Kazakh.
Use short and understandable sentences.

Risk must be one of:
Жоғары, Орташа, Төмен.

Do not copy field descriptions as answers.
Do not invent a confirmed diagnosis.
If unsure, use Белгісіз ақау.
Do not recommend replacing parts without inspection.

Example 1:

Symptoms: Тежегішті басқанда дыбыс шығады.

{{
    "category": "Тежегіш жүйесі",
    "cause": "Тежегіш қалыптарының немесе дискілерінің тозуы мүмкін.",
    "risk": "Жоғары",
    "recommendation": "Көлікті пайдаланбай, тежегіш жүйесін маманға тексертіңіз."
}}

Example 2:

Symptoms: Аккумулятор тез отырып қалады.

{{
    "category": "Аккумулятор",
    "cause": "Аккумулятор немесе зарядтау жүйесінде ақау болуы мүмкін.",
    "risk": "Орташа",
    "recommendation": "Аккумулятор мен генераторды тексертіңіз."
}}

Example 3:

Symptoms: Қозғалтқыш майын ауыстыру мерзімі келді.

{{
    "category": "Жоспарлы техникалық қызмет",
    "cause": "Жоспарлы қызмет көрсету мерзімі келді.",
    "risk": "Төмен",
    "recommendation": "Өндіруші нұсқаулығына сәйкес майды ауыстыруды жоспарлаңыз."
}}

Return only valid JSON.
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 400
        }
    }

    try:

        # Ollama API сұранысы

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        data = response.json()

        result = json.loads(data["response"])

        # Жауап форматын тексеру

        if not isinstance(result, dict):
            return None, "ЖИ жауабының форматы дұрыс емес."

        required_fields = [
            "category",
            "cause",
            "risk",
            "recommendation"
        ]

        for field in required_fields:

            value = result.get(field)

            if not isinstance(value, str):
                return None, "ЖИ жауабы толық емес."

            if not value.strip():
                return None, "ЖИ бос жауап берді."

            result[field] = value.strip()

        # Ақау санатын тексеру

        if result["category"] not in CATEGORIES:

            result["category"] = "Белгісіз ақау"

        # Қауіп деңгейін тексеру

        if result["risk"] not in [
            "Жоғары",
            "Орташа",
            "Төмен"
        ]:

            return None, "Қауіптілік деңгейі анықталмады."

        symptoms = description.lower()

        # Қауіпті ақаулардың кілт сөздері

        critical_words = [
            "тежегіш",
            "тормоз",
            "руль",
            "қызып",
            "перегрев",
            "температурасы жоғары",
            "жанармай ағып",
            "утечка топлива",
            "түтін",
            "дым",
            "brake",
            "steering",
            "overheat",
            "fuel leak"
        ]

        # Қосымша жіктеу ережесі

        if any(word in symptoms for word in [
            "тежегіш",
            "тормоз",
            "brake"
        ]):

            result["category"] = "Тежегіш жүйесі"

            result["cause"] = (
                "Тежегіш қалыптарының, дискілерінің "
                "немесе басқа бөлшектерінің "
                "тозуы мүмкін. Нақты себебі "
                "диагностика арқылы анықталады."
            )

        # Қауіпсіздік ережесі

        if (
            result["category"] in CRITICAL_CATEGORIES
            or any(
                word in symptoms
                for word in critical_words
            )
        ):

            result["risk"] = "Жоғары"

        # Қауіпті ақауларға ұсыныс

        if result["risk"] == "Жоғары":

            result["recommendation"] = (
                "Көлікті қауіпсіз жерде тоқтатыңыз. "
                "Пайдалануды жалғастырмай, кәсіби "
                "техникалық диагностикаға жүгініңіз."
            )

        # Белгісіз ақаулар

        elif result["category"] == "Белгісіз ақау":

            result["cause"] = (
                "Нақты себепті анықтау үшін "
                "мәлімет жеткіліксіз."
            )

            result["recommendation"] = (
                "Ақаудың белгілерін нақтылап, "
                "маманға тексертіңіз. Қауіптілік "
                "деңгейі толық анықталған жоқ."
            )

        # Қалған ақаулар

        else:

            result["recommendation"] = (
                "Ұсынысты техникалық маманмен нақтылаңыз. "
                "Диагностикасыз бөлшектерді ауыстырмаңыз."
            )

        return result, None

    # Байланыс қатесі

    except requests.exceptions.ConnectionError:

        return None, (
            "Ollama серверіне қосылу мүмкін болмады."
        )

    # Жауап беру уақытының асып кетуі

    except requests.exceptions.Timeout:

        return None, (
            "ЖИ жауап беру уақыты асып кетті."
        )

    # API қатесі

    except requests.exceptions.RequestException:

        return None, (
            "Ollama API сұранысында қате пайда болды."
        )

    # JSON өңдеу қатесі

    except (ValueError, KeyError, TypeError):

        return None, (
            "ЖИ жауабын өңдеу кезінде қате пайда болды."
        )
