from collections.abc import Callable

from core.shared.infrastructure.refreshing import RefreshingValue


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_first_get_loads_then_serves_from_memory_until_the_ttl() -> None:
    loads: list[int] = []
    clock = Clock()
    value = RefreshingValue(lambda: loads.append(1) or len(loads), 60, clock, spawn=lambda f: f())
    assert value.get() == 1
    clock.now = 59
    assert value.get() == 1
    assert loads == [1]


def test_an_old_value_is_served_while_one_background_refresh_runs() -> None:
    loads: list[int] = []
    pending: list[Callable[[], None]] = []
    clock = Clock()
    value = RefreshingValue(lambda: loads.append(1) or len(loads), 60, clock, spawn=pending.append)
    value.get()
    clock.now = 61
    assert value.get() == 1  # stale, but immediate
    assert value.get() == 1
    assert len(pending) == 1  # a single refresh in flight
    pending.pop()()
    assert value.get() == 2


def test_a_failed_refresh_keeps_the_old_value_and_retries_later() -> None:
    results: list[object] = [1, RuntimeError("down"), 3]
    pending: list[Callable[[], None]] = []
    clock = Clock()

    def load() -> int:
        result = results.pop(0)
        if isinstance(result, Exception):
            raise result
        assert isinstance(result, int)
        return result

    value = RefreshingValue(load, 60, clock, spawn=pending.append)
    value.get()
    clock.now = 61
    value.get()
    pending.pop()()
    assert value.get() == 1
    pending.pop()()
    assert value.get() == 3
