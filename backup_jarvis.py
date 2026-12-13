# JARVIS_BACKUP_FIX_V0991
from contextlib import closing
from pathlib import Path
from datetime import datetime
import zipfile
import sqlite3
import tempfile
import shutil
import json
import hashlib

ROOT = Path(__file__).resolve().parent

DEST = ROOT / "backups" / "releases"

EXCLUDED = {
    ".venv", "venv", ".git", "__pycache__",
    "backups", "node_modules", ".ollama",
    "models", ".cache", "logs", "secrets"
}

EXTENSIONS = {
    ".py", ".ps1", ".bat", ".cmd",
    ".md", ".txt", ".json", ".toml",
    ".yaml", ".yml", ".ini", ".cfg",
    ".html", ".css", ".js", ".sql",
    ".db", ".sqlite", ".sqlite3"
}


def allowed(path):

    relative = path.relative_to(ROOT)

    if any(part.lower() in EXCLUDED for part in relative.parts):
        return False

    if any(part.startswith(".") for part in relative.parts):
        return False

    name = path.name.lower()

    if any(word in name for word in [
        "secret", "credential", "token",
        "api_key", "password"
    ]):
        return False

    if name == "launcher_state.json":
        return False

    return (
        path.suffix.lower() in EXTENSIONS
        or relative.parts[0] == "workspace"
    )


def main():

    print("JARVIS BACKUP v1.0.0")
    print("Includes source code, local memory and workspace.")
    print("Archive may contain private information.")
    print("Stop active tasks before making a backup.")

    if input("Continue? (tak/nie): ").strip().lower() != "tak":
        return

    DEST.mkdir(parents=True, exist_ok=True)

    files = [
        path for path in ROOT.rglob("*")
        if path.is_file()
        and not path.is_symlink()
        and path.resolve().is_relative_to(ROOT)
        and allowed(path)
    ]

    required = sum(path.stat().st_size for path in files)

    free = shutil.disk_usage(DEST).free

    if free < required * 2 + 100 * 1024**2:
        raise RuntimeError("Not enough disk space for backup")

    target = DEST / (
        "JARVIS_" +
        datetime.now().strftime("%Y%m%d_%H%M%S_%f") +
        ".zip"
    )

    partial = target.with_suffix(".partial")

    manifest = []

    try:

        with tempfile.TemporaryDirectory() as temp:

            with zipfile.ZipFile(
                partial,
                "w",
                compression=zipfile.ZIP_DEFLATED,
                compresslevel=3
            ) as archive:

                for index, path in enumerate(files):

                    relative = path.relative_to(ROOT).as_posix()
                    source = path

                    if path.suffix.lower() in {
                        ".db", ".sqlite", ".sqlite3"
                    }:

                        source = Path(temp) / f"database_{index}.db"

                        with closing(sqlite3.connect(
                            path.as_uri() + "?mode=ro",
                            uri=True,
                            timeout=5
                        )) as origin:

                            with closing(sqlite3.connect(source)) as copy:

                                origin.backup(copy)

                    digest = hashlib.sha256()

                    with source.open("rb") as stream:
                        for chunk in iter(
                            lambda: stream.read(1024 * 1024),
                            b""
                        ):
                            digest.update(chunk)

                    archive.write(source, relative)

                    manifest.append({
                        "file": relative,
                        "sha256": digest.hexdigest()
                    })

                archive.writestr(
                    "_jarvis_backup_manifest.json",
                    json.dumps(manifest, indent=2)
                )

        with zipfile.ZipFile(partial) as archive:

            if archive.testzip() is not None:
                raise RuntimeError("ZIP integrity check failed")

        partial.replace(target)

        print("[OK] Files:", len(manifest))
        print("[OK] Backup:", target)
        print("[OK] Size MB:", round(
            target.stat().st_size / 1024**2, 2
        ))

    except Exception:

        partial.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    main()
