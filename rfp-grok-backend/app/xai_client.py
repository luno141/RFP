import json
from typing import Any, Dict
from openai import OpenAI
from app.config import settings

def get_client() -> OpenAI:
    if not settings.XAI_API_KEY:
        raise RuntimeError("Missing XAI_API_KEY. Put it in .env (see .env.example).")
    return OpenAI(api_key=settings.XAI_API_KEY, base_url=settings.XAI_BASE_URL)

def call_grok_structured(
    *,
    instructions: str,
    user_content: str,
    schema_name: str,
    schema: Dict[str, Any],
    temperature: float = 0.2,
) -> Dict[str, Any]:
    """
    Calls xAI using OpenAI-compatible Responses API and requests strict JSON schema output.
    """
    client = get_client()
    resp = client.responses.create(
        model=settings.XAI_MODEL,
        instructions=instructions,
        input=[{"role": "user", "content": user_content}],
        text={
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "strict": True,
                "schema": schema,
            }
        },
        temperature=temperature,
    )

    raw = getattr(resp, "output_text", None)
    if raw is None:
        raw = ""
        for item in resp.output or []:
            if item.get("type") == "message":
                for c in item.get("content", []):
                    if c.get("type") == "output_text":
                        raw += c.get("text", "")

    return json.loads(raw)

