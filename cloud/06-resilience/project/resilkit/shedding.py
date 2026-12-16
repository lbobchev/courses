import threading

DEFAULT_THRESHOLDS = {"low": 0.5, "normal": 0.8, "critical": 1.0}


class LoadShedder:
    def __init__(self, limit, thresholds=None):
        self._limit = limit
        self._thresholds = dict(thresholds or DEFAULT_THRESHOLDS)
        self._lock = threading.Lock()
        self._in_flight = 0
        self.shed = {name: 0 for name in self._thresholds}

    @property
    def in_flight(self):
        with self._lock:
            return self._in_flight

    def try_enter(self, priority):
        # TODO(9): raise ValueError for an unknown priority
        # TODO(9): admit when in_flight < limit * threshold of the priority; else count it in self.shed and refuse
        return True

    def exit(self):
        # TODO(9): count one less; raise RuntimeError when nothing is in flight
        pass
