import os
import time
from google import genai
from google.genai import types
from google.genai.errors import ServerError
from agent.schemas import AuditResult


SYSTEM_PROMPT = """
Ты — старший системный аналитик и QA-лид. Проведи статический аудит документа с требованиями до начала разработки и тестирования.

Опирайся на стандарты:
- ISO/IEC/IEEE 29148:2018 п. 5.2.5 (качество отдельного требования): необходимость, независимость от реализации/дизайна, однозначность, полнота, атомарность/единичность, выполнимость, проверяемость.
- ISO/IEC/IEEE 29148:2018 п. 5.2.6 и IEEE Std 830-1998 п. 4.3 (качество всего набора требований): полнота набора, непротиворечивость, неизбыточность, модифицируемость/структурированность.

Правила:
1. Выдели все требования из документа. Если в документе нет ID — присвой сквозные ID (REQ-001, REQ-002...) и сохрани точную цитату.
2. Запрещены общие фразы без привязки к тексту. Каждое замечание должно ссылаться на конкретную цитату или фрагмент документа.
3. Отвечай строго на русском языке.
"""


def analyze_requirements(document_text: str) -> AuditResult:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError("Укажите корректный GEMINI_API_KEY в файле .env")

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    client = genai.Client(api_key=api_key)

    prompt = (
        "Проведи статический аудит следующего документа с требованиями:\n\n"
        f"{document_text}"
    )

    last_error: Exception | None = None
    for attempt in range(1, 5):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=AuditResult,
                    temperature=0.1,
                ),
            )
            if not response.text:
                raise RuntimeError("Модель вернула пустой ответ.")
            return AuditResult.model_validate_json(response.text)
        except ServerError as exc:
            last_error = exc
            if attempt < 4:
                time.sleep(2 * attempt)
                continue
            raise

    raise RuntimeError(f"Не удалось получить ответ от модели: {last_error}")
