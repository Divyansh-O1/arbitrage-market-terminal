"""Basic pre-publication scan for accidental secrets and unsafe trading calls."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
BLOCKED_NAMES = {".env", "secrets.toml"}
TEXT_SUFFIXES = {".py", ".txt", ".md", ".toml", ".ini", ".bat", ".json", ".yaml", ".yml", ".cfg"}
SKIP_DIRS = {".venv", "venv", "__pycache__", ".git", ".pytest_cache"}
SECRET_PATTERNS = [
    re.compile(r"(?i)(?:api[_-]?secret|secret[_-]?key|password|access[_-]?token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)\b(?:sk|pk)_(?:live|test)_[A-Za-z0-9]{16,}\b"),
]
UNSAFE_CALL = re.compile(r"\.(?:create_order|create_market_order|create_limit_order|cancel_order|fetch_balance|withdraw|transfer)\s*\(")


def should_skip(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.parts)


def run_checks() -> int:
    problems = []
    scanned = 0
    for path in ROOT.rglob("*"):
        if not path.is_file() or should_skip(path):
            continue
        if path.name in BLOCKED_NAMES or (path.name.startswith(".env.") and path.name != ".env.example"):
            problems.append(f"Blocked secret file present: {path.relative_to(ROOT)}")
            continue
        if path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}:
            problems.append(f"Potential private-key file present: {path.relative_to(ROOT)}")
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        scanned += 1
        for pattern in SECRET_PATTERNS:
            if pattern.search(content):
                problems.append(f"Possible secret pattern in {path.relative_to(ROOT)}")
                break
        if path.suffix.lower() == ".py" and UNSAFE_CALL.search(content):
            problems.append(f"Potential private/trading API call in {path.relative_to(ROOT)}")

    if problems:
        for problem in problems:
            print("FAIL:", problem)
        return 1
    print(f"PASS: scanned {scanned} text files; no obvious secrets or private/trading calls found.")
    print("NOTE: this is a basic source scan, not a complete security audit.")
    return 0


if __name__ == "__main__":
    sys.exit(run_checks())
