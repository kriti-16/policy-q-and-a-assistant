import json
from datetime import datetime
from pathlib import Path
import streamlit as st
from verify import ask

LOG = Path("audit_log.jsonl")

def save_log(entry):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

st.set_page_config(page_title="Policy Q&A Assistant", page_icon="📘")
st.title("📘 Policy Q&A Assistant")
st.caption("Answers come only from approved policy documents, with sources.")

role = st.selectbox("Your role", ["employee", "manager"])

# Clear the previous answer when the role changes, so nothing carries over
if st.session_state.get("role") != role:
    st.session_state["role"] = role
    st.session_state.pop("last", None)

question = st.text_input("Ask a policy question",
                         placeholder="e.g. When must travel expense claims be submitted?")

if st.button("Ask") and question.strip():
    with st.spinner("Searching policies..."):
        result = ask(question, role)
    st.session_state["last"] = {"question": question, "role": role, **result}
    save_log({"time": datetime.now().isoformat(timespec="seconds"),
              "role": role, "question": question,
              "answer": result["answer"], "sources": result["sources"],
              "verified": result["verified"]})

last = st.session_state.get("last")
if last:
    st.subheader("Answer")
    if last["sources"]:
        st.success(last["answer"])
        st.markdown("**Sources**")
        for src in last["sources"]:
            st.markdown(f"- {src}")
    else:
        st.warning(last["answer"])

    col1, col2 = st.columns(2)
    if col1.button("👍 Helpful"):
        save_log({"time": datetime.now().isoformat(timespec="seconds"),
                  "role": role, "feedback": "up", "question": last["question"]})
        st.toast("Thanks for the feedback!")
    if col2.button("👎 Not helpful"):
        save_log({"time": datetime.now().isoformat(timespec="seconds"),
                  "role": role, "feedback": "down", "question": last["question"]})
        st.toast("Thanks, we'll review this answer.")

# Only managers may see the audit log
if role == "manager":
    with st.expander("Audit log (last 10 entries, managers only)"):
        if LOG.exists():
            for line in LOG.read_text(encoding="utf-8").splitlines()[-10:]:
                st.json(json.loads(line))
        else:
            st.write("No questions yet.")