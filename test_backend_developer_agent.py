import json
from agents.backend_developer_agent import BackendDeveloperAgent

# load previous agent outputs
with open("outputs/requirement_output.json", "r") as f:
    requirement_data = json.load(f)

with open("outputs/ui_designer_output.json", "r") as f:
    ui_data = json.load(f)

requirement_output = requirement_data["output"]
ui_output = ui_data["output"]

print("Running Backend Developer Agent...")
print(f"Project: {requirement_output['project_name']}\n")

agent = BackendDeveloperAgent()
result = agent.develop(requirement_output, ui_output)

if result["status"] == "success":
    output = result["output"]
    print("✅ Backend Developer Agent Output:")
    print(f"\n📁 Folder Structure:")
    for folder in output["folder_structure"]:
        print(f"   {folder}")

    print(f"\n🔌 API Endpoints:")
    for endpoint in output["api_endpoints"]:
        print(f"   [{endpoint['method']}] {endpoint['route']} → {endpoint['description']}")

    print(f"\n📦 Requirements:")
    print(f"   {output['requirements_txt'].replace(chr(10), ', ')}")

    print(f"\n⚙️  Config:")
    print(f"   Database : {output['config']['database_uri']}")
    print(f"   Debug    : {output['config']['debug']}")

    path = agent.save_output(result)
    print(f"\n💾 Output saved to: {path}")
else:
    print(f"❌ Error: {result['error']}")
