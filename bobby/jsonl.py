"""Read and write JSON Lines files of Pydantic models."""

from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def read_jsonl(path: Path, model: type[T]) -> list[T]:
    if not path.exists():
        raise FileNotFoundError(f"{path} not found")
    with path.open(encoding="utf-8") as f:
        return [model.model_validate_json(line) for line in f if line.strip()]


def append_jsonl(path: Path, item: BaseModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" keeps files identical on Windows and macOS/Linux.
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(item.model_dump_json() + "\n")
