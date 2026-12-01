
"""Installable CLI task manager using argparse subcommands."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from typing import Any

VALID_STATUSES = ("todo", "done")


def default_storage_path() -> Path:
    """Resolve the default JSON storage path (supports TASKCLI_DATA_FILE override)."""
    override = os.environ.get("TASKCLI_DATA_FILE")
    if override:
        return Path(override)
    return Path.home() / ".taskcli_tasks.json"


def validate_due_date(due_str: str) -> str:
    """Validate YYYY-MM-DD date format and return normalized string."""
    try:
        parsed = datetime.strptime(due_str.strip(), "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d")
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid due date '{due_str}'. Expected YYYY-MM-DD."
        ) from exc


def load_tasks(filepath: Path) -> list[dict[str, Any]]:
    """Load tasks from JSON, returning an empty list if missing or invalid."""
    if not filepath.exists():
        return []
    try:
        data = json.loads(filepath.read_text(encoding="utf-8"))
        if isinstance(data, list) and all(isinstance(item, dict) for item in data):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return []


def save_tasks(tasks: list[dict[str, Any]], filepath: Path) -> None:
    """Persist tasks to JSON."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(json.dumps(tasks, indent=2), encoding="utf-8")


def next_task_id(tasks: list[dict[str, Any]]) -> int:
    """Return the next sequential integer task ID."""
    if not tasks:
        return 1
    return max(int(task.get("id", 0)) for task in tasks) + 1


def add_task(
    title: str,
    due_date: str | None = None,
    filepath: Path | None = None,
) -> dict[str, Any]:
    """Create and save a new task."""
    target = filepath or default_storage_path()
    tasks = load_tasks(target)
    normalized_due = validate_due_date(due_date) if due_date else None

    task = {
        "id": next_task_id(tasks),
        "title": title.strip(),
        "status": "todo",
        "due": normalized_due,
    }
    tasks.append(task)
    save_tasks(tasks, target)
    return task


def list_tasks(
    status: str | None = None,
    due_date: str | None = None,
    filepath: Path | None = None,
) -> list[dict[str, Any]]:
    """Return tasks filtered by optional status and/or due date."""
    target = filepath or default_storage_path()
    tasks = load_tasks(target)

    if status is not None:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'. Must be one of {VALID_STATUSES}.")
        tasks = [t for t in tasks if t.get("status") == status]

    if due_date is not None:
        normalized_due = validate_due_date(due_date)
        tasks = [t for t in tasks if t.get("due") == normalized_due]

    return tasks


def complete_task(task_id: int, filepath: Path | None = None) -> dict[str, Any]:
    """Mark a task as done by ID."""
    target = filepath or default_storage_path()
    tasks = load_tasks(target)
    for task in tasks:
        if int(task.get("id", -1)) == task_id:
            task["status"] = "done"
            save_tasks(tasks, target)
            return task
    raise KeyError(f"Task with ID {task_id} not found.")


def delete_task(task_id: int, filepath: Path | None = None) -> dict[str, Any]:
    """Delete a task by ID."""
    target = filepath or default_storage_path()
    tasks = load_tasks(target)
    for idx, task in enumerate(tasks):
        if int(task.get("id", -1)) == task_id:
            removed = tasks.pop(idx)
            save_tasks(tasks, target)
            return removed
    raise KeyError(f"Task with ID {task_id} not found.")


def format_tasks(tasks: list[dict[str, Any]]) -> str:
    """Format a list of tasks for terminal output."""
    if not tasks:
        return "No matching tasks found."
    lines = []
    for t in tasks:
        due_part = f" (due: {t['due']})" if t.get("due") else ""
        lines.append(f"[{t['id']}] [{t['status']}] {t['title']}{due_part}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser and subcommands."""
    parser = argparse.ArgumentParser(
        prog="taskcli",
        description="Command-line task manager with status and due-date filters.",
    )
    parser.add_argument(
        "--data-file",
        type=Path,
        default=None,
        help="Path to JSON task file (defaults to ~/.taskcli_tasks.json or TASKCLI_DATA_FILE).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a new task.")
    add_parser.add_argument("title", help="Task description/title.")
    add_parser.add_argument(
        "--due",
        type=validate_due_date,
        default=None,
        help="Due date in YYYY-MM-DD format.",
    )

    list_parser = subparsers.add_parser("list", help="List tasks with optional filters.")
    list_parser.add_argument(
        "--status",
        choices=VALID_STATUSES,
        default=None,
        help="Filter by task status (todo or done).",
    )
    list_parser.add_argument(
        "--due",
        type=validate_due_date,
        default=None,
        help="Filter by due date in YYYY-MM-DD format.",
    )

    done_parser = subparsers.add_parser("done", help="Mark a task as completed.")
    done_parser.add_argument("id", type=int, help="ID of the task to mark done.")

    delete_parser = subparsers.add_parser("delete", help="Delete a task.")
    delete_parser.add_argument("id", type=int, help="ID of the task to delete.")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    storage = args.data_file or default_storage_path()

    try:
        if args.command == "add":
            created = add_task(args.title, due_date=args.due, filepath=storage)
            due_info = f" (due {created['due']})" if created["due"] else ""
            print(f"Added task [{created['id']}]: {created['title']}{due_info}")
            return 0

        if args.command == "list":
            tasks = list_tasks(status=args.status, due_date=args.due, filepath=storage)
            print(format_tasks(tasks))
            return 0

        if args.command == "done":
            updated = complete_task(args.id, filepath=storage)
            print(f"Marked task [{updated['id']}] as done: {updated['title']}")
            return 0

        if args.command == "delete":
            removed = delete_task(args.id, filepath=storage)
            print(f"Deleted task [{removed['id']}]: {removed['title']}")
            return 0

    except (KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
