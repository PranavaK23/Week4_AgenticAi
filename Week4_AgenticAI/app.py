import streamlit as st
import json
import re
from datetime import datetime
from groq import Groq
from duckduckgo_search import DDGS

st.set_page_config(page_title="Research Agent", page_icon="🔬", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #0f1117; }
    [data-testid="stSidebar"] { background-color: #1a1d27; }
    .tool-call {
        background: linear-gradient(135deg, #1e2235, #252840);
        border: 1px solid #3d4166;
        border-left: 4px solid #6c63ff;
        border-radius: 10px;
        padding: 12px 16px;
        margin: 8px 0;
        font-size: 0.85rem;
        color: #a0a8d0;
    }
    .tool-result {
        background: linear-gradient(135deg, #1a2e1a, #1e3320);
        border: 1px solid #2d5230;
        border-left: 4px solid #4caf50;
        border-radius: 10px;
        padding: 12px 16px;
        margin: 4px 0;
        font-size: 0.82rem;
        color: #90c890;
    }
    .step-badge {
        background: #6c63ff22;
        border: 1px solid #6c63ff55;
        border-radius: 20px;
        padding: 2px 12px;
        font-size: 0.75rem;
        color: #9d97ff;
        display: inline-block;
        margin-bottom: 6px;
    }
    .memory-chip {
        background: #ff980022;
        border: 1px solid #ff980055;
        border-radius: 6px;
        padding: 4px 10px;
        font-size: 0.78rem;
        color: #ffb74d;
        display: inline-block;
        margin: 3px;
    }
    .final-answer {
        background: linear-gradient(135deg, #1a1d2e, #1e2035);
        border: 1px solid #3d4166;
        border-radius: 12px;
        padding: 18px 20px;
        color: #dde;
    }
    .stat-box {
        background: #1e2235;
        border: 1px solid #3d4166;
        border-radius: 10px;
        padding: 12px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# ── Session state ──────────────────────────────────────────────────────────────
if "messages"      not in st.session_state: st.session_state.messages      = []
if "memory"        not in st.session_state: st.session_state.memory        = []
if "searches_done" not in st.session_state: st.session_state.searches_done = 0

# ── Tool implementations ───────────────────────────────────────────────────────
def web_search(query="", max_results=5, **kwargs):
    if not query:
        return json.dumps({"error": "No query provided"})
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(str(query), max_results=int(max_results)))
        if not results:
            return json.dumps({"error": "No results found"})
        out = [{"rank": i+1, "title": r.get("title",""), "url": r.get("href",""), "snippet": r.get("body","")} for i, r in enumerate(results)]
        st.session_state.searches_done += 1
        return json.dumps(out, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)})

def save_to_memory(fact="", category="general", **kwargs):
    if not fact:
        return json.dumps({"error": "No fact provided"})
    entry = {
        "id": len(st.session_state.memory) + 1,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "category": str(category),
        "fact": str(fact)
    }
    st.session_state.memory.append(entry)
    return json.dumps({"status": "saved", "memory_id": entry["id"]})

def recall_memory(query="", **kwargs):
    if not st.session_state.memory:
        return json.dumps({"entries": [], "message": "No memory stored yet."})
    q = str(query).lower() if query else ""
    filtered = [m for m in st.session_state.memory
                if not q or q in m["fact"].lower() or q in m["category"].lower()]
    return json.dumps({"entries": filtered, "total": len(filtered)})

def summarize_and_analyze(text="", task="summarize", **kwargs):
    if not text:
        return json.dumps({"error": "No text provided"})
    return json.dumps({
        "task": task,
        "word_count": len(str(text).split()),
        "preview": str(text)[:300] + ("..." if len(str(text)) > 300 else ""),
        "status": "ready_for_llm_analysis"
    })

def calculate(expression="", **kwargs):
    if not expression:
        return json.dumps({"error": "No expression provided"})
    try:
        safe = re.sub(r'[^0-9+\-*/().,% ]', '', str(expression))
        result = eval(safe, {"__builtins__": {}})
        return json.dumps({"expression": expression, "result": result})
    except Exception as e:
        return json.dumps({"error": str(e)})

TOOL_MAP = {
    "web_search": web_search,
    "save_to_memory": save_to_memory,
    "recall_memory": recall_memory,
    "summarize_and_analyze": summarize_and_analyze,
    "calculate": calculate,
}

TOOLS = [
    {"type": "function", "function": {
        "name": "web_search",
        "description": "Search the web for current information on any topic.",
        "parameters": {"type": "object", "properties": {
            "query":       {"type": "string",  "description": "The search query"},
            "max_results": {"type": "integer", "description": "Number of results (1-8)", "default": 5}
        }, "required": ["query"]}
    }},
    {"type": "function", "function": {
        "name": "save_to_memory",
        "description": "Save an important fact or insight to session memory.",
        "parameters": {"type": "object", "properties": {
            "fact":     {"type": "string", "description": "The fact to remember"},
            "category": {"type": "string", "description": "Category: statistics, source, definition, insight"}
        }, "required": ["fact"]}
    }},
    {"type": "function", "function": {
        "name": "recall_memory",
        "description": "Retrieve previously saved memory entries.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "Optional keyword to filter memory"}
        }}
    }},
    {"type": "function", "function": {
        "name": "summarize_and_analyze",
        "description": "Analyze or summarize a piece of text.",
        "parameters": {"type": "object", "properties": {
            "text": {"type": "string", "description": "Text to analyze"},
            "task": {"type": "string", "description": "Task: summarize, extract_facts, compare, critique"}
        }, "required": ["text"]}
    }},
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Evaluate a mathematical expression.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string", "description": "Math expression e.g. 45 * 2 / 100"}
        }, "required": ["expression"]}
    }},
]

# ── Workflow renderer ──────────────────────────────────────────────────────────
def render_workflow(steps, placeholder):
    html = ""
    for s in steps:
        n = s["num"]
        if s["kind"] == "plan":
            html += f'<div class="tool-call"><span class="step-badge">Step {n} · Planning</span><br>{s["content"]}</div>'
        elif s["kind"] == "tool_call":
            name = s["content"]
            html += f'<div class="tool-call"><span class="step-badge">Step {n} · Tool Call</span><br><b style="color:#6c63ff">🔧 {name}</b><br><pre style="margin:4px 0 0;font-size:0.78rem;color:#7a82b0;white-space:pre-wrap">{s["extra"][:300]}</pre></div>'
        elif s["kind"] == "tool_result":
            html += f'<div class="tool-result">✅ <b>Result:</b> {s["content"]}</div>'
        elif s["kind"] == "complete":
            html += f'<div class="tool-call" style="border-left-color:#4caf50"><span class="step-badge" style="background:#4caf5022;border-color:#4caf5055;color:#81c784">✓ Complete</span><br>{s["content"]}</div>'
    placeholder.markdown(html, unsafe_allow_html=True)

# ── Safe tool dispatcher ───────────────────────────────────────────────────────
def safe_dispatch(name, raw_args):
    """Parse args safely and call the tool, never crashing on bad input."""
    # Parse arguments
    if raw_args is None:
        inputs = {}
    elif isinstance(raw_args, dict):
        inputs = raw_args
    elif isinstance(raw_args, str):
        try:
            parsed = json.loads(raw_args)
            inputs = parsed if isinstance(parsed, dict) else {}
        except Exception:
            inputs = {}
    else:
        inputs = {}

    fn = TOOL_MAP.get(name)
    if not fn:
        return json.dumps({"error": f"Unknown tool: {name}"})
    try:
        return fn(**inputs)
    except Exception as e:
        return json.dumps({"error": str(e)})

# ── Agentic loop ───────────────────────────────────────────────────────────────
def run_agent(user_query, workflow_placeholder, api_key):
    client = Groq(api_key=api_key)

    memory_context = ""
    if st.session_state.memory:
        memory_context = "\nSession Memory:\n" + "\n".join(
            f"- [{m['category']}] {m['fact']}" for m in st.session_state.memory[-8:]
        )

    system_prompt = f"""You are an AI Research Agent. For every query:
1. Call recall_memory first to check existing knowledge
2. Run 2-3 web_search calls with specific queries
3. Call summarize_and_analyze on key search content
4. Call calculate if any numbers need computing
5. Call save_to_memory with 2-3 important facts
6. Write a comprehensive final answer with sources

Today: {datetime.now().strftime("%B %d, %Y")}{memory_context}"""

    messages = [{"role": "system", "content": system_prompt}]
    for msg in st.session_state.messages[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_query})

    steps = []
    step_num = [0]

    def add_step(kind, content, extra=""):
        step_num[0] += 1
        steps.append({"num": step_num[0], "kind": kind, "content": content, "extra": extra})
        render_workflow(steps, workflow_placeholder)

    add_step("plan", f"Query: <i>{user_query}</i><br>Starting agentic workflow...")

    final_text = ""

    for _ in range(12):
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=3000,
            temperature=0.3,
        )

        choice = response.choices[0]
        msg    = choice.message

        if msg.content:
            final_text = msg.content

        if choice.finish_reason == "stop" or not msg.tool_calls:
            break

        # Build assistant message for history
        assistant_msg = {
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": []
        }
        for tc in msg.tool_calls:
            assistant_msg["tool_calls"].append({
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments or "{}"
                }
            })
        messages.append(assistant_msg)

        # Execute each tool call
        for tc in msg.tool_calls:
            name = tc.function.name
            raw  = tc.function.arguments  # may be None or "{}" or valid JSON

            # Show what we're calling
            try:
                pretty = json.dumps(json.loads(raw or "{}"), indent=2)
            except Exception:
                pretty = str(raw or "")
            add_step("tool_call", name, pretty)

            # Dispatch safely
            result = safe_dispatch(name, raw)

            # Friendly display
            try:
                parsed = json.loads(result)
                if isinstance(parsed, list) and name == "web_search":
                    display = "<br>".join(f"• {r.get('title','')}" for r in parsed[:3])
                elif isinstance(parsed, dict) and "fact" in str(parsed.get("status","")):
                    display = f"✓ {result[:150]}"
                elif isinstance(parsed, dict) and "result" in parsed:
                    display = f"= {parsed['result']}"
                else:
                    display = result[:200]
            except Exception:
                display = result[:200]

            add_step("tool_result", display)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result
            })

    add_step("complete", "Research complete — generating final answer...")
    return final_text, steps

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔬 Research Agent")
    st.markdown("*Agentic AI · Week 4*")
    st.divider()

    api_key = st.text_input("🔑 Groq API Key", type="password", placeholder="gsk_...")
    st.caption("Free at [console.groq.com](https://console.groq.com)")
    st.divider()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f'<div class="stat-box"><div style="font-size:1.4rem;color:#6c63ff">🔍</div><div style="font-size:1.3rem;color:white;font-weight:bold">{st.session_state.searches_done}</div><div style="font-size:0.72rem;color:#7a82b0">Searches</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="stat-box"><div style="font-size:1.4rem">🧠</div><div style="font-size:1.3rem;color:white;font-weight:bold">{len(st.session_state.memory)}</div><div style="font-size:0.72rem;color:#7a82b0">Memories</div></div>', unsafe_allow_html=True)

    st.divider()
    st.markdown("#### 🧠 Session Memory")
    if st.session_state.memory:
        for m in st.session_state.memory[-8:]:
            st.markdown(f'<div class="memory-chip">#{m["id"]} [{m["category"]}]</div><div style="font-size:0.78rem;color:#ccc;margin:2px 0 8px 0">{m["fact"][:90]}...</div>', unsafe_allow_html=True)
    else:
        st.caption("No memory yet. Run a query!")

    st.divider()
    st.markdown("#### 💡 Try These")
    for ex in [
        "Compare Python vs JavaScript for AI in 2025",
        "Latest breakthroughs in quantum computing?",
        "Impact of AI on job markets with statistics",
        "Best free open-source LLMs available today",
    ]:
        if st.button(ex, use_container_width=True, key=ex):
            st.session_state["pending_query"] = ex

    st.divider()
    if st.button("🗑️ Clear Session", use_container_width=True):
        st.session_state.messages      = []
        st.session_state.memory        = []
        st.session_state.searches_done = 0
        st.rerun()

# ── Main ───────────────────────────────────────────────────────────────────────
st.markdown("# 🔬 AI Research Agent")
st.markdown("*Autonomous research: plans, searches, analyzes, remembers, and synthesizes.*")

with st.expander("📊 How the Agent Works", expanded=False):
    st.code("User Query → Recall Memory → Plan → Web Search ×2-3 → Analyze → Calculate → Save Memory → Final Report")

st.divider()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "workflow" in msg:
            with st.expander("🔧 View Workflow Steps", expanded=False):
                render_workflow(msg["workflow"], st)

user_input = st.chat_input("Ask me to research anything...")
if "pending_query" in st.session_state:
    user_input = st.session_state.pop("pending_query")

if user_input:
    if not api_key:
        st.warning("⚠️ Please enter your Groq API key in the sidebar. Get one free at console.groq.com")
        st.stop()

    with st.chat_message("user"):
        st.markdown(user_input)
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("assistant"):
        st.markdown("**🤖 Agent activated — running multi-step workflow...**")
        col_wf, col_ans = st.columns([1, 1])
        with col_wf:
            st.markdown("#### 🔧 Live Workflow")
            wf_placeholder = st.empty()
        with col_ans:
            st.markdown("#### 📝 Research Report")
            ans_placeholder = st.empty()
            ans_placeholder.markdown("*Researching...*")

        final_answer, steps = run_agent(user_input, wf_placeholder, api_key)
        ans_placeholder.markdown(
            f'<div class="final-answer">{final_answer}</div>',
            unsafe_allow_html=True
        )

    st.session_state.messages.append({
        "role": "assistant",
        "content": final_answer,
        "workflow": steps
    })
    st.rerun()
