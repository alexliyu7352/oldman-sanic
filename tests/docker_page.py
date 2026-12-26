"""Builds and runs the project of docs/en/deployment/docker.md with Docker, from
the files on the page, to check that it works as written. Not a pytest module:
.github/workflows/docker.yml runs it when the page changes."""

import json
import re
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

PAGE = Path(__file__).parents[1] / "docs" / "en" / "deployment" / "docker.md"


def run(*command, cwd):
    print("$", *command, flush=True)
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def answer(url):
    for _ in range(100):
        try:
            return urllib.request.urlopen(url, timeout=2).read().decode()
        except OSError:
            time.sleep(0.2)
    raise SystemExit(f"{url} does not answer")


def main():
    blocks = re.findall(r"^```(\w+)\n(.*?)^```$", PAGE.read_text(), re.S | re.M)
    first = {}
    for language, text in blocks:
        first.setdefault(language, text)
    requirements = next(text for _, text in blocks if text.startswith("# requirements.txt"))

    with tempfile.TemporaryDirectory() as directory:
        for name, text in (
            ("server.py", first["python"]),
            ("requirements.txt", requirements),
            ("Dockerfile", first["dockerfile"]),
            ("nginx.conf", first["nginx"]),
            ("compose.yaml", first["yaml"]),
        ):
            Path(directory, name).write_text(text)

        run("docker", "build", "-t", "myapp", ".", cwd=directory)
        for options, command in (
            ((), ()),
            (("--cpus=2",), ("sanic", "server:app", "--host=0.0.0.0", "--workers=2")),
        ):
            run("docker", "run", "--name", "myapp", "-p", "8000:8000", *options, "-d", "myapp", *command, cwd=directory)
            assert answer("http://localhost:8000") == "OK!"
            began = time.monotonic()
            run("docker", "stop", "myapp", cwd=directory)
            took = time.monotonic() - began
            state = json.loads(run("docker", "inspect", "myapp", cwd=directory))[0]["State"]
            print(run("docker", "logs", "myapp", cwd=directory))
            # Stopped by the signal, not killed after Docker's ten seconds.
            assert state["ExitCode"] == 0 and took < 8, (state, took)
            run("docker", "rm", "myapp", cwd=directory)

        run("docker", "compose", "up", "-d", "--build", cwd=directory)
        assert answer("http://localhost") == "OK!"
        run("docker", "compose", "down", cwd=directory)


if __name__ == "__main__":
    main()
