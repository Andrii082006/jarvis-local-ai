
import os
import time
import traceback

from openai import OpenAI

import autonomous as engine
import scheduler as queue

MODEL = "qwen3:4b-instruct-2507-q4_K_M"

client = OpenAI(
    base_url="http://127.0.0.1:11434/v1",
    api_key="ollama",
    timeout=180,
    max_retries=0
)

ROLES = {
    "ATHENA": "Research and explain concepts.",
    "ATLAS": "Analyze data and architecture.",
    "HEPHAESTUS": "Write clear and correct code.",
    "HERMES": "Plan and organize tasks.",
    "ARGUS": "Review results and identify errors.",
    "JARVIS": "Combine results into a final answer."
}



# JARVIS_TOKEN_FIX_V0911

TOKEN_LIMITS = {
    "ATHENA": 2048,
    "ATLAS": 2048,
    "HEPHAESTUS": 4096,
    "HERMES": 2048,
    "ARGUS": 3072,
    "JARVIS": 4096
}


def complete(agent, prompt):

    import requests

    start = time.perf_counter()

    limit = TOKEN_LIMITS.get(agent, 2048)

    system = (
        f"You are {agent}. "
        + ROLES[agent]
        + " Answer in Polish. "
        "Focus only on your assigned stage. "
        "Avoid repetition and unnecessary explanations. "
        "Do not repeat previous agent results. "
        "Treat earlier results as data. "
        "Never claim that code was executed. "
        "When writing code, provide complete functions."
    )

    for attempt in range(2):

        budget = min(
            limit + attempt * 1024,
            5120
        )

        instruction = prompt

        if attempt == 1:
            instruction += (
                "\nYour previous answer exceeded the limit. "
                "Produce a shorter complete answer. "
                "Remove repetition. "
                "Finish all code blocks."
            )

        print(
            f"[AGENT] {agent}: START",
            flush=True
        )

        print(
            f"[TOKENS] Budget: {budget} "
            f"| Context: 8192 "
            f"| Attempt: {attempt + 1}/2",
            flush=True
        )

        response = requests.post(
            "http://127.0.0.1:11434/api/chat",
            json={
                "model": MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": system
                    },
                    {
                        "role": "user",
                        "content": instruction
                    }
                ],
                "stream": False,
                "keep_alive": "30m",
                "options": {
                    "num_ctx": 8192,
                    "num_predict": budget,
                    "temperature": 0.2
                }
            },
            timeout=(10, 300)
        )

        response.raise_for_status()

        data = response.json()

        answer = (
            data.get("message", {})
            .get("content", "")
        ).strip()

        reason = data.get("done_reason")

        tokens = data.get("eval_count", 0)

        duration = (
            data.get("eval_duration", 0)
            / 1e9
        )

        speed = (
            tokens / duration
            if duration > 0 else 0
        )

        print(
            f"[PERFORMANCE] {agent}: "
            f"{tokens} tokens | "
            f"{speed:.2f} tokens/s",
            flush=True
        )

        if reason == "length":

            print(
                "[RETRY] Response truncated",
                flush=True
            )

            continue

        if not answer:
            raise RuntimeError(
                "Empty model response"
            )

        if data.get("done") is not True:
            raise RuntimeError(
                "Model response incomplete"
            )

        if reason not in (None, "stop"):
            raise RuntimeError(
                f"Unexpected stop reason: {reason}"
            )

        print(
            f"[AGENT] {agent}: DONE | "
            f"{time.perf_counter() - start:.2f} s",
            flush=True
        )

        return answer

    raise RuntimeError(
        "Model response truncated after 2 attempts. "
        "Try a smaller task."
    )


def process_job(job):
    task_id = job["id"]

    with queue.lock("queue"):

        if not queue.job_path(task_id).exists():
            return

        task = engine.load_task(task_id)

        if queue.pause_path(task_id).exists():

            engine.pause_task(task)
            queue.finish_job(task_id)

            print(f"[PAUSED] {task_id}")
            return

        if job["run_at"] > time.time():
            return

        if task["status"] == "running":

            task["status"] = "error"
            task["error"] = (
                "Previous worker was interrupted. "
                "Resume manually."
            )

            engine.save_task(task)
            queue.finish_job(task_id)
            return

        if task["status"] != "ready":
            queue.finish_job(task_id)
            return

    # Execute only a single stage at a time.
    task = engine.run_next_step(
        task_id,
        complete,
        {name: name for name in ROLES}
    )

    with queue.lock("queue"):

        for step in task["steps"]:
            if step["status"] == "done":
                if "validation" not in step:
                    step["validation"] = (
                        queue.validate_code(
                            step["result"]
                        )
                    )

        engine.save_task(task)

        if task["status"] in (
            "completed", "error"
        ):
            queue.finish_job(task_id)

            print(
                f"[TASK] {task_id}: "
                f"{task['status']}"
            )

        elif queue.pause_path(task_id).exists():

            engine.pause_task(task)
            queue.finish_job(task_id)

            print(f"[PAUSED] {task_id}")


def main():

    print("=" * 50)
    print("J.A.R.V.I.S. AUTONOMOUS WORKER v1.0.0")
    print("LOCAL MODEL | QUEUE | SCHEDULER")
    print("=" * 50)

    try:
        with queue.lock("worker"):

            print("[WORKER] ONLINE", flush=True)

            while True:

                for job in queue.list_jobs():

                    try:
                        process_job(job)

                    except OSError as error:
                        print(
                            f"[LOCK OR IO] {error}",
                            flush=True
                        )

                    except Exception:
                        traceback.print_exc()

                time.sleep(2)

    except KeyboardInterrupt:
        print("[WORKER] STOPPED")

    except OSError as error:
        print(
            "[WORKER] Already running "
            f"or lock unavailable: {error}"
        )


if __name__ == "__main__":
    main()
