"""Interactive REPL: type a sentence, see which tool(s) the model picks.

Run with the venv's python, e.g.:
    ./venv/bin/python test_tool_selection.py
"""
import json

from langchain_ollama import ChatOllama

from tools import ALL_TOOLS

OLLAMA_MODEL = "lfm2.5-thinking"
OLLAMA_BASE_URL = "http://localhost:11434"

SYSTEM_PROMPT = (
    "You are the coordination agent for a multisig wallet. Given a user's "
    "request, call the single most appropriate tool with the correct "
    "arguments. If no tool applies, respond in plain text instead."
)


def main() -> None:
    llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    print(f"Bound tools: {[t.name for t in ALL_TOOLS]}")
    print("Type a sentence to see which tool the model picks (Ctrl+D to quit).\n")

    while True:
        try:
            text = input("> ").strip()
        except EOFError:
            print()
            break
        if not text:
            continue

        response = llm_with_tools.invoke(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ]
        )

        if response.tool_calls:
            for call in response.tool_calls:
                print(f"tool: {call['name']}")
                print(f"args: {json.dumps(call['args'], indent=2)}")
        else:
            print("tool: (none)")
            if response.content:
                print(f"reply: {response.content}")
        print()


if __name__ == "__main__":
    main()
