import asyncio
import hmac
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from app import config
from app.agent import CareerAgent
from app.database import init_db
from app.services import human_in_loop, notifications, tracker
from ui.key_panel import looks_like_key_error, render_key_panel

st.set_page_config(page_title="JobPilot AI", page_icon="🧭", layout="wide")
init_db()

def require_login():
    password = os.getenv("APP_PASSWORD", "")
    if not password:
        st.sidebar.caption("Login band hai (APP_PASSWORD set nahi). Sirf apne PC par chalao.")
        return
    if st.session_state.get("authed"):
        return

    st.title("🧭 JobPilot AI")
    st.caption("Login zaroori hai")
    entered = st.text_input("Password", type="password")
    if st.button("Login"):
        if hmac.compare_digest(entered.encode(), password.encode()):
            st.session_state.authed = True
            st.session_state.fails = 0
            st.rerun()
        else:
            st.session_state.fails = st.session_state.get("fails", 0) + 1
            time.sleep(min(2 * st.session_state.fails, 10))
            st.error("Password galat hai.")
    st.stop()


require_login()


class AgentRunner:
    """Agent ko alag thread ke event loop mein chalata hai."""

    def __init__(self):
        if sys.platform == "win32":
            self.loop = asyncio.ProactorEventLoop()
        else:
            self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        self.agent = asyncio.run_coroutine_threadsafe(self._start(), self.loop).result(timeout=90)

    async def _start(self):
        return await CareerAgent().__aenter__()

    def chat(self, message):
        return asyncio.run_coroutine_threadsafe(self.agent.chat(message), self.loop).result()


@st.cache_resource(show_spinner="Agent start ho raha hai...")
def get_runner():
    return AgentRunner()


try:
    from app.services import secrets_store as _sec
    _sec.apply_to_environ()
except Exception:
    pass
runner = get_runner()

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Salam! Main JobPilot hoon. Resume upload karo ya likho: 'jobs dhoondo'.",
        }
    ]

# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("Resume")
    uploaded = st.file_uploader("PDF ya DOCX", type=["pdf", "docx"])
    role = st.text_input("Target role", value="")
    if uploaded and st.button("Resume analyze karo"):
        path = config.UPLOAD_DIR / uploaded.name
        path.write_bytes(uploaded.getbuffer())
        st.session_state.queued = f"Is resume ko analyze karo: {path}. Target role: {role or 'best fit'}"

    st.header("Applications")
    summary = tracker.get_summary()
    cols = st.columns(2)
    for i, (status, count) in enumerate(summary.items()):
        cols[i % 2].metric(status, count)

    st.header("Aapke action ke liye")
    tasks = human_in_loop.get_pending_tasks()
    if not tasks:
        st.caption("Koi pending task nahi")
    for t in tasks:
        st.warning(f"[{t['task_type']}] {t['message']}")
        answer = st.text_input("Jawab (OTP/answer, optional)", key=f"ans_{t['task_id']}")
        c1, c2 = st.columns(2)
        if c1.button("Done", key=f"done_{t['task_id']}"):
            human_in_loop.resolve_task(t["task_id"], answer)
            st.rerun()
        if c2.button("Skip", key=f"skip_{t['task_id']}"):
            human_in_loop.cancel_task(t["task_id"])
            st.rerun()

    st.header("Notifications")
    unread = notifications.get_unread()
    st.caption(f"{len(unread)} unread")
    for n in unread[:5]:
        st.info(f"{n['title']}")
    if unread and st.button("Sab read karo"):
        notifications.mark_all_read()
        st.rerun()

    if st.button("Nayi chat (history saaf)"):
        runner.agent._history = []
        st.session_state.messages = []
        st.rerun()

    st.header("Quick actions")
    if st.button("Aaj ka report"):
        st.session_state.queued = "Aaj ka daily report dikhao."
    if st.button("Top jobs dikhao"):
        st.session_state.queued = "Top 5 jobs dikhao jinka score sabse zyada hai."
    if st.button("Inbox check karo"):
        st.session_state.queued = "Meri emails check karo."

    st.caption(
        f"Auto-apply: {'ON' if config.AUTO_APPLY_ENABLED else 'OFF'} | "
        f"Threshold: {config.MATCH_THRESHOLD}%"
    )

# ---------------- Chat ----------------
st.title("🧭 JobPilot AI")

if st.session_state.get("key_problem"):
    render_key_panel(compact=False)

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

prompt = st.chat_input("Agent se kuch bhi poocho...")
if st.session_state.get("queued"):
    prompt = st.session_state.pop("queued")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Soch raha hoon..."):
            try:
                reply = runner.chat(prompt)
            except Exception as e:
                reply = f"Error aaya: {e}"
                if looks_like_key_error(e):
                    st.session_state.key_problem = True
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.rerun()