from pathlib import Path
from datetime import datetime
import subprocess
import sys
import json
import hashlib
import zipfile

import quality as qc
import repair_loop as rl
import internet_pro as ip
import system_monitor as sm
import sandbox as sb

results = []

def test(name, fn):
    try:
        fn()
        results.append({"name": name, "status": "PASSED"})
        print("[PASS]", name)
    except Exception as error:
        results.append({
            "name": name,
            "status": "FAILED",
            "error": repr(error)
        })
        print("[FAIL]", name, repr(error))

def syntax_test():
    for line in Path(".gitignore").read_text(
        encoding="utf-8-sig"
    ).splitlines():
        if line.startswith("!/") and line.endswith(".py"):
            path = Path(line[2:])
            compile(
                path.read_text(encoding="utf-8-sig"),
                str(path), "exec"
            )

def version_test():
    assert Path("VERSION").read_text().strip() == "1.0.0"

def dependencies_test():
    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        check=True
    )

def privacy_test():
    private = [
        ".env", "jarvis_memory.db",
        "profile.json", "computer_actions.jsonl",
        "launcher_state.json", "workspace/",
        "backups/", "tasks/", "queue/",
        "voices/", ".venv/"
    ]
    for name in private:
        result = subprocess.run(
            ["git", "check-ignore", "-q", name]
        )
        assert result.returncode == 0, name

def quality_test():
    assert qc.inspect_block("print(123)")["syntax"]
    assert not qc.inspect_block("if True")["syntax"]
    assert qc.inspect_block(
        "def test_example():\n    assert True"
    )["tests"]
    assert qc.inspect_block(
        "import os\nos.system('test')"
    )["warnings"]

def citations_test():
    assert ip.normalize_citations(
        "Information (id 1)."
    ) == "Information [1]."
    assert ip.validate_citations(
        "Information [1].", 1
    )["valid"]
    assert not ip.validate_citations(
        "Information [99].", 5
    )["valid"]

def internet_test():
    assert ip.detect_search_mode(
        "Latest AI news"
    ) == "news"
    assert ip.detect_period(
        "Aktualnosci z ostatnich 30 dni"
    ) == 30
    assert ip.detect_search_mode(
        "Python documentation"
    ) == "web"
    assert ip.detect_period(
        "Latest AI news today"
    ) == 1

def backup_test():
    archives = sorted(
        Path("backups/releases").glob("JARVIS_*.zip")
    )
    assert archives

    with zipfile.ZipFile(archives[-1]) as archive:
        assert archive.testzip() is None

        manifest = json.loads(
            archive.read("_jarvis_backup_manifest.json")
        )

        assert manifest

        for item in manifest:
            content = archive.read(item["file"])
            assert hashlib.sha256(
                content
            ).hexdigest() == item["sha256"]

def protection_test():
    session = rl.create_session(
        rl.demo_files(),
        "Regression test"
    )
    rl.verify_tests(session, session["current"])

    changed = dict(session["current"])
    changed["test_calculator.py"] = "pass"

    try:
        rl.verify_tests(session, changed)
    except ValueError:
        return

    raise AssertionError("Protected tests modified")

def monitor_test():
    data = sm.system_snapshot()
    assert 0 <= data["cpu"]["usage"] <= 100
    assert 0 <= data["ram"]["usage"] <= 100
    assert data["disk"]["free"] >= 0

def ollama_test():
    assert sm.ollama_status()["online"]

def worker_test():
    data = sm.worker_status()
    assert data["count"] <= 1

def sandbox_test():
    assert sb.docker_status()
    result = sb.run_tests(sb.demo_files())
    assert result["status"] == "PASSED", result
    assert result["tests_run"] == 3

def repair_test():
    session = rl.create_session(
        rl.demo_files(), "Repair calculator"
    )

    original_hash = session["tests_hash"]

    result = rl.execute_tests(session)
    assert result["status"] == "FAILED"
    assert session["status"] == "REPAIR_REQUIRED"

    def mock_complete(agent, prompt):
        return json.dumps({
            "calculator.py":
                "def add(a, b):\n"
                "    return a + b\n"
        })

    rl.propose_repair(session, mock_complete)
    rl.approve_repair(session)

    result = rl.execute_tests(session)

    assert result["status"] == "PASSED"
    assert result["tests_run"] == 3
    assert session["tests_hash"] == original_hash
    assert session["attempts"] == 1

    rl.verify_tests(session, session["current"])

print("=" * 55)
print("JARVIS FINAL REGRESSION TESTS")
print("=" * 55)

test("Python syntax", syntax_test)
test("Release version", version_test)
test("Python dependencies", dependencies_test)
test("Private file protection", privacy_test)
test("Quality validator", quality_test)
test("Citation validation", citations_test)
test("Internet router", internet_test)
test("Backup integrity", backup_test)
test("Protected tests", protection_test)
test("Hardware monitor", monitor_test)
test("Ollama connection", ollama_test)
test("Worker duplication", worker_test)
test("Docker sandbox", sandbox_test)
test("Repair loop with mocked AI", repair_test)

passed = sum(
    item["status"] == "PASSED"
    for item in results
)

failed = len(results) - passed

report = {
    "version": Path("VERSION").read_text().strip(),
    "timestamp": datetime.now().isoformat(),
    "total": len(results),
    "passed": passed,
    "failed": failed,
    "tests": results
}

Path("workspace").mkdir(exist_ok=True)

Path("workspace/final_regression_report.json").write_text(
    json.dumps(report, indent=2),
    encoding="utf-8"
)

print("=" * 55)
print("TOTAL:", len(results))
print("PASSED:", passed)
print("FAILED:", failed)

if failed:
    print("STATUS: NEEDS REVIEW")
    sys.exit(1)

print("STATUS: ALL REGRESSION TESTS PASSED")

