"""Run the Week 5-6 matching and feature-freeze regression without touching shared data.

Usage: <QA python> e2e/scripts/week5-6-qa.py [--postgres]

Suites (all from backend/ as working directory):
  1. engine    - backend/ai_matching/tests (FastAPI engine unit/API tests)
  2. django    - every collected backend app suite plus the readiness/demand
                 tests.py files (NEW-10), Week 4/5/6 QA files and QA controls

SQLite uses pytest-django's in-memory test database. --postgres requires an
explicit DATABASE_URL pointing at an isolated synthetic server with CREATEDB.
Raw logs/JUnit stay in ignored .cache/; summary.json holds names/statuses only.
"""

import argparse
import json
import os
import secrets
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--postgres", action="store_true")
args = parser.parse_args()
env = os.environ.copy()
if args.postgres and not env.get("DATABASE_URL", "").startswith(
    ("postgresql://", "postgres://")
):
    parser.error("--postgres requires an isolated PostgreSQL DATABASE_URL")
if not args.postgres:
    env["DATABASE_URL"] = ""
env.update(
    {
        "PYTHON_DOTENV_DISABLED": "1",
        "DEBUG": "False",
        "SECRET_KEY": secrets.token_urlsafe(48),
        "ALLOWED_HOSTS": "testserver,localhost,127.0.0.1",
        "REQUIRE_ENGINE_TESTS": "1",
    }
)
stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
evidence = ROOT / ".cache" / "qa-week5-6" / stamp
evidence.mkdir(parents=True, exist_ok=False)

# Listed per app: pytest drops an explicit file that lies under a directory argument
# already given, so "apps" plus "apps/readiness/tests.py" would silently skip NEW-10 files.
DJANGO_TARGETS = [
    "apps/accounts/tests",
    "apps/registry/tests",
    "apps/matching/tests",
    "apps/dashboard/tests",
    "apps/audit/tests",
    "apps/readiness/tests.py",
    "apps/demand/tests.py",
    "../e2e/backend/test_controls.py",
    "../e2e/backend/test_week4_workflows.py",
    "../e2e/backend/test_week5_matching.py",
    "../e2e/backend/test_week6_regression.py",
]
SUITES = {
    "engine": ["ai_matching/tests"],
    "django": ["--ds=config.settings", *DJANGO_TARGETS],
}
database_url = env.get("DATABASE_URL", "")
SECRETS = [
    v for v in (env["SECRET_KEY"], database_url, urlsplit(database_url).password) if v
]


def redact(text):
    for value in SECRETS:
        text = text.replace(value, "[REDACTED]")
    return text


def cases_from(junit):
    cases = []
    if not junit.exists():
        return cases
    for case in ET.parse(junit).iter("testcase"):
        outcome, detail = "passed", ""
        for tag in ("failure", "error", "skipped"):
            node = case.find(tag)
            if node is not None:
                outcome = {"failure": "failed", "error": "error", "skipped": "blocked"}[
                    tag
                ]
                detail = redact(node.attrib.get("message", ""))[:300]
                break
        cases.append(
            {
                "suite": case.attrib.get("classname", ""),
                "test": case.attrib["name"],
                "outcome": outcome,
                "detail": detail,
            }
        )
    return cases


results, exit_code = {}, 0
for name, targets in SUITES.items():
    junit = evidence / f"{name}.xml"
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-p",
        "no:cacheprovider",
        "--tb=short",
        "-q",
        "-rs",
        *targets,
        f"--junitxml={junit}",
    ]
    run = subprocess.run(
        command,
        cwd=ROOT / "backend",
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    (evidence / f"{name}.txt").write_text(
        redact(run.stdout + run.stderr), encoding="utf-8"
    )
    cases = cases_from(junit)
    results[name] = {
        "command": "python -m pytest " + " ".join(targets),
        "exit_code": run.returncode,
        "counts": {
            k: sum(c["outcome"] == k for c in cases)
            for k in ("passed", "failed", "blocked", "error")
        },
        "cases": cases,
    }
    exit_code = exit_code or run.returncode
    print(f"[{name}] exit={run.returncode} {results[name]['counts']}")

git = lambda *a: subprocess.check_output(["git", *a], cwd=ROOT, text=True).strip()
summary = {
    "executed_utc": datetime.now(UTC).isoformat(),
    "head_sha": git("rev-parse", "HEAD"),
    "branch": git("branch", "--show-current"),
    "uncommitted_changes": bool(git("status", "--porcelain")),
    "database": "postgresql" if args.postgres else "sqlite in-memory",
    "python": sys.version.split()[0],
    "suites": results,
}
(evidence / "summary.json").write_text(
    json.dumps(summary, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps({"evidence": str(evidence.relative_to(ROOT))}))
sys.exit(exit_code)
