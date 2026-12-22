"""Export the committed project, excluding local data and previous QA reports."""
from pathlib import Path
import subprocess
import zipfile


def main():
    root = Path(__file__).resolve().parents[2]
    archive = root / "dist" / "ReturnIQ-360.zip"
    archive.parent.mkdir(exist_ok=True)
    subprocess.run(["git", "archive", "--format=zip", "--prefix=ReturnIQ-360/",
                    "-o", str(archive), "HEAD"], cwd=root, check=True)
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() or "ReturnIQ-360/start.ps1" not in bundle.namelist():
            raise RuntimeError("Archive verification failed")
    print(archive)


if __name__ == "__main__":
    main()
