# J.A.R.V.I.S. Local AI

Local multi-agent AI assistant for Windows.

Version: 1.0.0

## Overview

JARVIS is a local AI assistant built with Python,
Streamlit, Ollama and a Qwen3 4B Instruct model.

The project focuses on local inference, persistent
memory, task orchestration, document generation,
voice interaction and controlled code testing.

Local inference does not require paid API calls.

## AI agents

| Agent | Role |
|---|---|
| JARVIS | Main assistant and orchestration |
| ATHENA | Research and analysis |
| ATLAS | Data and analytical tasks |
| HEPHAESTUS | Software development |
| HERMES | Communication and documentation |
| ARGUS | Quality and safety review |

## Features

- Local AI chat
- FAST and DEEP processing modes
- SQLite conversation memory
- Document generation and analysis
- Voice recognition and synthesis
- Computer control
- Autonomous task execution
- Task scheduling
- Static code quality review
- Docker-based Python testing
- Controlled code repair
- Internet research with source references
- Hardware and service monitoring
- Windows desktop launcher
- Backup and restore

## Development environment

- Windows 11
- Python 3.14.3
- NVIDIA RTX 4050 Laptop GPU
- Intel Core i7-13620H
- 16 GB RAM
- Ollama
- Docker Desktop for sandbox testing

These are development machine specifications,
not verified minimum hardware requirements.

## Installation

Install Python, Ollama and Git.
Docker Desktop is needed for sandbox testing.

Create the Python environment:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Download the local model:

```powershell
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Start the application:

```powershell
powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\start_jarvis.ps1
```

Open the dashboard:

http://127.0.0.1:8501

For sandbox functionality, start Docker Desktop
and download the Python sandbox image:

```powershell
docker pull python:3.12-slim
```

Additional voice model files and local configuration
may be required. They are not included in the repository.

## Privacy and security

Private memory, user profiles, generated documents,
API keys, action logs, task data and backups
must not be committed.

Internet queries are sent to external search providers.

Generated code requires review before execution.
Docker isolation reduces risk but is not absolute.

Source citations do not guarantee factual accuracy.

## Backup and restore

Use backup_jarvis.py and restore_jarvis.py.

Backups may contain private information and are
not encrypted.

## Release status

First official release.

Validated on Windows 11 with Python 3.14.3.
14 regression tests passed.
14 isolated project imports passed.
Clean dependency installation passed.

Experimental personal AI assistant. Not certified for production or high-risk use.

## Author

Andrii

