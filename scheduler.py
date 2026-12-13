
import json
import os
import time
import uuid
import re

from pathlib import Path
from contextlib import contextmanager

import msvcrt
import autonomous as engine

ROOT = Path(__file__).resolve().parent
QUEUE = ROOT / "queue"
QUEUE.mkdir(exist_ok=True)


@contextmanager
def lock(name):
    path = QUEUE / (name + ".lock")

    with path.open("a+b") as file:
        file.seek(0, 2)

        if file.tell() == 0:
            file.write(b"0")
            file.flush()

        file.seek(0)

        msvcrt.locking(
            file.fileno(),
            msvcrt.LK_NBLCK,
            1
        )

        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(
                file.fileno(),
                msvcrt.LK_UNLCK,
                1
            )


def atomic_json(path, data):
    temporary = path.with_suffix(
        "." + uuid.uuid4().hex + ".tmp"
    )

    temporary.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    os.replace(temporary, path)


def job_path(task_id):
    engine.task_path(task_id)
    return QUEUE / (task_id + ".job")


def pause_path(task_id):
    engine.task_path(task_id)
    return QUEUE / (task_id + ".pause")


def enqueue(task_id, delay_minutes=0):
    with lock("queue"):

        path = job_path(task_id)

        if path.exists():
            raise ValueError("Task already queued")

        task = engine.load_task(task_id)

        if task["status"] in (
            "paused", "error", "running"
        ):
            engine.resume_task(task)

        elif task["status"] != "ready":
            raise ValueError("Approve task first")

        pause_path(task_id).unlink(
            missing_ok=True
        )

        job = {
            "id": task_id,
            "created": time.time(),
            "run_at": (
                time.time()
                + max(0, delay_minutes) * 60
            )
        }

        atomic_json(path, job)

        return job


def request_pause(task_id):
    with lock("queue"):

        if not job_path(task_id).exists():
            raise ValueError("Task not queued")

        pause_path(task_id).touch()


def list_jobs():
    jobs = []

    for file in QUEUE.glob("*.job"):
        try:
            jobs.append(
                json.loads(
                    file.read_text(
                        encoding="utf-8"
                    )
                )
            )
        except (OSError, ValueError):
            continue

    return sorted(
        jobs,
        key=lambda job: job["run_at"]
    )


def finish_job(task_id):
    job_path(task_id).unlink(
        missing_ok=True
    )

    pause_path(task_id).unlink(
        missing_ok=True
    )


def validate_code(text):
    blocks = re.findall(
        r"```(?:python|py)[ \t]*\r?\n(.*?)```",
        text,
        flags=re.DOTALL | re.IGNORECASE
    )

    results = []

    for number, block in enumerate(blocks, 1):
        try:
            compile(
                block,
                "<generated_code>",
                "exec"
            )

            results.append({
                "block": number,
                "status": "SYNTAX OK"
            })

        except SyntaxError as error:
            results.append({
                "block": number,
                "status": "SYNTAX ERROR",
                "line": error.lineno,
                "message": error.msg
            })

    return results
