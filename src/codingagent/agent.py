import json
import os
import subprocess

from dotenv import load_dotenv
from groq import Groq

from codingagent import tools as tools_module
from codingagent.tools import available_functions, tools

load_dotenv()

MODEL = "openai/gpt-oss-120b"
MAX_RETRIES = 3      # attempts to fix the bug
MAX_STEPS = 10       # tool calls allowed in one attempt

client = Groq(api_key=os.getenv("GROQ_API_KEY"), max_retries=6)  # waits and retries on rate limit

SYSTEM_PROMPT = """You are a coding agent that fixes simple bugs in C++ files.
Steps:
1. Use search_files to find files related to the bug.
2. Use search_in_file to see the code with line numbers.
3. Use replace_line to fix the buggy line(s). Keep the original indentation.
4. When done, reply with a short summary of what you changed (no more tool calls).
Only change what is needed to fix the bug."""


# ---------------- Compile and run the C++ files ----------------
def compile_and_run():
    workspace = tools_module.WORKSPACE
    cpp_files = [os.path.join(workspace, f) for f in os.listdir(workspace) if f.endswith(".cpp")]
    exe = os.path.join(workspace, "program")
    build = subprocess.run(["g++", *cpp_files, "-o", exe], capture_output=True, text=True)
    if build.returncode != 0:
        return False, build.stderr
    try:
        run = subprocess.run([exe], capture_output=True, text=True, timeout=10)
        output = run.stdout + run.stderr
    except subprocess.TimeoutExpired:
        output = "Program timed out after 10 seconds (infinite loop?)"
    os.remove(exe)
    return True, output


# ---------------- One attempt: LLM + tools loop ----------------
def run_attempt(messages, log=print):
    for step in range(1, MAX_STEPS + 1):
        log(f"\n--- Step {step}: asking the LLM ---")
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=tools, tool_choice="auto", temperature=0
        )
        message = response.choices[0].message

        # No tool call -> LLM thinks it is done
        if not message.tool_calls:
            log(f"[LLM] {message.content}")
            messages.append({"role": "assistant", "content": message.content or ""})
            return

        messages.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in message.tool_calls
            ],
        })

        for tc in message.tool_calls:
            name = tc.function.name
            log(f"[TOOL CALLED] {name}")
            log(f"[ARGS] {tc.function.arguments}")

            func = available_functions.get(name)
            try:
                result = func(**json.loads(tc.function.arguments)) if func else f"Error: unknown tool '{name}'"
            except Exception as e:
                result = f"Error: bad tool call ({e})"
            log(f"[TOOL RESULT]\n{result}")

            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    log("[!] Step limit reached in this attempt.")


# ---------------- Main agent with retries ----------------
def solve_bug(bug):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Bug report: {bug}"},
    ]

    for attempt in range(1, MAX_RETRIES + 1):
        print(f"\n========== ATTEMPT {attempt} of {MAX_RETRIES} ==========")
        run_attempt(messages)

        print("\n[CHECK] Compiling and running the program...")
        ok, output = compile_and_run()
        if not ok:
            print(f"[CHECK] Compile FAILED:\n{output}")
            messages.append({"role": "user", "content": f"Your change does not compile. Errors:\n{output}\nFix it."})
            continue

        print(f"[CHECK] Compiled OK. Program output:\n{output}")
        answer = input("Is the bug fixed? (y/n): ").strip().lower()
        if answer == "y":
            print(f"\n[DONE] Bug solved in {attempt} attempt(s).")
            return
        feedback = input("What is still wrong? ")
        messages.append({"role": "user", "content": f"Bug is not fixed yet. Program output:\n{output}\nUser says: {feedback}"})

    print(f"\n[FAILED] Sorry, I cannot solve this bug in {MAX_RETRIES} attempts.")


def main():
    print(f"Coding agent ready. Working on files in: {tools_module.WORKSPACE}")
    bug = input("Describe the bug: ")
    solve_bug(bug)


if __name__ == "__main__":
    main()
