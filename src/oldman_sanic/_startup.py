"""What oldman_sanic.pth runs at every start of Python: it only registers a
finder, and everything else waits for the first `import sanic`, so that
programs without Sanic pay next to nothing."""

import os
import sys

ROOTS = ("sanic", "sanic_routing", "sanic_testing")


class FirstImport:
    """The finder: in front of the others, for Sanic's own package may be
    installed too (its plugins require it)."""

    @staticmethod
    def find_spec(name, path=None, target=None):
        if name.partition(".")[0] not in ROOTS:
            return None
        from oldman_sanic._alias import install

        return install().find_spec(name, path, target)


def register() -> None:
    if os.environ.get("OLDMAN_SANIC", "").lower() in ("0", "off", "false", "no"):
        return
    if FirstImport not in sys.meta_path:
        sys.meta_path.insert(0, FirstImport)
