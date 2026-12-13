# Security

## Supported release

JARVIS Local AI 1.0.0.

## Operating assumptions

JARVIS is intended for local personal use.

The Streamlit dashboard binds to 127.0.0.1.
Do not expose it directly to the public internet.

Review generated code and autonomous tasks before
allowing actions with real-world consequences.

## Private information

Never commit:

- .env files
- API credentials
- SQLite memory databases
- User profiles
- Workspace documents
- Task queues
- Action logs
- Backups

Backups may contain sensitive information and are
not encrypted.

## Sandbox

Docker limits network access, memory, CPU usage,
process counts and Linux privileges.

These restrictions reduce risk but do not guarantee
complete isolation from malicious code.

## AI limitations

Model outputs and cited information require review.
A successful test does not prove that generated
software is correct or secure.

## Vulnerability reporting

Report suspected vulnerabilities privately to
the repository owner where possible.

Do not publish credentials or personal data
in public issue reports.

## Audit status

Static checks and selected sensitive functions
have been reviewed. No independent comprehensive
security audit has been performed.
