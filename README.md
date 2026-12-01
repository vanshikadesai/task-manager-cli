# Task Manager CLI (`taskcli`)

A command-line task manager built with Python's `argparse` subcommands and JSON persistence. Supports adding, listing, completing, and deleting tasks, plus filtering by status (`todo` or `done`) or due date (`YYYY-MM-DD`).

## Installation

1. Clone the repository and enter the project directory:

```bash
git clone [https://github.com/vanshikadesai/task-manager-cli.git](https://github.com/vanshikadesai/task-manager-cli.git)
cd task-manager-cli
```

2. Install in editable mode so the `taskcli` command is available in your environment:

```bash
pip install -e .
```

*(Alternatively, run directly with `python task_manager.py <subcommand>` without installing.)*

## Usage Examples

```bash
# Add tasks (with optional --due YYYY-MM-DD)
taskcli add "Finish capstone README" --due 2026-12-10
taskcli add "Review pull request"

# List all tasks
taskcli list

# Filter by status ("todo" or "done")
taskcli list --status todo

# Filter by due date
taskcli list --due 2026-12-10

# Mark a task as done by ID
taskcli done 1

# Delete a task by ID
taskcli delete 2
```

## Running Tests

Install `pytest` if needed and run the test suite:

```bash
pip install pytest
pytest
```

## Decisions Made

- **Subcommands over a menu loop:** Used `argparse` subparsers (`add`, `list`, `done`, `delete`) so each action runs as a clean one-shot CLI command.
- **JSON storage with safe fallback:** Stored tasks in `~/.taskcli_tasks.json` by default (overrideable via `--data-file` or `TASKCLI_DATA_FILE`), returning an empty list if the file is missing or malformed.
- **Strict date validation:** Enforced `YYYY-MM-DD` on `--due` arguments so date filtering is consistent and predictable.
