import streamlit as st
from dotenv import load_dotenv
from agent import TaskPilotAgent
from database import init_db, get_all_tasks, clear_completed_tasks

load_dotenv()
st.set_page_config(page_title="TaskPilot AI", page_icon="🤖", layout="wide")
init_db()

if "agent" not in st.session_state:
    st.session_state.agent = TaskPilotAgent()
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.title("🤖 TaskPilot AI")
    st.caption("Your tool-using personal assistant")
    st.markdown("---")
    st.subheader("What I can do")
    st.markdown("- Create and manage tasks\n- Calculate expressions\n- Tell current date and time\n- Remember this chat session")
    st.markdown("---")
    st.subheader("Task database")
    tasks = get_all_tasks()
    pending = sum(t["status"] == "Pending" for t in tasks)
    completed = sum(t["status"] == "Completed" for t in tasks)
    c1, c2 = st.columns(2)
    c1.metric("Pending", pending)
    c2.metric("Completed", completed)
    if st.button("Refresh task list", use_container_width=True):
        st.rerun()
    if st.button("Clear completed tasks", use_container_width=True):
        clear_completed_tasks()
        st.success("Completed tasks cleared.")
        st.rerun()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.agent.reset()
        st.rerun()
    st.markdown("---")
    st.caption("API key is read from `.env`. Without it, local demo mode remains available.")

st.title("TaskPilot AI")
st.write("Tell me what you need. I'll decide whether to answer directly or use a tool.")
if not st.session_state.agent.has_api_key:
    st.info("Demo mode: add GEMINI_API_KEY to `.env` to enable Gemini-powered tool selection. Task tools and local commands still work.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("tool"):
            st.caption(f"Tool used: {msg['tool']}")

with st.container():
    st.markdown("**Try asking:**")
    examples = [
        "Add a task to finish my Python assignment tomorrow",
        "Show my pending tasks",
        "What is 245 multiplied by 18?",
        "What is the date and time now?"
    ]
    cols = st.columns(2)
    for i, example in enumerate(examples):
        if cols[i % 2].button(example, key=f"example_{i}", use_container_width=True):
            st.session_state.pending_prompt = example

prompt = st.chat_input("Message TaskPilot...")
if "pending_prompt" in st.session_state:
    prompt = st.session_state.pop("pending_prompt")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Thinking and checking available tools..."):
            try:
                answer, tool_name = st.session_state.agent.respond(prompt)
            except Exception as exc:
                answer, tool_name = f"Something went wrong: {exc}", None
            st.markdown(answer)
            if tool_name:
                st.caption(f"Tool used: {tool_name}")
    st.session_state.messages.append({"role": "assistant", "content": answer, "tool": tool_name})

st.markdown("---")
st.subheader("Your saved tasks")
tasks = get_all_tasks()
if tasks:
    for task in tasks:
        icon = "✅" if task["status"] == "Completed" else "🕒"
        due = f" · Due: {task['due_date']}" if task["due_date"] else ""
        st.write(f"{icon} **#{task['id']} {task['title']}** — {task['status']}{due}")
else:
    st.caption("No tasks saved yet. Ask TaskPilot to add one.")
