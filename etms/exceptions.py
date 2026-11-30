"""Custom exception hierarchy for the Employee Task Management System."""


class TaskManagerError(Exception):
    """Base exception for all ETMS domain and application errors."""


class ValidationError(TaskManagerError):
    """Raised when user input or model data fails validation."""


class InvalidEmployeeIDError(ValidationError):
    """Raised when an employee ID has an invalid format or does not exist."""


class InvalidTaskIDError(ValidationError):
    """Raised when a task ID has an invalid format or does not exist."""


class AuthenticationError(TaskManagerError):
    """Raised when login credentials are invalid."""


class AuthorizationError(TaskManagerError):
    """Raised when a user lacks required bitwise permissions for an action."""


class StorageError(TaskManagerError):
    """Raised when reading, writing, or appending persistent files fails."""
