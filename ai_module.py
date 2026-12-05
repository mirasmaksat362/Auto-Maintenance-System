import requests
import json

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"


def analyze_fault(vehicle, description):

    prompt = f"""
You are a vehicle maintenance assistant.

Vehicle: {vehicle}
Reported symptoms: {description}

Classify the reported symptoms.
Do not claim a confirmed diagnosis.
Do not invent technical details.
If information is insufficient, say so.

Return only a JSON object with these fields:

{{
    "category": "Ақау санаты",
    "cause": "Ықтимал себеп",
    "risk": "Жоғары",
    "recommendation": "Ұсынылатын әрекет"
}}

All values must be in Kazakh.
Risk must be one of:
Жоғары, Орташа, Төмен.

For brake, steering, overheating, fuel leak
or other potentially dangerous faults,
use high risk and recommend professional inspection.
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_predict": 500
        }
    }

    try:

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        data = response.json()

        result = json.loads(data["response"])

        required_fields = [
            "category",
            "cause",
            "risk",
            "recommendation"
        ]

        for field in required_fields:
            if not isinstance(result.get(field), str):
                return None, "ЖИ жауабының форматы дұрыс емес."

            if not result[field].strip():
                return None, "ЖИ толық жауап бермеді."

        if result["risk"] not in [
            "Жоғары", "Орташа", "Төмен"
        ]:
            return None, "Қауіптілік деңгейі анықталмады."

        symptoms = description.lower()

        critical_words = [
            "тежегіш",
            "тормоз",
            "руль",
            "қызып",
            "перегрев",
            "жанармай ағып",
            "утечка топлива",
            "түтін",
            "дым",
            "brake",
            "steering",
            "overheat",
            "fuel leak"
        ]

        if any(word in symptoms for word in critical_words):

            result["risk"] = "Жоғары"

            result["recommendation"] = (
                "Көлікті қауіпсіз жерде тоқтатыңыз. "
                "Пайдалануды жалғастырмай, "
                "кәсіби техникалық диагностикаға жүгініңіз."
            )

        return result, None

    except requests.exceptions.ConnectionError:

        return None, "Ollama серверіне қосылу мүмкін болмады."

    except requests.exceptions.Timeout:

        return None, "ЖИ моделінің жауап беру уақыты асып кетті."

    except requests.exceptions.RequestException:

        return None, "Ollama API сұранысында қате пайда болды."

    except (ValueError, KeyError, TypeError):

        return None, "ЖИ жауабын өңдеу кезінде қате пайда болды."
