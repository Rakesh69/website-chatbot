import pytest

from app.core.errors import RateLimited
from app.core.ratelimit import RateLimiter


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_blocks_after_limit_and_recovers_when_window_passes():
    clock = Clock()
    limiter = RateLimiter(window_seconds=60, clock=clock)
    for _ in range(3):
        limiter.check("a", 3, "slow down")
    with pytest.raises(RateLimited, match="slow down"):
        limiter.check("a", 3, "slow down")
    clock.now += 61
    limiter.check("a", 3, "slow down")


def test_keys_are_counted_separately():
    limiter = RateLimiter(clock=Clock())
    limiter.check("a", 1, "no")
    limiter.check("b", 1, "no")
    with pytest.raises(RateLimited):
        limiter.check("a", 1, "no")


def test_stale_keys_are_dropped_once_over_capacity():
    clock = Clock()
    limiter = RateLimiter(window_seconds=10, max_keys=2, clock=clock)
    for key in ("a", "b", "c"):
        limiter.check(key, 5, "no")
    clock.now += 30
    limiter.check("d", 5, "no")
    assert set(limiter._hits) == {"d"}
