"""Verify dependency availability before the shared engine packages or releases HA."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    manifest = Path("custom_components/tasso_tierregister/manifest.json")
    requirements = json.loads(manifest.read_text())["requirements"]
    with tempfile.TemporaryDirectory(prefix="tasso-dependency-") as destination:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "download",
                "--no-deps",
                "--no-cache-dir",
                "--dest",
                destination,
                *requirements,
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
