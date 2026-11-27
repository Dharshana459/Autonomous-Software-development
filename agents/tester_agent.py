import json
import os
from agents.base_agent import BaseAgent


class TesterAgent(BaseAgent):
    def __init__(self):
        super().__init__("Tester Agent", use_strong_model=False)

    def test(self, requirement_output: dict, ui_output: dict,
             backend_output: dict, database_output: dict) -> dict:
        """
        Pure Python validation — zero LLM calls.
        Compares what was required vs what was generated and scores accordingly.
        """
        try:
            project_name = requirement_output.get("project_name", "Project")
            pages_req    = [p["name"].lower() for p in requirement_output.get("pages", [])]
            features     = requirement_output.get("core_features", [])
            pages_ui     = [p["name"].lower() for p in ui_output.get("pages", [])]
            endpoints    = [e.get("route", "") for e in backend_output.get("api_endpoints", [])]
            tables       = [t.get("name", "") for t in database_output.get("tables", [])]
            flask_code   = backend_output.get("flask_app_code", "")

            checks = []
            score  = 100

            # ── Page coverage ─────────────────────────────────────────
            missing_pages = [p for p in pages_req if p not in pages_ui]
            if missing_pages:
                score -= len(missing_pages) * 5
                checks.append({
                    "category": "UI Coverage",
                    "check_name": "All required pages have UI designs",
                    "status": "fail",
                    "message": f"Missing UI for: {missing_pages}"
                })
            else:
                checks.append({
                    "category": "UI Coverage",
                    "check_name": "All required pages have UI designs",
                    "status": "pass",
                    "message": f"All {len(pages_req)} pages have UI designs"
                })

            # ── API endpoints exist ───────────────────────────────────
            if endpoints:
                checks.append({
                    "category": "Backend",
                    "check_name": "API endpoints defined",
                    "status": "pass",
                    "message": f"{len(endpoints)} endpoints defined"
                })
            else:
                score -= 15
                checks.append({
                    "category": "Backend",
                    "check_name": "API endpoints defined",
                    "status": "fail",
                    "message": "No API endpoints found"
                })

            # ── Database tables exist ─────────────────────────────────
            if tables:
                checks.append({
                    "category": "Database",
                    "check_name": "Database tables defined",
                    "status": "pass",
                    "message": f"{len(tables)} tables defined: {tables}"
                })
            else:
                score -= 15
                checks.append({
                    "category": "Database",
                    "check_name": "Database tables defined",
                    "status": "fail",
                    "message": "No database tables found"
                })

            # ── Flask code generated ──────────────────────────────────
            if flask_code and len(flask_code) > 100:
                checks.append({
                    "category": "Backend",
                    "check_name": "Flask app code generated",
                    "status": "pass",
                    "message": f"Flask app.py has {len(flask_code.splitlines())} lines"
                })
            else:
                score -= 20
                checks.append({
                    "category": "Backend",
                    "check_name": "Flask app code generated",
                    "status": "fail",
                    "message": "Flask code is missing or too short"
                })

            # ── Security: authentication check ───────────────────────
            auth_keywords = ["login", "auth", "password", "token", "session"]
            has_auth = any(k in flask_code.lower() for k in auth_keywords)
            if has_auth:
                checks.append({
                    "category": "Security",
                    "check_name": "Authentication present",
                    "status": "pass",
                    "message": "Auth-related code detected"
                })
            else:
                score -= 5
                checks.append({
                    "category": "Security",
                    "check_name": "Authentication present",
                    "status": "warning",
                    "message": "No authentication code detected — consider adding login"
                })

            # ── Features coverage ─────────────────────────────────────
            checks.append({
                "category": "Requirements",
                "check_name": "Core features listed",
                "status": "pass" if len(features) >= 3 else "warning",
                "message": f"{len(features)} core features defined"
            })
            if len(features) < 3:
                score -= 5

            # clamp score
            score = max(0, min(100, score))
            overall = "pass" if score >= 70 else ("warning" if score >= 50 else "fail")

            # recommendations
            recommendations = []
            if not has_auth:
                recommendations.append("Add user authentication (login/logout)")
            if len(endpoints) < 3:
                recommendations.append("Add more REST API endpoints for full CRUD support")
            if len(tables) < 2:
                recommendations.append("Consider adding more database tables for relationships")
            recommendations.append("Add input validation on all API endpoints")
            recommendations.append("Add error handling for database operations")

            # bugs found
            bugs_found = []
            if "debug=True" in flask_code:
                bugs_found.append({
                    "severity": "low",
                    "location": "app.py",
                    "description": "debug=True should not be used in production",
                    "fix": "Set debug=False or use environment variable"
                })
            if missing_pages:
                bugs_found.append({
                    "severity": "medium",
                    "location": "UI Designer",
                    "description": f"Pages missing from UI: {missing_pages}",
                    "fix": "Ensure all required pages have corresponding HTML templates"
                })

            result = {
                "overall_status": overall,
                "score": score,
                "summary": (
                    f"{project_name} scored {score}/100. "
                    f"{len(checks)} checks run, "
                    f"{sum(1 for c in checks if c['status'] == 'pass')} passed."
                ),
                "checks": checks,
                "missing_pages": missing_pages,
                "missing_apis": [],
                "missing_tables": [],
                "recommendations": recommendations,
                "bugs_found": bugs_found
            }

            return {"status": "success", "agent": self.agent_name, "output": result}

        except Exception as e:
            return {"status": "error", "agent": self.agent_name, "error": str(e)}

    def save_output(self, result: dict, output_dir: str = "outputs"):
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, "tester_output.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        return path
