#  AI Research Agent — Week 4: Agentic AI

An autonomous AI research assistant that plans, searches, analyzes, remembers, and synthesizes information — all without manual intervention.

---

##  What I Built

A **multi-tool Agentic AI Research Assistant**. Unlike a basic chatbot, this agent autonomously:

- Decides **how many searches** to run and with what queries
- **Calls multiple tools** in sequence based on the task
- **Stores findings** to session memory and recalls them in future queries
- **Calculates** numerical insights when relevant
- **Synthesizes** everything into a structured research report

---

##  Agent Workflow

```
User Query
     │
     ▼
Recall Memory      ← Check session memory first (Tool: recall_memory)
     │
     ▼
Planning           ← LLM decides search strategy
     │
     ▼
Web Search ×2-4    ← DuckDuckGo live search (Tool: web_search)
     │
     ▼
Summarize/Analyze  ← Process and structure results (Tool: summarize_and_analyze)
     │
     ▼
Calculate          ← Numerical analysis if needed (Tool: calculate)
     │
     ▼
Save to Memory     ← Persist key insights (Tool: save_to_memory)
     │
     ▼
Final Report       ← Comprehensive synthesized answer
```

The agent runs in a **loop** — it keeps calling tools until it's confident it has enough information to answer.

---

##  Tools Used

| Tool | Purpose |
|------|---------|
| `web_search` | Live web search via DuckDuckGo — gets current, real-world information |
| `save_to_memory` | Saves important facts/insights to persistent session memory |
| `recall_memory` | Retrieves stored memory to avoid redundant searches and build on prior context |
| `summarize_and_analyze` | Structures and pre-processes raw text before the LLM synthesizes it |
| `calculate` | Evaluates mathematical expressions for numerical comparisons and statistics |

**Why tools are needed:** A single LLM call can only use training data. These tools give the agent access to:
- Real-time internet data (web_search)
- Persistent context across queries (memory tools)
- Verifiable numerical computation (calculate)

---

##  Memory Implementation

Memory is stored as a **session-scoped list** of structured entries:
```json
{
  "id": 3,
  "timestamp": "14:32:05",
  "category": "statistics",
  "fact": "Python has 8.2 million active developers as of 2025 (Stack Overflow survey)"
}
```

- The agent **always checks memory first** before searching
- Key findings from every query are saved automatically
- Memory is displayed live in the sidebar
- Builds cumulative knowledge across a session (ask follow-up questions and the agent remembers)

---

##  Setup & Run

### Prerequisites
- Python 3.10+
- An Anthropic API key

### Installation

```bash
git clone <your-repo-url>
cd research_agent
pip install -r requirements.txt
```

### Set API Key

```bash
# Linux/Mac
export ANTHROPIC_API_KEY=your_key_here

# Windows
set ANTHROPIC_API_KEY=your_key_here
```

### Run

```bash
streamlit run app.py
```

---

##  Features

- **Live workflow visualization** — watch every tool call happen in real time
- **Session memory sidebar** — see what the agent has learned across queries
- **Search counter** — tracks how many web searches were performed
- **Dark, polished UI** — professional research tool aesthetic
- **Multi-turn context** — agent remembers previous conversation turns
- **Example queries** — one-click presets to demo the agent's capabilities

---

##  Example Queries to Try

- "Compare Python vs JavaScript for AI development in 2025"
- "What are the latest breakthroughs in quantum computing?"
- "Research the best open-source LLMs available today"
- "What is the economic impact of AI on software jobs?"

Then ask follow-ups — the agent will **remember** what it found before!

---

##  Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | Claude Sonnet (Anthropic API) |
| Web Search | DuckDuckGo Search (duckduckgo-search) |
| Frontend | Streamlit |
| Memory | In-session Python list (structured JSON) |
| Tool Calling | Anthropic native tool use API |

---

##  Project Structure

```
research_agent/
├── app.py              # Main Streamlit app + agentic loop
├── requirements.txt    # Dependencies
└── README.md           # This file
```
