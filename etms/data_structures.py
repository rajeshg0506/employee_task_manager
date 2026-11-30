"""Custom data structures (Stack, Queue, Iterator) and recursive algorithms."""

from collections import deque
from typing import Any, Callable, Generic, Iterable, TypeVar

from etms.constants import PRIORITY_RANK

T = TypeVar("T")


class Stack(Generic[T]):
    """Last-In, First-Out (LIFO) stack backed by a Python list."""

    def __init__(self, initial_items: Iterable[T] | None = None) -> None:
        self._items: list[T] = list(initial_items) if initial_items else []

    def push(self, item: T) -> None:
        """Push an item onto the top of the stack."""
        self._items.append(item)

    def pop(self) -> T:
        """Remove and return the top item from the stack."""
        if self.is_empty():
            raise IndexError("Cannot pop from an empty stack.")
        return self._items.pop()

    def peek(self) -> T:
        """Return the top item without removing it."""
        if self.is_empty():
            raise IndexError("Cannot peek at an empty stack.")
        return self._items[-1]

    def is_empty(self) -> bool:
        """Return True if the stack contains no items."""
        return len(self._items) == 0

    def to_list(self) -> list[T]:
        """Return a shallow copy of items from bottom to top."""
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return reversed(self._items)


class Queue(Generic[T]):
    """First-In, First-Out (FIFO) queue backed by collections.deque."""

    def __init__(self, initial_items: Iterable[T] | None = None) -> None:
        self._items: deque[T] = deque(initial_items) if initial_items else deque()

    def enqueue(self, item: T) -> None:
        """Add an item to the back of the queue."""
        self._items.append(item)

    def dequeue(self) -> T:
        """Remove and return the front item from the queue."""
        if self.is_empty():
            raise IndexError("Cannot dequeue from an empty queue.")
        return self._items.popleft()

    def peek(self) -> T:
        """Return the front item without removing it."""
        if self.is_empty():
            raise IndexError("Cannot peek at an empty queue.")
        return self._items[0]

    def remove_matching(self, predicate: Callable[[T], bool]) -> bool:
        """Remove the first item matching predicate; return True if removed."""
        for idx, item in enumerate(self._items):
            if predicate(item):
                del self._items[idx]
                return True
        return False

    def is_empty(self) -> bool:
        """Return True if the queue contains no items."""
        return len(self._items) == 0

    def to_list(self) -> list[T]:
        """Return a shallow copy of queued items in FIFO order."""
        return list(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items)


class PriorityTaskIterator:
    """Custom iterator yielding tasks ordered from highest priority and earliest deadline."""

    def __init__(self, tasks: Iterable[Any]) -> None:
        self._ordered_tasks = sorted(
            tasks,
            key=lambda task: (-PRIORITY_RANK.get(task.priority, 0), task.deadline, task.task_id),
        )
        self._index = 0

    def __iter__(self) -> "PriorityTaskIterator":
        return self

    def __next__(self) -> Any:
        if self._index >= len(self._ordered_tasks):
            raise StopIteration
        item = self._ordered_tasks[self._index]
        self._index += 1
        return item


def recursive_count_tasks(
    tasks: list[Any],
    predicate: Callable[[Any], bool],
    index: int = 0,
) -> int:
    """Recursively count tasks satisfying a predicate."""
    if index >= len(tasks):
        return 0
    matched = 1 if predicate(tasks[index]) else 0
    return matched + recursive_count_tasks(tasks, predicate, index + 1)


def recursive_binary_search_id(
    sorted_items: list[Any],
    target_id: str,
    key_getter: Callable[[Any], str],
    low: int = 0,
    high: int | None = None,
) -> Any | None:
    """Recursively binary-search a sorted list of entities by string ID."""
    if high is None:
        high = len(sorted_items) - 1
    if low > high:
        return None
    mid = (low + high) // 2
    mid_id = key_getter(sorted_items[mid])
    if mid_id == target_id:
        return sorted_items[mid]
    if target_id < mid_id:
        return recursive_binary_search_id(sorted_items, target_id, key_getter, low, mid - 1)
    return recursive_binary_search_id(sorted_items, target_id, key_getter, mid + 1, high)


def recursive_dependency_depth(
    task_id: str,
    task_map: dict[str, Any],
    visited: set[str] | None = None,
) -> int:
    """Recursively compute dependency chain depth for a task while guarding against cycles."""
    seen = set(visited) if visited else set()
    if task_id in seen or task_id not in task_map:
        return 0
    task = task_map[task_id]
    parent_id = getattr(task, "parent_task_id", None)
    if not parent_id or parent_id not in task_map:
        return 1
    seen.add(task_id)
    return 1 + recursive_dependency_depth(parent_id, task_map, seen)
