# Autonomous Software Development Team 🚀

An autonomous multi-agent AI system powered by Groq LLMs (Llama 3 models) and Flask. It takes a software concept or user idea and automatically coordinates a team of specialized AI agents to analyze requirements, design the UI, build the backend, model the database, write tests, and document the project.

---

## 🤖 The Agent Team

1. **Requirement Agent**: Analyzes the idea, defines project scope, user stories, tech stack, and key features.
2. **UI Designer Agent**: Crafts frontend interfaces using HTML, CSS, and interactive JavaScript.
3. **Backend Developer Agent**: Develops server logic, RESTful APIs, and route handlers.
4. **Database Agent**: Creates database schemas, models, and initial seed data.
5. **Tester Agent**: Generates comprehensive unit and integration tests and calculates a test quality score.
6. **Documentation Agent**: Automatically documents the project with setup instructions, API references, and architecture overview.

---

## 🛠️ Tech Stack

- **Backend / Web Server**: Python, Flask, Flask-CORS
- **AI / LLM Orchestration**: Groq API (`llama-3.3-70b-versatile`, `llama-3.1-8b-instant`)
- **Frontend**: HTML5, CSS3, Modern JavaScript
- **Environment Management**: `python-dotenv`

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/Dharshana459/Autonomous-Software-development.git
cd Autonomous-Software-development
```

### 2. Set Up Virtual Environment & Dependencies
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Open `.env` and set your Groq API key:
```env
GROQ_API_KEY=your_groq_api_key_here
```
*(Get a free key from [console.groq.com](https://console.groq.com)).*

---

## 💻 Running the Application

### Option A: Web UI
Start the Flask development server:
```bash
python app.py
```
Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser, enter your software idea, and watch the agents build the project in real time.

### Option B: CLI / Full Pipeline Test
Run the full multi-agent pipeline from the command line:
```bash
python test_full_pipeline.py
```

### Option C: Test Individual Agents
Test individual agents in isolation:
- `python test_requirement_agent.py`
- `python test_ui_designer_agent.py`
- `python test_backend_developer_agent.py`
- `python test_database_agent.py`
- `python test_tester_agent.py`
- `python test_documentation_agent.py`

---

## 📁 Project Structure

```
├── agents/                      # Multi-agent implementations
│   ├── base_agent.py            # Base agent class with Groq API integration
│   ├── requirement_agent.py     # Requirements analysis agent
│   ├── ui_designer_agent.py     # Frontend designer agent
│   ├── backend_developer_agent.py # Backend developer agent
│   ├── database_agent.py        # Database modeling agent
│   ├── tester_agent.py          # Testing & QA agent
│   ├── documentation_agent.py   # Technical writer agent
│   └── orchestrator.py          # Pipeline coordinator & state manager
├── static/                      # Web UI static assets (CSS, JS)
├── templates/                   # Flask HTML templates
├── generated_projects/          # Generated applications & exported ZIPs
├── outputs/                     # Agent-generated artifacts & JSON files
├── app.py                       # Main Flask web application
├── requirements.txt             # Python dependencies
└── .env.example                 # Template for environment variables
```
