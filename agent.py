import os
import json
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from rag import search_docs

# ---------- Setup ----------
load_dotenv(Path(__file__).parent / ".env", override=True)
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-120b"
MAX_STEPS = 6


# ---------- TOOLS (normal Python functions) ----------
TASKS = []  # simple task list, kept in memory for now


def get_current_time():
    return datetime.now().strftime("%A, %d %B %Y, %H:%M")


def calculator(expression):
    allowed = set("0123456789+-*/(). ")
    if not set(expression) <= allowed:
        return "Error: only numbers and + - * / ( ) are allowed."
    try:
        return str(eval(expression))
    except Exception as e:
        return f"Error: {e}"


def create_task(title, owner="unassigned"):
    task = {"id": len(TASKS) + 1, "title": title, "owner": owner, "status": "open"}
    TASKS.append(task)
    return json.dumps(task)


def list_tasks():
    return json.dumps(TASKS) if TASKS else "No tasks yet."



# Connects the tool NAME the AI asks for to the real Python function
TOOL_FUNCTIONS = {
    "get_current_time": get_current_time,
    "calculator": calculator,
    "create_task": create_task,
    "list_tasks": list_tasks,
    "search_docs": search_docs,
}


# ---------- TOOL DESCRIPTIONS (what the AI reads) ----------
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get today's date and the current time.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Calculate a maths expression, e.g. '25 * 4 + 10'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "The maths expression"}
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Create a new task in the team's task tracker.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "What needs to be done"},
                    "owner": {"type": "string", "description": "Who is responsible"},
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "List all tasks in the team's task tracker.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Search Nimbus Labs company documents: leave policy, onboarding guide, and IT and security policy. Use this for any question about company rules, benefits, tools or processes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "What to search for"}
                },
                "required": ["query"],
            },
        },
    },
]



SYSTEM_PROMPT = (
    "You are a helpful team assistant. Use tools whenever they help: "
    "calculator for any maths, get_current_time for dates, "
    "create_task and list_tasks for the task tracker. "
    "Answer clearly and briefly."
)


# ---------- Runs one tool safely ----------
def run_tool(name, arguments_json):
    if name not in TOOL_FUNCTIONS:
        return f"Error: unknown tool '{name}'"
    try:
        args = json.loads(arguments_json or "{}")
        return TOOL_FUNCTIONS[name](**args)
    except Exception as e:
        return f"Error running {name}: {e}"


# ---------- THE AGENT LOOP ----------
def run_agent(user_message, history):
    history.append({"role": "user", "content": user_message})

    for step in range(1, MAX_STEPS + 1):
        # THINK: send the conversation and the tool manual to the AI
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
        )
        message = response.choices[0].message

        # No tool needed → final answer
        if not message.tool_calls:
            history.append({"role": "assistant", "content": message.content})
            return message.content

        # The AI asked for tools → remember its request
        history.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in message.tool_calls
            ],
        })

        # ACT + OBSERVE: run each tool, give the result back
        for tc in message.tool_calls:
            print(f"  🔧 Step {step}: {tc.function.name}({tc.function.arguments})")
            result = run_tool(tc.function.name, tc.function.arguments)
            print(f"     ↳ {result}")
            history.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    return "Sorry, I couldn't finish within the step limit."



# ---------- CHAT IN THE TERMINAL (with memory) ----------
if __name__ == "__main__":
    print("🤖 Agent ready! Type 'quit' to exit.\n")
    history = []  # the agent's memory
    while True:
        user_input = input("You: ")
        if user_input.lower() in ("quit", "exit"):
            break
        answer = run_agent(user_input, history)
        print(f"\nAgent: {answer}\n")