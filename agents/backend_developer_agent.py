import json
import os
from agents.base_agent import BaseAgent


class BackendDeveloperAgent(BaseAgent):
    def __init__(self):
        super().__init__("Backend Developer Agent", use_strong_model=False)

    def develop(self, requirement_output: dict, ui_output: dict) -> dict:
        project_name = requirement_output.get("project_name", "Web App")
        pages        = [p["name"] for p in requirement_output.get("pages", [])]
        features     = requirement_output.get("core_features", [])

        # Single call — generate Flask code only (most valuable output)
        code_prompt = f"""Write a complete runnable Flask app.py for "{project_name}".
Pages: {pages}
Features: {features}

Strict requirements:
- Import: Flask, render_template, request, jsonify, Flask-SQLAlchemy, Flask-CORS
- Define SQLAlchemy models for each entity
- Add REST API routes (GET, POST, DELETE) with jsonify responses and error handling
- Add routes to render each HTML page with render_template
- Use: sqlite:///app.db
- End with:
  if __name__ == '__main__':
      with app.app_context():
          db.create_all()
      app.run(debug=True)
- Under 120 lines
- Return ONLY raw Python code. No markdown, no explanation, no code fences."""

        try:
            raw_code = self._call_groq(code_prompt)
            raw_code = raw_code.replace("```python", "").replace("```", "").strip()

            # Build endpoints list from code (no extra LLM call)
            endpoints = self._extract_endpoints(raw_code, pages)

            result = {
                "folder_structure": ["app.py", "templates/", "static/css/", "static/js/"],
                "api_endpoints": endpoints,
                "requirements_txt": "flask\nflask-cors\nflask-sqlalchemy",
                "config": {"database_uri": "sqlite:///app.db", "debug": True},
                "flask_app_code": raw_code,
            }

            return {"status": "success", "agent": self.agent_name, "output": result}

        except Exception as e:
            return {"status": "error", "agent": self.agent_name, "error": str(e)}

    def _extract_endpoints(self, code: str, pages: list) -> list:
        """Extract route definitions from generated code — no LLM needed."""
        import re
        endpoints = []
        pattern = re.compile(
            r'@app\.route\(["\']([^"\']+)["\'](?:.*?methods=\[([^\]]+)\])?\)',
            re.DOTALL
        )
        for match in pattern.finditer(code):
            route   = match.group(1)
            methods = match.group(2)
            if methods:
                for m in re.findall(r'[A-Z]+', methods):
                    endpoints.append({"method": m, "route": route, "description": f"{m} {route}"})
            else:
                endpoints.append({"method": "GET", "route": route, "description": f"GET {route}"})
        # fallback if regex found nothing
        if not endpoints:
            for page in pages:
                endpoints.append({"method": "GET", "route": f"/{page.lower().replace(' ','_')}", "description": f"Render {page} page"})
            endpoints.append({"method": "GET",    "route": "/api/data",   "description": "Get data"})
            endpoints.append({"method": "POST",   "route": "/api/data",   "description": "Create data"})
            endpoints.append({"method": "DELETE", "route": "/api/data/<int:id>", "description": "Delete data"})
        return endpoints

    def save_output(self, result: dict, output_dir: str = "outputs"):
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, "backend_output.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        return path
