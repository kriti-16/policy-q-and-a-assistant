import json
from datetime import datetime
from pathlib import Path
import streamlit as st
from verify import ask

LOG = Path("audit_log.jsonl")
SECTIONS = json.loads(Path("sections.json").read_text(encoding="utf-8"))

def save_log(entry):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def read_log():
    if not LOG.exists():
        return []
    return [json.loads(l) for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()]

st.set_page_config(page_title="Policy Q&A Assistant", page_icon="📘", layout="wide")

# ---------- Styling ----------
st.markdown("""
<style>
.hero {background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 50%, #db2777 100%);
       padding: 28px 32px; border-radius: 18px; color: white; margin-bottom: 18px;}
.hero h1 {margin: 0; font-size: 2.1rem; color: white;}
.hero p {margin: 6px 0 0; opacity: .9; font-size: 1.05rem;}
.pill {display:inline-block; background: rgba(255,255,255,.2); padding: 4px 12px;
       border-radius: 999px; margin: 10px 6px 0 0; font-size: .85rem;}
.src {border-left: 4px solid #7c3aed; background: rgba(124,58,237,.08);
      padding: 10px 14px; border-radius: 10px; margin: 6px 0;}
.refuse {border-left: 4px solid #f59e0b; background: rgba(245,158,11,.1);
         padding: 14px; border-radius: 10px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>📘 Policy Q&A Assistant</h1>
  <p>Ask any HR or company policy question. Get a cited answer in seconds.</p>
  <span class="pill">✅ Answers only from official documents</span>
  <span class="pill">📎 Every answer cited</span>
  <span class="pill">🔒 Role-based access</span>
  <span class="pill">🚫 Refuses when unsure</span>
</div>
""", unsafe_allow_html=True)

# ---------- Sidebar ----------
with st.sidebar:
    st.header("👤 Who are you?")
    role = st.radio("Role", ["employee", "manager"], horizontal=True)
    if st.session_state.get("role") != role:
        st.session_state["role"] = role
        st.session_state["chat"] = []   # clear answers when role changes

    st.divider()
    st.header("📚 Documents you can access")
    seen = {}
    for s in SECTIONS:
        access = str(s.get("access_role", "")).strip().lower()
        if role == "manager" or access != "manager":
            seen[(str(s.get("policy")), str(s.get("version")))] = access
    for (policy, version), access in sorted(seen.items()):
        icon = "🔒" if access == "manager" else "📄"
        st.markdown(f"{icon} **{policy}** · {version}")

    st.divider()
    st.header("💡 Try asking")
    samples = ["When must travel expense claims be submitted?",
               "How did the claim deadline change from v1 to v2?",
               "How many days of paid annual leave do I get?",
               "Are facilitation payments allowed?",
               "Does the company reimburse gym memberships?",
               "What salary increase is recommended for an Exceeds rating?"]
    for q in samples:
        if st.button(q, use_container_width=True):
            st.session_state["pending"] = q

# ---------- Chat ----------
st.session_state.setdefault("chat", [])
if role == "manager":
    left, right = st.columns([2.2, 1])
else:
    left, right = st.container(), None

with left:
    for msg in st.session_state["chat"]:
        with st.chat_message("user"):
            st.write(msg["question"])
        with st.chat_message("assistant", avatar="📘"):
            if msg["sources"]:
                st.write(msg["answer"])
                st.markdown("**Sources**")
                for src in msg["sources"]:
                    st.markdown(f'<div class="src">📎 {src}</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="refuse">🚫 {msg["answer"]}<br>'
                            "<small>No approved document covers this, so I won't guess.</small></div>",
                            unsafe_allow_html=True)

    if st.session_state["chat"]:
        last = st.session_state["chat"][-1]
        c1, c2, _ = st.columns([1, 1, 4])
        if c1.button("👍 Helpful"):
            save_log({"time": datetime.now().isoformat(timespec="seconds"), "role": role,
                      "feedback": "up", "question": last["question"]})
            st.toast("Thanks for the feedback!", icon="🎉")
        if c2.button("👎 Not helpful"):
            save_log({"time": datetime.now().isoformat(timespec="seconds"), "role": role,
                      "feedback": "down", "question": last["question"]})
            st.toast("Thanks, we'll review this answer.", icon="📝")

typed = st.chat_input("Ask a policy question...")
question = typed or st.session_state.pop("pending", None)
if question:
    with st.spinner("🔎 Searching policies and checking sources..."):
        result = ask(question, role)
    st.session_state["chat"].append({"question": question, **result})
    save_log({"time": datetime.now().isoformat(timespec="seconds"), "role": role,
              "question": question, "answer": result["answer"],
              "sources": result["sources"], "verified": result["verified"]})
    st.rerun()

# ---------- Manager dashboard ----------
if right is not None:
    with right:
        st.subheader("📊 Usage dashboard")
        log = read_log()
        asked = [e for e in log if "answer" in e]
        refused = [e for e in asked if not e.get("sources")]
        ups = sum(1 for e in log if e.get("feedback") == "up")
        downs = sum(1 for e in log if e.get("feedback") == "down")
        m1, m2 = st.columns(2)
        m1.metric("Questions", len(asked))
        m2.metric("Refused", len(refused))
        m3, m4 = st.columns(2)
        m3.metric("👍 Helpful", ups)
        m4.metric("👎 Not helpful", downs)
        if asked:
            st.progress(1 - len(refused) / len(asked), text="Answer rate")
        with st.expander("🗂️ Audit log (managers only)"):
            for e in log[-10:][::-1]:
                st.json(e)
