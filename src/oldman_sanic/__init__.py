"""Runs applications written for Sanic on oldman-server.

Nothing has to be imported from here: once the package is installed,
`import sanic` gives oldman-server (see _startup). Where Python starts
without its site module (`python -S`, some bundlers), call install() before
anything imports Sanic."""

__version__ = "0.1.0"

# The release of Sanic whose interface is provided.
SANIC_VERSION = "25.12.1"


def install() -> None:
    """Make `import sanic`, `sanic_routing` and `sanic_testing` give
    oldman-server, whether Sanic is installed or not."""
    from oldman_sanic._alias import install

    install()
