class DeadlineExceeded(Exception):
    pass


class Deadline:
    def __init__(self, clock, timeout):
        self._clock = clock
        self._end = clock.now() + timeout

    def remaining(self):
        return max(0.0, self._end - self._clock.now())

    def expired(self):
        return self.remaining() <= 0.0

    def check(self):
        if self.expired():
            raise DeadlineExceeded()
