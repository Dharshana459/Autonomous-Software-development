import json
import os
import re
import sys
import time
import zipfile
from datetime import datetime
from agents.requirement_agent import RequirementAgent
from agents.ui_designer_agent import UIDesignerAgent
from agents.backend_developer_agent import BackendDeveloperAgent
from agents.database_agent import DatabaseAgent
from agents.tester_agent import TesterAgent
from agents.documentation_agent import DocumentationAgent

# force UTF-8 output so emojis don't crash on Windows cp1252
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class Orchestrator:
    def __init__(self):
        self.agents = {
            "requirement":   {"name": "Requirement Agent",       "status": "pending"},
            "ui_designer":   {"name": "UI Designer Agent",       "status": "pending"},
            "backend":       {"name": "Backend Developer Agent", "status": "pending"},
            "database":      {"name": "Database Agent",          "status": "pending"},
            "tester":        {"name": "Tester Agent",            "status": "pending"},
            "documentation": {"name": "Documentation Agent",     "status": "pending"},
        }
        self.outputs = {}
        self.output_dir = "outputs"
        self.project_dir = None

    def _update_status(self, agent_key: str, status: str):
        self.agents[agent_key]["status"] = status
        icon = {"pending": "[.]", "running": "[>]", "done": "[OK]", "error": "[!]"}.get(status, "")
        print(f"  {icon} {self.agents[agent_key]['name']} -> {status}")

    def run(self, user_idea: str) -> dict:
        print("\n" + "="*55)
        print("   Autonomous Software Development Team")
        print("="*55)
        print(f"\nUser Idea: {user_idea}\n")
        print("Starting agent pipeline...\n")

        req_agent   = RequirementAgent()
        ui_agent    = UIDesignerAgent()
        be_agent    = BackendDeveloperAgent()
        db_agent    = DatabaseAgent()
        t_agent     = TesterAgent()
        doc_agent   = DocumentationAgent()

        # step 1 - requirement agent
        self._update_status("requirement", "running")
        result = req_agent.analyze(user_idea)
        if result["status"] != "success":
            self._update_status("requirement", "error")
            return {"status": "error", "error": result["error"], "step": "requirement"}
        self.outputs["requirement"] = result["output"]
        req_agent.save_output(result)
        self._update_status("requirement", "done")

        # step 2 - ui designer agent
        self._update_status("ui_designer", "running")
        result = ui_agent.design(self.outputs["requirement"])
        if result["status"] != "success":
            self._update_status("ui_designer", "error")
            return {"status": "error", "error": result["error"], "step": "ui_designer"}
        self.outputs["ui_designer"] = result["output"]
        ui_agent.save_output(result)
        self._update_status("ui_designer", "done")

        # step 3 - backend developer agent
        self._update_status("backend", "running")
        result = be_agent.develop(self.outputs["requirement"], self.outputs["ui_designer"])
        if result["status"] != "success":
            self._update_status("backend", "error")
            return {"status": "error", "error": result["error"], "step": "backend"}
        self.outputs["backend"] = result["output"]
        be_agent.save_output(result)
        self._update_status("backend", "done")

        # step 4 - database agent
        self._update_status("database", "running")
        result = db_agent.generate(self.outputs["requirement"], self.outputs["backend"])
        if result["status"] != "success":
            self._update_status("database", "error")
            return {"status": "error", "error": result["error"], "step": "database"}
        self.outputs["database"] = result["output"]
        db_agent.save_output(result)
        self._update_status("database", "done")

        # step 5 - tester agent
        self._update_status("tester", "running")
        result = t_agent.test(
            self.outputs["requirement"],
            self.outputs["ui_designer"],
            self.outputs["backend"],
            self.outputs["database"]
        )
        if result["status"] != "success":
            self._update_status("tester", "error")
            return {"status": "error", "error": result["error"], "step": "tester"}
        self.outputs["tester"] = result["output"]
        t_agent.save_output(result)
        self._update_status("tester", "done")

        # step 6 - documentation agent
        self._update_status("documentation", "running")
        result = doc_agent.document(
            self.outputs["requirement"],
            self.outputs["ui_designer"],
            self.outputs["backend"],
            self.outputs["database"],
            self.outputs["tester"]
        )
        if result["status"] != "success":
            self._update_status("documentation", "error")
            return {"status": "error", "error": result["error"], "step": "documentation"}
        self.outputs["documentation"] = result["output"]
        doc_agent.save_output(result)
        self._update_status("documentation", "done")

        # generate project files
        print("\n[>] Generating project files...")
        project_path = self._generate_project_files()

        # create zip
        print("[>] Creating ZIP file...")
        zip_path = self._create_zip(project_path)

        print("\n" + "="*55)
        print("[OK] Project generation complete!")
        print(f"Project folder : {project_path}")
        print(f"ZIP file       : {zip_path}")
        print(f"Test Score     : {self.outputs['tester'].get('score', 'N/A')}/100")
        print("="*55)

        return {
            "status": "success",
            "project_name": self.outputs["requirement"]["project_name"],
            "project_path": project_path,
            "zip_path": zip_path,
            "agents": self.agents,
            "outputs": self.outputs
        }

    def _generate_project_files(self) -> str:
        # sanitize project name for use as a folder name
        raw_name = self.outputs["requirement"].get("project_name", "project")
        project_name = re.sub(r'[^\w\-]', '_', raw_name.lower()).strip('_') or "project"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        project_path = os.path.join("generated_projects", f"{project_name}_{timestamp}")

        os.makedirs(project_path, exist_ok=True)
        os.makedirs(os.path.join(project_path, "templates"), exist_ok=True)
        os.makedirs(os.path.join(project_path, "static", "css"), exist_ok=True)
        os.makedirs(os.path.join(project_path, "static", "js"), exist_ok=True)

        # app.py
        flask_code = self.outputs["backend"].get("flask_app_code", "# Flask app")
        flask_code = flask_code.replace("\\n", "\n").replace("\\t", "    ")
        flask_code = self._fix_flask_code(flask_code)
        self._write_file(project_path, "app.py", flask_code)

        # requirements.txt — ensure essential packages are always included
        reqs = self.outputs["backend"].get("requirements_txt", "")
        reqs = reqs.replace("\\n", "\n").strip()
        essential = {"flask", "flask-cors", "flask-sqlalchemy"}
        existing = {r.strip().lower().split("==")[0] for r in reqs.splitlines() if r.strip()}
        for pkg in essential:
            if pkg not in existing:
                reqs += f"\n{pkg}"
        self._write_file(project_path, "requirements.txt", reqs.strip())

        # database.sql
        create_sql = self.outputs["database"].get("create_tables_sql", "")
        insert_sql = self.outputs["database"].get("sample_data_sql", "")
        sql = (create_sql + "\n\n" + insert_sql).replace("\\n", "\n")
        self._write_file(project_path, "database.sql", sql.strip())

        # README.md
        readme = self.outputs["documentation"].get("readme", "# Project\n")
        self._write_file(project_path, "README.md", readme.replace("\\n", "\n"))

        # HTML pages
        pages = self.outputs["ui_designer"].get("pages", [])
        if not pages:
            # fallback: generate a simple index page
            pages = [{"name": "index", "wireframe_html": f"<html><body><h1>{raw_name}</h1></body></html>"}]
        for page in pages:
            page_name = page.get("name", "page")
            filename = re.sub(r'[^\w\-]', '_', page_name.lower()).strip('_') + ".html"
            html = page.get("wireframe_html", f"<html><body><h1>{page_name}</h1></body></html>")
            self._write_file(os.path.join(project_path, "templates"), filename, html)

        # style.css
        css = self.outputs["ui_designer"].get("global_css", "/* styles */")
        self._write_file(os.path.join(project_path, "static", "css"), "style.css", css)

        self.project_dir = project_path
        return project_path

    def _fix_flask_code(self, code: str) -> str:
        if "db.create_all()" in code and "with app.app_context()" not in code:
            code = code.replace(
                "db.create_all()",
                "with app.app_context():\n    db.create_all()"
            )
        if "if __name__" not in code:
            code += "\n\nif __name__ == '__main__':\n    with app.app_context():\n        db.create_all()\n    app.run(debug=True)\n"
        return code

    def _clean_sql(self, sql: str) -> str:
        """Remove orphaned value tuples that appear without a preceding INSERT INTO statement."""
        lines = sql.splitlines()
        cleaned = []
        last_was_insert = False
        for line in lines:
            stripped = line.strip()
            upper = stripped.upper()
            if upper.startswith("INSERT"):
                last_was_insert = True
                cleaned.append(line)
            elif upper.startswith("CREATE") or upper.startswith("--") or upper.startswith("DROP"):
                last_was_insert = False
                cleaned.append(line)
            elif re.match(r'^\(\s*\d+\s*,', stripped) and not last_was_insert:
                # orphaned tuple row with no INSERT context — skip it
                continue
            else:
                cleaned.append(line)
        return "\n".join(cleaned)

    def _write_file(self, folder: str, filename: str, content: str):
        path = os.path.join(folder, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def _create_zip(self, project_path: str) -> str:
        zip_path = project_path + ".zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(project_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, project_path)
                    zf.write(file_path, arcname)
        return zip_path
