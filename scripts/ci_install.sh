#!/usr/bin/env bash
# Installs the built package into the current Python, as users get it, with an
# oldman-server and the requirements of a set of tests (.github/workflows).
#
#   scripts/ci_install.sh released|latest GROUP
#
# built/dist-<server>/ has the package. "released" takes oldman-server from
# PyPI, "latest" from built/oldman-server/. GROUP: a dependency group of
# pyproject.toml.
set -euo pipefail

cd "$(dirname "$0")/.."
packages=(built/dist-"$1"/*.whl)
if [[ "$1" == latest ]]; then
  packages+=(built/oldman-server/*-"$(python -c 'import sys; print("cp%d%d" % sys.version_info[:2])')"-*.whl)
fi
python -m pip install --quiet "uv==0.9.18"
python -m uv pip install --quiet --python "$(python -c 'import sys; print(sys.executable)')" \
  "${packages[@]}" --group "$2"
python -c "
import oldman_sanic, oldman_server, sanic
print('oldman-sanic', oldman_sanic.__version__, 'on oldman-server', oldman_server.__version__)
assert sanic.Sanic.__mro__[1] is oldman_server.OldmanServer
"
