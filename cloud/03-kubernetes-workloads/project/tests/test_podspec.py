import unittest

from kcheck.loader import load_text
from kcheck.podspec import containers, pod_labels, pod_spec, replicas


def one(text):
    return load_text(text)[0]


DEPLOYMENT = """\
kind: Deployment
metadata: {name: d}
spec:
  replicas: 4
  template:
    metadata:
      labels: {a: b}
    spec:
      initContainers:
        - {name: init, image: x:1}
      containers:
        - {name: main, image: x:1}
"""

CRONJOB = """\
kind: CronJob
metadata: {name: c}
spec:
  jobTemplate:
    spec:
      template:
        spec:
          containers:
            - {name: job, image: x:1}
"""


class PodSpecTest(unittest.TestCase):
    def test_pod_spec_of_a_pod(self):
        manifest = one("kind: Pod\nmetadata: {name: p}\nspec:\n  containers:\n    - {name: a, image: x:1}\n")
        self.assertEqual([path for path, _ in containers(manifest)], ["containers[a]"])

    def test_pod_spec_of_a_deployment(self):
        manifest = one(DEPLOYMENT)
        self.assertIn("containers", pod_spec(manifest))
        self.assertEqual(pod_labels(manifest), {"a": "b"})

    def test_init_containers_come_first(self):
        paths = [path for path, _ in containers(one(DEPLOYMENT))]
        self.assertEqual(paths, ["initContainers[init]", "containers[main]"])

    def test_cronjob_template(self):
        self.assertEqual([p for p, _ in containers(one(CRONJOB))], ["containers[job]"])

    def test_replicas(self):
        self.assertEqual(replicas(one(DEPLOYMENT)), 4)
        self.assertEqual(replicas(one("kind: Deployment\nmetadata: {name: d}\nspec: {}\n")), 1)

    def test_missing_sections_do_not_raise(self):
        manifest = one("kind: Deployment\nmetadata: {name: d}\n")
        self.assertEqual(containers(manifest), [])
        self.assertEqual(pod_labels(manifest), {})


if __name__ == "__main__":
    unittest.main()
