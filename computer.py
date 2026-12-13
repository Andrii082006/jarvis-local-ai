
import os
import json
import re
import shutil
import subprocess
import unicodedata
import webbrowser
import psutil

from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT / "workspace"
LOG = ROOT / "computer_actions.jsonl"

SYSTEM32 = Path(
    os.environ.get("WINDIR", "C:/Windows")
) / "System32"

ACTIONS = {
    "calculator": "Kalkulator",
    "notepad": "Notatnik",
    "explorer": "Eksplorator plikow",
    "workspace": "Folder roboczy JARVISA",
    "vscode": "Visual Studio Code",
    "browser": "Przegladarka internetowa",
    "system": "Diagnostyka komputera",
    "gpu": "Diagnostyka GPU"
}


def normalize(text):
    text = unicodedata.normalize(
        "NFKD", text.lower()
    )

    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )

    return text.replace("\u0142", "l")


def detect_action(text):
    text = normalize(text).strip()

    text = re.sub(
        r"^(jarvis|jarwiz)[,:\s]+",
        "",
        text
    )

    text = text.rstrip(".!? ")

    commands = {
        "otworz kalkulator": "calculator",
        "uruchom kalkulator": "calculator",
        "otworz notatnik": "notepad",
        "uruchom notatnik": "notepad",
        "otworz eksplorator plikow": "explorer",
        "otworz folder roboczy": "workspace",
        "otworz workspace": "workspace",
        "otworz visual studio code": "vscode",
        "uruchom visual studio code": "vscode",
        "otworz vs code": "vscode",
        "otworz przegladarke": "browser",
        "uruchom przegladarke": "browser",
        "sprawdz stan komputera": "system",
        "sprawdz wykorzystanie procesora": "system",
        "sprawdz pamiec ram": "system",
        "sprawdz temperature gpu": "gpu",
        "sprawdz temperature karty graficznej": "gpu",
        "sprawdz karte graficzna": "gpu"
    }

    return commands.get(text)


def system_info():
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage(str(ROOT))

    return (
        f"CPU: {psutil.cpu_percent(interval=0.5)}%\n"
        f"RAM: {ram.percent}%\n"
        f"RAM used: {ram.used / 1024**3:.2f} GB\n"
        f"RAM total: {ram.total / 1024**3:.2f} GB\n"
        f"Disk free: {disk.free / 1024**3:.2f} GB"
    )


def gpu_info():
    executable = shutil.which("nvidia-smi")

    if not executable:
        raise RuntimeError("nvidia-smi not found")

    result = subprocess.run(
        [
            executable,
            "--query-gpu=name,temperature.gpu,"
            "utilization.gpu,memory.used,memory.total",
            "--format=csv,noheader"
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=True
    )

    return (
        "GPU | Temperature | Usage | VRAM\n"
        + result.stdout.strip()
    )


def open_vscode():
    local = Path(os.environ["LOCALAPPDATA"])
    program = Path(
        os.environ.get("ProgramFiles", "C:/Program Files")
    )

    candidates = [
        local / "Programs/Microsoft VS Code/Code.exe",
        program / "Microsoft VS Code/Code.exe"
    ]

    for executable in candidates:
        if executable.is_file():
            subprocess.Popen(
                [str(executable), str(ROOT)],
                shell=False
            )
            return "VS Code launch requested"

    raise FileNotFoundError("VS Code not found")


def write_log(action, status, result):
    entry = {
        "time": datetime.now().isoformat(),
        "action": action,
        "status": status,
        "result": str(result)
    }

    with LOG.open("a", encoding="utf-8") as file:
        file.write(
            json.dumps(entry, ensure_ascii=False) + "\n"
        )


def execute_action(action):
    if action not in ACTIONS:
        raise ValueError("Action not allowed")

    try:
        if action == "calculator":
            subprocess.Popen(
                [str(SYSTEM32 / "calc.exe")],
                shell=False
            )
            result = "Calculator launch requested"

        elif action == "notepad":
            subprocess.Popen(
                [str(SYSTEM32 / "notepad.exe")],
                shell=False
            )
            result = "Notepad launch requested"

        elif action == "explorer":
            os.startfile(str(ROOT))
            result = "Explorer launch requested"

        elif action == "workspace":
            os.startfile(str(WORKSPACE))
            result = "Workspace launch requested"

        elif action == "vscode":
            result = open_vscode()

        elif action == "browser":
            if not webbrowser.open(
                "https://www.google.com"
            ):
                raise RuntimeError(
                    "Browser launch failed"
                )

            result = "Browser launch requested"

        elif action == "system":
            result = system_info()

        elif action == "gpu":
            result = gpu_info()

    except Exception as error:
        write_log(action, "error", error)
        raise

    write_log(action, "ok", result)
    return result


def recent_actions(limit=20):
    if not LOG.exists():
        return []

    lines = LOG.read_text(
        encoding="utf-8"
    ).splitlines()

    return [
        json.loads(line)
        for line in reversed(lines[-limit:])
        if line.strip()
    ]
