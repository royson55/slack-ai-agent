import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

# Tasks are saved in a file, so they survive restarts
TASKS_FILE = Path(__file__).parent / "tasks.json"

mcp = MCPServer("task-tracker")


def load_tasks():
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    return []


def save_tasks(tasks):
    TASKS_FILE.write_text(json.dumps(tasks, indent=2), encoding="utf-8")


@mcp.tool()
def create_task(title: str, owner: str = "unassigned") -> str:
    """Create a new task in the team's task tracker."""
    tasks = load_tasks()
    task = {"id": len(tasks) + 1, "title": title, "owner": owner, "status": "open"}
    tasks.append(task)
    save_tasks(tasks)
    return json.dumps(task)


@mcp.tool()
def list_tasks(owner: str = "") -> str:
    """List tasks in the team's task tracker. Optionally filter by owner."""
    tasks = load_tasks()
    if owner:
        tasks = [t for t in tasks if t["owner"].lower() == owner.lower()]
    return json.dumps(tasks) if tasks else "No tasks found."


@mcp.tool()
def complete_task(task_id: int) -> str:
    """Mark a task as done, using its id number."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "done"
            save_tasks(tasks)
            return json.dumps(task)
    return f"Error: no task with id {task_id}"


if __name__ == "__main__":
    mcp.run(transport="stdio")