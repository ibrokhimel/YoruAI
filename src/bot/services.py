"""Container bundling shared runtime services for handlers."""
from __future__ import annotations

from dataclasses import dataclass

from .config import Config
from .jobs import JobManager


@dataclass
class Services:
    config: Config
    jobs: JobManager

    @classmethod
    def create(cls, config: Config) -> "Services":
        return cls(
            config=config,
            jobs=JobManager(),
        )
