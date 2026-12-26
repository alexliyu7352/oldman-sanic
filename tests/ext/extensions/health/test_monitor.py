import pytest

from sanic import Sanic

from sanic_ext import Extend
from sanic_ext.extensions.health.monitor import HealthMonitor


@pytest.mark.parametrize(
    "settings,timeout",
    (
        ({}, None),
        ({"HEALTH": True}, 30),
        ({"HEALTH": True, "HEALTH_MONITOR": False}, None),
        ({"HEALTH": True, "WORKER_HEALTH_TIMEOUT": 7}, 7),
        ({"HEALTH": True, "WORKER_HEALTH_TIMEOUT": 0}, 0),
    ),
)
def test_the_timeout(bare_app: Sanic, recwarn, settings, timeout):
    bare_app.config.update(settings)
    Extend(bare_app)
    assert bare_app.config.WORKER_HEALTH_TIMEOUT == timeout
    assert not [each for each in recwarn if "HEALTH" in str(each.message)]


@pytest.mark.parametrize("misses,seconds,timeout", ((2, 5, 10), (1, 0.5, 1)))
def test_the_settings_that_it_replaces(
    bare_app: Sanic, misses, seconds, timeout
):
    config = {
        "health": True,
        "health_max_misses": misses,
        "health_missed_threshhold": seconds,
    }
    with pytest.warns(DeprecationWarning, match=f"WORKER_HEALTH_TIMEOUT = {timeout},"):
        Extend(bare_app, config=config)
    assert bare_app.config.WORKER_HEALTH_TIMEOUT == timeout


def test_a_setting_without_effect(bare_app: Sanic):
    with pytest.warns(DeprecationWarning, match="REPORT_INTERVAL.*no effect"):
        config = {"health": True, "health_report_interval": 1}
        Extend(bare_app, config=config)


def test_setup(bare_app: Sanic):
    Extend(bare_app)
    HealthMonitor.setup(bare_app, max_misses=4, missed_threshhold=3)
    assert bare_app.config.WORKER_HEALTH_TIMEOUT == 12
