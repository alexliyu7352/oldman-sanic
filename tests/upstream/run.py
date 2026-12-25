"""Runs Sanic's own tests against this package, each file in a process of its
own, and compares the failures with known.toml: a failure that is not listed
there, and a listed one that passes, both fail the run.

    python run.py --mode asyncio|shards|same-thread [--source sanic.tar.gz]
                  [--out DIRECTORY] [file ...]

--stock runs them on the Sanic that is installed, to see what fails there."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from fnmatch import fnmatchcase
from pathlib import Path

URL = "https://github.com/sanic-org/sanic/archive/refs/tags/v25.12.1.tar.gz"
SHA256 = "4596e5c02da5df23ff19d1031766f0fb5bd94b43ea7b96a40193c270bd6202aa"
HERE = Path(__file__).parent
NATIVE = "OLDMAN_SERVER_NATIVE_"
MODES = {
    "asyncio": {f"{NATIVE}SERVER": "false"},
    "shards": {f"{NATIVE}SERVER": "true", f"{NATIVE}SHARDS": "1"},
    "same-thread": {f"{NATIVE}SERVER": "true", f"{NATIVE}SAME_THREAD": "true"},
}
SECONDS = 120  # for a file


def unpack(source: Path | None, tree: Path, edits: dict) -> None:
    if source is None:
        source = tree.parent / "sanic.tar.gz"
        urllib.request.urlretrieve(URL, source)
    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA256:
        sys.exit(f"{source} is not {URL}")
    with tarfile.open(source) as archive:
        for member in archive.getmembers():
            member.name = member.name.partition("/")[2]
            # Not the package itself: it would be imported from here.
            if member.name and not member.name.startswith("sanic/"):
                archive.extract(member, tree, filter="data")
    for name, removals in edits.items():
        file = tree / name
        text = file.read_text()
        for removal in removals:
            if removal not in text:
                sys.exit(f"known.toml: {name} has no {removal!r}")
            text = text.replace(removal, "", 1)
        file.write_text(text)


def run_file(tree: Path, name: str, env: dict, out: Path) -> dict:
    """The outcome of each test: {test: (outcome, message)}."""
    label = name.replace("/", "_")
    results, log = out / f"{label}.jsonl", out / f"{label}.log"
    results.write_text("")
    command = [sys.executable, "-m", "pytest", name, "-p", "record", "-q"]
    command += ["-p", "no:cacheprovider", "--tb=short"]
    with log.open("w") as output:
        try:
            code = subprocess.run(
                command,
                cwd=tree,
                env={**env, "UPSTREAM_RESULTS": str(results)},
                stdout=output,
                stderr=subprocess.STDOUT,
                timeout=SECONDS,
            ).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    outcomes = {}
    for line in results.read_text().splitlines():
        test, outcome, message = json.loads(line)
        if outcomes.get(test, ("",))[0] != "failed":
            outcomes[test] = outcome, message
    if code not in (0, 1, 5) and not any(
        outcome == "failed" for outcome, _ in outcomes.values()
    ):
        outcomes[name] = "failed", f"pytest ended with {code}"
    return outcomes


def matches(test: str, pattern: str) -> bool:
    return fnmatchcase(test, pattern.replace("[", "[[]"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=MODES, default="asyncio")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--stock", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    known = tomllib.loads((HERE / "known.toml").read_text())
    env = {**os.environ, "PYTHONPATH": str(HERE)}
    env |= {"OLDMAN_SANIC": "off"} if args.stock else MODES[args.mode]

    with tempfile.TemporaryDirectory() as temporary:
        tree = Path(temporary) / "tree"
        out = args.out or Path(temporary) / "out"
        out.mkdir(parents=True)
        unpack(args.source, tree, {} if args.stock else known["edits"])
        files = args.files or sorted(
            str(file.relative_to(tree)) for file in (tree / "tests").rglob("test_*.py")
        )
        skipped = [] if args.stock else known["skip"]["files"]
        files = [name for name in files if name not in skipped]
        # test_timeout_logic.py has connections from the clock's 0, which is
        # the machine's start, time out after 120 seconds.
        time.sleep(max(0, 125 - time.monotonic()))
        with ThreadPoolExecutor(args.jobs) as pool:
            runs = pool.map(
                lambda name: run_file(tree, name, env, out.resolve()), files
            )
            outcomes = {test: o for run in runs for test, o in run.items()}
        # Many of the tests use fixed ports, which another file's may have.
        for name in sorted(
            {
                test.partition("::")[0]
                for test, (_, message) in outcomes.items()
                if "Address already in use" in message
            }
        ):
            outcomes |= run_file(tree, name, env, out.resolve())

    failed = {t: m for t, (o, m) in outcomes.items() if o == "failed"}
    passed = sum(outcome == "passed" for outcome, _ in outcomes.values())
    label = "stock" if args.stock else args.mode
    print(f"{label}: {passed} passed, {len(failed)} failed, {len(files)} files")
    if args.stock:
        for test, message in sorted(failed.items()):
            print(f"  {test}: {message[:160]}")
        return 0
    groups = [
        group for group in known["known"] if args.mode in group.get("modes", MODES)
    ]
    patterns = [pattern for group in groups for pattern in group["tests"]]
    always = [
        pattern
        for group in groups
        if not group.get("sometimes")
        for pattern in group["tests"]
    ]
    new = [t for t in failed if not any(matches(t, p) for p in patterns)]
    # Only those whose file ran.
    stale = [
        pattern
        for pattern in always
        if pattern.partition("::")[0] in files
        and not any(matches(test, pattern) for test in failed)
    ]
    for test in sorted(new):
        print(f"  not in known.toml: {test}: {failed[test][:160]}")
    for pattern in stale:
        print(f"  in known.toml, but does not fail: {pattern}")
    return 1 if new or stale else 0


if __name__ == "__main__":
    sys.exit(main())
