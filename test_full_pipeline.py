import time
import sys
sys.stdout.reconfigure(encoding="utf-8")

from agents.orchestrator import Orchestrator

start  = time.time()
orch   = Orchestrator()
result = orch.run("Build a student task manager with login, task creation, and dashboard")
elapsed = time.time() - start

print()
print("=" * 40)
print("STATUS  :", result["status"])
print("TIME    :", round(elapsed, 1), "s")

if result["status"] == "success":
    print("PROJECT :", result["project_name"])
    print("SCORE   :", result["outputs"]["tester"]["score"])
    print("ZIP     :", result["zip_path"])
    print()
    print("Agent results:")
    for k, v in result["agents"].items():
        print(f"  {k:20s}: {v['status']}")
else:
    print("ERROR   :", result.get("error"))
    print("STEP    :", result.get("step"))
