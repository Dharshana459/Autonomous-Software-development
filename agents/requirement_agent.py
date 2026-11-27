import json
import os
from agents.base_agent import BaseAgent


class RequirementAgent(BaseAgent):
    def __init__(self):
        # JSON-only task — fast model is sufficient
        super().__init__("Requirement Agent", use_strong_model=False)

    def analyze(self, user_idea: str) -> dict:
        prompt = f"""You are a software requirement analyst.
Analyze this idea and return ONLY a valid JSON object — no markdown, no explanation.

Idea: "{user_idea}"

JSON structure:
{{
  "project_name": "string",
  "project_description": "string",
  "project_type": "web",
  "pages": [
    {{"name": "string", "description": "string", "features": ["f1", "f2"]}}
  ],
  "core_features": ["f1", "f2", "f3", "f4", "f5"],
  "tech_stack": {{
    "frontend": "HTML/CSS/JS",
    "backend": "Flask",
    "database": "SQLite",
    "other": []
  }},
  "target_audience": "string",
  "complexity": "simple"
}}

Rules: at least 3 pages, at least 5 core_features. Return ONLY the JSON."""
        try:
            raw = self._call_groq(prompt)
            result = self._parse_json(raw)
            return {"status": "success", "agent": self.agent_name, "output": result}
        except json.JSONDecodeError as e:
            return {"status": "error", "agent": self.agent_name, "error": f"JSON parse error: {e}"}
        except Exception as e:
            return {"status": "error", "agent": self.agent_name, "error": str(e)}

    def save_output(self, result: dict, output_dir: str = "outputs"):
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, "requirement_output.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        return path
