"""Run the backend CI suites with synthetic data and retain sanitized evidence.

Usage: python e2e/scripts/week5-6-qa.py [--postgres]
SQLite uses in-memory pytest databases. PostgreSQL requires local PostgreSQL
17 client/server tools (initdb and pg_ctl) and pgvector, as in CI.
"""

import argparse
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SUITES = {
    "backend": ("backend", ["--ds=config.settings", "apps"]),
    "engine": ("backend", ["ai_matching/tests"]),
    "qa": (
        "backend",
        [
            "--ds=config.settings",
            "-rs",
            "../e2e/backend/test_controls.py",
            "../e2e/backend/test_week4_workflows.py",
            "../e2e/backend/test_week5_matching.py",
            "../e2e/backend/test_week6_regression.py",
        ],
    ),
    "database": ("database", ["--ds=config.settings", "apps/demand/tests"]),
}


@contextmanager
def test_database(use_postgres, env):
    if not use_postgres:
        yield
        return

    initdb, pg_ctl = shutil.which("initdb"), shutil.which("pg_ctl")
    if not initdb or not pg_ctl:
        raise SystemExit("--postgres requires initdb and pg_ctl on PATH")

    with tempfile.TemporaryDirectory(prefix="inchi-qa-pg-") as temporary:
        directory = Path(temporary)
        data = directory / "data"
        password = secrets.token_urlsafe(32)
        password_file = directory / "password"
        password_file.write_text(password + "\n", encoding="utf-8")
        subprocess.run(
            [
                initdb,
                "-D",
                data,
                "--username=qa_runner",
                "--auth-local=reject",
                "--auth-host=scram-sha-256",
                f"--pwfile={password_file}",
                "--encoding=UTF8",
                "--no-locale",
            ],
            env=env,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        password_file.unlink()
        # PostgreSQL must acquire this loopback port before any test starts.
        # A collision fails startup instead of reusing the other server.
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        with (data / "postgresql.conf").open("a", encoding="utf-8") as handle:
            handle.write(
                f"\nlisten_addresses = '127.0.0.1'\nunix_socket_directories = ''\nport = {port}\n"
            )
        try:
            start = subprocess.run(
                [pg_ctl, "-D", data, "-l", directory / "postgres.log", "-w", "start"],
                env=env,
                check=False,
                stdout=subprocess.DEVNULL,
            )
            if start.returncode:
                raise SystemExit("Could not start the disposable QA PostgreSQL cluster")
            env["DATABASE_URL"] = (
                f"postgresql://qa_runner:{password}@127.0.0.1:{port}/postgres"
            )
            yield
        finally:
            if (data / "postmaster.pid").exists():
                subprocess.run(
                    [pg_ctl, "-D", data, "-m", "fast", "-w", "stop"],
                    env=env,
                    check=True,
                    stdout=subprocess.DEVNULL,
                )


def sensitive_values(source):
    values = set()
    for key, value in source.items():
        if value and re.search(
            r"PASSWORD|PASSWD|SECRET|TOKEN|API_KEY|CREDENTIAL", key, re.IGNORECASE
        ):
            values.add(value)
    database_url = source.get("DATABASE_URL", "")
    if database_url:
        values.add(database_url)
        try:
            password = urlsplit(database_url).password
        except ValueError:
            password = None
        if password:
            values.update((password, unquote(password)))
    return values


def redact(text, secrets_to_remove):
    for value in sorted(secrets_to_remove, key=len, reverse=True):
        text = text.replace(value, "[REDACTED]")
    return text


def retain_junit(raw, destination, secrets_to_remove):
    if not raw.is_file():
        return []
    source = ET.parse(raw)
    # Retain only structural JUnit data. Tracebacks, properties, output streams,
    # and free-form messages may include values the runner cannot enumerate.
    attributes = {
        "testsuites": {"name", "tests", "failures", "errors", "skipped", "time"},
        "testsuite": {"name", "tests", "failures", "errors", "skipped", "time"},
        "testcase": {"name", "classname", "time"},
        "failure": set(),
        "error": set(),
        "skipped": set(),
    }

    def copy(node):
        clean = ET.Element(
            node.tag,
            {
                key: redact(value, secrets_to_remove)
                for key, value in node.attrib.items()
                if key in attributes[node.tag]
            },
        )
        for child in node:
            if child.tag in attributes:
                clean.append(copy(child))
        return clean

    clean = copy(source.getroot())
    ET.ElementTree(clean).write(destination, encoding="utf-8", xml_declaration=True)
    cases = []
    for case in clean.iter("testcase"):
        outcome = "passed"
        for tag in ("failure", "error", "skipped"):
            if case.find(tag) is not None:
                outcome = {"failure": "failed", "error": "error", "skipped": "skipped"}[
                    tag
                ]
                break
        cases.append(
            {
                "suite": case.get("classname", ""),
                "test": case.get("name", ""),
                "outcome": outcome,
            }
        )
    return cases


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def sanitize_ci_junit():
    destination = ROOT / "backend" / "test-results" / "sanitized"
    destination.mkdir(parents=True, exist_ok=True)
    secrets_to_remove = sensitive_values(os.environ)
    for name, (directory, _) in SUITES.items():
        retain_junit(
            ROOT / directory / "test-results" / f"{name}.xml",
            destination / f"{name}.xml",
            secrets_to_remove,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--postgres", action="store_true")
    mode.add_argument(
        "--sanitize-ci-junit", action="store_true", help=argparse.SUPPRESS
    )
    args = parser.parse_args()
    if args.sanitize_ci_junit:
        sanitize_ci_junit()
        return 0
    # Discard inherited connection options and pytest arguments such as --reuse-db.
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("PG", "DB_"))
        and key not in {"DATABASE_URL", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"}
    }
    env.update(
        {
            "USE_SQLITE": "False" if args.postgres else "True",
            "PYTHON_DOTENV_DISABLED": "1",
            "DEBUG": "False",
            "SECRET_KEY": secrets.token_urlsafe(48),
            "ALLOWED_HOSTS": "testserver,localhost,127.0.0.1",
            "REQUIRE_ENGINE_TESTS": "1",
        }
    )
    secrets_to_remove = sensitive_values(os.environ) | sensitive_values(env)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    evidence = ROOT / ".cache" / "qa-week5-6" / stamp
    results, exit_code = {}, 0
    with test_database(args.postgres, env), tempfile.TemporaryDirectory() as temporary:
        secrets_to_remove |= sensitive_values(env)
        evidence.mkdir(parents=True, exist_ok=False, mode=0o700)
        for name, (directory, targets) in SUITES.items():
            junit = Path(temporary) / f"{name}.xml"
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
                cwd=ROOT / directory,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            (evidence / f"{name}.txt").write_text(
                redact(run.stdout + run.stderr, secrets_to_remove), encoding="utf-8"
            )
            cases = retain_junit(junit, evidence / f"{name}.xml", secrets_to_remove)
            results[name] = {
                "cwd": directory,
                "command": "python -m pytest " + " ".join(targets),
                "exit_code": run.returncode,
                "counts": {
                    k: sum(c["outcome"] == k for c in cases)
                    for k in ("passed", "failed", "skipped", "error")
                },
                "cases": cases,
            }
            exit_code = exit_code or run.returncode
            print(f"[{name}] exit={run.returncode} {results[name]['counts']}")

    summary = {
        "executed_utc": datetime.now(UTC).isoformat(),
        "head_sha": git("rev-parse", "HEAD"),
        "branch": git("branch", "--show-current"),
        "uncommitted_changes": bool(git("status", "--porcelain")),
        "database": "isolated PostgreSQL" if args.postgres else "sqlite in-memory",
        "python": sys.version.split()[0],
        "suites": results,
    }
    (evidence / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"evidence": str(evidence.relative_to(ROOT))}))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
