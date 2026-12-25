"""pytest plugin of run.py: writes down each test's outcome, and lets signals
go to the tests' own processes only (Sanic's tests of its worker manager use
made-up process ids)."""

import json
import mimetypes
import os

RESULTS = os.environ["UPSTREAM_RESULTS"]
_kill = os.kill


def _is_ours(pid: int) -> bool:
    while pid > 1:
        if pid == os.getpid():
            return True
        try:
            with open(f"/proc/{pid}/stat") as stat:
                pid = int(stat.read().rpartition(")")[2].split()[1])
        except OSError:
            return False
    return False


def kill(pid, sig):
    if sig and not _is_ours(pid):
        raise ProcessLookupError(f"{pid} is not a process of this test")
    _kill(pid, sig)


def killpg(group, sig):
    raise ProcessLookupError(f"signal to the process group {group}")


os.kill, os.killpg = kill, killpg
mimetypes.add_type("text/javascript", ".js")  # not so in an older /etc/mime.types


def _write(test, outcome, message=""):
    with open(RESULTS, "a") as results:
        results.write(json.dumps([test, outcome, message]) + "\n")


def pytest_runtest_logreport(report):
    if report.when == "call" or report.outcome != "passed":
        message = str(report.longrepr).splitlines()[-1:] if report.failed else []
        _write(report.nodeid, report.outcome, "".join(message))


def pytest_collectreport(report):
    if report.failed:
        lines = str(report.longrepr).splitlines()
        errors = [line for line in lines if line.startswith("E ")]
        _write(report.nodeid, "failed", "".join(errors[-1:]))
