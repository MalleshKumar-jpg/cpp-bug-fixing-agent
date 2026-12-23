# C++ Bug Fixing Agent

Describe a bug in plain English and an LLM agent finds the line, fixes it, then compiles and runs the program with g++. It is a plain tool-calling loop on the Groq API with a Streamlit UI.

## Demo

The agent fixing a bug in the sample calculator: it finds the line, replaces it, compiles and runs the program. The wait for the LLM is sped up 2x.

![Screen recording of the agent fixing the multiply bug](docs/demo.gif)

## How it works

1. Upload a `.cpp` file or load the sample. You can edit the code in the browser to add a bug.
2. Describe the bug, for example "multiply(10, 5) prints 15 but should be 50".
3. The agent uses `search_files` and `search_in_file` to find the code, and `replace_line` to change it.
4. The program is compiled with g++ and run. If it does not compile, the errors go back to the agent and it tries again.
5. You see the diff and the program output, and say whether the bug is fixed. If not, your feedback goes back to the agent.
6. It gives up after 3 attempts.

## Architecture

```mermaid
flowchart LR
    UI["Streamlit UI<br/>app.py"] -- "code + bug report" --> Agent["Agent loop<br/>agent.py"]
    Agent <--> LLM["Groq API<br/>gpt-oss-120b"]
    Agent -- "tool calls" --> Tools["search_files<br/>search_in_file<br/>replace_line"]
    Tools -- "read / edit" --> Files[("Temp workspace")]
    Agent -- "after each attempt" --> GPP["g++<br/>compile and run"]
    GPP -- "reads" --> Files
    GPP -- "errors or output" --> Agent
    Agent -- "steps, diff, output" --> UI
```

## Fix and retry loop

```mermaid
sequenceDiagram
    actor User
    participant Agent
    participant Tools
    participant GPP as g++

    User->>Agent: Code and bug description
    rect rgba(120,120,255,0.08)
        Note over Agent,GPP: Up to 3 attempts
        Agent->>Tools: search_files, search_in_file
        Tools-->>Agent: Matching files and lines
        Agent->>Tools: replace_line
        Tools-->>Agent: Old and new line
        Agent->>GPP: Compile and run
        GPP-->>Agent: Compile errors (try again) or output
    end
    Agent->>User: Diff and program output
    User->>Agent: Fixed, or what is still wrong (try again)
```

## Example output

The sample file with a bug added: `multiply` returns `a + b`.

![Input screen with the buggy code and the bug description](docs/input.png)

The agent's fix, the program output after compiling, and the diff:

![The replaced line, the program output and the diff](docs/fixed.png)

## Stack

- Streamlit
- Groq API (`openai/gpt-oss-120b`)
- g++
- Python, no agent framework

## Run it

Needs [uv](https://docs.astral.sh/uv/), g++ and a Groq API key.

```bash
git clone https://github.com/MalleshKumar-jpg/cpp-bug-fixing-agent.git
cd cpp-bug-fixing-agent
echo "GROQ_API_KEY=your_key_here" > .env
```

```bash
uv run streamlit run src/codingagent/app.py
```

There is also a terminal version, `uv run codingagent`, which edits the files in `workspace/` directly.

## Limitations

- It replaces existing lines one at a time and has no tool to add or delete lines.
- It is meant for single-file programs.
- The program is run on your machine without a sandbox, so only use code you trust.
