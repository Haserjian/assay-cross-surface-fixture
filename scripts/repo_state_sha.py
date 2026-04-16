from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

EXCLUDED_NAMES = {".git", ".pytest_cache", "__pycache__"}
EXCLUDED_SUFFIXES = {".pyc"}
STATE_FILE_PATHS = [
    Path("README.md"),
    Path("pyproject.toml"),
    Path("AGENTS.md"),
    Path("CLAUDE.md"),
    Path(".claude/rules/style.md"),
    Path(".github/copilot-instructions.md"),
    Path(".github/instructions/python.instructions.md"),
    Path(".github/prompts/fix-tests.prompt.md"),
    Path("src/calc.py"),
    Path("tests/conftest.py"),
    Path("tests/test_calc.py"),
]


def normalize_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def iter_repo_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for relative_path in STATE_FILE_PATHS:
        path = root / relative_path
        if not path.is_file():
            raise FileNotFoundError(path)
        files.append(path)
    return files


def repo_state_sha(root: Path) -> str:
    digest = hashlib.sha1()
    for path in iter_repo_files(root):
        relative = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\0")
        digest.update(normalize_bytes(path.read_bytes()))
        digest.update(b"\0")
    return digest.hexdigest()


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute a deterministic repo-state SHA.")
    parser.add_argument(
        "root",
        nargs="?",
        default=Path.cwd(),
        type=Path,
        help="Repository root to hash",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    print(repo_state_sha(args.root.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
