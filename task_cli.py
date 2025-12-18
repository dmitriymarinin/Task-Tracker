import json
import os
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional


TASKS_FILE = "tasks.json"


def now_iso() -> str:
    """Вернуть текущее время в ISO-формате."""
    return datetime.now().isoformat(timespec="seconds")


def load_tasks() -> List[Dict[str, Any]]:
    """Загрузить задачи из JSON-файла.

    Если файл отсутствует или пустой/повреждён, вернуть пустой список.
    """
    if not os.path.exists(TASKS_FILE):
        return []

    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            if not content:
                return []
            data = json.loads(content)
            # гарантируем список
            if isinstance(data, list):
                return data
            return []
    except (OSError, json.JSONDecodeError):
        # повреждённый файл не должен ломать CLI
        return []


def save_tasks(tasks: List[Dict[str, Any]]) -> None:
    """Сохранить список задач в JSON-файл."""
    try:
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(tasks, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        print(f"Ошибка записи файла задач: {exc}", file=sys.stderr)
        sys.exit(1)


def get_next_id(tasks: List[Dict[str, Any]]) -> int:
    """Получить следующий свободный ID задачи."""
    if not tasks:
        return 1
    max_id = max((t.get("id", 0) for t in tasks), default=0)
    return max_id + 1


def find_task(tasks: List[Dict[str, Any]], task_id: int) -> Optional[Dict[str, Any]]:
    """Найти задачу по ID."""
    for task in tasks:
        if task.get("id") == task_id:
            return task
    return None


def cmd_add(args: List[str]) -> None:
    if not args:
        print("Ошибка: не указано описание задачи.")
        print("Использование: task-cli add \"Описание задачи\"")
        sys.exit(1)

    description = " ".join(args).strip()
    if not description:
        print("Ошибка: пустое описание задачи.")
        sys.exit(1)

    tasks = load_tasks()
    task_id = get_next_id(tasks)
    timestamp = now_iso()

    new_task: Dict[str, Any] = {
        "id": task_id,
        "description": description,
        "status": "todo",  # todo, in-progress, done
        "createdAt": timestamp,
        "updatedAt": timestamp,
    }
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Задача успешно добавлена (ID: {task_id})")


def cmd_update(args: List[str]) -> None:
    if len(args) < 2:
        print("Ошибка: нужно указать ID и новое описание.")
        print("Использование: task-cli update <id> \"Новое описание\"")
        sys.exit(1)

    try:
        task_id = int(args[0])
    except ValueError:
        print("Ошибка: ID задачи должен быть целым числом.")
        sys.exit(1)

    new_description = " ".join(args[1:]).strip()
    if not new_description:
        print("Ошибка: пустое описание задачи.")
        sys.exit(1)

    tasks = load_tasks()
    task = find_task(tasks, task_id)
    if not task:
        print(f"Ошибка: задача с ID {task_id} не найдена.")
        sys.exit(1)

    task["description"] = new_description
    task["updatedAt"] = now_iso()
    save_tasks(tasks)
    print(f"Задача {task_id} успешно обновлена.")


def cmd_delete(args: List[str]) -> None:
    if len(args) != 1:
        print("Ошибка: нужно указать ID задачи для удаления.")
        print("Использование: task-cli delete <id>")
        sys.exit(1)

    try:
        task_id = int(args[0])
    except ValueError:
        print("Ошибка: ID задачи должен быть целым числом.")
        sys.exit(1)

    tasks = load_tasks()
    before_count = len(tasks)
    tasks = [t for t in tasks if t.get("id") != task_id]

    if len(tasks) == before_count:
        print(f"Ошибка: задача с ID {task_id} не найдена.")
        sys.exit(1)

    save_tasks(tasks)
    print(f"Задача {task_id} успешно удалена.")


def _change_status(task_id_str: str, new_status: str, status_label: str) -> None:
    try:
        task_id = int(task_id_str)
    except ValueError:
        print("Ошибка: ID задачи должен быть целым числом.")
        sys.exit(1)

    tasks = load_tasks()
    task = find_task(tasks, task_id)
    if not task:
        print(f"Ошибка: задача с ID {task_id} не найдена.")
        sys.exit(1)

    task["status"] = new_status
    task["updatedAt"] = now_iso()
    save_tasks(tasks)
    print(f"Задача {task_id} помечена как {status_label}.")


def cmd_mark_in_progress(args: List[str]) -> None:
    if len(args) != 1:
        print("Ошибка: нужно указать ID задачи.")
        print("Использование: task-cli mark-in-progress <id>")
        sys.exit(1)
    _change_status(args[0], "in-progress", "в работе")


def cmd_mark_done(args: List[str]) -> None:
    if len(args) != 1:
        print("Ошибка: нужно указать ID задачи.")
        print("Использование: task-cli mark-done <id>")
        sys.exit(1)
    _change_status(args[0], "done", "выполнена")


def format_task(task: Dict[str, Any]) -> str:
    """Вернуть строковое представление задачи для вывода в консоль."""
    return (
        f"[{task.get('id')}] "
        f"({task.get('status')}) "
        f"{task.get('description')} "
        f"(создано: {task.get('createdAt')}, обновлено: {task.get('updatedAt')})"
    )


def cmd_list(args: List[str]) -> None:
    status_filter: Optional[str] = None
    if args:
        allowed = {"todo", "in-progress", "done"}
        if args[0] not in allowed:
            print("Ошибка: неизвестный фильтр статуса.")
            print("Допустимые значения: todo, in-progress, done")
            sys.exit(1)
        status_filter = args[0]

    tasks = load_tasks()
    if status_filter:
        tasks = [t for t in tasks if t.get("status") == status_filter]

    if not tasks:
        if status_filter:
            print(f"Нет задач со статусом '{status_filter}'.")
        else:
            print("Список задач пуст.")
        return

    for task in tasks:
        print(format_task(task))


def print_usage() -> None:
    print("Task Tracker CLI")
    print()
    print("Использование:")
    print("  python task_cli.py add \"Описание задачи\"")
    print("  python task_cli.py update <id> \"Новое описание\"")
    print("  python task_cli.py delete <id>")
    print("  python task_cli.py mark-in-progress <id>")
    print("  python task_cli.py mark-done <id>")
    print("  python task_cli.py list [todo|in-progress|done]")
    print()
    print("Примеры:")
    print("  python task_cli.py add \"Купить продукты\"")
    print("  python task_cli.py update 1 \"Купить продукты и приготовить ужин\"")
    print("  python task_cli.py list done")


def main(argv: List[str]) -> None:
    if not argv:
        print_usage()
        sys.exit(0)

    command, *args = argv

    if command == "add":
        cmd_add(args)
    elif command == "update":
        cmd_update(args)
    elif command == "delete":
        cmd_delete(args)
    elif command == "mark-in-progress":
        cmd_mark_in_progress(args)
    elif command == "mark-done":
        cmd_mark_done(args)
    elif command == "list":
        cmd_list(args)
    elif command in ("-h", "--help"):
        print_usage()
    else:
        print(f"Неизвестная команда: {command}")
        print_usage()
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])


