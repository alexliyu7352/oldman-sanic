from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sanic_ext.config import replaced


if TYPE_CHECKING:
    from sanic import Sanic


class HealthMonitor:
    """The settings of Sanic Extensions for the monitor that the worker
    manager has: WORKER_HEALTH_TIMEOUT, the time that a worker may be silent."""

    @classmethod
    def setup(
        cls,
        app: Sanic,
        max_misses: Optional[int] = None,
        report_interval: Optional[int] = None,
        missed_threshhold: Optional[int] = None,
    ):
        config = app.config
        misses = max_misses or config.HEALTH_MAX_MISSES
        seconds = missed_threshhold or config.HEALTH_MISSED_THRESHHOLD
        timeout = max(1, misses * seconds)
        if config.WORKER_HEALTH_TIMEOUT is None:
            config.WORKER_HEALTH_TIMEOUT = timeout
            if (misses, seconds) != (3, 10):
                replaced(
                    "HEALTH_MAX_MISSES and HEALTH_MISSED_THRESHHOLD are "
                    f"deprecated. Set WORKER_HEALTH_TIMEOUT = {timeout}, the "
                    "seconds after which a silent worker is replaced."
                )
        if (report_interval or config.HEALTH_REPORT_INTERVAL) != 5:
            replaced("HEALTH_REPORT_INTERVAL is deprecated: it has no effect.")
