from pathlib import Path
from datetime import datetime
import zipfile
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def main():

    archives = sorted(
        (ROOT / "backups" / "releases").glob("JARVIS_*.zip"),
        reverse=True
    )

    if not archives:
        print("No backups found.")
        return

    for index, path in enumerate(archives, 1):
        print(f"{index}. {path.name}")

    choice = int(input("Backup number: "))

    if not 1 <= choice <= len(archives):
        raise ValueError("Invalid backup number")

    target = (
        ROOT / "backups" / "restored" /
        datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    )

    target.mkdir(parents=True, exist_ok=False)

    with zipfile.ZipFile(archives[choice - 1]) as archive:

        manifest = json.loads(
            archive.read("_jarvis_backup_manifest.json")
        )

        for item in manifest:

            destination = (target / item["file"]).resolve()

            if not destination.is_relative_to(target.resolve()):
                raise RuntimeError("Unsafe archive path")

            content = archive.read(item["file"])

            if hashlib.sha256(content).hexdigest() != item["sha256"]:
                raise RuntimeError("Checksum mismatch")

            destination.parent.mkdir(
                parents=True, exist_ok=True
            )

            destination.write_bytes(content)

    print("[OK] Backup verified and extracted.")
    print("[OK] Restore folder:", target)
    print("Live JARVIS files were not overwritten.")
    print("Review files before copying them into the project.")


if __name__ == "__main__":
    main()
