
import csv
import json
import subprocess
import urllib.request

from pathlib import Path
from datetime import datetime

import psutil


def run_command(args, timeout=5):

    try:

        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

        return {
            "ok": result.returncode == 0,
            "output": result.stdout.strip(),
            "error": result.stderr.strip()
        }

    except Exception as error:

        return {
            "ok": False,
            "output": "",
            "error": str(error)
        }


def gpu_status():

    result = run_command([
        "nvidia-smi",
        "--query-gpu=name,temperature.gpu,"
        "utilization.gpu,memory.used,"
        "memory.total,power.draw",
        "--format=csv,noheader,nounits"
    ])

    if not result["ok"]:
        return {
            "available": False,
            "error": result["error"]
        }

    try:

        row = next(
            csv.reader(
                result["output"].splitlines()
            )
        )

        name, temp, usage, used, total, power = [
            value.strip() for value in row
        ]

        def number(value):
            try:
                return float(value)
            except ValueError:
                return None

        return {
            "available": True,
            "name": name,
            "temperature": number(temp),
            "usage": number(usage),
            "vram_used": number(used),
            "vram_total": number(total),
            "power": number(power)
        }

    except Exception as error:

        return {
            "available": False,
            "error": str(error)
        }


def ollama_status():

    try:

        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({})
        )

        with opener.open(
            "http://127.0.0.1:11434/api/ps",
            timeout=3
        ) as response:

            data = json.loads(
                response.read()
            )

        models = []

        for model in data.get("models", []):

            models.append({
                "name": model.get(
                    "name",
                    model.get("model", "")
                ),
                "size_gb": round(
                    model.get("size", 0) / 1024**3,
                    2
                ),
                "vram_gb": round(
                    model.get("size_vram", 0) / 1024**3,
                    2
                )
            })

        return {
            "online": True,
            "models": models
        }

    except Exception as error:

        return {
            "online": False,
            "models": [],
            "error": str(error)
        }


def docker_status():

    result = run_command([
        "docker",
        "info",
        "--format",
        "{{.OSType}}"
    ], timeout=8)

    return {
        "online": result["ok"],
        "os": result["output"],
        "error": result["error"]
    }


def worker_status():

    workers = []

    for proc in psutil.process_iter([
        "pid",
        "ppid",
        "name",
        "cmdline",
        "cwd"
    ]):

        try:

            info = proc.info

            args = info.get("cmdline") or []

            name = (
                info.get("name") or ""
            ).lower()

            if not name.startswith("python"):
                continue

            for arg in args[1:]:

                candidate = Path(arg)

                if candidate.name.lower() != "worker.py":
                    continue

                if not candidate.is_absolute():

                    cwd = info.get("cwd")

                    if not cwd:
                        continue

                    candidate = Path(cwd) / candidate

                if candidate.resolve() == (
                    Path(__file__).parent / "worker.py"
                ).resolve():

                    workers.append({
                        "pid": info["pid"],
                        "ppid": info["ppid"]
                    })

                    break

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
            OSError
        ):
            continue

    pids = {row["pid"] for row in workers}

    roots = [
        row["pid"]
        for row in workers
        if row["ppid"] not in pids
    ]

    return {
        "online": bool(workers),
        "count": len(roots),
        "pids": sorted(pids)
    }


def system_snapshot():

    ram = psutil.virtual_memory()

    disk = psutil.disk_usage(
        str(Path.home())
    )

    frequency = psutil.cpu_freq()

    return {
        "timestamp": datetime.now().isoformat(),

        "cpu": {
            "usage": psutil.cpu_percent(
                interval=0.25
            ),
            "cores": psutil.cpu_count(
                logical=False
            ),
            "threads": psutil.cpu_count(),
            "frequency": round(
                frequency.current
            ) if frequency else None
        },

        "ram": {
            "total": round(
                ram.total / 1024**3, 2
            ),
            "available": round(
                ram.available / 1024**3, 2
            ),
            "usage": ram.percent
        },

        "disk": {
            "total": round(
                disk.total / 1024**3, 2
            ),
            "free": round(
                disk.free / 1024**3, 2
            ),
            "usage": disk.percent
        },

        "gpu": gpu_status(),
        "ollama": ollama_status(),
        "docker": docker_status(),
        "worker": worker_status()
    }

