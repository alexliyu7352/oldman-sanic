import contextlib
import itertools
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from importlib.util import find_spec

import pytest

# The tests of Sanic Extensions, where these are installed.
collect_ignore = ["ext"] if find_spec("sanic_ext") is None else []

# macOS and Windows have the server in Python only.
NATIVE = find_spec("oldman_server.native._native") is not None
needs_native = pytest.mark.skipif(not NATIVE, reason="there is no native host")

# The two layouts of the native host, and the server in Python.
SERVERS = {
    "asyncio": {"OLDMAN_SERVER_NATIVE_SERVER": "false"},
    "shards": {"OLDMAN_SERVER_NATIVE_SHARDS": "1"},
    "same-thread": {"OLDMAN_SERVER_NATIVE_SAME_THREAD": "true"},
}


_ports = itertools.count(os.getpid() * 97)


def free_port() -> int:
    """A port that no other test process takes before the server has it: one
    that the system picks could be given to another at once."""
    while True:
        port = 20000 + next(_ports) % 12000
        with contextlib.suppress(OSError), socket.create_server(("127.0.0.1", port)):
            return port


@pytest.fixture
def run(tmp_path):
    """run(source, *arguments, env={}): a Python program, to its end."""

    def run(source, *arguments, env=None, options=()):
        program = tmp_path / "program.py"
        program.write_text(source)
        return subprocess.run(
            [sys.executable, *options, str(program), *arguments],
            env={**os.environ, **(env or {})},
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=60,
        )

    return run


class Server:
    def __init__(self, process, port, log):
        self.process, self.port, self.log = process, port, log

    def request(self, path="/", headers={}, data=None):
        """(status, headers, body)"""
        url = f"http://127.0.0.1:{self.port}{path}"
        request = urllib.request.Request(url, data, headers)
        try:
            response = urllib.request.urlopen(request, timeout=10)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read().decode()

    def get(self, path="/") -> str:
        status, _, body = self.request(path)
        assert status == 200, body
        return body

    def output(self) -> str:
        return self.log.read_text()


@pytest.fixture
def serve(tmp_path):
    """with serve(source, command, env={}) as server: a program that serves
    at $PORT; `command` is what follows `python`."""

    @contextlib.contextmanager
    def serve(source, *command, env=None):
        (tmp_path / "server.py").write_text(source)
        port, log = free_port(), tmp_path / "log"
        command = [each.replace("$PORT", str(port)) for each in command]
        with log.open("w") as output:
            process = subprocess.Popen(
                [sys.executable, *(command or ["server.py"])],
                env={**os.environ, "PORT": str(port), **(env or {})},
                cwd=tmp_path,
                stdout=output,
                stderr=subprocess.STDOUT,
            )
        server = Server(process, port, log)
        try:
            end = time.monotonic() + 30
            while True:
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError:
                    if process.poll() is not None or time.monotonic() > end:
                        pytest.fail(f"does not serve:\n{server.output()}")
                    time.sleep(0.05)
            yield server
        finally:
            process.terminate()
            process.wait(30)

    return serve
