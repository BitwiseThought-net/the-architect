import time

from lib import utils


def _count_beats(monkeypatch):
    beats = []
    monkeypatch.setattr(utils, "update_heartbeat", lambda: beats.append(1))
    return beats


def test_beats_during_a_blocking_call_and_stops_after(monkeypatch):
    beats = _count_beats(monkeypatch)
    with utils.heartbeat_while_running(5, interval=0.01):
        time.sleep(0.1)
    count = len(beats)
    assert count > 2
    time.sleep(0.05)
    assert len(beats) == count


def test_stops_beating_after_the_limit(monkeypatch):
    beats = _count_beats(monkeypatch)
    with utils.heartbeat_while_running(0.05, interval=0.01):
        time.sleep(0.15)
        count = len(beats)
        time.sleep(0.05)
        assert len(beats) == count
