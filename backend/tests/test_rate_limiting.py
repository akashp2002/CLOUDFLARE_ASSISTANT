"""Rate limiting, concurrency leases and client IP resolution."""

from app.security import ConcurrencyLimiter, RateLimiter, Settings, client_ip


def settings(**overrides):
    values = dict(
        per_minute=2, per_hour=3, per_day=4, global_per_day=100, max_concurrent=2,
        max_concurrent_per_ip=1, max_body_bytes=1000, trusted_proxy_hops=0, max_tracked_clients=10,
    )
    values.update(overrides)
    return Settings(**values)


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


def test_sliding_windows():
    clock = Clock()
    limiter = RateLimiter(settings(), clock=clock)
    assert limiter.check("a").allowed and limiter.check("a").allowed
    blocked = limiter.check("a")
    assert not blocked.allowed and blocked.reason == "2 questions per minute"
    assert limiter.check("b").allowed  # other clients unaffected

    clock.now += 61
    assert limiter.check("a").allowed
    assert not limiter.check("a").allowed  # hourly limit (3) reached
    clock.now += 3601
    assert limiter.check("a").allowed
    assert not limiter.check("a").allowed  # daily limit (4) reached


def test_global_daily_cap():
    limiter = RateLimiter(settings(global_per_day=3), clock=Clock())
    assert all(limiter.check(f"ip{i}").allowed for i in range(3))
    decision = limiter.check("ip99")
    assert not decision.allowed and decision.reason == "global daily capacity"


def test_tracked_clients_are_bounded():
    limiter = RateLimiter(settings(max_tracked_clients=10), clock=Clock())
    for i in range(50):
        limiter.check(f"ip{i}")
    assert len(limiter._clients) <= 11


def test_concurrency_leases_expire():
    clock = Clock()
    limiter = ConcurrencyLimiter(max_total=2, max_per_key=1, lease_seconds=60, clock=clock)
    lease, _ = limiter.acquire("a")
    assert limiter.acquire("a") == (None, "client")
    limiter.acquire("b")
    assert limiter.acquire("c") == (None, "server")
    clock.now += 61  # leases that were never released expire
    assert limiter.acquire("c")[0] is not None


def test_client_ip_uses_only_trusted_hops():
    scope = {"client": ("10.0.0.1", 1), "headers": [(b"x-forwarded-for", b"6.6.6.6, 203.0.113.7")]}
    assert client_ip(scope, 0) == "10.0.0.1"  # no trusted proxy: header ignored
    assert client_ip(scope, 1) == "203.0.113.7"  # added by the trusted proxy
    assert client_ip({"client": ("10.0.0.1", 1), "headers": []}, 1) == "10.0.0.1"
