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
        if priority not in self._thresholds:
            raise ValueError(f"unknown priority: {priority}")
        with self._lock:
            if self._in_flight < self._limit * self._thresholds[priority]:
                self._in_flight += 1
                return True
            self.shed[priority] += 1
            return False

    def exit(self):
        with self._lock:
            if self._in_flight == 0:
                raise RuntimeError("exit without enter")
            self._in_flight -= 1
