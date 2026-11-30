"""Decorators for logging service calls and enforcing bitwise role permissions."""

from functools import wraps
from typing import Any, Callable

from etms.exceptions import AuthenticationError, AuthorizationError


def log_operation(action_name: str | None = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Log entry, completion, and errors of service methods using self.logger."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        label = action_name or func.__name__

        @wraps(func)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            logger = getattr(self, "logger", None)
            actor = getattr(getattr(self, "current_user", None), "username", "anonymous")
            if logger is not None:
                logger.info("Action '%s' started by '%s'", label, actor)
            try:
                result = func(self, *args, **kwargs)
            except Exception as exc:
                if logger is not None:
                    logger.warning("Action '%s' failed for '%s': %s", label, actor, exc)
                raise
            else:
                if logger is not None:
                    logger.info("Action '%s' completed by '%s'", label, actor)
                return result

        return wrapper

    return decorator


def require_permission(required_flag: int) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Ensure the currently authenticated user has the required bitwise permission flag."""

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            user = getattr(self, "current_user", None)
            if user is None:
                raise AuthenticationError("Authentication required before performing this action.")
            if not user.has_permission(required_flag):
                raise AuthorizationError(
                    f"User '{user.username}' lacks required permission bitmask {bin(required_flag)}."
                )
            return func(self, *args, **kwargs)

        return wrapper

    return decorator
