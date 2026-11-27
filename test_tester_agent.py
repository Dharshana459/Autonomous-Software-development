import json
from agents.tester_agent import TesterAgent

# load all previous agent outputs
with open("outputs/requirement_output.json", "r") as f:
    requirement_output = json.load(f)["output"]

with open("outputs/ui_designer_output.json", "r") as f:
    ui_output = json.load(f)["output"]

with open("outputs/backend_output.json", "r") as f:
    backend_output = json.load(f)["output"]

with open("outputs/database_output.json", "r") as f:
    database_output = json.load(f)["output"]

print("Running Tester Agent...")
print(f"Project: {requirement_output['project_name']}\n")

agent = TesterAgent()
result = agent.test(requirement_output, ui_output, backend_output, database_output)

if result["status"] == "success":
    output = result["output"]
    print("✅ Tester Agent Output:")
    print(f"\n📊 Overall Status : {output['overall_status'].upper()}")
    print(f"📊 Score          : {output['score']}/100")
    print(f"📊 Summary        : {output['summary']}")

    print(f"\n✅ Checks ({len(output['checks'])}):")
    for check in output["checks"]:
        icon = "✅" if check["status"] == "pass" else "⚠️" if check["status"] == "warning" else "❌"
        print(f"   {icon} [{check['category']}] {check['check_name']} → {check['message']}")

    if output["missing_pages"]:
        print(f"\n❌ Missing Pages:")
        for page in output["missing_pages"]:
            print(f"   - {page}")

    if output["missing_apis"]:
        print(f"\n❌ Missing APIs:")
        for api in output["missing_apis"]:
            print(f"   - {api}")

    if output["bugs_found"]:
        print(f"\n🐛 Bugs Found ({len(output['bugs_found'])}):")
        for bug in output["bugs_found"]:
            print(f"   [{bug['severity'].upper()}] {bug['location']} → {bug['description']}")

    print(f"\n💡 Recommendations:")
    for rec in output["recommendations"]:
        print(f"   - {rec}")

    path = agent.save_output(result)
    print(f"\n💾 Output saved to: {path}")
else:
    print(f"❌ Error: {result['error']}")
