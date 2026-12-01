
"""Tests for task_manager CLI and storage functions."""

from pathlib import Path
import pytest

import task_manager


def test_add_and_filter_by_status_and_due_date(tmp_path: Path) -> None:
    data_file = tmp_path / "tasks.json"

    t1 = task_manager.add_task("Submit capstone", due_date="2026-12-15", filepath=data_file)
    t2 = task_manager.add_task("Buy groceries", due_date="2026-12-20", filepath=data_file)
    task_manager.complete_task(t1["id"], filepath=data_file)

    done_tasks = task_manager.list_tasks(status="done", filepath=data_file)
    assert len(done_tasks) == 1
    assert done_tasks[0]["id"] == t1["id"]

    due_tasks = task_manager.list_tasks(due_date="2026-12-20", filepath=data_file)
    assert len(due_tasks) == 1
    assert due_tasks[0]["title"] == "Buy groceries"
    assert t2["status"] == "todo"


def test_complete_and_delete_task_cli(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data_file = tmp_path / "tasks.json"

    exit_add = task_manager.main(["--data-file", str(data_file), "add", "Write README"])
    assert exit_add == 0
    capsys.readouterr()

    exit_done = task_manager.main(["--data-file", str(data_file), "done", "1"])
    assert exit_done == 0
    out_done = capsys.readouterr().out
    assert "done" in out_done

    exit_list = task_manager.main(["--data-file", str(data_file), "list", "--status", "done"])
    assert exit_list == 0
    out_list = capsys.readouterr().out
    assert "Write README" in out_list

    exit_delete = task_manager.main(["--data-file", str(data_file), "delete", "1"])
    assert exit_delete == 0
    remaining = task_manager.list_tasks(filepath=data_file)
    assert remaining == []


def test_missing_or_corrupt_file_starts_empty(tmp_path: Path) -> None:
    missing_file = tmp_path / "does_not_exist.json"
    assert task_manager.load_tasks(missing_file) == []

    broken_file = tmp_path / "broken.json"
    broken_file.write_text("{not valid json", encoding="utf-8")
    assert task_manager.load_tasks(broken_file) == []

    with pytest.raises(KeyError):
        task_manager.complete_task(99, filepath=missing_file)
