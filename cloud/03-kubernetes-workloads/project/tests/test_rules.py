import copy
import unittest

import yaml

from kcheck.check import check
from kcheck.loader import load_text

GOOD = yaml.safe_load("""
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  labels:
    app.kubernetes.io/name: web
    app.kubernetes.io/instance: web-1
    app.kubernetes.io/version: "1.0"
spec:
  replicas: 1
  template:
    metadata:
      labels: {app.kubernetes.io/name: web}
    spec:
      securityContext:
        runAsNonRoot: true
        seccompProfile: {type: RuntimeDefault}
      containers:
        - name: web
          image: registry.example.com/web:1.0
          readinessProbe: {httpGet: {path: /readyz, port: 8080}}
          livenessProbe: {httpGet: {path: /healthz, port: 8080}}
          resources:
            requests: {cpu: 100m, memory: 64Mi}
            limits: {memory: 64Mi}
          securityContext: {allowPrivilegeEscalation: false}
""")


def run(doc, *extra):
    text = "---\n".join(yaml.safe_dump(d) for d in (doc, *extra))
    return check(load_text(text))


def rules(doc, *extra):
    return sorted({f.rule for f in run(doc, *extra)})


def variant(edit):
    doc = copy.deepcopy(GOOD)
    edit(doc)
    return doc


def container(doc):
    return doc["spec"]["template"]["spec"]["containers"][0]


class BaselineTest(unittest.TestCase):
    def test_good_workload_has_no_findings(self):
        self.assertEqual(run(GOOD), [])

    def test_non_workload_kinds_are_ignored(self):
        self.assertEqual(run({"kind": "Service", "metadata": {"name": "s"}, "spec": {}}), [])


class ProbeTest(unittest.TestCase):
    def test_k001_readiness_missing(self):
        doc = variant(lambda d: container(d).pop("readinessProbe"))
        self.assertEqual(rules(doc), ["K001"])

    def test_k002_liveness_missing(self):
        doc = variant(lambda d: container(d).pop("livenessProbe"))
        found = run(doc)
        self.assertEqual([(f.rule, f.severity) for f in found], [("K002", "warning")])

    def test_probes_are_not_required_for_jobs(self):
        job = {"kind": "Job", "metadata": {"name": "j", "labels": GOOD["metadata"]["labels"]}, "spec": {"template": copy.deepcopy(GOOD["spec"]["template"])}}
        for key in ("readinessProbe", "livenessProbe"):
            job["spec"]["template"]["spec"]["containers"][0].pop(key)
        self.assertEqual(rules(job), [])

    def test_init_containers_need_no_probes(self):
        def edit(d):
            d["spec"]["template"]["spec"]["initContainers"] = [{
                "name": "i", "image": "x:1",
                "resources": {"requests": {"cpu": "1m", "memory": "1Mi"}, "limits": {"memory": "1Mi"}},
                "securityContext": {"allowPrivilegeEscalation": False},
            }]
        self.assertEqual(rules(variant(edit)), [])


class ResourceTest(unittest.TestCase):
    def test_k003_names_the_missing_request(self):
        doc = variant(lambda d: container(d)["resources"]["requests"].pop("cpu"))
        found = run(doc)
        self.assertEqual([f.rule for f in found], ["K003"])
        self.assertIn("cpu", found[0].message)
        self.assertNotIn("memory", found[0].message)

    def test_k003_no_resources_at_all(self):
        doc = variant(lambda d: container(d).pop("resources"))
        self.assertEqual(rules(doc), ["K003", "K004"])

    def test_k004_memory_limit_missing(self):
        doc = variant(lambda d: container(d)["resources"].pop("limits"))
        self.assertEqual(rules(doc), ["K004"])

    def test_cpu_limit_is_not_required(self):
        self.assertNotIn("K004", rules(GOOD))


class ImageTest(unittest.TestCase):
    def test_k005_variants(self):
        for image, bad in (("web:latest", True), ("web", True), ("registry:5000/web", True),
                           ("registry:5000/web:1.0", False), ("web@sha256:" + "a" * 64, False), ("web:1.0@sha256:" + "a" * 64, False)):
            with self.subTest(image=image):
                doc = variant(lambda d: container(d).__setitem__("image", image))
                self.assertEqual("K005" in rules(doc), bad)


class SecurityTest(unittest.TestCase):
    def test_k006_pod_level_setting_is_inherited(self):
        self.assertNotIn("K006", rules(GOOD))

    def test_k006_missing(self):
        doc = variant(lambda d: d["spec"]["template"]["spec"].pop("securityContext"))
        self.assertEqual(rules(doc), ["K006", "K010"])

    def test_k006_container_overrides_pod(self):
        doc = variant(lambda d: container(d)["securityContext"].update({"runAsNonRoot": False}))
        self.assertEqual(rules(doc), ["K006"])

    def test_k007_privilege_escalation(self):
        doc = variant(lambda d: container(d).pop("securityContext"))
        self.assertEqual(rules(doc), ["K007"])

    def test_k010_seccomp(self):
        doc = variant(lambda d: d["spec"]["template"]["spec"]["securityContext"].pop("seccompProfile"))
        self.assertEqual(rules(doc), ["K010"])

    def test_container_level_seccomp_is_accepted(self):
        def edit(d):
            d["spec"]["template"]["spec"]["securityContext"].pop("seccompProfile")
            container(d)["securityContext"]["seccompProfile"] = {"type": "RuntimeDefault"}
        self.assertEqual(rules(variant(edit)), [])


class AvailabilityTest(unittest.TestCase):
    def pdb(self, match, namespace=None):
        meta = {"name": "web"}
        if namespace:
            meta["namespace"] = namespace
        return {"apiVersion": "policy/v1", "kind": "PodDisruptionBudget", "metadata": meta,
                "spec": {"maxUnavailable": 1, "selector": {"matchLabels": match}}}

    def test_k008_two_replicas_without_pdb(self):
        doc = variant(lambda d: d["spec"].update({"replicas": 2}))
        self.assertEqual(rules(doc), ["K008"])

    def test_k008_single_replica_needs_no_pdb(self):
        self.assertNotIn("K008", rules(GOOD))

    def test_k008_matching_pdb(self):
        doc = variant(lambda d: d["spec"].update({"replicas": 2}))
        self.assertEqual(run(doc, self.pdb({"app.kubernetes.io/name": "web"})), [])

    def test_k008_selector_that_does_not_match(self):
        doc = variant(lambda d: d["spec"].update({"replicas": 2}))
        self.assertEqual(rules(doc, self.pdb({"app.kubernetes.io/name": "other"})), ["K008"])

    def test_k008_pdb_in_another_namespace_does_not_count(self):
        doc = variant(lambda d: d["spec"].update({"replicas": 2}))
        self.assertEqual(rules(doc, self.pdb({"app.kubernetes.io/name": "web"}, "elsewhere")), ["K008"])

    def test_k008_empty_selector_does_not_count(self):
        doc = variant(lambda d: d["spec"].update({"replicas": 2}))
        self.assertEqual(rules(doc, self.pdb({})), ["K008"])

    def test_k008_statefulset_is_checked(self):
        doc = variant(lambda d: d.update({"kind": "StatefulSet"}) or d["spec"].update({"replicas": 3}))
        self.assertEqual(rules(doc), ["K008"])


class LabelTest(unittest.TestCase):
    def test_k009_lists_the_missing_labels(self):
        doc = variant(lambda d: d["metadata"]["labels"].pop("app.kubernetes.io/version"))
        found = run(doc)
        self.assertEqual([f.rule for f in found], ["K009"])
        self.assertIn("app.kubernetes.io/version", found[0].message)

    def test_k009_no_labels(self):
        doc = variant(lambda d: d["metadata"].pop("labels"))
        self.assertEqual(rules(doc), ["K009"])


if __name__ == "__main__":
    unittest.main()
