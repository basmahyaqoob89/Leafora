"""Structured plant-care text using Gemini, with a safe fallback.

Person C task B4. Uses only the Python standard library, so no extra
packages are needed. The API key is read from the environment or from
backend/.env (which is gitignored and never committed).
"""

import json
import os
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)

# The five short lists the report page displays.
KEYS = (
    "organic",
    "chemical",
    "prevention",
    "fieldObservations",
    "careRecommendations",
)
ADVICE_KEYS = ("organic", "chemical", "prevention")
NOTE_KEYS = ("fieldObservations", "careRecommendations")

_cache: dict[str, dict[str, list[str]]] = {}


def _api_key() -> str:
    """Read GEMINI_API_KEY from the environment or backend/.env."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("GEMINI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def _fallback(disease: str) -> dict[str, list[str]]:
    """Generic text used when Gemini is missing, slow, or unavailable."""
    readable = disease.replace("___", " - ").replace("_", " ")
    return {
        "organic": [
            f"Remove and discard leaves affected by {readable}; do not compost infected material.",
            "Improve airflow and avoid wetting the leaves when watering.",
        ],
        "chemical": [
            "Confirm the diagnosis before applying any treatment.",
            "If treatment is needed, use a product labeled for this crop and follow its instructions.",
        ],
        "prevention": [
            "Use clean tools and clear plant debris from the growing area.",
            "Check nearby plants regularly for early symptoms.",
        ],
        "fieldObservations": [
            f"Check for the typical symptoms of {readable} on older and newer leaves.",
            "Compare affected leaves with healthy ones on the same plant.",
        ],
        "careRecommendations": [
            "Keep the plant watered at soil level and avoid stress while it recovers.",
            "Photograph the same leaves regularly to track any change.",
        ],
    }


def _ask_gemini(disease: str, key: str) -> dict[str, list[str]]:
    """Ask Gemini for all five report sections and return them as lists."""
    prompt = (
        "You are a careful plant-health assistant. Give short, practical text for "
        "the condition below. Reply with ONLY a JSON object with exactly these keys: "
        "organic, chemical, prevention, fieldObservations, careRecommendations. "
        "Each key maps to an array of two short strings. "
        "organic/chemical/prevention are treatment options. "
        "fieldObservations describes what a grower should look for to confirm the "
        "condition. careRecommendations describes general care while the plant "
        "recovers. No markdown.\n"
        f"Condition: {disease}"
    )
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.2,
            },
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        f"{GEMINI_URL}?key={key}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        raw = json.loads(response.read().decode("utf-8"))

    text = raw["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text)
    # Accept either camelCase or snake_case keys from the model.
    normalised = {k.replace("_", "").lower(): v for k, v in data.items()}
    result = {
        name: [str(item) for item in normalised.get(name.replace("_", "").lower(), [])][:3]
        for name in KEYS
    }
    if not any(result.values()):
        raise ValueError("Gemini returned no report text")
    return result


def get_advice(disease: str) -> dict[str, list[str]]:
    """Return all five sections for a disease. Always succeeds."""
    disease = disease or "Unknown plant condition"
    if disease in _cache:
        return _cache[disease]

    key = _api_key()
    if key:
        try:
            result = _ask_gemini(disease, key)
        except Exception:
            # Network error, bad key, slow response, or unexpected format:
            # fall back to safe generic text instead of failing the request.
            result = _fallback(disease)
    else:
        result = _fallback(disease)

    _cache[disease] = result
    return result
