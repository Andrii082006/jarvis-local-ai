# Changelog

## 1.0.0 - 2026-12-13

First official release of JARVIS Local AI.

### Features

- Six AI agent roles
- Local Ollama inference
- Qwen3 4B Instruct support
- FAST and DEEP processing
- Persistent SQLite memory
- Document generation and analysis
- Speech recognition and synthesis
- Controlled Windows computer actions
- Autonomous task execution
- Task scheduler
- Static code quality validation
- Restricted Docker sandbox
- Code repair workflow
- Internet research and citation validation
- Hardware and service monitoring
- Windows desktop launcher
- Backup and restore with checksums

### Fixes

- SQLite connection cleanup on Windows
- Internet news routing
- Polish query normalization
- Streamlit width parameter migration
- Consistent application version labels

### Validation

- 14 regression tests passed
- 14 isolated module imports passed
- 17 application modules syntax checked
- 80 pinned dependencies installed
- No dependency conflicts detected
- Backup creation and restoration tested

### Known limitations

- Windows-focused implementation
- Limited local model reasoning capacity
- Internet citations require factual verification
- Sandbox isolation is not absolute
- Generated code requires human review
- Automated repair tests can be manipulated
- Backups are not encrypted
- Full independent security audit not performed
