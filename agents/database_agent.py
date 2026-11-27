import json
import os
import re
from agents.base_agent import BaseAgent


class DatabaseAgent(BaseAgent):
    def __init__(self):
        super().__init__("Database Agent", use_strong_model=False)

    def generate(self, requirement_output: dict, backend_output: dict) -> dict:
        """
        Pure Python SQL generation — zero LLM calls.
        Extracts models from Flask code and builds SQL from them.
        """
        try:
            project_name = requirement_output.get("project_name", "App")
            features     = requirement_output.get("core_features", [])
            flask_code   = backend_output.get("flask_app_code", "")

            # parse SQLAlchemy models from the generated Flask code
            tables = self._parse_models_from_code(flask_code, features)

            create_sql = self._build_create_sql(tables)
            insert_sql = self._build_insert_sql(tables)

            result = {
                "database_type": "SQLite",
                "tables": [
                    {
                        "name": t["name"],
                        "description": f"{t['name']} table",
                        "columns": [
                            {"name": c["name"], "type": c["type"], "constraints": c.get("constraints", "")}
                            for c in t["columns"]
                        ]
                    }
                    for t in tables
                ],
                "relationships": self._infer_relationships(tables),
                "create_tables_sql": create_sql,
                "sample_data_sql":   insert_sql,
            }

            return {"status": "success", "agent": self.agent_name, "output": result}

        except Exception as e:
            return {"status": "error", "agent": self.agent_name, "error": str(e)}

    # ------------------------------------------------------------------ #
    #  Parsers                                                             #
    # ------------------------------------------------------------------ #

    def _parse_models_from_code(self, flask_code: str, features: list) -> list:
        """Extract SQLAlchemy model class names and columns from Flask code."""
        tables = []

        # find all class X(db.Model) blocks
        model_pattern = re.compile(
            r'class\s+(\w+)\s*\(db\.Model\).*?(?=\nclass\s|\Z)',
            re.DOTALL
        )
        col_pattern = re.compile(
            r'(\w+)\s*=\s*db\.Column\s*\(\s*db\.(\w+)'
            r'(?:.*?primary_key\s*=\s*True)?'
            r'(?:.*?nullable\s*=\s*(False|True))?',
            re.DOTALL
        )

        for m in model_pattern.finditer(flask_code):
            model_name = m.group(1)
            block      = m.group(0)
            table_name = re.search(
                r'__tablename__\s*=\s*["\'](\w+)["\']', block
            )
            tname = table_name.group(1) if table_name else model_name.lower() + "s"

            columns = []
            for col in col_pattern.finditer(block):
                col_name    = col.group(1)
                col_type_py = col.group(2).upper()
                nullable    = col.group(3)

                sql_type = self._py_to_sql_type(col_type_py)
                constraints = ""
                if col_name == "id":
                    constraints = "PRIMARY KEY AUTOINCREMENT"
                elif nullable == "False":
                    constraints = "NOT NULL"

                columns.append({
                    "name": col_name,
                    "type": sql_type,
                    "constraints": constraints
                })

            # always ensure id column exists
            if not any(c["name"] == "id" for c in columns):
                columns.insert(0, {
                    "name": "id",
                    "type": "INTEGER",
                    "constraints": "PRIMARY KEY AUTOINCREMENT"
                })

            tables.append({"name": tname, "model": model_name, "columns": columns})

        # fallback — if no models found in code, infer from features
        if not tables:
            tables = self._infer_tables_from_features(features)

        return tables

    def _py_to_sql_type(self, py_type: str) -> str:
        mapping = {
            "INTEGER": "INTEGER", "INT": "INTEGER",
            "STRING":  "TEXT",    "TEXT": "TEXT",
            "FLOAT":   "REAL",    "NUMERIC": "REAL",
            "BOOLEAN": "INTEGER", "BOOL": "INTEGER",
            "DATETIME":"TEXT",    "DATE": "TEXT",
        }
        return mapping.get(py_type, "TEXT")

    def _infer_tables_from_features(self, features: list) -> list:
        """Fallback: build sensible tables based on feature keywords."""
        tables = []
        feat_str = " ".join(features).lower()

        # always add users if auth-related
        if any(k in feat_str for k in ["login", "auth", "user", "register", "signup"]):
            tables.append({
                "name": "users", "model": "User",
                "columns": [
                    {"name": "id",         "type": "INTEGER", "constraints": "PRIMARY KEY AUTOINCREMENT"},
                    {"name": "username",   "type": "TEXT",    "constraints": "NOT NULL UNIQUE"},
                    {"name": "email",      "type": "TEXT",    "constraints": "NOT NULL UNIQUE"},
                    {"name": "password",   "type": "TEXT",    "constraints": "NOT NULL"},
                    {"name": "created_at", "type": "TEXT",    "constraints": ""},
                ]
            })

        # main entity table
        entity = "tasks"
        if   any(k in feat_str for k in ["product", "shop", "store", "item"]):
            entity = "products"
        elif any(k in feat_str for k in ["post", "blog", "article"]):
            entity = "posts"
        elif any(k in feat_str for k in ["order", "cart", "checkout"]):
            entity = "orders"
        elif any(k in feat_str for k in ["student", "course", "class"]):
            entity = "courses"
        elif any(k in feat_str for k in ["appointment", "booking", "reservation"]):
            entity = "bookings"

        tables.append({
            "name": entity, "model": entity.rstrip("s").capitalize(),
            "columns": [
                {"name": "id",          "type": "INTEGER", "constraints": "PRIMARY KEY AUTOINCREMENT"},
                {"name": "title",       "type": "TEXT",    "constraints": "NOT NULL"},
                {"name": "description", "type": "TEXT",    "constraints": ""},
                {"name": "status",      "type": "TEXT",    "constraints": ""},
                {"name": "user_id",     "type": "INTEGER", "constraints": ""},
                {"name": "created_at",  "type": "TEXT",    "constraints": ""},
            ]
        })

        if not tables:
            tables.append({
                "name": "items", "model": "Item",
                "columns": [
                    {"name": "id",    "type": "INTEGER", "constraints": "PRIMARY KEY AUTOINCREMENT"},
                    {"name": "name",  "type": "TEXT",    "constraints": "NOT NULL"},
                    {"name": "value", "type": "TEXT",    "constraints": ""},
                ]
            })

        return tables

    # ------------------------------------------------------------------ #
    #  SQL Builders                                                        #
    # ------------------------------------------------------------------ #

    def _build_create_sql(self, tables: list) -> str:
        blocks = []
        for t in tables:
            cols = []
            for c in t["columns"]:
                line = f"  {c['name']} {c['type']}"
                if c.get("constraints"):
                    line += f" {c['constraints']}"
                cols.append(line)
            block = (
                f"CREATE TABLE IF NOT EXISTS {t['name']} (\n"
                + ",\n".join(cols)
                + "\n);"
            )
            blocks.append(block)
        return "\n\n".join(blocks)

    def _build_insert_sql(self, tables: list) -> str:
        blocks = []
        for t in tables:
            col_names = [c["name"] for c in t["columns"] if c["name"] != "id"]
            if not col_names:
                continue
            placeholders = self._sample_rows(t["name"], col_names)
            if placeholders:
                cols_str = ", ".join(col_names)
                rows_str = ",\n  ".join(placeholders)
                block = f"INSERT INTO {t['name']} ({cols_str}) VALUES\n  {rows_str};"
                blocks.append(block)
        return "\n\n".join(blocks)

    def _sample_rows(self, table_name: str, col_names: list) -> list:
        """Generate realistic sample values based on column names."""
        samples = {
            "username":   ["'alice'",   "'bob'",     "'charlie'"],
            "email":      ["'alice@example.com'", "'bob@example.com'", "'charlie@example.com'"],
            "password":   ["'hashed_pw_1'", "'hashed_pw_2'", "'hashed_pw_3'"],
            "title":      ["'Task One'",  "'Task Two'",  "'Task Three'"],
            "name":       ["'Item One'",  "'Item Two'",  "'Item Three'"],
            "description":["'First description'", "'Second description'", "'Third description'"],
            "status":     ["'active'",   "'pending'",  "'completed'"],
            "created_at": ["'2024-01-01'", "'2024-01-02'", "'2024-01-03'"],
            "user_id":    ["1", "2", "3"],
            "price":      ["9.99", "19.99", "29.99"],
            "quantity":   ["10", "25", "5"],
            "content":    ["'First content'", "'Second content'", "'Third content'"],
            "due_date":   ["'2024-12-01'", "'2024-12-15'", "'2024-12-31'"],
            "priority":   ["'high'", "'medium'", "'low'"],
            "completed":  ["0", "1", "0"],
        }
        rows = []
        for i in range(3):
            vals = []
            for col in col_names:
                col_l = col.lower()
                if col_l in samples:
                    vals.append(samples[col_l][i])
                elif "id" in col_l:
                    vals.append(str(i + 1))
                elif "date" in col_l or "time" in col_l:
                    vals.append(f"'2024-01-0{i+1}'")
                elif "price" in col_l or "cost" in col_l or "amount" in col_l:
                    vals.append(str((i + 1) * 10.99))
                elif "count" in col_l or "qty" in col_l or "num" in col_l:
                    vals.append(str(i + 1))
                else:
                    vals.append(f"'Sample {col} {i+1}'")
            rows.append(f"({', '.join(vals)})")
        return rows

    def _infer_relationships(self, tables: list) -> list:
        """Detect foreign key relationships from column names."""
        rels = []
        table_names = {t["name"] for t in tables}
        for t in tables:
            for col in t["columns"]:
                if col["name"].endswith("_id"):
                    ref = col["name"][:-3]  # strip _id
                    # check plural form
                    for candidate in [ref, ref + "s", ref + "es"]:
                        if candidate in table_names and candidate != t["name"]:
                            rels.append({
                                "from_table": t["name"],
                                "to_table": candidate,
                                "type": "many-to-one",
                                "description": f"{t['name']}.{col['name']} -> {candidate}.id"
                            })
                            break
        return rels

    def save_output(self, result: dict, output_dir: str = "outputs"):
        os.makedirs(output_dir, exist_ok=True)
        path = os.path.join(output_dir, "database_output.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        return path
