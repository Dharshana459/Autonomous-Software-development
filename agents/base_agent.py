import sys
import time
import re
import json
import os
from groq import Groq, RateLimitError
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

FAST_MODEL   = "llama-3.1-8b-instant"
STRONG_MODEL = "llama-3.3-70b-versatile"


class BaseAgent:
    def __init__(self, agent_name: str, use_strong_model: bool = False):
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "GROQ_API_KEY not found. Please set it in your .env file.\n"
                "Get a free key at: https://console.groq.com"
            )
        self.client     = Groq(api_key=api_key)
        self.model      = STRONG_MODEL if use_strong_model else FAST_MODEL
        self.agent_name = agent_name
        self._pacing    = 2   # short delay — all agents use fast model now

    def _call_groq(self, prompt: str, retries: int = 4) -> str:
        for attempt in range(retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=2048
                )
                text = response.choices[0].message.content.strip()
                time.sleep(self._pacing)
                return text
            except RateLimitError as e:
                msg   = str(e)
                match = re.search(r"try again in (\d+(?:\.\d+)?)s", msg)
                delay = (float(match.group(1)) + 2) if match else (20 + attempt * 10)
                print(f"  [wait] Rate limit — waiting {delay:.0f}s "
                      f"(attempt {attempt + 1}/{retries})")
                time.sleep(delay)
            except Exception:
                raise
        raise Exception(
            f"Rate limit persisted after {retries} retries. "
            "Wait a moment and try again."
        )

    def _parse_json(self, raw: str) -> dict:
        raw = re.sub(r"```(?:json)?", "", raw).strip()
        raw = re.sub(r"```", "", raw).strip()
        raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', raw)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            start = raw.find('{')
            end   = raw.rfind('}')
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(raw[start:end + 1])
                except json.JSONDecodeError:
                    pass
            raise
