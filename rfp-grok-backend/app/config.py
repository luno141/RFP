import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    APP_NAME = "RFP Multi-Agent Backend (xAI Grok)"
    XAI_API_KEY = os.getenv("XAI_API_KEY", "API KEY")
    XAI_MODEL = os.getenv("XAI_MODEL", "grok4-fast-non-reasoning")
    # xAI OpenAI-compatible base URL (per xAI docs)
    XAI_BASE_URL = "https://api.x.ai/v1"

settings = Settings()
