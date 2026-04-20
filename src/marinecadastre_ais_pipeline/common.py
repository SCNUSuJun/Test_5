from __future__ import annotations

import fcntl
import json
import logging
import multiprocessing
import os
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, is_dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Iterator


def configure_logging(verbose: bool = False) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def date_range(start: date, end: date) -> Iterator[date]:
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def advisory_lock(path: Path) -> Iterator[None]:
    ensure_dir(path.parent)
    with path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def write_json(path: Path, payload: object) -> None:
    ensure_dir(path.parent)
    if is_dataclass(payload):
        serializable = asdict(payload)
    else:
        serializable = payload
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f"{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        json.dump(serializable, handle, indent=2, ensure_ascii=False)
        temp_path = Path(handle.name)
    os.replace(temp_path, path)


def read_json(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve_worker_count(requested: int, task_count: int) -> int:
    if task_count <= 0:
        return 1
    available = multiprocessing.cpu_count()
    if requested <= 0:
        requested = available
    return max(1, min(requested, available, task_count))
