"""Domain models demonstrating abstraction, inheritance, MRO, encapsulation, and composition."""

from abc import ABC, abstractmethod
from datetime import date, datetime
import hashlib
from typing import Any

from etms.constants import COMPANY_NAME, PERM_NONE, ROLE_PERMISSIONS
from etms.exceptions import ValidationError
from etms.validators import (
    validate_date,
    validate_email,
    validate_employee_id,
    validate_name,
    validate_non_empty,
    validate_phone,
    validate_priority,
    validate_status,
    validate_task_id,
)


class BaseEntity(ABC):
    """Abstract base class for persistent domain entities."""

    company_name: str = COMPANY_NAME  # Class variable shared across entities

    def __init__(self, created_at: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    @abstractmethod
    def to_dict(self) -> dict[str, Any]:
        """Serialize the entity to a JSON-compatible dictionary."""

    @classmethod
    @abstractmethod
    def from_dict(cls, data: dict[str, Any]) -> "BaseEntity":
        """Reconstruct an entity from a serialized dictionary."""

    @abstractmethod
    def display_summary(self) -> str:
        """Return a concise single-line human-readable summary."""


class AuthenticatableMixin:
    """Mixin adding encapsulated password hashing and bitwise permission flags."""

    def __init__(
        self,
        password_hash: str = "",
        permissions: int = PERM_NONE,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.__password_hash = password_hash  # Private attribute (name mangled)
        self._permissions = permissions

    @staticmethod
    def hash_password(raw_password: str) -> str:
        """Return a SHA-256 hex digest for a non-empty password."""
        cleaned = validate_non_empty(raw_password, "Password")
        return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()

    def set_password(self, raw_password: str) -> None:
        """Validate and store the hashed password."""
        self.__password_hash = self.hash_password(raw_password)

    def verify_password(self, raw_password: str) -> bool:
        """Check whether a raw password matches the stored hash."""
        if not raw_password or not self.__password_hash:
            return False
        return self.hash_password(raw_password) == self.__password_hash

    @property
    def password_hash(self) -> str:
        """Read-only accessor for the stored password hash."""
        return self.__password_hash

    @property
    def permissions(self) -> int:
        """Return the user's bitwise permission mask."""
        return self._permissions

    def has_permission(self, flag: int) -> bool:
        """Check whether all bits in `flag` are enabled on this account."""
        return (self._permissions & flag) == flag

    def grant_permission(self, flag: int) -> None:
        """Enable permission bits using bitwise OR assignment."""
        self._permissions |= flag

    def revoke_permission(self, flag: int) -> None:
        """Disable permission bits using bitwise AND with inverted mask."""
        self._permissions &= ~flag

    def toggle_permission(self, flag: int) -> None:
        """Flip permission bits using bitwise XOR assignment."""
        self._permissions ^= flag


class AuditableMixin:
    """Mixin tracking entity modification timestamps and change notes."""

    def __init__(self, updated_at: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.updated_at = updated_at or datetime.now().isoformat(timespec="seconds")

    def touch(self) -> None:
        """Update the modification timestamp."""
        self.updated_at = datetime.now().isoformat(timespec="seconds")


class ContactInfo:
    """Value object composed inside Person for contact details."""

    def __init__(self, email: str, phone: str) -> None:
        self._email = validate_email(email)
        self._phone = validate_phone(phone)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._email = validate_email(value)

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = validate_phone(value)

    def to_dict(self) -> dict[str, str]:
        return {"email": self._email, "phone": self._phone}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ContactInfo":
        return cls(email=data["email"], phone=data["phone"])


class Person(BaseEntity):
    """Base person class (multilevel inheritance level 2)."""

    def __init__(
        self,
        name: str,
        contact: ContactInfo,
        created_at: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(created_at=created_at, **kwargs)
        self._name = validate_name(name)
        self.contact = contact  # Composition

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = validate_name(value)

    def get_role(self) -> str:
        """Polymorphic role label overridden by subclasses."""
        return "Person"

    def display_summary(self) -> str:
        return f"{self.name} ({self.get_role()}) - {self.contact.email}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self._name,
            "contact": self.contact.to_dict(),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Person":
        return cls(
            name=data["name"],
            contact=ContactInfo.from_dict(data["contact"]),
            created_at=data.get("created_at"),
        )


class UserAccount(Person, AuthenticatableMixin, AuditableMixin):
    """Authenticated user account demonstrating cooperative multiple inheritance & MRO."""

    def __init__(
        self,
        username: str,
        name: str,
        contact: ContactInfo,
        password_hash: str = "",
        permissions: int = PERM_NONE,
        created_at: str | None = None,
        updated_at: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            name=name,
            contact=contact,
            password_hash=password_hash,
            permissions=permissions,
            created_at=created_at,
            updated_at=updated_at,
            **kwargs,
        )
        self.username = validate_non_empty(username, "Username")

    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data.update(
            {
                "username": self.username,
                "password_hash": self.password_hash,
                "permissions": self.permissions,
                "updated_at": self.updated_at,
            }
        )
        return data


class Admin(UserAccount):
    """System administrator (hierarchical inheritance branch from UserAccount)."""

    def __init__(
        self,
        admin_id: str,
        username: str,
        name: str,
        contact: ContactInfo,
        password_hash: str = "",
        permissions: int | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
    ) -> None:
        resolved_permissions = (
            ROLE_PERMISSIONS["Admin"] if permissions is None else permissions
        )
        super().__init__(
            username=username,
            name=name,
            contact=contact,
            password_hash=password_hash,
            permissions=resolved_permissions,
            created_at=created_at,
            updated_at=updated_at,
        )
        self.admin_id = validate_non_empty(admin_id, "Admin ID")

    def get_role(self) -> str:
        return "Admin"

    def display_summary(self) -> str:
        return f"[{self.admin_id}] {self.name} (Admin) | {self.contact.email}"

    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data["admin_id"] = self.admin_id
        data["role"] = self.get_role()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Admin":
        return cls(
            admin_id=data["admin_id"],
            username=data["username"],
            name=data["name"],
            contact=ContactInfo.from_dict(data["contact"]),
            password_hash=data.get("password_hash", ""),
            permissions=data.get("permissions"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )


class Employee(UserAccount):
    """Registered software company employee (hierarchical branch from UserAccount)."""

    total_employees_created: int = 0  # Class variable

    def __init__(
        self,
        employee_id: str,
        name: str,
        contact: ContactInfo,
        department: str,
        designation: str,
        skills: set[str] | list[str] | None = None,
        password_hash: str = "",
        permissions: int | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
    ) -> None:
        validated_id = validate_employee_id(employee_id)
        resolved_permissions = (
            ROLE_PERMISSIONS["Employee"] if permissions is None else permissions
        )
        super().__init__(
            username=validated_id,
            name=name,
            contact=contact,
            password_hash=password_hash,
            permissions=resolved_permissions,
            created_at=created_at,
            updated_at=updated_at,
        )
        self._employee_id = validated_id
        self._department = validate_non_empty(department, "Department")
        self._designation = validate_non_empty(designation, "Designation")
        self._skills: set[str] = {
            s.strip() for s in (skills or []) if isinstance(s, str) and s.strip()
        }
        Employee.total_employees_created += 1

    @property
    def employee_id(self) -> str:
        return self._employee_id

    @property
    def department(self) -> str:
        return self._department

    @department.setter
    def department(self, value: str) -> None:
        self._department = validate_non_empty(value, "Department")
        self.touch()

    @property
    def designation(self) -> str:
        return self._designation

    @designation.setter
    def designation(self, value: str) -> None:
        self._designation = validate_non_empty(value, "Designation")
        self.touch()

    @property
    def skills(self) -> set[str]:
        return set(self._skills)

    def add_skill(self, skill: str) -> None:
        cleaned = validate_non_empty(skill, "Skill")
        self._skills.add(cleaned)
        self.touch()

    def get_role(self) -> str:
        return "Employee"

    def display_summary(self) -> str:
        skills_text = ", ".join(sorted(self._skills)) if self._skills else "None"
        return (
            f"[{self._employee_id}] {self.name} | {self._designation} ({self._department}) "
            f"| Email: {self.contact.email} | Skills: {skills_text}"
        )

    @classmethod
    def format_next_id(cls, numeric_seq: int) -> str:
        """Generate formatted unique employee ID from a numeric sequence."""
        if numeric_seq < 1:
            raise ValidationError("Employee sequence must be positive.")
        return f"EMP{numeric_seq:04d}"

    def to_dict(self) -> dict[str, Any]:
        data = super().to_dict()
        data.update(
            {
                "employee_id": self._employee_id,
                "department": self._department,
                "designation": self._designation,
                "skills": sorted(self._skills),
                "role": self.get_role(),
            }
        )
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Employee":
        return cls(
            employee_id=data["employee_id"],
            name=data["name"],
            contact=ContactInfo.from_dict(data["contact"]),
            department=data["department"],
            designation=data["designation"],
            skills=set(data.get("skills", [])),
            password_hash=data.get("password_hash", ""),
            permissions=data.get("permissions"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )


class Task(BaseEntity):
    """Task entity supporting priority, deadline, status, assignment, and optional parent task."""

    def __init__(
        self,
        task_id: str,
        title: str,
        description: str,
        priority: str = "Medium",
        deadline: str | date = "",
        status: str = "Pending",
        assigned_to: str | None = None,
        parent_task_id: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
    ) -> None:
        super().__init__(created_at=created_at)
        self._task_id = validate_task_id(task_id)
        self._title = validate_non_empty(title, "Task title")
        self._description = validate_non_empty(description, "Task description")
        self._priority = validate_priority(priority)
        self._deadline = (
            deadline if isinstance(deadline, date) else validate_date(deadline, "Deadline")
        )
        self._status = validate_status(status)
        self._assigned_to = (
            validate_employee_id(assigned_to) if assigned_to is not None else None
        )
        self._parent_task_id = (
            validate_task_id(parent_task_id) if parent_task_id is not None else None
        )
        self.updated_at = updated_at or datetime.now().isoformat(timespec="seconds")

    @property
    def task_id(self) -> str:
        return self._task_id

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = validate_non_empty(value, "Task title")
        self._touch()

    @property
    def description(self) -> str:
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        self._description = validate_non_empty(value, "Task description")
        self._touch()

    @property
    def priority(self) -> str:
        return self._priority

    @priority.setter
    def priority(self, value: str) -> None:
        self._priority = validate_priority(value)
        self._touch()

    @property
    def deadline(self) -> date:
        return self._deadline

    @deadline.setter
    def deadline(self, value: str | date) -> None:
        self._deadline = (
            value if isinstance(value, date) else validate_date(value, "Deadline")
        )
        self._touch()

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = validate_status(value)
        self._touch()

    @property
    def assigned_to(self) -> str | None:
        return self._assigned_to

    @assigned_to.setter
    def assigned_to(self, emp_id: str | None) -> None:
        self._assigned_to = validate_employee_id(emp_id) if emp_id is not None else None
        self._touch()

    @property
    def parent_task_id(self) -> str | None:
        return self._parent_task_id

    def _touch(self) -> None:
        self.updated_at = datetime.now().isoformat(timespec="seconds")

    def is_overdue(self, reference_date: date | None = None) -> bool:
        """Return True if the task is not Completed and its deadline has passed."""
        today = reference_date or date.today()
        return self._status != "Completed" and self._deadline < today

    @classmethod
    def format_next_id(cls, numeric_seq: int) -> str:
        if numeric_seq < 1:
            raise ValidationError("Task sequence must be positive.")
        return f"TSK{numeric_seq:04d}"

    def display_summary(self) -> str:
        assignee = self._assigned_to if self._assigned_to is not None else "Unassigned"
        overdue_tag = " [OVERDUE]" if self.is_overdue() else ""
        return (
            f"[{self._task_id}] {self._title} | Priority: {self._priority} | "
            f"Status: {self._status}{overdue_tag} | Due: {self._deadline.isoformat()} | "
            f"Assignee: {assignee}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self._task_id,
            "title": self._title,
            "description": self._description,
            "priority": self._priority,
            "deadline": self._deadline.isoformat(),
            "status": self._status,
            "assigned_to": self._assigned_to,
            "parent_task_id": self._parent_task_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Task":
        return cls(
            task_id=data["task_id"],
            title=data["title"],
            description=data["description"],
            priority=data["priority"],
            deadline=data["deadline"],
            status=data["status"],
            assigned_to=data.get("assigned_to"),
            parent_task_id=data.get("parent_task_id"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )
