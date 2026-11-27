from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
from agents.orchestrator import Orchestrator
import os
import threading

app = Flask(__name__)
CORS(app)

# track running job
_job = {"status": "idle", "result": None, "error": None, "agents": {}}
_lock = threading.Lock()


def _run_pipeline(user_idea: str):
    with _lock:
        _job["status"] = "running"
        _job["result"] = None
        _job["error"] = None
        _job["agents"] = {}
    try:
        orch = Orchestrator()

        # hook: sync orch.agents into _job after each update
        original_update = orch._update_status
        def _hooked_update(key, status):
            original_update(key, status)
            with _lock:
                _job["agents"] = {k: dict(v) for k, v in orch.agents.items()}
        orch._update_status = _hooked_update

        result = orch.run(user_idea)
        with _lock:
            if result["status"] == "success":
                _job["status"] = "done"
                _job["result"] = result
                _job["agents"] = result.get("agents", {})
            else:
                _job["status"] = "error"
                _job["error"] = result.get("error", "Unknown error")
                _job["agents"] = {k: dict(v) for k, v in orch.agents.items()}
    except Exception as e:
        with _lock:
            _job["status"] = "error"
            _job["error"] = str(e)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/run", methods=["POST"])
def run_agents():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid JSON body"}), 400
    user_idea = data.get("idea", "").strip()
    if not user_idea:
        return jsonify({"error": "No idea provided"}), 400

    with _lock:
        if _job["status"] == "running":
            return jsonify({"error": "Pipeline already running"}), 409

    t = threading.Thread(target=_run_pipeline, args=(user_idea,), daemon=True)
    t.start()
    return jsonify({"status": "started"})


@app.route("/api/status")
def get_status():
    with _lock:
        job = dict(_job)

    if job["status"] == "done" and job["result"]:
        result = job["result"]
        return jsonify({
            "status": "done",
            "project_name": result.get("project_name", ""),
            "project_path": result.get("project_path", ""),
            "zip_path": result.get("zip_path", ""),
            "score": result["outputs"]["tester"].get("score", 0),
            "agents": result.get("agents", {}),
            "outputs": result.get("outputs", {})
        })

    return jsonify({
        "status": job["status"],
        "error": job.get("error"),
        "agents": job.get("agents", {})
    })


@app.route("/api/reset", methods=["POST"])
def reset():
    """Reset the job state so a new pipeline can be started."""
    with _lock:
        if _job["status"] == "running":
            return jsonify({"error": "Pipeline is currently running, cannot reset"}), 409
        _job["status"] = "idle"
        _job["result"] = None
        _job["error"] = None
        _job["agents"] = {}
    return jsonify({"status": "reset"})


@app.route("/api/output/<agent_name>")
def get_output(agent_name: str):
    # sanitize agent_name to prevent path traversal
    safe_name = agent_name.replace("/", "").replace("\\", "").replace("..", "")
    path = os.path.join("outputs", f"{safe_name}_output.json")
    if not os.path.exists(path):
        return jsonify({"error": "Output not found"}), 404
    with open(path, encoding="utf-8") as f:
        import json
        return jsonify(json.load(f))


@app.route("/api/download")
def download_zip():
    with _lock:
        result = _job.get("result")
    if not result:
        return jsonify({"error": "No project generated yet"}), 404
    zip_path = result.get("zip_path", "")
    if not zip_path or not os.path.exists(zip_path):
        return jsonify({"error": "ZIP file not found"}), 404
    return send_file(zip_path, as_attachment=True, download_name="generated_project.zip")


if __name__ == "__main__":
    os.makedirs("outputs", exist_ok=True)
    os.makedirs("generated_projects", exist_ok=True)
    app.run(debug=True, port=5000)
