
import ast
import re
import hashlib

from datetime import datetime


RISKY_MODULES = {
    "subprocess",
    "socket",
    "ctypes",
    "winreg",
    "paramiko",
    "shutil",
    "os"
}


RISKY_CALLS = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "system",
    "popen",
    "remove",
    "unlink",
    "rmtree",
    "Popen"
}


def extract_python(text):

    return re.findall(
        r"```(?:python|py)[ \t]*\r?\n(.*?)```",
        text,
        flags=re.DOTALL | re.IGNORECASE
    )


def inspect_block(code):

    result = {
        "syntax": False,
        "functions": [],
        "tests": [],
        "warnings": [],
        "error": ""
    }

    try:
        tree = ast.parse(code)
        compile(tree, "<generated>", "exec")

    except (SyntaxError, ValueError) as error:
        result["error"] = str(error)
        return result

    result["syntax"] = True

    for node in ast.walk(tree):

        if isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef)
        ):

            result["functions"].append(node.name)

            if node.name.startswith("test_"):
                result["tests"].append(node.name)

        elif isinstance(node, ast.Import):

            for alias in node.names:

                root = alias.name.split(".")[0]

                if root in RISKY_MODULES:
                    result["warnings"].append(
                        "Review import: " + alias.name
                    )

        elif isinstance(node, ast.ImportFrom):

            root = (node.module or "").split(".")[0]

            if root in RISKY_MODULES:
                result["warnings"].append(
                    "Review import: " + root
                )

        elif isinstance(node, ast.Call):

            name = ""

            if isinstance(node.func, ast.Name):
                name = node.func.id

            elif isinstance(node.func, ast.Attribute):
                name = node.func.attr

            if name in RISKY_CALLS:
                result["warnings"].append(
                    "Review function call: " + name
                )

    result["warnings"] = sorted(
        set(result["warnings"])
    )

    return result


def audit_task(task):

    final = task["steps"][-1].get("result", "")

    final_blocks = extract_python(final)

    specialist_blocks = []

    for step in task["steps"][:-1]:

        for block in extract_python(
            step.get("result", "")
        ):

            specialist_blocks.append({
                "agent": step["agent"],
                "code": block
            })

    checks = [
        inspect_block(block)
        for block in final_blocks
    ]

    final_tests = sum(
        len(item["tests"])
        for item in checks
    )

    syntax_errors = [
        item["error"]
        for item in checks
        if not item["syntax"]
    ]

    warnings = sorted({
        warning
        for item in checks
        for warning in item["warnings"]
    })

    goal = task["goal"].lower()

    expects_python = "python" in goal

    expects_tests = any(
        word in goal
        for word in [
            "testy",
            "testow",
            "test",
            "unittest",
            "pytest"
        ]
    )

    issues = []

    if expects_python and not final_blocks:
        issues.append(
            "Missing Python code in final report."
        )

    if expects_tests and final_tests == 0:
        issues.append(
            "No recognizable test functions."
        )

    if syntax_errors:
        issues.append(
            "Python syntax errors detected."
        )

    if final.count("```") % 2:
        issues.append(
            "Unbalanced Markdown code fences."
        )

    return {
        "task_id": task["id"],
        "checked_at": datetime.now().isoformat(),
        "final_blocks": len(final_blocks),
        "specialist_blocks": len(specialist_blocks),
        "test_functions": final_tests,
        "syntax_errors": syntax_errors,
        "warnings": warnings,
        "issues": issues,
        "status": (
            "NEEDS_REVIEW"
            if issues or warnings
            else "STATIC_CHECKS_OK"
        ),
        "runtime_tested": False,
        "sha256": hashlib.sha256(
            final.encode("utf-8")
        ).hexdigest(),
        "recovered_code": specialist_blocks
    }


# JARVIS_SMART_VALIDATOR_V094

import sys

_original_audit_task = audit_task


def discover_modules(blocks):

    modules = set()

    for block in blocks:

        matches = re.findall(
            r"(?m)^\s*#\s*(?:[\w-]+[/\\])*"
            r"([a-zA-Z_]\w*)\.py\s*$",
            block
        )

        modules.update(matches)

    return modules


def analyze_dependencies(blocks):

    provided = discover_modules(blocks)

    standard = set(sys.stdlib_module_names)
    standard.update(sys.builtin_module_names)

    missing = set()
    unused = set()
    problems = set()

    for number, block in enumerate(blocks, 1):

        try:
            tree = ast.parse(block)
        except SyntaxError:
            continue

        used_names = {
            node.id
            for node in ast.walk(tree)
            if isinstance(node, ast.Name)
            and isinstance(node.ctx, ast.Load)
        }

        for node in ast.walk(tree):

            imports = []

            if isinstance(node, ast.Import):

                for alias in node.names:

                    root = alias.name.split(".")[0]

                    imports.append((
                        root,
                        alias.asname or root
                    ))

            elif isinstance(node, ast.ImportFrom):

                root = (node.module or "").split(".")[0]

                if root == "__future__":
                    continue

                for alias in node.names:

                    imports.append((
                        root,
                        alias.asname or alias.name
                    ))

            for root, name in imports:

                if (
                    root
                    and root not in standard
                    and root not in provided
                ):
                    missing.add(root)

                if (
                    name != "*"
                    and name not in used_names
                ):
                    unused.add(
                        f"Block {number}: {name}"
                    )

            if isinstance(node, ast.Call):

                function = ""

                if isinstance(node.func, ast.Name):
                    function = node.func.id

                elif isinstance(node.func, ast.Attribute):
                    function = node.func.attr

                if function == "patch" and node.args:

                    target = node.args[0]

                    if (
                        isinstance(target, ast.Constant)
                        and isinstance(target.value, str)
                    ):

                        valid = re.fullmatch(
                            r"[A-Za-z_]\w*"
                            r"(?:\.[A-Za-z_]\w*)+",
                            target.value
                        )

                        if not valid:
                            problems.add(
                                f"Block {number}, "
                                f"line {node.lineno}: "
                                f"Invalid patch target: "
                                f"{target.value}"
                            )

    return {
        "provided_modules": sorted(provided),
        "unresolved_dependencies": sorted(missing),
        "unused_imports": sorted(unused),
        "test_problems": sorted(problems)
    }


def audit_task(task):

    report = _original_audit_task(task)

    final = task["steps"][-1].get("result", "")

    blocks = extract_python(final)

    dependencies = analyze_dependencies(blocks)

    report["dependencies"] = dependencies

    for name in dependencies["unresolved_dependencies"]:

        report["warnings"].append(
            "Dependency not supplied in report: "
            + name
        )

    for name in dependencies["unused_imports"]:

        report["warnings"].append(
            "Potentially unused import: " + name
        )

    for problem in dependencies["test_problems"]:

        report["issues"].append(problem)

    report["warnings"] = sorted(
        set(report["warnings"])
    )

    report["issues"] = sorted(
        set(report["issues"])
    )

    report["status"] = (
        "NEEDS_REVIEW"
        if report["issues"] or report["warnings"]
        else "STATIC_CHECKS_OK"
    )

    report["runtime_tested"] = False

    return report

