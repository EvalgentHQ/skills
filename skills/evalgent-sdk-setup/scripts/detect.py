#!/usr/bin/env python3
"""Print what an Evalgent SDK setup needs to know about a project, as JSON.

Usage: python detect.py [project_dir]

Read-only and standard library only: it reads dependency files and scans Python sources for a
few patterns. It never imports the project, runs its code, or reads .env files. Its findings
are hints; confirm them by reading the files.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git", ".venv", "venv", "env", ".env", "node_modules", "__pycache__", ".tox", ".nox",
    ".mypy_cache", ".ruff_cache", ".pytest_cache", "build", "dist", "site-packages",
}
MAX_FILES = 2000
MAX_BYTES = 512_000

DEP_FILES = ["pyproject.toml", "setup.py", "setup.cfg", "Pipfile"]
LOCKFILES = {
    "uv.lock": "uv",
    "poetry.lock": "poetry",
    "Pipfile.lock": "pipenv",
    "pdm.lock": "pdm",
}

PATTERNS = {
    "pipecat_import": re.compile(r"^\s*(from|import)\s+pipecat\b", re.M),
    "livekit_import": re.compile(r"^\s*(from|import)\s+livekit\.agents\b", re.M),
    "pipecat_worker": re.compile(r"\b(PipelineWorker|PipelineTask)\s*\("),
    "livekit_entrypoint": re.compile(
        r"(async\s+def\s+entrypoint\s*\(|entrypoint_fnc\s*=|@\w+\.rtc_session|WorkerOptions\s*\()"
    ),
    "livekit_session_start": re.compile(r"\bsession\.start\s*\("),
    "main_guard": re.compile(r"""if\s+__name__\s*==\s*['"]__main__['"]"""),
    "load_dotenv": re.compile(r"\bload_dotenv\s*\("),
    "evalgent": re.compile(r"^\s*(from|import)\s+evalgent\b", re.M),
    "evalgent_sdk": re.compile(r"\bevalgent_sdk\b"),
    "otel": re.compile(
        r"(TracerProvider\s*\(|set_tracer_provider\s*\(|\blogfire\b|\blangfuse\b|setup_tracing\s*\()"
    ),
}

VERSION_RE = r"""(?<![\w-])["']?{name}(?![\w-])(\[[^\]]*\])?["']?\s*(?:=\s*["'])?\s*([<>=!~^][^"',\]\n;]*)?"""


def read(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_BYTES:
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def dep_spec(text: str, name: str) -> str | None:
    """The version spec given for a package in a dependency file, '' if unpinned."""
    m = re.search(VERSION_RE.format(name=re.escape(name)), text, re.I)
    if not m:
        return None
    return (m.group(2) or "").strip()


def installed_sdk(venv_dir: Path) -> dict[str, str]:
    """Versions of `evalgent` (new) and `evalgent_sdk` (old pre-release) installed in a venv."""
    found: dict[str, str] = {}
    site_dirs = list(venv_dir.glob("lib/python*/site-packages")) + list(venv_dir.glob("Lib/site-packages"))
    for site in site_dirs:
        for info in site.glob("*.dist-info"):
            name, _, version = info.name[: -len(".dist-info")].partition("-")
            key = re.sub(r"[-_.]+", "_", name).lower()
            if key in ("evalgent", "evalgent_sdk"):
                found[key] = version
    return found


def python_files(root: Path):
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            if name.endswith(".py"):
                yield Path(dirpath) / name
                count += 1
                if count >= MAX_FILES:
                    return


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        print(json.dumps({"error": f"not a directory: {root}"}))
        return 1

    dep_texts: dict[str, str] = {}
    for name in DEP_FILES:
        if (root / name).is_file():
            dep_texts[name] = read(root / name)
    for req in sorted(root.glob("requirements*.txt")) + sorted(root.glob("requirements/*.txt")):
        dep_texts[str(req.relative_to(root))] = read(req)

    lockfiles = [name for name in LOCKFILES if (root / name).is_file()]
    pyproject = dep_texts.get("pyproject.toml", "")
    if lockfiles:
        manager = LOCKFILES[lockfiles[0]]
    elif "[tool.poetry]" in pyproject:
        manager = "poetry"
    elif "Pipfile" in dep_texts:
        manager = "pipenv"
    else:
        manager = "pip"

    def declared(pkg: str) -> dict[str, str]:
        found = {}
        for fname, text in dep_texts.items():
            spec = dep_spec(text, pkg)
            if spec is not None:
                found[fname] = spec or "(unpinned)"
        return found

    requires_python = None
    m = re.search(r"""requires-python\s*=\s*["']([^"']+)["']""", pyproject)
    if m:
        requires_python = m.group(1)
    python_version_file = read(root / ".python-version").strip() or None
    docker_python = None
    dockerfile = root / "Dockerfile"
    if dockerfile.is_file():
        m = re.search(r"^\s*FROM\s+\S*python:(\S+)", read(dockerfile), re.M | re.I)
        if m:
            docker_python = m.group(1)

    hits: dict[str, list[str]] = {key: [] for key in PATTERNS}
    for path in python_files(root):
        text = read(path)
        if not text:
            continue
        rel = str(path.relative_to(root))
        for key, pattern in PATTERNS.items():
            if pattern.search(text):
                hits[key].append(rel)

    frameworks = []
    if declared("pipecat-ai") or hits["pipecat_import"]:
        frameworks.append("pipecat")
    if declared("livekit-agents") or hits["livekit_import"]:
        frameworks.append("livekit")

    entry_candidates: dict[str, list[str]] = {}
    if "pipecat" in frameworks:
        entry_candidates["pipecat_worker_built_in"] = hits["pipecat_worker"]
    if "livekit" in frameworks:
        entry_candidates["livekit_entrypoint_in"] = hits["livekit_entrypoint"]
        entry_candidates["livekit_session_start_in"] = hits["livekit_session_start"]
    entry_candidates["main_guard_in"] = hits["main_guard"]

    gitignore = read(root / ".gitignore")
    env_ignored = bool(re.search(r"^\s*/?\.env\s*$|^\s*\.env\*?\s*$", gitignore, re.M))

    venvs = []
    for name in (".venv", "venv", "env"):
        bindir = root / name / ("Scripts" if sys.platform == "win32" else "bin")
        if (root / name / "pyvenv.cfg").is_file():
            cfg = read(root / name / "pyvenv.cfg")
            venvs.append({
                "dir": name,
                "has_pip": any((bindir / exe).exists() for exe in ("pip", "pip.exe", "pip3")),
                "made_by_uv": bool(re.search(r"^\s*uv\s*=", cfg, re.M)),
                "installed": installed_sdk(root / name),
            })

    # Which SDK the project has: `evalgent` (current) or `evalgent_sdk` (old pre-release,
    # to be replaced by evalgent>=0.1.0b4).
    new_seen = bool(declared("evalgent") or hits["evalgent"]
                    or any("evalgent" in v["installed"] for v in venvs))
    old_seen = bool(declared("evalgent-sdk") or hits["evalgent_sdk"]
                    or any("evalgent_sdk" in v["installed"] for v in venvs))
    sdk_found = ("both" if new_seen and old_seen else "evalgent" if new_seen
                 else "evalgent_sdk" if old_seen else None)

    result = {
        "project_dir": str(root),
        "frameworks": frameworks,
        "declared_versions": {
            "pipecat-ai": declared("pipecat-ai"),
            "livekit-agents": declared("livekit-agents"),
            "evalgent": declared("evalgent"),
            "evalgent-sdk (old pre-release)": declared("evalgent-sdk"),
        },
        "python": {
            "running": ".".join(map(str, sys.version_info[:3])),
            "requires_python": requires_python,
            "python_version_file": python_version_file,
            "dockerfile_base": docker_python,
        },
        "package_manager": manager,
        "venvs": venvs,
        "lockfiles": lockfiles,
        "dependency_files": sorted(dep_texts),
        "entry_candidates": entry_candidates,
        "load_dotenv_in": hits["load_dotenv"],
        "sdk_found": sdk_found,
        "evalgent_already_in": hits["evalgent"],
        "evalgent_sdk_already_in (old pre-release)": hits["evalgent_sdk"],
        "opentelemetry_setup_in": hits["otel"],
        "env_file": {
            "dotenv_exists": (root / ".env").exists(),
            "env_example": [n for n in (".env.example", ".env.sample", "example.env")
                            if (root / n).exists()],
            "dotenv_in_gitignore": env_ignored,
        },
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
