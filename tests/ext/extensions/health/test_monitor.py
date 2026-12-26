import pickle

from queue import Empty
from types import SimpleNamespace

from sanic_ext.extensions.health import monitor
from sanic_ext.extensions.health.monitor import HealthMonitor


class Publisher(list):
    send = list.append


class SilentQueue:
    """No worker reports; the monitor is stopped after some rounds."""

    def __init__(self, monitor):
        self.monitor = monitor
        self.rounds = 0

    def get(self, timeout):
        self.rounds += 1
        if self.rounds == 20:
            self.monitor.stop()
        raise Empty


def test_the_settings_apply_in_the_process_of_the_monitor(monkeypatch):
    monkeypatch.setattr(monitor, "signal_func", lambda *_: None)
    manager = SimpleNamespace(monitor_publisher=Publisher())
    with monkeypatch.context() as configured:
        configured.setattr(HealthMonitor, "MAX_MISSES", 2)
        configured.setattr(HealthMonitor, "MISSED_THRESHHOLD", 0)
        sent = pickle.dumps(HealthMonitor(SimpleNamespace(manager=manager)))
    # The class of the new process has its defaults
    monkeypatch.setattr(HealthMonitor, "MAX_MISSES", 3)
    monkeypatch.setattr(HealthMonitor, "MISSED_THRESHHOLD", 10)

    health = pickle.loads(sent)
    health(["Sanic-Server-0-0"], SilentQueue(health))

    assert set(health.monitor_publisher) == {"Sanic-Server-0-0"}
