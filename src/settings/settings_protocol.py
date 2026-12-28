from typing import Protocol
from pathlib import Path

class ProjectPaths(Protocol):
    def __call__(self) -> Path: ...