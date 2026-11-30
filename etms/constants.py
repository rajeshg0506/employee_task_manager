"""Application-wide immutable constants, permission bitmasks, and regex patterns."""

COMPANY_NAME = "TechNova Software Solutions"

# Tuples (immutable ordered constants)
VALID_PRIORITIES = ("Low", "Medium", "High")
VALID_STATUSES = ("Pending", "In Progress", "Completed")
EMPLOYEE_STATUS_TRANSITIONS = ("Pending", "In Progress", "Completed")

PRIORITY_RANK = {
    "Low": 1,
    "Medium": 2,
    "High": 3,
}

# Bitwise permission flags
PERM_NONE = 0
PERM_VIEW_SELF = 1 << 0        # 1  (0b00001)
PERM_UPDATE_SELF_TASK = 1 << 1 # 2  (0b00010)
PERM_MANAGE_EMPLOYEES = 1 << 2 # 4  (0b00100)
PERM_MANAGE_TASKS = 1 << 3     # 8  (0b01000)
PERM_VIEW_REPORTS = 1 << 4     # 16 (0b10000)

ROLE_PERMISSIONS = {
    "Employee": PERM_VIEW_SELF | PERM_UPDATE_SELF_TASK,
    "Admin": (
        PERM_VIEW_SELF
        | PERM_UPDATE_SELF_TASK
        | PERM_MANAGE_EMPLOYEES
        | PERM_MANAGE_TASKS
        | PERM_VIEW_REPORTS
    ),
}

# Regular expression patterns
EMAIL_PATTERN = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
PHONE_PATTERN = r"^\+?[0-9]{10,15}$"
DATE_PATTERN = r"^\d{4}-\d{2}-\d{2}$"
EMPLOYEE_ID_PATTERN = r"^EMP\d{4,}$"
TASK_ID_PATTERN = r"^TSK\d{4,}$"
NAME_PATTERN = r"^[A-Za-z][A-Za-z\s.'-]{1,49}$"

# Default file paths
DEFAULT_DATA_DIR = "data"
DEFAULT_REPORTS_DIR = "reports"
DEFAULT_LOGS_DIR = "logs"
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "Admin@123"
