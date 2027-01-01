"""Run the WinGet site PR checks on a temporary copy of the working files."""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]


def copy_inputs(root: Path, work: Path) -> None:
    # prepare_site.ps1 replaces _site and api/data. Never reuse either output.
    for name in (
        "index.html", "source.json", "information.json", "staticwebapp.config.json",
        "index.json", "scripts/prepare_site.ps1", "tests/site-payload.test.js",
    ):
        destination = work / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, destination)
    shutil.copytree(root / "packageManifests", work / "packageManifests")
    shutil.copytree(
        root / "api", work / "api",
        ignore=shutil.ignore_patterns("data", "node_modules", ".env*", "local.settings.json"),
    )


def run(work: Path, env: dict, tool: str, *args: str) -> None:
    print("+", tool, *args, flush=True)
    executable = shutil.which(tool)
    if not executable:
        raise FileNotFoundError(f"{tool} is required on PATH")
    subprocess.run([executable, *args], cwd=work, env=env, check=True)


def check_site(root: Path) -> None:
    with TemporaryDirectory(prefix="winget-check-") as directory:
        work = Path(directory).resolve()
        copy_inputs(root, work)
        env = os.environ.copy()
        env.pop("WEBSITE_HOSTNAME", None)  # No remote manifest fallback.
        env["WINGET_DATA_ROOT"] = str(work)
        run(work, env, "npm", "--prefix", "api", "test")
        del env["WINGET_DATA_ROOT"]
        run(work, env, "pwsh", "-NoProfile", "-NonInteractive", "-File", "./scripts/prepare_site.ps1")
        run(work, env, "node", "--test", "tests/site-payload.test.js")


if __name__ == "__main__":
    try:
        check_site(ROOT)
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except OSError as error:
        sys.exit(f"Site check failed: {error}")
