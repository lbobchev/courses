import threading
import unittest

from obskit import Registry, escape_label_value


class CounterTests(unittest.TestCase):
    def test_render_exact_text(self):
        registry = Registry()
        counter = registry.counter("jobs_total", "Jobs done.", ("kind",))
        counter.inc(kind="b")
        counter.inc(2, kind="a")
        self.assertEqual(
            registry.render(),
            "# HELP jobs_total Jobs done.\n"
            "# TYPE jobs_total counter\n"
            'jobs_total{kind="a"} 2\n'
            'jobs_total{kind="b"} 1\n',
        )

    def test_counter_without_labels(self):
        registry = Registry()
        registry.counter("up_total", "Starts.").inc()
        self.assertIn("up_total 1\n", registry.render())

    def test_counter_name_must_end_with_total(self):
        with self.assertRaises(ValueError):
            Registry().counter("jobs", "x")

    def test_counter_only_goes_up(self):
        counter = Registry().counter("jobs_total", "x")
        with self.assertRaises(ValueError):
            counter.inc(-1)

    def test_wrong_labels_are_refused(self):
        counter = Registry().counter("jobs_total", "x", ("kind",))
        with self.assertRaises(ValueError):
            counter.inc(other="a")
        with self.assertRaises(ValueError):
            counter.inc()

    def test_label_values_are_escaped(self):
        self.assertEqual(escape_label_value('a"b\\c\nd'), 'a\\"b\\\\c\\nd')
        registry = Registry()
        registry.counter("jobs_total", "x", ("path",)).inc(path='a"b')
        self.assertIn('jobs_total{path="a\\"b"} 1', registry.render())

    def test_counter_is_thread_safe(self):
        counter = Registry().counter("jobs_total", "x")
        threads = [threading.Thread(target=lambda: [counter.inc() for _ in range(500)]) for _ in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(counter.value(), 4000)


class HistogramTests(unittest.TestCase):
    def test_render_exact_text(self):
        registry = Registry()
        histogram = registry.histogram("lat_seconds", "Latency.", ("route",), buckets=(0.1, 1))
        for value in (0.0625, 0.5, 4.0):
            histogram.observe(value, route="/a")
        self.assertEqual(
            registry.render(),
            "# HELP lat_seconds Latency.\n"
            "# TYPE lat_seconds histogram\n"
            'lat_seconds_bucket{route="/a",le="0.1"} 1\n'
            'lat_seconds_bucket{route="/a",le="1"} 2\n'
            'lat_seconds_bucket{route="/a",le="+Inf"} 3\n'
            'lat_seconds_sum{route="/a"} 4.5625\n'
            'lat_seconds_count{route="/a"} 3\n',
        )

    def test_value_on_a_bound_counts_in_that_bucket(self):
        registry = Registry()
        registry.histogram("lat_seconds", "x", buckets=(1,)).observe(1.0)
        self.assertIn('lat_seconds_bucket{le="1"} 1', registry.render())

    def test_le_label_is_reserved(self):
        with self.assertRaises(ValueError):
            Registry().histogram("lat_seconds", "x", ("le",))

    def test_inf_bucket_equals_count(self):
        registry = Registry()
        histogram = registry.histogram("lat_seconds", "x", buckets=(1,))
        for value in (0.5, 7, 9):
            histogram.observe(value)
        text = registry.render()
        self.assertIn('lat_seconds_bucket{le="+Inf"} 3', text)
        self.assertIn("lat_seconds_count 3", text)

    def test_registry_output_ends_with_a_newline(self):
        registry = Registry()
        registry.counter("a_total", "x").inc()
        registry.histogram("b_seconds", "x").observe(1)
        self.assertTrue(registry.render().endswith("\n"))
        self.assertFalse(registry.render().endswith("\n\n"))


if __name__ == "__main__":
    unittest.main()
