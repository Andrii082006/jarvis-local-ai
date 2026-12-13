# JARVIS Local v1.0.0

## Architecture

- Windows 11
- Python and Streamlit
- Ollama local inference
- Qwen3 4B Instruct
- Six AI agent roles
- SQLite memory
- Docker isolated Python testing
- Autonomous worker and task scheduler
- Internet research and voice modules

## Start

Run start_jarvis.ps1 or use the desktop shortcut.

Dashboard: http://127.0.0.1:8501

## Docker

Use start_jarvis.ps1 -Docker when sandbox testing is needed.
Check Docker readiness in SYSTEM MONITOR.

## Stop

Finish active tasks and use stop_jarvis.ps1.
This stops processes recorded by the launcher.
Processes started elsewhere are not managed.

## Backup

Run backup_jarvis.py with the virtual environment Python.
Stop active work first.

The archive excludes the virtual environment, model folders,
hidden files and common credential filenames.
Backups contain private memory and workspace data.
Review before sharing. They are not encrypted.

## Restore

Run restore_jarvis.py and select an archive.
Files are verified and extracted into a separate directory.
Review them before replacing live project files.

## Limitations

AI output can be inaccurate.
Citation numbers do not establish factual correctness.
Generated code requires review and testing.
Sandbox isolation reduces risk but is not absolute.
Internet queries are sent to external providers.
