from cse_lens.datasource.ratelimit import MinIntervalLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 100.0
        self.slept: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.slept.append(s)
        self.now += s


def test_spaces_requests_by_min_interval() -> None:
    clock = FakeClock()
    lim = MinIntervalLimiter(1.5, clock=clock, sleep=clock.sleep)
    assert lim.wait() == 0
    assert lim.wait() == 1.5
    clock.now += 10
    assert lim.wait() == 0
    assert clock.slept == [1.5]


def test_push_back_delays_next_request() -> None:
    clock = FakeClock()
    lim = MinIntervalLimiter(1.0, clock=clock, sleep=clock.sleep)
    lim.wait()
    lim.push_back(30)
    assert lim.wait() == 30
