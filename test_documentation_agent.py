import json
import os
from agents.documentation_agent import DocumentationAgent

# load all previous agent outputs
with open("outputs/requirement_output.json", "r") as f:
    requirement_output = json.load(f)["output"]

with open("outputs/ui_designer_output.json", "r") as f:
    ui_output = json.load(f)["output"]

with open("outputs/backend_output.json", "r") as f:
    backend_output = json.load(f)["output"]

with open("outputs/database_output.json", "r") as f:
    database_output = json.load(f)["output"]

with open("outputs/tester_output.json", "r") as f:
    tester_output = json.load(f)["output"]

print("Running Documentation Agent...")
print(f"Project: {requirement_output['project_name']}\n")

agent = DocumentationAgent()
result = agent.document(requirement_output, ui_output, backend_output, database_output, tester_output)

if result["status"] == "success":
    output = result["output"]
    print("✅ Documentation Agent Output:")

    overview = output["project_overview"]
    print(f"\n📄 Project Overview:")
    print(f"   Name        : {overview['name']}")
    print(f"   Version     : {overview['version']}")
    print(f"   Description : {overview['description']}")
    print(f"   Tech Stack  : {', '.join(overview['tech_stack'])}")
    print(f"   Features    : {len(overview['features'])} features documented")
    print(f"   Pages       : {', '.join(overview['pages'])}")

    print(f"\n📘 README       : {len(output['readme'])} characters generated")
    print(f"📘 Install Guide: {len(output['installation_guide'])} characters generated")
    print(f"📘 API Docs     : {len(output['api_documentation'])} characters generated")

    # save actual README.md file
    os.makedirs("outputs", exist_ok=True)
    with open("outputs/README.md", "w") as f:
        f.write(output["readme"].replace("\\n", "\n"))
    print(f"\n📄 README.md saved to: outputs/README.md")

    path = agent.save_output(result)
    print(f"💾 Output saved to: {path}")
else:
    print(f"❌ Error: {result['error']}")
