"""Persistent file handling for JSON records, append-only audit logs, and reports."""

from datetime import datetime
import json
from pathlib import Path
from typing import Any, Iterator

from etms.constants import DEFAULT_DATA_DIR, DEFAULT_REPORTS_DIR
from etms.exceptions import StorageError


class FileStorageManager:
    """Manages reading, writing, creating, and appending persistent application files."""

    def __init__(
        self,
        data_dir: str | Path = DEFAULT_DATA_DIR,
        reports_dir: str | Path = DEFAULT_REPORTS_DIR,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.reports_dir = Path(reports_dir)
        self.employees_file = self.data_dir / "employees.json"
        self.tasks_file = self.data_dir / "tasks.json"
        self.admins_file = self.data_dir / "admins.json"
        self.metadata_file = self.data_dir / "metadata.json"
        self.audit_log_file = self.data_dir / "audit_log.txt"
        self._initialize_storage()

    def _initialize_storage(self) -> None:
        """Create required directories and initial empty files if missing."""
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.reports_dir.mkdir(parents=True, exist_ok=True)

            defaults: list[tuple[Path, Any]] = [
                (self.employees_file, []),
                (self.tasks_file, []),
                (self.admins_file, []),
                (self.metadata_file, {"next_employee_seq": 1001, "next_task_seq": 1001}),
            ]
            for file_path, default_payload in defaults:
                if not file_path.exists():
                    self._write_json(file_path, default_payload)

            if not self.audit_log_file.exists():
                with open(self.audit_log_file, "w", encoding="utf-8") as handle:
                    handle.write("# ETMS Audit Log\n")
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(f"Failed to initialize storage directories/files: {exc}") from exc

    def _read_json(self, path: Path) -> Any:
        """Read and parse a JSON file with explicit try/except/else/finally."""
        handle = None
        try:
            handle = open(path, "r", encoding="utf-8")
            data = json.load(handle)
        except FileNotFoundError as exc:
            raise StorageError(f"Required data file not found: {path}") from exc
        except (OSError, json.JSONDecodeError) as exc:
            raise StorageError(f"Unable to read/parse JSON file '{path}': {exc}") from exc
        else:
            return data
        finally:
            if handle is not None:
                handle.close()

    def _write_json(self, path: Path, payload: Any) -> None:
        """Write JSON data safely to disk."""
        handle = None
        try:
            handle = open(path, "w", encoding="utf-8")
            json.dump(payload, handle, indent=2)
        except (OSError, TypeError) as exc:
            raise StorageError(f"Unable to write JSON file '{path}': {exc}") from exc
        else:
            return None
        finally:
            if handle is not None:
                handle.close()

    def load_employees(self) -> list[dict[str, Any]]:
        data = self._read_json(self.employees_file)
        if not isinstance(data, list):
            raise StorageError("Corrupted employees.json: expected a JSON list.")
        return data

    def save_employees(self, records: list[dict[str, Any]]) -> None:
        self._write_json(self.employees_file, records)

    def load_tasks(self) -> list[dict[str, Any]]:
        data = self._read_json(self.tasks_file)
        if not isinstance(data, list):
            raise StorageError("Corrupted tasks.json: expected a JSON list.")
        return data

    def save_tasks(self, records: list[dict[str, Any]]) -> None:
        self._write_json(self.tasks_file, records)

    def load_admins(self) -> list[dict[str, Any]]:
        data = self._read_json(self.admins_file)
        if not isinstance(data, list):
            raise StorageError("Corrupted admins.json: expected a JSON list.")
        return data

    def save_admins(self, records: list[dict[str, Any]]) -> None:
        self._write_json(self.admins_file, records)

    def load_metadata(self) -> dict[str, int]:
        data = self._read_json(self.metadata_file)
        if not isinstance(data, dict):
            raise StorageError("Corrupted metadata.json: expected a JSON object.")
        return {
            "next_employee_seq": int(data.get("next_employee_seq", 1001)),
            "next_task_seq": int(data.get("next_task_seq", 1001)),
        }

    def save_metadata(self, metadata: dict[str, int]) -> None:
        self._write_json(self.metadata_file, metadata)

    def append_audit_entry(self, actor: str, message: str) -> None:
        """Append a timestamped audit line to audit_log.txt."""
        timestamp = datetime.now().isoformat(timespec="seconds")
        try:
            with open(self.audit_log_file, "a", encoding="utf-8") as handle:
                handle.write(f"[{timestamp}] {actor}: {message}\n")
        except OSError as exc:
            raise StorageError(f"Failed to append audit entry: {exc}") from exc

    def iter_audit_entries(self) -> Iterator[str]:
        """Generator yielding non-comment audit log lines lazily."""
        try:
            with open(self.audit_log_file, "r", encoding="utf-8") as handle:
                for line in handle:
                    stripped = line.strip()
                    if stripped and not stripped.startswith("#"):
                        yield stripped
        except OSError as exc:
            raise StorageError(f"Failed to read audit log: {exc}") from exc

    def write_report_file(self, filename: str, content: str) -> Path:
        """Write a generated text report file inside the reports directory."""
        report_path = self.reports_dir / filename
        try:
            with open(report_path, "w", encoding="utf-8") as handle:
                handle.write(content)
        except OSError as exc:
            raise StorageError(f"Failed to write report '{report_path}': {exc}") from exc
        return report_path
