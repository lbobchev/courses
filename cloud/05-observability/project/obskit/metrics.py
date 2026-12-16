import math
import threading


def escape_label_value(value):
    # TODO(6): escape backslash, double quote, and line feed as \\, \", and \n
    return str(value)


def escape_help(text):
    return text.replace("\\", "\\\\").replace("\n", "\\n")


def format_number(value):
    if value == math.inf:
        return "+Inf"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def format_labels(names, values, extra=()):
    pairs = list(zip(names, values)) + list(extra)
    if not pairs:
        return ""
    return "{" + ",".join(f'{name}="{escape_label_value(value)}"' for name, value in pairs) + "}"


class _Metric:
    kind = ""

    def __init__(self, name, help_text, labelnames=()):
        self.name = name
        self.help = help_text
        self.labelnames = tuple(labelnames)
        self._lock = threading.Lock()

    def _key(self, labels):
        if set(labels) != set(self.labelnames):
            raise ValueError(f"{self.name}: expected labels {list(self.labelnames)}")
        return tuple(str(labels[name]) for name in self.labelnames)

    def _header(self):
        return [f"# HELP {self.name} {escape_help(self.help)}", f"# TYPE {self.name} {self.kind}"]


class Counter(_Metric):
    kind = "counter"

    def __init__(self, name, help_text, labelnames=()):
        if not name.endswith("_total"):
            raise ValueError("counter names end with _total")
        super().__init__(name, help_text, labelnames)
        self._values = {}

    def inc(self, amount=1, **labels):
        if amount < 0:
            raise ValueError("a counter only goes up")
        key = self._key(labels)
        with self._lock:
            self._values[key] = self._values.get(key, 0) + amount

    def value(self, **labels):
        with self._lock:
            return self._values.get(self._key(labels), 0)

    def render(self):
        # TODO(6): one line per label set, sorted: name{labels} value
        return self._header()


class Histogram(_Metric):
    kind = "histogram"

    def __init__(self, name, help_text, labelnames=(), buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)):
        if "le" in labelnames:
            raise ValueError("le is reserved")
        super().__init__(name, help_text, labelnames)
        self.bounds = tuple(sorted(float(bound) for bound in buckets))
        self._series = {}

    def observe(self, value, **labels):
        # TODO(7): add the value to every bucket with value <= bound; keep sum and count for each label set
        pass

    def render(self):
        # TODO(7): for each label set: _bucket lines with le, then le="+Inf", then _sum and _count
        return self._header()


class Registry:
    CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"

    def __init__(self):
        self._metrics = []

    def counter(self, name, help_text, labelnames=()):
        metric = Counter(name, help_text, labelnames)
        self._metrics.append(metric)
        return metric

    def histogram(self, name, help_text, labelnames=(), buckets=None):
        metric = Histogram(name, help_text, labelnames, **({"buckets": buckets} if buckets else {}))
        self._metrics.append(metric)
        return metric

    def render(self):
        lines = []
        for metric in self._metrics:
            lines.extend(metric.render())
        return "\n".join(lines) + "\n"
