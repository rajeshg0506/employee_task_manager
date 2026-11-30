"""Interactive menu-driven CLI for the Employee Task Management System."""

from typing import Callable

from etms.constants import (
    COMPANY_NAME,
    DEFAULT_ADMIN_USERNAME,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from etms.exceptions import TaskManagerError
from etms.models import Employee
from etms.services import TaskManagementService


class TaskManagerCLI:
    """Menu-driven console application wrapping TaskManagementService."""

    def __init__(
        self,
        service: TaskManagementService | None = None,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.service = service or TaskManagementService()
        self._input = input_fn
        self._output = output_fn

    def _prompt(self, label: str, default: str | None = None) -> str:
        suffix = f" [{default}]" if default is not None else ""
        value = self._input(f"{label}{suffix}: ").strip()
        if not value and default is not None:
            return default
        return value

    def _print_header(self, title: str) -> None:
        self._output("")
        self._output("=" * 64)
        self._output(f"  {title}")
        self._output("=" * 64)

    def _print_table(self, headers: tuple[str, ...], *rows: tuple[str, ...], padding: int = 2) -> None:
        """Render an aligned text table using positional *rows and keyword padding."""
        if not rows:
            self._output("  (No records found)")
            return
        widths = [len(h) for h in headers]
        for row in rows:
            for idx, cell in enumerate(row):
                if idx < len(widths):
                    widths[idx] = max(widths[idx], len(str(cell)))
        sep = " " * padding
        header_line = sep.join(str(headers[i]).ljust(widths[i]) for i in range(len(headers)))
        self._output(header_line)
        self._output("-" * len(header_line))
        for row in rows:
            self._output(sep.join(str(row[i]).ljust(widths[i]) for i in range(len(headers))))

    # ------------------------------------------------------------------
    # Main Loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        """Run the main application menu until the user exits."""
        self._output(f"\nWelcome to {COMPANY_NAME} - Employee Task Management System")
        while True:
            self._print_header("MAIN MENU")
            self._output("1. Admin Login")
            self._output("2. Employee Login")
            self._output("3. Exit")
            try:
                choice = self._prompt("Select an option (1-3)")
            except (EOFError, KeyboardInterrupt):
                self._output("\nExiting Employee Task Management System. Goodbye!")
                break

            if choice == "1":
                self._handle_admin_login()
            elif choice == "2":
                self._handle_employee_login()
            elif choice == "3":
                self._output("Thank you for using ETMS. Goodbye!")
                break
            else:
                self._output("Invalid choice. Please enter 1, 2, or 3.")

    def _handle_admin_login(self) -> None:
        self._print_header("ADMIN LOGIN")
        username = self._prompt("Username", DEFAULT_ADMIN_USERNAME)
        password = self._prompt("Password")
        try:
            admin = self.service.login_admin(username, password)
            self._output(f"Welcome, {admin.name}!")
            self._admin_menu()
        except TaskManagerError as exc:
            self._output(f"Login failed: {exc}")

    def _handle_employee_login(self) -> None:
        self._print_header("EMPLOYEE LOGIN")
        emp_id = self._prompt("Employee ID (e.g. EMP1001)")
        password = self._prompt("Password")
        try:
            emp = self.service.login_employee(emp_id, password)
            self._output(f"Welcome, {emp.name} ({emp.employee_id})!")
            self._employee_menu()
        except TaskManagerError as exc:
            self._output(f"Login failed: {exc}")

    # ------------------------------------------------------------------
    # Admin Menu (Exact 8 items from specification)
    # ------------------------------------------------------------------
    def _admin_menu(self) -> None:
        while self.service.current_user is not None:
            self._print_header("ADMIN MENU")
            self._output("1. Register Employee")
            self._output("2. View Employees")
            self._output("3. Create Task")
            self._output("4. Assign Task")
            self._output("5. View All Tasks")
            self._output("6. Update Task")
            self._output("7. Generate Reports")
            self._output("8. Logout")
            choice = self._prompt("Select an option (1-8)")

            try:
                if choice == "1":
                    self._admin_register_employee()
                elif choice == "2":
                    self._admin_view_employees()
                elif choice == "3":
                    self._admin_create_task()
                elif choice == "4":
                    self._admin_assign_task()
                elif choice == "5":
                    self._admin_view_tasks()
                elif choice == "6":
                    self._admin_update_task()
                elif choice == "7":
                    self._admin_generate_reports()
                elif choice == "8":
                    self.service.logout()
                    self._output("Logged out successfully.")
                    break
                else:
                    self._output("Invalid choice. Please enter a number from 1 to 8.")
            except TaskManagerError as exc:
                self._output(f"Error: {exc}")

    def _admin_register_employee(self) -> None:
        self._print_header("REGISTER EMPLOYEE")
        name = self._prompt("Full Name")
        email = self._prompt("Email")
        phone = self._prompt("Phone (10-15 digits)")
        department = self._prompt("Department")
        designation = self._prompt("Designation")
        skills_raw = self._prompt("Skills (comma-separated, optional)", "")
        password = self._prompt("Initial Login Password")
        skills = {s.strip() for s in skills_raw.split(",") if s.strip()} if skills_raw else set()

        employee = self.service.register_employee(
            name=name,
            email=email,
            phone=phone,
            department=department,
            designation=designation,
            password=password,
            skills=skills,
        )
        self._output(f"Employee registered successfully! Assigned ID: {employee.employee_id}")

    def _display_employee_rows(self, employees: list[Employee]) -> None:
        rows = [
            (
                emp.employee_id,
                emp.name,
                emp.department,
                emp.designation,
                emp.contact.email,
                emp.contact.phone,
            )
            for emp in employees
        ]
        self._print_table(("ID", "Name", "Department", "Designation", "Email", "Phone"), *rows)

    def _admin_view_employees(self) -> None:
        while True:
            self._print_header("VIEW & MANAGE EMPLOYEES")
            employees = self.service.list_employees()
            self._display_employee_rows(employees)
            self._output("\nActions: [S]earch by ID/Name | [U]pdate Employee | [D]elete Employee | [B]ack")
            action = self._prompt("Choose action", "B").upper()

            if action == "B":
                break
            if action == "S":
                query = self._prompt("Enter Employee ID or Name")
                matches = self.service.search_employees(query)
                self._output(f"\nSearch results for '{query}':")
                self._display_employee_rows(matches)
            elif action == "U":
                emp_id = self._prompt("Enter Employee ID to update")
                self._output("Leave a field blank to keep the current value.")
                updates: dict[str, object] = {}
                name = self._prompt("New Name", "")
                email = self._prompt("New Email", "")
                phone = self._prompt("New Phone", "")
                department = self._prompt("New Department", "")
                designation = self._prompt("New Designation", "")
                skills_raw = self._prompt("Add Skills (comma-separated)", "")
                if name:
                    updates["name"] = name
                if email:
                    updates["email"] = email
                if phone:
                    updates["phone"] = phone
                if department:
                    updates["department"] = department
                if designation:
                    updates["designation"] = designation
                if skills_raw:
                    updates["skills"] = {s.strip() for s in skills_raw.split(",") if s.strip()}
                if updates:
                    updated = self.service.update_employee(emp_id, **updates)
                    self._output(f"Updated: {updated.display_summary()}")
                else:
                    self._output("No changes provided.")
            elif action == "D":
                emp_id = self._prompt("Enter Employee ID to delete")
                confirm = self._prompt(f"Confirm deletion of {emp_id}? (yes/no)", "no").lower()
                if confirm == "yes":
                    deleted = self.service.delete_employee(emp_id)
                    self._output(f"Deleted employee {deleted.employee_id} ({deleted.name}).")
                else:
                    self._output("Deletion cancelled.")
            else:
                self._output("Invalid action. Choose S, U, D, or B.")

    def _admin_create_task(self) -> None:
        self._print_header("CREATE TASK")
        title = self._prompt("Task Title")
        description = self._prompt("Description")
        priority = self._prompt(f"Priority ({'/'.join(VALID_PRIORITIES)})", "Medium")
        deadline = self._prompt("Deadline (YYYY-MM-DD)")
        assigned_to = self._prompt("Assign to Employee ID (optional)", "")
        task = self.service.create_task(
            title=title,
            description=description,
            priority=priority,
            deadline=deadline,
            assigned_to=assigned_to or None,
        )
        self._output(f"Task created: {task.display_summary()}")

    def _admin_assign_task(self) -> None:
        self._print_header("ASSIGN TASK")
        queued = self.service.get_unassigned_queue_ids()
        if queued:
            self._output(f"Unassigned FIFO Queue: {', '.join(queued)}")
        self._output("1. Assign specific Task ID to Employee")
        self._output("2. Assign next task from Unassigned Queue (FIFO)")
        mode = self._prompt("Choose mode (1-2)", "1")

        if mode == "2":
            emp_id = self._prompt("Employee ID")
            task = self.service.assign_next_queued_task(emp_id)
            self._output(f"Assigned queued task {task.task_id} to {emp_id}.")
        else:
            task_id = self._prompt("Task ID (e.g. TSK1001)")
            emp_id = self._prompt("Employee ID (e.g. EMP1001)")
            task = self.service.assign_task(task_id, emp_id)
            self._output(f"Assigned {task.task_id} to {task.assigned_to}.")

    def _admin_view_tasks(self) -> None:
        self._print_header("VIEW ALL TASKS")
        self._output("1. View All Tasks (sorted by Priority)")
        self._output("2. View All Tasks (sorted by Deadline)")
        self._output("3. View Employee-wise Assigned Tasks")
        mode = self._prompt("Select view (1-3)", "1")

        if mode == "3":
            grouped = self.service.get_employee_tasks_map()
            for emp_id, tasks in grouped.items():
                self._output(f"\n--- {emp_id} ({len(tasks)} tasks) ---")
                if not tasks:
                    self._output("  No assigned tasks.")
                for task in tasks:
                    self._output(f"  {task.display_summary()}")
            return

        sort_by = "deadline" if mode == "2" else "priority"
        tasks = self.service.list_all_tasks(sort_by=sort_by)
        rows = [
            (
                t.task_id,
                t.title[:28],
                t.priority,
                t.status,
                t.deadline.isoformat(),
                t.assigned_to or "Unassigned",
                "YES" if t.is_overdue() else "NO",
            )
            for t in tasks
        ]
        self._print_table(
            ("Task ID", "Title", "Priority", "Status", "Deadline", "Assignee", "Overdue"),
            *rows,
        )

    def _admin_update_task(self) -> None:
        self._print_header("UPDATE TASK")
        task_id = self._prompt("Task ID (e.g. TSK1001)")
        self._output("Leave blank to keep current value.")
        updates: dict[str, object] = {}
        title = self._prompt("New Title", "")
        description = self._prompt("New Description", "")
        priority = self._prompt(f"New Priority ({'/'.join(VALID_PRIORITIES)})", "")
        deadline = self._prompt("New Deadline (YYYY-MM-DD)", "")
        status = self._prompt(f"New Status ({'/'.join(VALID_STATUSES)})", "")
        assigned_to = self._prompt("New Assignee Employee ID", "")

        if title:
            updates["title"] = title
        if description:
            updates["description"] = description
        if priority:
            updates["priority"] = priority
        if deadline:
            updates["deadline"] = deadline
        if status:
            updates["status"] = status
        if assigned_to:
            updates["assigned_to"] = assigned_to

        if not updates:
            self._output("No task updates provided.")
            return
        updated = self.service.update_task(task_id, **updates)
        self._output(f"Updated: {updated.display_summary()}")

    def _admin_generate_reports(self) -> None:
        self._print_header("TASK REPORTS & ANALYTICS")
        report = self.service.generate_employee_wise_report(export_to_file=True)
        self._output(self.service.format_report_text(report))
        if "exported_file" in report:
            self._output(f"\nReport saved to: {report['exported_file']}")

    # ------------------------------------------------------------------
    # Employee Menu (Exact 5 items from specification)
    # ------------------------------------------------------------------
    def _employee_menu(self) -> None:
        while self.service.current_user is not None:
            self._print_header("EMPLOYEE MENU")
            self._output("1. View My Profile")
            self._output("2. View Assigned Tasks")
            self._output("3. Update Task Status")
            self._output("4. View Completed Tasks")
            self._output("5. Logout")
            choice = self._prompt("Select an option (1-5)")

            try:
                if choice == "1":
                    self._employee_view_profile()
                elif choice == "2":
                    self._employee_view_tasks(status_filter=None)
                elif choice == "3":
                    self._employee_update_task_status()
                elif choice == "4":
                    self._employee_view_tasks(status_filter="Completed")
                elif choice == "5":
                    self.service.logout()
                    self._output("Logged out successfully.")
                    break
                else:
                    self._output("Invalid choice. Please enter a number from 1 to 5.")
            except TaskManagerError as exc:
                self._output(f"Error: {exc}")

    def _employee_view_profile(self) -> None:
        user = self.service.current_user
        if not isinstance(user, Employee):
            return
        self._print_header("MY PROFILE")
        self._output(f"Employee ID : {user.employee_id}")
        self._output(f"Name        : {user.name}")
        self._output(f"Department  : {user.department}")
        self._output(f"Designation : {user.designation}")
        self._output(f"Email       : {user.contact.email}")
        self._output(f"Phone       : {user.contact.phone}")
        self._output(f"Skills      : {', '.join(sorted(user.skills)) or 'None'}")

    def _employee_view_tasks(self, status_filter: str | None) -> None:
        heading = "COMPLETED TASKS" if status_filter == "Completed" else "MY ASSIGNED TASKS"
        self._print_header(heading)
        tasks = self.service.get_my_tasks(status_filter=status_filter)
        rows = [
            (
                t.task_id,
                t.title[:30],
                t.priority,
                t.status,
                t.deadline.isoformat(),
                "YES" if t.is_overdue() else "NO",
            )
            for t in tasks
        ]
        self._print_table(("Task ID", "Title", "Priority", "Status", "Deadline", "Overdue"), *rows)

    def _employee_update_task_status(self) -> None:
        self._print_header("UPDATE MY TASK STATUS")
        task_id = self._prompt("Task ID (e.g. TSK1001)")
        new_status = self._prompt(f"New Status ({'/'.join(VALID_STATUSES)})")
        updated = self.service.update_task_status(task_id, new_status)
        self._output(f"Updated: {updated.display_summary()}")
