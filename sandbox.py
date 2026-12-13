
import ast
import json
import re
import shutil
import subprocess
import threading
import time
import uuid

import quality as qc

IMAGE = "python:3.12-slim"
TIMEOUT = 30
MAX_OUTPUT = 65536
MAX_SOURCE = 100000

RUN_LOCK = threading.Lock()


def docker_command():

    executable = shutil.which("docker")

    if not executable:
        raise RuntimeError("Docker CLI not found")

    return executable


def docker_status():

    try:
        result = subprocess.run(
            [
                docker_command(),
                "info",
                "--format",
                "{{.OSType}}"
            ],
            capture_output=True,
            text=True,
            timeout=10
        )

        return (
            result.returncode == 0
            and result.stdout.strip() == "linux"
        )

    except Exception:
        return False


def prepare_files(report):

    blocks = qc.extract_python(report)

    files = {}

    for index, block in enumerate(blocks, 1):

        compile(block, "<generated>", "exec")

        match = re.match(
            r"\s*#\s*([A-Za-z_]\w*\.py)\s*\n",
            block
        )

        name = (
            match.group(1)
            if match
            else f"block_{index}.py"
        )

        if name in files:
            raise ValueError(
                "Duplicate filename: " + name
            )

        files[name] = block

    return files


def validate_files(files):

    if not isinstance(files, dict):
        raise ValueError("Invalid files")

    if not 1 <= len(files) <= 20:
        raise ValueError("Invalid number of files")

    total = 0

    for name, source in files.items():

        if not re.fullmatch(
            r"[A-Za-z_]\w*\.py", name
        ):
            raise ValueError(
                "Invalid filename: " + name
            )

        if not isinstance(source, str):
            raise ValueError("Invalid source code")

        total += len(source.encode("utf-8"))

        compile(source, name, "exec")

    if total > MAX_SOURCE:
        raise ValueError("Source size limit exceeded")

    tests = [
        name for name in files
        if name.startswith("test_")
    ]

    if not tests:
        raise ValueError(
            "At least one test_*.py file is required"
        )

    return True


BOOTSTRAP = """
import json
import os
import sys
import re
import unittest
from pathlib import Path

files = json.load(sys.stdin)

root = Path("/tmp/jarvis")
root.mkdir(exist_ok=True)

for name, source in files.items():

    if not re.fullmatch(
        r"[A-Za-z_]\\w*\\.py", name
    ):
        raise ValueError("Invalid filename")

    (root / name).write_text(
        source, encoding="utf-8"
    )

os.chdir(root)
sys.path.insert(0, str(root))

suite = unittest.defaultTestLoader.discover(
    str(root), pattern="test_*.py"
)

count = suite.countTestCases()

if count == 0:
    print("NO_TESTS_DISCOVERED")
    sys.exit(3)

runner = unittest.TextTestRunner(
    verbosity=2
)

result = runner.run(suite)

print("JARVIS_TESTS_RUN:", result.testsRun)

sys.exit(
    0 if result.wasSuccessful() else 1
)
"""


def cleanup_container(name):

    try:
        result = subprocess.run(
            [docker_command(), "rm", "-f", name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10
        )

        # A nonzero status can mean --rm already removed it.
        return result.returncode == 0

    except Exception:
        return False


def run_tests(files):

    validate_files(files)

    if not RUN_LOCK.acquire(blocking=False):
        raise RuntimeError(
            "Another sandbox test is running"
        )

    name = "jarvis-test-" + uuid.uuid4().hex

    process = None
    reader = None
    output = bytearray()

    overflow = threading.Event()

    start = time.monotonic()
    status = "ERROR"
    exit_code = None

    try:

        if not docker_status():
            raise RuntimeError("Docker is not running")

        command = [
            docker_command(),
            "run",
            "--rm",
            "-i",
            "--name", name,
            "--pull", "never",
            "--network", "none",
            "--memory", "512m",
            "--memory-swap", "512m",
            "--cpus", "1",
            "--pids-limit", "64",
            "--read-only",
            "--cap-drop", "ALL",
            "--security-opt",
            "no-new-privileges:true",
            "--user", "65534:65534",
            "--ipc", "none",
            "--log-driver", "none",
            "--ulimit", "nofile=256:256",
            "--ulimit", "fsize=8388608:8388608",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,nodev,size=64m",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            IMAGE,
            "python",
            "-u",
            "-c",
            BOOTSTRAP
        ]

        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            shell=False
        )

        def read_output():

            while True:

                chunk = process.stdout.read1(4096)

                if not chunk:
                    break

                remaining = MAX_OUTPUT - len(output)

                if remaining > 0:
                    output.extend(chunk[:remaining])

                if len(chunk) > remaining:
                    overflow.set()

        reader = threading.Thread(
            target=read_output,
            daemon=True
        )
        reader.start()

        payload = json.dumps(
            files,
            ensure_ascii=False
        ).encode("utf-8")

        def send_input():
            try:
                process.stdin.write(payload)
                process.stdin.close()
            except (OSError, ValueError):
                pass

        threading.Thread(
            target=send_input,
            daemon=True
        ).start()

        deadline = time.monotonic() + TIMEOUT

        while process.poll() is None:

            if overflow.is_set():
                status = "OUTPUT_LIMIT"
                break

            if time.monotonic() >= deadline:
                status = "TIMEOUT"
                break

            time.sleep(0.1)

        else:

            exit_code = process.returncode

            status = (
                "PASSED" if exit_code == 0
                else "NO_TESTS" if exit_code == 3
                else "FAILED" if exit_code == 1
                else "ERROR"
            )

    finally:

        cleanup_container(name)

        if process and process.poll() is None:
            process.kill()

        if process:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass

        if reader:
            reader.join(timeout=3)

        RUN_LOCK.release()

    if overflow.is_set():
        status = "OUTPUT_LIMIT"

    text = output.decode(
        "utf-8", errors="replace"
    )

    match = re.search(
        r"JARVIS_TESTS_RUN:\s*(\d+)", text
    )

    tests_run = int(match.group(1)) if match else 0

    if status == "PASSED" and tests_run == 0:
        status = "UNVERIFIED"

    return {
        "status": status,
        "exit_code": exit_code,
        "tests_run": tests_run,
        "seconds": round(
            time.monotonic() - start, 2
        ),
        "output": text,
        "container": name
    }


def demo_files():

    return {
        "calculator.py":
            "def add(a, b):\n"
            "    return a + b\n",

        "test_calculator.py":
            "import unittest\n"
            "from calculator import add\n\n"
            "class CalculatorTests(unittest.TestCase):\n"
            "    def test_add(self):\n"
            "        self.assertEqual(add(2, 3), 5)\n"
            "    def test_negative(self):\n"
            "        self.assertEqual(add(-2, 2), 0)\n"
            "    def test_zero(self):\n"
            "        self.assertEqual(add(0, 0), 0)\n"
    }
