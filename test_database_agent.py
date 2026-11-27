import json
from agents.database_agent import DatabaseAgent

# load previous agent outputs
with open("outputs/requirement_output.json", "r") as f:
    requirement_data = json.load(f)

with open("outputs/backend_output.json", "r") as f:
    backend_data = json.load(f)

requirement_output = requirement_data["output"]
backend_output = backend_data["output"]

print("Running Database Agent...")
print(f"Project: {requirement_output['project_name']}\n")

agent = DatabaseAgent()
result = agent.generate(requirement_output, backend_output)

if result["status"] == "success":
    output = result["output"]
    print("✅ Database Agent Output:")
    print(f"\n🗄️  Database Type : {output['database_type']}")

    print(f"\n📋 Tables ({len(output['tables'])}):")
    for table in output["tables"]:
        cols = [col["name"] for col in table["columns"]]
        print(f"   {table['name']} → columns: {', '.join(cols)}")

    print(f"\n🔗 Relationships:")
    for rel in output["relationships"]:
        print(f"   {rel['from_table']} → {rel['to_table']} ({rel['type']})")

    path = agent.save_output(result)
    print(f"\n💾 Output saved to: {path}")
else:
    print(f"❌ Error: {result['error']}")
