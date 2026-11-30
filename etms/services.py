"""Core business logic and orchestration service for the Employee Task Management System."""

from datetime import date, datetime
import logging
from pathlib import Path
from typing import Any, Iterator

from etms.constants import (
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    PERM_MANAGE_EMPLOYEES,
    PERM_MANAGE_TASKS,
    PERM_UPDATE_SELF_TASK,
    PERM_VIEW_REPORTS,
    PERM_VIEW_SELF,
    PRIORITY_RANK,
)
from etms.data_structures import (
    PriorityTaskIterator,
    Queue,
    Stack,
    recursive_binary_search_id,
    recursive_count_tasks,
)
from etms.decorators import log_operation, require_permission
from etms.exceptions import (
    AuthenticationError,
    AuthorizationError,
    InvalidEmployeeIDError,
    InvalidTaskIDError,
    ValidationError,
)
from etms.logger_config import setup_logger
from etms.models import Admin, ContactInfo, Employee, Task, UserAccount
from etms.storage import FileStorageManager
from etms.validators import (
    validate_employee_id,
    validate_non_empty,
    validate_status,
    validate_task_id,
)


class TaskManagementService:
    """Facade coordinating employees, tasks, authentication, tracking, and reports."""

    def __init__(
        self,
        storage: FileStorageManager | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.storage = storage or FileStorageManager()
        self.logger = logger or setup_logger()
        self._employees: dict[str, Employee] = {}
        self._tasks: dict[str, Task] = {}
        self._admins: dict[str, Admin] = {}
        self._metadata: dict[str, int] = {"next_employee_seq": 1001, "next_task_seq": 1001}
        self._activity_stack: Stack[dict[str, Any]] = Stack()
        self._unassigned_queue: Queue[str] = Queue()
        self.current_user: UserAccount | None = None
        self._load_all()

    def _load_all(self) -> None:
        """Load persisted records into memory and rebuild auxiliary structures."""
        self._metadata = self.storage.load_metadata()

        self._admins.clear()
        for raw_admin in self.storage.load_admins():
            admin = Admin.from_dict(raw_admin)
            self._admins[admin.username.lower()] = admin

        if not self._admins:
            default_admin = Admin(
                admin_id="ADM001",
                username=DEFAULT_ADMIN_USERNAME,
                name="System Administrator",
                contact=ContactInfo("admin@technova.local", "+10000000000"),
                password_hash=Admin.hash_password(DEFAULT_ADMIN_PASSWORD),
            )
            self._admins[default_admin.username.lower()] = default_admin
            self._persist_admins()

        self._employees.clear()
        for raw_emp in self.storage.load_employees():
            emp = Employee.from_dict(raw_emp)
            self._employees[emp.employee_id] = emp

        self._tasks.clear()
        self._unassigned_queue = Queue()
        for raw_task in self.storage.load_tasks():
            task = Task.from_dict(raw_task)
            self._tasks[task.task_id] = task
            if task.assigned_to is None and task.status != "Completed":
                self._unassigned_queue.enqueue(task.task_id)

    def _persist_employees(self) -> None:
        self.storage.save_employees(
            [emp.to_dict() for emp in sorted(self._employees.values(), key=lambda e: e.employee_id)]
        )

    def _persist_tasks(self) -> None:
        self.storage.save_tasks(
            [task.to_dict() for task in sorted(self._tasks.values(), key=lambda t: t.task_id)]
        )

    def _persist_admins(self) -> None:
        self.storage.save_admins([adm.to_dict() for adm in self._admins.values()])

    def _persist_metadata(self) -> None:
        self.storage.save_metadata(self._metadata)

    def _record_history(self, action: str, summary: str) -> None:
        actor = self.current_user.username if self.current_user is not None else "system"
        self._activity_stack.push({"action": action, "actor": actor, "summary": summary})
        self.storage.append_audit_entry(actor, f"{action} - {summary}")

    # ------------------------------------------------------------------
    # Authentication & Session Management
    # ------------------------------------------------------------------
    @log_operation("admin_login")
    def login_admin(self, username: str, password: str) -> Admin:
        """Authenticate an administrator and set current_user."""
        cleaned_user = validate_non_empty(username, "Username").lower()
        admin = self._admins.get(cleaned_user)
        if admin is None or not admin.verify_password(password):
            raise AuthenticationError("Invalid admin username or password.")
        self.current_user = admin
        self._record_history("LOGIN", f"Admin '{admin.username}' logged in")
        return admin

    @log_operation("employee_login")
    def login_employee(self, employee_id: str, password: str) -> Employee:
        """Authenticate an employee by employee ID and password."""
        emp_id = validate_employee_id(employee_id)
        employee = self._employees.get(emp_id)
        if employee is None:
            raise InvalidEmployeeIDError(f"Employee '{emp_id}' was not found.")
        if not employee.verify_password(password):
            raise AuthenticationError("Invalid password for employee login.")
        self.current_user = employee
        self._record_history("LOGIN", f"Employee '{employee.employee_id}' logged in")
        return employee

    @log_operation("logout")
    def logout(self) -> None:
        """Clear the active user session."""
        if self.current_user is not None:
            self._record_history("LOGOUT", f"User '{self.current_user.username}' logged out")
            self.current_user = None

    # ------------------------------------------------------------------
    # Employee Management (Admin)
    # ------------------------------------------------------------------
    @require_permission(PERM_MANAGE_EMPLOYEES)
    @log_operation("register_employee")
    def register_employee(
        self,
        name: str,
        email: str,
        phone: str,
        department: str,
        designation: str,
        password: str,
        skills: set[str] | list[str] | None = None,
    ) -> Employee:
        """Register a new employee with an auto-generated unique ID and persist it."""
        cleaned_email = email.strip().lower()
        for existing in self._employees.values():
            if existing.contact.email == cleaned_email:
                raise ValidationError(f"An employee with email '{cleaned_email}' already exists.")

        seq = self._metadata["next_employee_seq"]
        emp_id = Employee.format_next_id(seq)
        while emp_id in self._employees:
            seq += 1
            emp_id = Employee.format_next_id(seq)

        employee = Employee(
            employee_id=emp_id,
            name=name,
            contact=ContactInfo(email=email, phone=phone),
            department=department,
            designation=designation,
            skills=skills,
            password_hash=Employee.hash_password(password),
        )
        self._employees[emp_id] = employee
        self._metadata["next_employee_seq"] = seq + 1
        self._persist_employees()
        self._persist_metadata()
        self._record_history("REGISTER_EMPLOYEE", f"Registered {emp_id} ({employee.name})")
        return employee

    @require_permission(PERM_MANAGE_EMPLOYEES)
    def list_employees(self) -> list[Employee]:
        """Return all employees sorted by employee ID."""
        return sorted(self._employees.values(), key=lambda emp: emp.employee_id)

    @require_permission(PERM_MANAGE_EMPLOYEES)
    def get_employee(self, employee_id: str) -> Employee:
        """Fetch an employee using recursive binary search on sorted employee records."""
        emp_id = validate_employee_id(employee_id)
        sorted_emps = self.list_employees()
        found = recursive_binary_search_id(sorted_emps, emp_id, lambda emp: emp.employee_id)
        if found is None:
            raise InvalidEmployeeIDError(f"Employee '{emp_id}' does not exist.")
        return found

    @require_permission(PERM_MANAGE_EMPLOYEES)
    def search_employees(self, query: str) -> list[Employee]:
        """Search employees by ID or partial case-insensitive name."""
        cleaned = validate_non_empty(query, "Search query").lower()
        return [
            emp
            for emp in self.list_employees()
            if cleaned in emp.employee_id.lower() or cleaned in emp.name.lower()
        ]

    @require_permission(PERM_MANAGE_EMPLOYEES)
    @log_operation("update_employee")
    def update_employee(self, employee_id: str, **updates: Any) -> Employee:
        """Update allowed employee attributes using keyword arguments (**kwargs)."""
        employee = self.get_employee(employee_id)
        allowed_fields = {"name", "email", "phone", "department", "designation", "skills", "password"}
        unknown = set(updates.keys()) - allowed_fields
        if unknown:
            raise ValidationError(f"Unsupported employee update fields: {', '.join(sorted(unknown))}")

        if "name" in updates and updates["name"] is not None:
            employee.name = updates["name"]
        if "email" in updates and updates["email"] is not None:
            new_email = updates["email"].strip().lower()
            for emp_id, existing in self._employees.items():
                if emp_id != employee.employee_id and existing.contact.email == new_email:
                    raise ValidationError(f"Email '{new_email}' is already used by {emp_id}.")
            employee.contact.email = updates["email"]
        if "phone" in updates and updates["phone"] is not None:
            employee.contact.phone = updates["phone"]
        if "department" in updates and updates["department"] is not None:
            employee.department = updates["department"]
        if "designation" in updates and updates["designation"] is not None:
            employee.designation = updates["designation"]
        if "skills" in updates and updates["skills"] is not None:
            for skill in updates["skills"]:
                employee.add_skill(skill)
        if "password" in updates and updates["password"]:
            employee.set_password(updates["password"])

        employee.touch()
        self._persist_employees()
        self._record_history("UPDATE_EMPLOYEE", f"Updated details for {employee.employee_id}")
        return employee

    @require_permission(PERM_MANAGE_EMPLOYEES)
    @log_operation("delete_employee")
    def delete_employee(self, employee_id: str) -> Employee:
        """Delete an employee and unassign any tasks currently assigned to them."""
        employee = self.get_employee(employee_id)
        del self._employees[employee.employee_id]

        for task in self._tasks.values():
            if task.assigned_to == employee.employee_id:
                task.assigned_to = None
                if task.status != "Completed" and task.task_id not in self._unassigned_queue:
                    self._unassigned_queue.enqueue(task.task_id)

        self._persist_employees()
        self._persist_tasks()
        self._record_history("DELETE_EMPLOYEE", f"Deleted {employee.employee_id} ({employee.name})")
        return employee

    # ------------------------------------------------------------------
    # Task Management (Admin & Employee)
    # ------------------------------------------------------------------
    @require_permission(PERM_MANAGE_TASKS)
    @log_operation("create_task")
    def create_task(
        self,
        title: str,
        description: str,
        priority: str = "Medium",
        deadline: str | date = "",
        assigned_to: str | None = None,
        parent_task_id: str | None = None,
    ) -> Task:
        """Create a new task, optionally assigning it immediately, and persist it."""
        resolved_assignee: str | None = None
        if assigned_to is not None and assigned_to.strip():
            resolved_assignee = self.get_employee(assigned_to).employee_id

        resolved_parent: str | None = None
        if parent_task_id is not None and parent_task_id.strip():
            resolved_parent = self.get_task(parent_task_id).task_id

        seq = self._metadata["next_task_seq"]
        task_id = Task.format_next_id(seq)
        while task_id in self._tasks:
            seq += 1
            task_id = Task.format_next_id(seq)

        task = Task(
            task_id=task_id,
            title=title,
            description=description,
            priority=priority,
            deadline=deadline,
            status="Pending",
            assigned_to=resolved_assignee,
            parent_task_id=resolved_parent,
        )
        self._tasks[task_id] = task
        self._metadata["next_task_seq"] = seq + 1

        if task.assigned_to is None:
            self._unassigned_queue.enqueue(task.task_id)

        self._persist_tasks()
        self._persist_metadata()
        self._record_history("CREATE_TASK", f"Created {task_id} '{task.title}'")
        return task

    @require_permission(PERM_VIEW_SELF)
    def get_task(self, task_id: str) -> Task:
        """Fetch a task by ID or raise InvalidTaskIDError."""
        cleaned_id = validate_task_id(task_id)
        task = self._tasks.get(cleaned_id)
        if task is None:
            raise InvalidTaskIDError(f"Task '{cleaned_id}' does not exist.")
        return task

    @require_permission(PERM_MANAGE_TASKS)
    @log_operation("assign_task")
    def assign_task(self, task_id: str, employee_id: str) -> Task:
        """Assign an existing task to a registered employee."""
        task = self.get_task(task_id)
        employee = self.get_employee(employee_id)
        task.assigned_to = employee.employee_id
        self._unassigned_queue.remove_matching(lambda queued_id: queued_id == task.task_id)
        self._persist_tasks()
        self._record_history("ASSIGN_TASK", f"Assigned {task.task_id} to {employee.employee_id}")
        return task

    @require_permission(PERM_MANAGE_TASKS)
    @log_operation("assign_next_queued_task")
    def assign_next_queued_task(self, employee_id: str) -> Task:
        """Dequeue the oldest unassigned task (FIFO) and assign it to an employee."""
        employee = self.get_employee(employee_id)
        while not self._unassigned_queue.is_empty():
            next_task_id = self._unassigned_queue.dequeue()
            task = self._tasks.get(next_task_id)
            if task is not None and task.assigned_to is None:
                task.assigned_to = employee.employee_id
                self._persist_tasks()
                self._record_history(
                    "DEQUEUE_ASSIGN",
                    f"Dequeued {task.task_id} and assigned to {employee.employee_id}",
                )
                return task
        raise ValidationError("No unassigned tasks are waiting in the queue.")

    @require_permission(PERM_MANAGE_TASKS)
    def list_all_tasks(self, sort_by: str = "priority") -> list[Task]:
        """Return all tasks sorted by priority (custom iterator), deadline, or task_id."""
        tasks = list(self._tasks.values())
        if sort_by == "priority":
            return list(PriorityTaskIterator(tasks))
        if sort_by == "deadline":
            return sorted(tasks, key=lambda t: (t.deadline, -PRIORITY_RANK.get(t.priority, 0)))
        return sorted(tasks, key=lambda t: t.task_id)

    @require_permission(PERM_MANAGE_TASKS)
    @log_operation("update_task")
    def update_task(self, task_id: str, **updates: Any) -> Task:
        """Admin update of task attributes (title, description, priority, deadline, status, assigned_to)."""
        task = self.get_task(task_id)
        allowed = {"title", "description", "priority", "deadline", "status", "assigned_to"}
        unknown = set(updates.keys()) - allowed
        if unknown:
            raise ValidationError(f"Unsupported task update fields: {', '.join(sorted(unknown))}")

        if "title" in updates and updates["title"] is not None:
            task.title = updates["title"]
        if "description" in updates and updates["description"] is not None:
            task.description = updates["description"]
        if "priority" in updates and updates["priority"] is not None:
            task.priority = updates["priority"]
        if "deadline" in updates and updates["deadline"] is not None:
            task.deadline = updates["deadline"]
        if "status" in updates and updates["status"] is not None:
            task.status = updates["status"]
        if "assigned_to" in updates:
            assignee = updates["assigned_to"]
            if assignee is None or (isinstance(assignee, str) and not assignee.strip()):
                task.assigned_to = None
                if task.status != "Completed" and task.task_id not in self._unassigned_queue:
                    self._unassigned_queue.enqueue(task.task_id)
            else:
                emp = self.get_employee(assignee)
                task.assigned_to = emp.employee_id
                self._unassigned_queue.remove_matching(lambda qid: qid == task.task_id)

        self._persist_tasks()
        self._record_history("UPDATE_TASK", f"Updated task {task.task_id}")
        return task

    @require_permission(PERM_UPDATE_SELF_TASK)
    @log_operation("update_my_task_status")
    def update_task_status(self, task_id: str, new_status: str) -> Task:
        """Allow an employee (or admin) to update a task's status."""
        task = self.get_task(task_id)
        validated_status = validate_status(new_status)
        if isinstance(self.current_user, Employee) and task.assigned_to != self.current_user.employee_id:
            raise AuthorizationError(
                f"Task '{task.task_id}' is not assigned to employee '{self.current_user.employee_id}'."
            )
        task.status = validated_status
        self._persist_tasks()
        self._record_history("UPDATE_STATUS", f"Task {task.task_id} status -> {validated_status}")
        return task

    # ------------------------------------------------------------------
    # Generators, Tracking, and Reporting
    # ------------------------------------------------------------------
    def iter_employee_tasks(self, employee_id: str) -> Iterator[Task]:
        """Generator yielding tasks assigned to a specific employee ordered by priority."""
        emp_id = validate_employee_id(employee_id)
        for task in PriorityTaskIterator(self._tasks.values()):
            if task.assigned_to == emp_id:
                yield task

    def iter_overdue_tasks(self, reference_date: date | None = None) -> Iterator[Task]:
        """Generator yielding all overdue tasks."""
        for task in self._tasks.values():
            if task.is_overdue(reference_date):
                yield task

    @require_permission(PERM_VIEW_SELF)
    def get_my_tasks(self, status_filter: str | None = None) -> list[Task]:
        """Return tasks assigned to the logged-in employee, optionally filtered by status."""
        if not isinstance(self.current_user, Employee):
            raise AuthorizationError("Only an employee session can query personal assigned tasks.")
        tasks = list(self.iter_employee_tasks(self.current_user.employee_id))
        if status_filter is not None:
            normalized = validate_status(status_filter)
            tasks = list(filter(lambda t: t.status == normalized, tasks))
        return tasks

    @require_permission(PERM_VIEW_REPORTS)
    def get_employee_tasks_map(self) -> dict[str, list[Task]]:
        """Group tasks by assigned employee ID (and 'Unassigned')."""
        grouped: dict[str, list[Task]] = {emp_id: [] for emp_id in sorted(self._employees)}
        grouped["Unassigned"] = []
        for task in PriorityTaskIterator(self._tasks.values()):
            key = task.assigned_to if task.assigned_to in grouped else "Unassigned"
            grouped[key].append(task)
        return grouped

    def calculate_metrics(
        self,
        tasks: list[Task] | None = None,
        reference_date: date | None = None,
    ) -> tuple[int, int, int, int, int, float]:
        """Return a tuple: (total, completed, pending, in_progress, overdue, completion_pct)."""
        task_list = list(self._tasks.values()) if tasks is None else tasks
        total = len(task_list)
        completed = recursive_count_tasks(task_list, lambda t: t.status == "Completed")
        pending = recursive_count_tasks(task_list, lambda t: t.status == "Pending")
        in_progress = recursive_count_tasks(task_list, lambda t: t.status == "In Progress")
        overdue = recursive_count_tasks(task_list, lambda t: t.is_overdue(reference_date))
        completion_pct = round((completed / total) * 100, 2) if total > 0 else 0.0
        return (total, completed, pending, in_progress, overdue, completion_pct)

    @require_permission(PERM_VIEW_REPORTS)
    def generate_employee_wise_report(
        self,
        *include_sections: str,
        reference_date: date | None = None,
        export_to_file: bool = False,
    ) -> dict[str, Any]:
        """Build a nested dictionary report with overall & employee-wise task analytics."""
        sections = set(include_sections) if include_sections else {"summary", "employees", "overdue"}
        all_tasks = list(self._tasks.values())
        overall_tuple = self.calculate_metrics(all_tasks, reference_date=reference_date)
        departments: set[str] = {emp.department for emp in self._employees.values()}

        report: dict[str, Any] = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "departments": sorted(departments),
            "unassigned_queue_count": len(self._unassigned_queue),
            "recent_actions_count": len(self._activity_stack),
        }

        if "summary" in sections:
            report["overall"] = {
                "total": overall_tuple[0],
                "completed": overall_tuple[1],
                "pending": overall_tuple[2],
                "in_progress": overall_tuple[3],
                "overdue": overall_tuple[4],
                "completion_percentage": overall_tuple[5],
            }

        if "employees" in sections:
            employee_reports: dict[str, dict[str, Any]] = {}
            for emp in self.list_employees():
                emp_tasks = list(self.iter_employee_tasks(emp.employee_id))
                metrics = self.calculate_metrics(emp_tasks, reference_date=reference_date)
                employee_reports[emp.employee_id] = {
                    "profile": {
                        "name": emp.name,
                        "department": emp.department,
                        "designation": emp.designation,
                    },
                    "counts": {
                        "total": metrics[0],
                        "completed": metrics[1],
                        "pending": metrics[2],
                        "in_progress": metrics[3],
                        "overdue": metrics[4],
                        "completion_percentage": metrics[5],
                    },
                    "tasks": [t.to_dict() for t in emp_tasks],
                }
            report["employees"] = employee_reports

        if "overdue" in sections:
            overdue_tasks = sorted(
                self.iter_overdue_tasks(reference_date=reference_date),
                key=lambda t: t.deadline,
            )
            report["overdue_tasks"] = [t.to_dict() for t in overdue_tasks]

        if export_to_file:
            report_text = self.format_report_text(report)
            filename = f"task_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            report_path = self.storage.write_report_file(filename, report_text)
            report["exported_file"] = str(report_path)
            self._record_history("GENERATE_REPORT", f"Exported report to {Path(report_path).name}")

        return report

    @staticmethod
    def format_report_text(report: dict[str, Any]) -> str:
        """Render the nested dictionary report as a clean plain-text report."""
        lines: list[str] = [
            "=" * 72,
            "EMPLOYEE TASK MANAGEMENT SYSTEM - REPORT",
            f"Generated At: {report.get('generated_at', '')}",
            f"Departments : {', '.join(report.get('departments', [])) or 'None'}",
            "=" * 72,
        ]
        overall = report.get("overall")
        if overall:
            lines.extend(
                [
                    "OVERALL TASK METRICS:",
                    f"  Total Tasks   : {overall['total']}",
                    f"  Completed     : {overall['completed']}",
                    f"  In Progress   : {overall['in_progress']}",
                    f"  Pending       : {overall['pending']}",
                    f"  Overdue       : {overall['overdue']}",
                    f"  Completion %  : {overall['completion_percentage']}%",
                    "-" * 72,
                ]
            )
        employees = report.get("employees", {})
        lines.append("EMPLOYEE-WISE TASK REPORT:")
        if not employees:
            lines.append("  No registered employees.")
        for emp_id, details in employees.items():
            prof = details["profile"]
            cnt = details["counts"]
            lines.append(
                f"  {emp_id} | {prof['name']} ({prof['designation']}, {prof['department']})"
            )
            lines.append(
                f"    Total: {cnt['total']} | Completed: {cnt['completed']} | "
                f"In Progress: {cnt['in_progress']} | Pending: {cnt['pending']} | "
                f"Overdue: {cnt['overdue']} | Completion: {cnt['completion_percentage']}%"
            )
            for task_info in details["tasks"]:
                lines.append(
                    f"      - [{task_info['task_id']}] {task_info['title']} "
                    f"({task_info['priority']}, {task_info['status']}, Due: {task_info['deadline']})"
                )
        overdue_list = report.get("overdue_tasks", [])
        lines.extend(["-" * 72, f"OVERDUE TASKS ({len(overdue_list)}):"])
        if not overdue_list:
            lines.append("  None")
        for t in overdue_list:
            lines.append(
                f"  - [{t['task_id']}] {t['title']} | Assignee: {t['assigned_to'] or 'Unassigned'} | Due: {t['deadline']}"
            )
        lines.append("=" * 72)
        return "\n".join(lines)

    def get_recent_activity(self, limit: int = 10) -> list[dict[str, Any]]:
        """Return up to `limit` most recent operations from the LIFO activity stack."""
        items: list[dict[str, Any]] = []
        for idx, entry in enumerate(self._activity_stack):
            if idx >= limit:
                break
            items.append(entry)
        return items

    def get_unassigned_queue_ids(self) -> list[str]:
        """Return queued unassigned task IDs in FIFO order."""
        return self._unassigned_queue.to_list()
