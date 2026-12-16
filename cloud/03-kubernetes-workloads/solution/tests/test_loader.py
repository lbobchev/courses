import os
import tempfile
import unittest

from kcheck.loader import ManifestError, load_path, load_text

TWO = """\
apiVersion: v1
kind: Service
metadata:
  name: a
---
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: b
  namespace: team
"""


class LoaderTest(unittest.TestCase):
    def test_multi_document_stream(self):
        manifests = load_text(TWO)
        self.assertEqual([m.ref for m in manifests], ["Service/a", "Deployment/b"])

    def test_empty_documents_are_skipped(self):
        self.assertEqual(load_text("---\n---\n"), [])

    def test_namespace_defaults(self):
        manifests = load_text(TWO)
        self.assertEqual([m.namespace for m in manifests], ["default", "team"])

    def test_invalid_yaml(self):
        with self.assertRaises(ManifestError):
            load_text("a: [unclosed\n")

    def test_not_a_kubernetes_object(self):
        with self.assertRaises(ManifestError) as caught:
            load_text("- just\n- a list\n", "list.yaml")
        self.assertIn("list.yaml", str(caught.exception))
        with self.assertRaises(ManifestError):
            load_text("name: x\n")

    def test_yaml_does_not_construct_python_objects(self):
        with self.assertRaises(ManifestError):
            load_text("kind: X\nvalue: !!python/object/apply:os.getcwd []\n")

    def test_load_directory_reads_yaml_and_yml_in_name_order(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, kind in (("b.yml", "Service"), ("a.yaml", "Pod"), ("c.txt", "Ignored")):
                with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
                    handle.write(f"kind: {kind}\nmetadata:\n  name: {name[0]}\n")
            self.assertEqual([m.ref for m in load_path(folder)], ["Pod/a", "Service/b"])

    def test_load_single_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "one.yaml")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("kind: Pod\nmetadata:\n  name: p\n")
            self.assertEqual(len(load_path(path)), 1)


if __name__ == "__main__":
    unittest.main()
