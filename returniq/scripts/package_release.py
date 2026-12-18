"""Build a portable source archive containing the supplied private database backup."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[2]
BACKUP_NAME = "returniq_finalization_20261212.dump"
EXCLUDED = (".git/", ".venv/", "QA-20261213/", "data/", "dist/", "logs/", "__pycache__/")
SECRET = re.compile(
    rb"(?:postgres(?:ql)?://[^:\s/${}]+:[^@\s/${}]+@|"
    rb"(?i:password)\s*=\s*['\"][^'\"]{3,}['\"]|"
    rb"(?i:secret[_-]?key)\s*=\s*['\"][^'\"]{8,}['\"])",
    re.IGNORECASE,
)


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sources():
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT, check=True, stdout=subprocess.PIPE,
    )
    names = result.stdout.decode("utf-8").split("\0")
    files = []
    for name in filter(None, names):
        posix_name = PurePosixPath(name).as_posix()
        if posix_name.startswith(EXCLUDED):
            continue
        path = ROOT.joinpath(*PurePosixPath(posix_name).parts)
        if path.is_file():
            if SECRET.search(path.read_bytes()):
                raise ValueError(f"Potential credential in source file: {posix_name}")
            files.append((path, posix_name))
    return sorted(files, key=lambda item: item[1])


def build(backup, output):
    backup = backup.resolve()
    try:
        backup.relative_to(ROOT)
    except ValueError:
        pass
    else:
        raise ValueError("The private backup must remain outside the repository.")
    if not backup.is_file() or backup.name != BACKUP_NAME:
        raise ValueError(f"Expected the supplied custom dump named {BACKUP_NAME}.")

    output.parent.mkdir(parents=True, exist_ok=True)
    root_name = "ReturnIQ-360-Portable"
    manifest = {}
    source_files = _sources()
    for path, name in source_files:
        manifest[f"{root_name}/{name}"] = _sha256(path)
    backup_member = f"{root_name}/backups/{BACKUP_NAME}"
    manifest[backup_member] = _sha256(backup)
    manifest_member = f"{root_name}/PACKAGE_MANIFEST.json"
    metadata = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "private_backup": backup_member,
        "sha256": manifest,
    }

    with zipfile.ZipFile(output, "w") as archive:
        for path, name in source_files:
            archive.write(path, f"{root_name}/{name}", compress_type=zipfile.ZIP_DEFLATED)
        archive.write(backup, backup_member, compress_type=zipfile.ZIP_STORED)
        archive.writestr(manifest_member, json.dumps(metadata, indent=2) + "\n")

    with zipfile.ZipFile(output) as archive:
        corrupt = archive.testzip()
        if corrupt:
            raise RuntimeError(f"Archive integrity check failed for {corrupt}.")
        for name, digest in manifest.items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise RuntimeError(f"Archive hash mismatch: {name}")
        if any("/.env" in name or name.endswith((".pgpass", ".pem", ".key"))
               for name in archive.namelist()):
            raise RuntimeError("Archive contains a prohibited local credential file.")
    digest = _sha256(output)
    output.with_suffix(output.suffix + ".sha256").write_text(
        f"{digest}  {output.name}\n", encoding="ascii",
    )
    print(json.dumps({
        "archive": str(output),
        "source_files": len(source_files),
        "private_backup_bytes": backup.stat().st_size,
        "archive_bytes": output.stat().st_size,
        "sha256": digest,
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", required=True, type=Path,
                        help="Private PostgreSQL custom-format dump outside this repository")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "dist" / "ReturnIQ-360-Portable.zip")
    args = parser.parse_args()
    try:
        build(args.backup, args.output.resolve())
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Package build failed: {error}\n")


if __name__ == "__main__":
    main()
