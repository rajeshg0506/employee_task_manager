"""Input and domain validation helpers using regular expressions."""

from datetime import date, datetime
import re

from etms.constants import (
    DATE_PATTERN,
    EMAIL_PATTERN,
    EMPLOYEE_ID_PATTERN,
    NAME_PATTERN,
    PHONE_PATTERN,
    TASK_ID_PATTERN,
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from etms.exceptions import (
    InvalidEmployeeIDError,
    InvalidTaskIDError,
    ValidationError,
)


def validate_non_empty(value: str, field_name: str = "Value") -> str:
    """Ensure a string value is non-empty after stripping whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} cannot be empty.")
    return value.strip()


def validate_name(name: str, field_name: str = "Name") -> str:
    """Validate a person's name using a regular expression."""
    cleaned = validate_non_empty(name, field_name)
    if not re.fullmatch(NAME_PATTERN, cleaned):
        raise ValidationError(
            f"{field_name} must be 2-50 characters and contain only letters, spaces, '.', \"'\", or '-'."
        )
    return cleaned


def validate_email(email: str) -> str:
    """Validate an email address against standard regex rules."""
    cleaned = validate_non_empty(email, "Email").lower()
    if not re.fullmatch(EMAIL_PATTERN, cleaned):
        raise ValidationError(f"Invalid email format: {email}")
    return cleaned


def validate_phone(phone: str) -> str:
    """Validate a phone number containing 10 to 15 digits (optional leading +)."""
    cleaned = validate_non_empty(phone, "Phone")
    normalized = re.sub(r"[\s-]", "", cleaned)
    if not re.fullmatch(PHONE_PATTERN, normalized):
        raise ValidationError(
            "Phone must contain 10 to 15 digits (optionally starting with '+')."
        )
    return normalized


def validate_employee_id(emp_id: str) -> str:
    """Validate an employee ID (e.g. EMP1001)."""
    if not isinstance(emp_id, str):
        raise InvalidEmployeeIDError("Employee ID must be a string.")
    cleaned = emp_id.strip().upper()
    if not re.fullmatch(EMPLOYEE_ID_PATTERN, cleaned):
        raise InvalidEmployeeIDError(
            f"Invalid employee ID '{emp_id}'. Expected format like EMP1001."
        )
    return cleaned


def validate_task_id(task_id: str) -> str:
    """Validate a task ID (e.g. TSK1001)."""
    if not isinstance(task_id, str):
        raise InvalidTaskIDError("Task ID must be a string.")
    cleaned = task_id.strip().upper()
    if not re.fullmatch(TASK_ID_PATTERN, cleaned):
        raise InvalidTaskIDError(
            f"Invalid task ID '{task_id}'. Expected format like TSK1001."
        )
    return cleaned


def validate_date(date_str: str, field_name: str = "Deadline") -> date:
    """Validate and parse a YYYY-MM-DD date string."""
    cleaned = validate_non_empty(date_str, field_name)
    if not re.fullmatch(DATE_PATTERN, cleaned):
        raise ValidationError(f"{field_name} must be in YYYY-MM-DD format.")
    try:
        return datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(f"Invalid calendar date for {field_name}: {cleaned}") from exc


def validate_choice(
    value: str,
    allowed: tuple[str, ...] | list[str] | set[str],
    field_name: str = "Option",
    case_sensitive: bool = False,
) -> str:
    """Validate that a string belongs to an allowed set of choices."""
    cleaned = validate_non_empty(value, field_name)
    if case_sensitive:
        if cleaned in allowed:
            return cleaned
    else:
        lookup = {item.lower(): item for item in allowed}
        if cleaned.lower() in lookup:
            return lookup[cleaned.lower()]
    raise ValidationError(
        f"Invalid {field_name} '{value}'. Allowed values: {', '.join(allowed)}."
    )


def validate_priority(priority: str) -> str:
    """Validate a task priority value."""
    return validate_choice(priority, VALID_PRIORITIES, field_name="Priority")


def validate_status(status: str) -> str:
    """Validate a task status value."""
    return validate_choice(status, VALID_STATUSES, field_name="Status")
