from agents.requirement_agent import RequirementAgent
import json

agent = RequirementAgent()

user_idea = "Build a restaurant website with online reservations and menu display"

print("Running Requirement Agent...")
print(f"User Idea: {user_idea}\n")

result = agent.analyze(user_idea)

if result["status"] == "success":
    print("✅ Requirement Agent Output:")
    print(json.dumps(result["output"], indent=2))
    path = agent.save_output(result)
    print(f"\n💾 Output saved to: {path}")
else:
    print(f"❌ Error: {result['error']}")
