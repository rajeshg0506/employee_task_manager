"""Entry point for the Employee Task Management System."""

from etms.cli import TaskManagerCLI


def main() -> None:
    """Launch the interactive Employee Task Management System CLI."""
    app = TaskManagerCLI()
    app.run()


if __name__ == "__main__":
    main()
