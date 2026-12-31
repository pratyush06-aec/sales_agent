from collections.abc import Callable
from typing import Any

from fastapi import BackgroundTasks


def enqueue_background_job(
    background_tasks: BackgroundTasks,
    func: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> None:
    """Dev-friendly task runner using FastAPI BackgroundTasks (no Celery/Redis needed)."""
    background_tasks.add_task(func, *args, **kwargs)
