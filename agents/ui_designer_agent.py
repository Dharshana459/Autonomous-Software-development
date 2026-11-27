import json
import os
from agents.base_agent import BaseAgent


class UIDesignerAgent(BaseAgent):
    def __init__(self):
        super().__init__("UI Designer Agent", use_strong_model=False)

    def design(self, requirement_output: dict) -> dict:
        project_name = requirement_output.get("project_name", "App")
        pages        = [p["name"] for p in requirement_output.get("pages", [])]

        # Single call — get JSON metadata only (no CSS from LLM)
        prompt = f"""You are a UI/UX designer.
Design a UI plan for "{project_name}" and return ONLY a valid JSON object.

Pages: {pages}

JSON structure:
{{
  "design_theme": "modern",
  "color_palette": {{
    "primary": "#4f46e5",
    "secondary": "#7c3aed",
    "background": "#f8fafc",
    "text": "#1e293b",
    "accent": "#06b6d4"
  }},
  "typography": {{
    "heading_font": "Inter",
    "body_font": "Inter",
    "base_size": "16px"
  }},
  "layout_style": "responsive grid",
  "pages": [
    {{
      "name": "page name",
      "layout": "single column",
      "sections": ["Header", "Main Content", "Footer"],
      "components": ["Navbar", "Button", "Form", "Card"]
    }}
  ]
}}

Return ONLY the JSON. No markdown, no explanation."""

        try:
            raw = self._call_groq(prompt)
            result = self._parse_json(raw)

            # Build CSS in Python — no LLM call needed
            palette = result.get("color_palette", {
                "primary": "#4f46e5", "secondary": "#7c3aed",
                "background": "#f8fafc", "text": "#1e293b", "accent": "#06b6d4"
            })
            result["global_css"] = self._build_css(palette)

            # Build wireframe HTML per page in Python
            for page in result.get("pages", []):
                page["wireframe_html"] = self._basic_html(
                    page["name"], palette,
                    page.get("sections", []),
                    page.get("components", [])
                )

            return {"status": "success", "agent": self.agent_name, "output": result}

        except json.JSONDecodeError as e:
            return {"status": "error", "agent": self.agent_name, "error": f"JSON parse error: {e}"}
        except Exception as e:
            return {"status": "error", "agent": self.agent_name, "error": str(e)}

    def _build_css(self, palette: dict) -> str:
        p  = palette.get("primary",    "#4f46e5")
        s  = palette.get("secondary",  "#7c3aed")
        bg = palette.get("background", "#f8fafc")
        tx = palette.get("text",       "#1e293b")
        ac = palette.get("accent",     "#06b6d4")
        return f"""*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
:root {{
  --primary:    {p};
  --secondary:  {s};
  --bg:         {bg};
  --text:       {tx};
  --accent:     {ac};
  --radius:     8px;
}}
body {{ font-family: Inter, system-ui, sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }}
header {{ background: var(--primary); color: #fff; padding: 16px 24px; display: flex; align-items: center; justify-content: space-between; }}
nav a {{ color: #fff; text-decoration: none; margin-left: 16px; font-weight: 500; }}
nav a:hover {{ text-decoration: underline; }}
main {{ max-width: 1100px; margin: 0 auto; padding: 32px 24px; }}
h1 {{ font-size: 2rem; font-weight: 700; margin-bottom: 8px; }}
h2 {{ font-size: 1.4rem; font-weight: 600; margin-bottom: 6px; }}
p  {{ color: #475569; margin-bottom: 12px; }}
.btn {{ display: inline-block; background: var(--primary); color: #fff; padding: 10px 24px; border-radius: var(--radius); border: none; cursor: pointer; font-size: 0.95rem; font-weight: 600; text-decoration: none; transition: opacity .2s; }}
.btn:hover {{ opacity: 0.88; }}
.btn-secondary {{ background: var(--secondary); }}
.card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: var(--radius); padding: 20px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }}
form {{ display: flex; flex-direction: column; gap: 12px; max-width: 480px; }}
input, textarea, select {{ padding: 10px 14px; border: 1px solid #cbd5e1; border-radius: var(--radius); font-size: 0.95rem; outline: none; }}
input:focus, textarea:focus {{ border-color: var(--primary); box-shadow: 0 0 0 3px rgba(79,70,229,.15); }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ text-align: left; padding: 10px 14px; border-bottom: 1px solid #e2e8f0; }}
th {{ background: #f1f5f9; font-weight: 600; }}
footer {{ text-align: center; padding: 20px; color: #94a3b8; font-size: 0.85rem; border-top: 1px solid #e2e8f0; margin-top: 40px; }}
@media (max-width: 640px) {{ main {{ padding: 20px 16px; }} nav a {{ margin-left: 8px; }} }}"""

    def _basic_html(self, page_name: str, palette: dict,
                    sections: list, components: list) -> str:
        primary = palette.get("primary",    "#4f46e5")
        bg      = palette.get("background", "#f8fafc")
        text    = palette.get("text",       "#1e293b")
        nav_links = " ".join(f'<a href="#">{c}</a>' for c in components[:4])
        secs    = "\n".join(
            f'  <section style="padding:24px 0"><h2>{s}</h2><p>{s} content goes here.</p></section>'
            for s in sections
        )
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{page_name}</title>
  <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
  <header>
    <h1>{page_name}</h1>
    <nav>{nav_links}</nav>
  </header>
  <main>
{secs}
  </main>
  <footer><p>Generated by Autonomous Dev Team</p></footer>
</body>
</html>"""

    def save_output(self, result: dict, output_dir: str = "outputs"):
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, "ui_designer_output.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        return path
