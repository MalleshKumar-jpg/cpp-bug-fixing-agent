import os

# The agent only works on files inside this folder
WORKSPACE = os.path.join(os.path.dirname(__file__), "..", "..", "workspace")
WORKSPACE = os.path.abspath(WORKSPACE)


# ---------------- Tool 1: search_files ----------------
def search_files(keyword: str = "") -> str:
    """List .cpp/.h files in the workspace. If keyword is given, only files containing it."""
    found = []
    for root, _, files in os.walk(WORKSPACE):
        for name in files:
            if not name.endswith((".cpp", ".h", ".hpp")):
                continue
            path = os.path.join(root, name)
            with open(path) as f:
                text = f.read()
            if keyword == "" or keyword.lower() in text.lower():
                found.append(os.path.relpath(path, WORKSPACE))
    if not found:
        return f"No files found for keyword '{keyword}'."
    return "\n".join(found)


# ---------------- Tool 2: search_in_file ----------------
def search_in_file(path: str, keyword: str = "") -> str:
    """Return lines (with line numbers) of a file. If keyword is given, only matching lines."""
    full_path = os.path.join(WORKSPACE, path)
    if not os.path.exists(full_path):
        return f"Error: file '{path}' not found."
    with open(full_path) as f:
        lines = f.readlines()
    result = []
    for i, line in enumerate(lines, start=1):
        if keyword == "" or keyword.lower() in line.lower():
            result.append(f"{i}: {line.rstrip()}")
    if not result:
        return f"No lines found with keyword '{keyword}' in {path}."
    return "\n".join(result)


# ---------------- Tool 3: replace_line ----------------
def replace_line(path: str, line_number: int, new_line: str) -> str:
    """Replace one line of a file with a new line."""
    full_path = os.path.join(WORKSPACE, path)
    if not os.path.exists(full_path):
        return f"Error: file '{path}' not found."
    with open(full_path) as f:
        lines = f.readlines()
    if line_number < 1 or line_number > len(lines):
        return f"Error: line {line_number} does not exist (file has {len(lines)} lines)."
    old_line = lines[line_number - 1].rstrip("\n")
    lines[line_number - 1] = new_line.rstrip("\n") + "\n"
    with open(full_path, "w") as f:
        f.writelines(lines)
    return f"Replaced line {line_number}.\nOld: {old_line}\nNew: {new_line}"


# ---------------- Tools schema ----------------
tools = [
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "List paths of C++ files in the project. Give a keyword (e.g. a function name) to list only files containing it, or empty string to list all files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "Word to search for, e.g. 'add'. Use '' for all files."}
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": "Show lines of a file with their line numbers. Give a keyword to show only matching lines, or empty string to show the whole file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path returned by search_files, e.g. 'calculator.cpp'"},
                    "keyword": {"type": "string", "description": "Word to search for. Use '' to see the whole file."},
                },
                "required": ["path", "keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "replace_line",
            "description": "Replace a single line in a file with a new line. Keep the original indentation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path, e.g. 'calculator.cpp'"},
                    "line_number": {"type": "integer", "description": "Line number to replace (starts at 1)"},
                    "new_line": {"type": "string", "description": "The full new line of code"},
                },
                "required": ["path", "line_number", "new_line"],
            },
        },
    },
]

available_functions = {
    "search_files": search_files,
    "search_in_file": search_in_file,
    "replace_line": replace_line,
}
