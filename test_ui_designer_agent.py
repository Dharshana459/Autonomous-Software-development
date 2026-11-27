import json
from agents.ui_designer_agent import UIDesignerAgent

# load requirement agent output
with open("outputs/requirement_output.json", "r") as f:
    requirement_data = json.load(f)

requirement_output = requirement_data["output"]

print("Running UI Designer Agent...")
print(f"Project: {requirement_output['project_name']}\n")

agent = UIDesignerAgent()
result = agent.design(requirement_output)

if result["status"] == "success":
    output = result["output"]
    print("✅ UI Designer Agent Output:")
    print(f"\n🎨 Design Theme   : {output['design_theme']}")
    print(f"🎨 Layout Style   : {output['layout_style']}")
    print(f"\n🎨 Color Palette  :")
    for key, val in output["color_palette"].items():
        print(f"   {key:12}: {val}")
    print(f"\n✏️  Typography     :")
    print(f"   Heading Font : {output['typography']['heading_font']}")
    print(f"   Body Font    : {output['typography']['body_font']}")
    print(f"\n📄 Pages Designed :")
    for page in output["pages"]:
        print(f"   - {page['name']} → {len(page['sections'])} sections, {len(page['components'])} components")

    path = agent.save_output(result)
    print(f"\n💾 Output saved to: {path}")
else:
    print(f"❌ Error: {result['error']}")
