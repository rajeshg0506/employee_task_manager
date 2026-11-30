# Employee Task Management System (ETMS)

A modular, menu-driven **Employee Task Management System** built strictly with **Core Python** (standard library only).

## Project Structure

```text
employee_task_manager/
├── main.py                       # Application entry point
├── .gitignore                    # Excludes __pycache__, data/, logs/, and reports/
└── etms/
    ├── __init__.py
    ├── constants.py              # Immutable tuples, bitwise permission flags, regex patterns
    ├── exceptions.py             # Custom exception hierarchy
    ├── logger_config.py          # File logging setup (logs/app.log)
    ├── validators.py             # Regex & domain input validation
    ├── data_structures.py        # Stack, Queue, PriorityTaskIterator, recursive helpers
    ├── decorators.py             # @log_operation and @require_permission decorators
    ├── models.py                 # OOP hierarchy (ABC, mixins, MRO, encapsulation, composition)
    ├── storage.py                # Persistent JSON, append-only audit log, and text report files
    ├── services.py               # Business logic, task tracking, analytics, and generators
    └── cli.py                    # Main Menu, Admin Menu, and Employee Menu
```

## Running the Application

```powershell
python main.py
```

### Default Administrator Credentials

- **Username:** `admin`
- **Password:** `Admin@123`

## Features

- **Employee Management:** Register employees with auto-generated unique IDs (`EMP1001`, ...), view all employees, search by ID or name, update details, and delete employee records (unassigning and re-queuing incomplete tasks).
- **Task Management:** Create tasks with priorities (`Low`, `Medium`, `High`) and deadlines (`YYYY-MM-DD`), assign directly or from the unassigned FIFO queue, update task details/statuses (`Pending`, `In Progress`, `Completed`), view all tasks, and inspect employee-wise assignments.
- **Task Tracking & Reports:** Track total, completed, pending, in-progress, and overdue tasks, calculate completion percentages, generate employee-wise nested dictionary reports, and export formatted `.txt` reports to `reports/`.
- **User Management:** Role-based Admin and Employee authentication with SHA-256 password hashing and bitwise permission flags.
- **Persistence:** Employee, task, admin, and sequence records are persisted in `data/*.json`, audit events are appended to `data/audit_log.txt`, and application logs are written to `logs/app.log`.

## Core Python Concepts Demonstrated

- **Data Structures:** `list`, `tuple`, `set`, `dict`, nested `dict`, `Stack` (LIFO), and `Queue` (FIFO).
- **Operators:** Arithmetic, comparison, logical, assignment, membership, identity, and bitwise (`&`, `|`, `^`, `~`, `<<`).
- **Functions:** Positional, keyword, and default arguments, `*args` and `**kwargs`, `lambda` expressions, and recursive functions (`recursive_count_tasks`, `recursive_binary_search_id`, `recursive_dependency_depth`).
- **OOP:** Abstraction (`BaseEntity` with `ABC` / `@abstractmethod`), composition (`ContactInfo` in `Person`), multilevel & hierarchical inheritance (`BaseEntity -> Person -> UserAccount -> Admin / Employee`), cooperative MRO (`AuthenticatableMixin`, `AuditableMixin`, `super()`), encapsulation (`__password_hash`, `@property`), `@classmethod`, `@staticmethod`, and polymorphism.
- **File Handling & Exception Handling:** Create/read/write/append file operations using `try`/`except`/`else`/`finally`, multiple exception handlers, and custom exceptions raised via `raise`.
- **Additional Concepts:** Decorators (`@log_operation`, `@require_permission`), generators (`iter_employee_tasks`, `iter_overdue_tasks`, `iter_audit_entries`), custom iterator (`PriorityTaskIterator`), regular expressions (`re`), and `logging`.
