"""In-memory background job manager.

Long-running connector calls run as asyncio tasks. Submitting returns a job id
immediately; an optional async notifier is invoked when the job finishes.

State lives only in memory for this first version (no DB).
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Awaitable, Callable, Dict, List, Optional


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in (JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED)


# A factory producing the coroutine to run. A factory (not a bare coroutine)
# avoids "coroutine was never awaited" warnings if submission is rejected.
CoroFactory = Callable[[], Awaitable[str]]
Notifier = Callable[["Job"], Awaitable[None]]


@dataclass
class Job:
    id: str
    kind: str  # hermes | claude | shell
    label: str  # short human description (e.g. truncated prompt)
    chat_id: Optional[int]
    status: JobStatus = JobStatus.PENDING
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    result: Optional[str] = None
    error: Optional[str] = None

    def duration(self) -> Optional[float]:
        if self.started_at is None:
            return None
        end = self.finished_at if self.finished_at is not None else time.time()
        return end - self.started_at

    def summary(self) -> str:
        dur = self.duration()
        dur_s = f"{dur:.1f}s" if dur is not None else "-"
        return f"#{self.id} [{self.status.value}] {self.kind}: {self.label} ({dur_s})"


class JobManager:
    """Tracks and runs background jobs in memory."""

    def __init__(self, notifier: Optional[Notifier] = None) -> None:
        self._jobs: Dict[str, Job] = {}
        self._tasks: Dict[str, "asyncio.Task[None]"] = {}
        self._notifier = notifier
        self._counter = 0

    def set_notifier(self, notifier: Notifier) -> None:
        self._notifier = notifier

    def _next_id(self) -> str:
        self._counter += 1
        return str(self._counter)

    def submit(
        self,
        *,
        kind: str,
        label: str,
        chat_id: Optional[int],
        coro_factory: CoroFactory,
    ) -> Job:
        """Create a job and schedule it; returns immediately with the Job."""
        job = Job(id=self._next_id(), kind=kind, label=label, chat_id=chat_id)
        self._jobs[job.id] = job
        task = asyncio.ensure_future(self._run(job, coro_factory))
        self._tasks[job.id] = task
        return job

    async def _run(self, job: Job, coro_factory: CoroFactory) -> None:
        job.status = JobStatus.RUNNING
        job.started_at = time.time()
        try:
            job.result = await coro_factory()
            job.status = JobStatus.DONE
        except asyncio.CancelledError:
            job.status = JobStatus.CANCELLED
            job.error = "cancelled"
            job.finished_at = time.time()
            await self._notify(job)
            raise
        except Exception as exc:  # noqa: BLE001 - report any connector failure
            job.status = JobStatus.FAILED
            job.error = str(exc) or exc.__class__.__name__
        finally:
            if job.finished_at is None:
                job.finished_at = time.time()
            self._tasks.pop(job.id, None)

        await self._notify(job)

    async def _notify(self, job: Job) -> None:
        if self._notifier is None:
            return
        try:
            await self._notifier(job)
        except Exception:  # noqa: BLE001 - notification must never crash the loop
            pass

    def get(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    def list(self) -> List[Job]:
        return sorted(self._jobs.values(), key=lambda j: int(j.id))

    def active(self) -> List[Job]:
        return [j for j in self.list() if not j.status.is_terminal]

    def stop(self, job_id: str) -> bool:
        """Request cancellation of a running job. Returns True if cancelled."""
        job = self._jobs.get(job_id)
        if job is None or job.status.is_terminal:
            return False
        task = self._tasks.get(job_id)
        if task is None:
            return False
        return task.cancel()
