"""Runs applications written for Sanic on oldman-server.

Nothing has to be imported from here: once the package is installed,
`import sanic` gives oldman-server (see _startup). Where Python starts
without its site module (`python -S`, some bundlers), call install() before
anything imports Sanic."""

__version__ = "0.2.0"

# The release of Sanic whose interface is provided.
SANIC_VERSION = "25.12.1"


def install() -> None:
    """Make `import sanic`, `sanic_routing` and `sanic_testing` give
    oldman-server, whether Sanic is installed or not."""
    import sys

    from oldman_sanic._startup import ROOTS, Finder

    if Finder in sys.meta_path:
        return
    if loaded := sorted(m for m in sys.modules if m.partition(".")[0] in ROOTS):
        raise ImportError(
            "oldman_sanic.install() has to run before Sanic is imported; "
            f"already imported: {', '.join(loaded[:5])}"
        )
    sys.meta_path.insert(0, Finder)
