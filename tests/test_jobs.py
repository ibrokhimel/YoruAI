"""JobManager state transitions and metadata (in-memory, no real connectors)."""
import asyncio

import pytest

from bot.jobs import Job, JobManager, JobStatus


async def _wait_terminal(job: Job, timeout: float = 2.0) -> None:
    """Spin the event loop until the job reaches a terminal state."""
    loop = asyncio.get_event_loop()
    deadline = loop.time() + timeout
    while not job.status.is_terminal:
        if loop.time() > deadline:
            raise AssertionError(f"job #{job.id} did not finish: {job.status}")
        await asyncio.sleep(0.01)


async def test_job_success_transition_and_result():
    notified = []
    mgr = JobManager(notifier=lambda j: _record(notified, j))

    async def factory():
        return "the output"

    job = mgr.submit(kind="hermes", label="x", chat_id=42, coro_factory=factory)
    assert job.status in (JobStatus.PENDING, JobStatus.RUNNING)

    await _wait_terminal(job)
    assert job.status == JobStatus.DONE
    assert job.result == "the output"
    assert job.error is None
    assert job.started_at is not None
    assert job.finished_at is not None
    assert job.duration() is not None
    # notifier fired with the finished job
    await asyncio.sleep(0.01)
    assert notified and notified[-1].id == job.id


async def test_job_failure_transition_records_error():
    mgr = JobManager()

    async def factory():
        raise RuntimeError("boom")

    job = mgr.submit(kind="claude", label="y", chat_id=None, coro_factory=factory)
    await _wait_terminal(job)
    assert job.status == JobStatus.FAILED
    assert job.error == "boom"
    assert job.result is None


async def test_job_cancel_transition():
    mgr = JobManager()
    started = asyncio.Event()

    async def factory():
        started.set()
        await asyncio.sleep(10)
        return "never"

    job = mgr.submit(kind="shell", label="z", chat_id=1, coro_factory=factory)
    await asyncio.wait_for(started.wait(), timeout=1.0)
    assert mgr.stop(job.id) is True
    await _wait_terminal(job)
    assert job.status == JobStatus.CANCELLED


async def test_stop_unknown_job_returns_false():
    mgr = JobManager()
    assert mgr.stop("999") is False


async def test_stop_finished_job_returns_false():
    mgr = JobManager()

    async def factory():
        return "done"

    job = mgr.submit(kind="hermes", label="a", chat_id=1, coro_factory=factory)
    await _wait_terminal(job)
    assert mgr.stop(job.id) is False


async def test_get_and_list_and_active():
    mgr = JobManager()

    async def quick():
        return "ok"

    j1 = mgr.submit(kind="hermes", label="1", chat_id=1, coro_factory=quick)
    j2 = mgr.submit(kind="claude", label="2", chat_id=1, coro_factory=quick)
    assert mgr.get(j1.id) is j1
    assert mgr.get("nope") is None
    ids = [j.id for j in mgr.list()]
    assert ids == sorted(ids, key=int)
    await _wait_terminal(j1)
    await _wait_terminal(j2)
    assert mgr.active() == []


async def test_ids_are_sequential():
    mgr = JobManager()

    async def quick():
        return "ok"

    j1 = mgr.submit(kind="hermes", label="1", chat_id=1, coro_factory=quick)
    j2 = mgr.submit(kind="hermes", label="2", chat_id=1, coro_factory=quick)
    assert int(j2.id) == int(j1.id) + 1


def test_jobstatus_terminal_flags():
    assert JobStatus.DONE.is_terminal
    assert JobStatus.FAILED.is_terminal
    assert JobStatus.CANCELLED.is_terminal
    assert not JobStatus.PENDING.is_terminal
    assert not JobStatus.RUNNING.is_terminal


def test_job_summary_contains_id_and_kind():
    job = Job(id="7", kind="hermes", label="hi", chat_id=1)
    s = job.summary()
    assert "#7" in s
    assert "hermes" in s


async def _record(bucket, job):
    bucket.append(job)
