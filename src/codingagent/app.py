import difflib
import os
import tempfile

import streamlit as st

from codingagent import tools as tools_module
from codingagent.agent import MAX_RETRIES, SYSTEM_PROMPT, compile_and_run, run_attempt

SAMPLE_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "workspace", "calculator.cpp")

st.set_page_config(page_title="Bug Fixing Agent", page_icon="🐞", layout="wide")


# ---------------- Session state ----------------
def reset():
    st.session_state.stage = "input"     # input -> review -> done / failed
    st.session_state.attempt = 0
    st.session_state.messages = []
    st.session_state.history = []        # one entry per attempt


if "stage" not in st.session_state:
    reset()
    st.session_state.workspace = tempfile.mkdtemp(prefix="bugagent_")
    st.session_state.file_name = "main.cpp"
    st.session_state.code = ""
    st.session_state.original = ""


def file_path():
    return os.path.join(st.session_state.workspace, st.session_state.file_name)


def show_log(text):
    """Pretty-print one log line from the agent."""
    if text.startswith("[TOOL CALLED]"):
        st.markdown(f"🔧 **Tool called:** `{text.split('] ')[1]}`")
    elif text.startswith("[ARGS]"):
        st.caption(f"Arguments: {text[7:]}")
    elif text.startswith("[TOOL RESULT]"):
        st.code(text[14:], language="cpp")
    elif text.startswith("[LLM]"):
        st.info(f"🤖 **LLM:** {text[6:]}")
    elif "Step" in text:
        st.markdown("**" + text.strip(" -\n") + "**")
    else:
        st.write(text)


def show_diff():
    with open(file_path()) as f:
        fixed = f.read()
    diff = difflib.unified_diff(
        st.session_state.original.splitlines(), fixed.splitlines(),
        "before", "after", lineterm="",
    )
    st.subheader("📝 Changes made")
    st.code("\n".join(diff) or "No changes", language="diff")
    left, right = st.columns(2)
    left.markdown("**Before**")
    left.code(st.session_state.original, language="cpp", line_numbers=True)
    right.markdown("**After**")
    right.code(fixed, language="cpp", line_numbers=True)
    st.download_button("⬇️ Download fixed file", fixed, file_name=st.session_state.file_name)


# ---------------- Run attempts until the code compiles (or retries run out) ----------------
def run_agent():
    tools_module.WORKSPACE = st.session_state.workspace
    while st.session_state.attempt < MAX_RETRIES:
        st.session_state.attempt += 1
        n = st.session_state.attempt
        entries = []
        with st.status(f"Attempt {n} of {MAX_RETRIES}: agent is working...", expanded=True) as box:
            def log(text):
                entries.append(text)
                show_log(text)

            run_attempt(st.session_state.messages, log)
            st.markdown("**⚙️ Compiling and running the program...**")
            ok, output = compile_and_run()
            box.update(label=f"Attempt {n}: {'compiled OK' if ok else 'compile failed'}",
                       state="complete" if ok else "error", expanded=False)

        st.session_state.history.append({"attempt": n, "entries": entries, "ok": ok, "output": output})
        if ok:
            st.session_state.stage = "review"
            return
        st.session_state.messages.append(
            {"role": "user", "content": f"Your change does not compile. Errors:\n{output}\nFix it."})
    st.session_state.stage = "failed"


# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("🐞 How it works")
    st.markdown(f"""
1. Upload a `.cpp` file (or load the sample)
2. Describe the bug in plain English
3. The LLM uses tools to find and fix it:
   - `search_files`: find related files
   - `search_in_file`: get lines with line numbers
   - `replace_line`: replace a buggy line
4. The code is compiled and run with `g++`
5. You confirm if the bug is fixed

Max **{MAX_RETRIES} attempts**, then the agent gives up.
""")
    st.caption("LLM: Groq · openai/gpt-oss-120b · no LangGraph")
    if st.button("🔄 Start over"):
        reset()
        st.rerun()


st.title("🐞 Bug Fixing Agent")
st.write("An LLM agent that fixes simple bugs in C++ code using three tools.")

stage = st.session_state.stage

# ---------------- Step 1 & 2: file + bug ----------------
if stage == "input":
    st.subheader("1️⃣ Choose a C++ file")
    col1, col2 = st.columns([3, 1])
    uploaded = col1.file_uploader("Upload a .cpp file", type=["cpp"])
    if uploaded and st.session_state.get("uploaded_id") != uploaded.file_id:
        st.session_state.uploaded_id = uploaded.file_id
        st.session_state.file_name = uploaded.name
        st.session_state.code = uploaded.getvalue().decode()
    col2.write("")
    col2.write("")
    if col2.button("📄 Load sample file"):
        st.session_state.file_name = "calculator.cpp"
        with open(SAMPLE_FILE) as f:
            st.session_state.code = f.read()

    st.text_area(f"Code: {st.session_state.file_name} (you can edit it here to add a bug)",
                 key="code", height=400)

    st.subheader("2️⃣ Describe the bug")
    bug = st.text_input("Bug in plain English", placeholder="e.g. add(10, 5) returns 5 instead of 15")

    if st.button("🚀 Fix the bug", type="primary", disabled=not (st.session_state.code and bug)):
        # Put only this file in the workspace
        for f in os.listdir(st.session_state.workspace):
            os.remove(os.path.join(st.session_state.workspace, f))
        with open(file_path(), "w") as f:
            f.write(st.session_state.code)
        st.session_state.original = st.session_state.code
        st.session_state.bug = bug
        st.session_state.messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Bug report: {bug}"},
        ]
        run_agent()
        st.rerun()

# ---------------- Results ----------------
else:
    st.markdown(f"**File:** `{st.session_state.file_name}`  \n**Bug:** {st.session_state.bug}")

    st.subheader("🔍 Agent steps")
    for h in st.session_state.history:
        icon = "✅" if h["ok"] else "❌"
        with st.expander(f"{icon} Attempt {h['attempt']} of {MAX_RETRIES}", expanded=h is st.session_state.history[-1]):
            for text in h["entries"]:
                show_log(text)
            st.markdown("**⚙️ Compile and run result:**")
            st.code(h["output"], language="text")

    if stage == "review":
        show_diff()
        st.subheader("❓ Is the bug fixed?")
        feedback = st.text_input("If not, what is still wrong?")
        c1, c2 = st.columns(2)
        if c1.button("✅ Yes, it's fixed", type="primary"):
            st.session_state.stage = "done"
            st.rerun()
        if c2.button("❌ Not fixed, try again"):
            if st.session_state.attempt >= MAX_RETRIES:
                st.session_state.stage = "failed"
            else:
                st.session_state.messages.append({"role": "user", "content":
                    f"Bug is not fixed yet. Program output:\n{st.session_state.history[-1]['output']}\nUser says: {feedback}"})
                run_agent()
            st.rerun()

    elif stage == "done":
        st.success(f"🎉 Bug solved in {st.session_state.attempt} attempt(s)!")
        show_diff()

    elif stage == "failed":
        st.error(f"😞 Sorry, I cannot solve this bug in {MAX_RETRIES} attempts.")
        show_diff()
