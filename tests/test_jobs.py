from proofreview.jobs import JobQueue


def test_job_queue_deduplicates_and_completes(tmp_path):
    queue = JobQueue(tmp_path / "jobs.db")
    first = queue.enqueue(str(tmp_path), "base", "head")
    second = queue.enqueue(str(tmp_path), "base", "head")
    assert first == second
    job = queue.claim()
    assert job is not None
    assert job.id == first
    queue.complete(job.id)
    assert queue.status(job.id)["status"] == "completed"


def test_failed_job_is_retried_then_dead_lettered(tmp_path):
    queue = JobQueue(tmp_path / "jobs.db")
    job_id = queue.enqueue(str(tmp_path), "base", "head")
    job = queue.claim()
    queue.fail(job, "temporary", maximum_attempts=1)
    assert queue.status(job_id)["status"] == "failed"
