import json
import os
import shutil
import tempfile
import unittest

from dataset import Case, DatasetError, audit_dataset, load_dataset, split_dataset


class DatasetTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)

    def write(self, lines):
        path = os.path.join(self.folder, "cases.jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        return path


class LoadTests(DatasetTestCase):
    def test_loads_cases_and_skips_blank_lines(self):
        path = self.write(
            [
                json.dumps({"id": "a", "input": "2+2?", "expected": "4", "tags": ["math"]}),
                "",
                json.dumps({"id": "b", "input": "Capital of France?"}),
            ]
        )
        self.assertEqual(
            load_dataset(path),
            [Case("a", "2+2?", "4", ("math",)), Case("b", "Capital of France?", None, ())],
        )

    def test_invalid_json_names_the_line(self):
        path = self.write([json.dumps({"id": "a", "input": "x"}), "{not json"])
        with self.assertRaises(DatasetError) as caught:
            load_dataset(path)
        self.assertEqual(str(caught.exception), "line 2: invalid JSON")

    def test_missing_or_empty_fields(self):
        for row in ({"input": "x"}, {"id": "a"}, {"id": "", "input": "x"}, {"id": 1, "input": "x"}):
            with self.assertRaises(DatasetError, msg=row):
                load_dataset(self.write([json.dumps(row)]))

    def test_duplicate_id(self):
        path = self.write([json.dumps({"id": "a", "input": "x"}), json.dumps({"id": "a", "input": "y"})])
        with self.assertRaises(DatasetError) as caught:
            load_dataset(path)
        self.assertIn("duplicate id 'a'", str(caught.exception))

    def test_bad_tags_and_non_object(self):
        with self.assertRaises(DatasetError):
            load_dataset(self.write([json.dumps({"id": "a", "input": "x", "tags": "math"})]))
        with self.assertRaises(DatasetError):
            load_dataset(self.write(["[1, 2]"]))


def make_cases():
    cases = []
    for tag, count in (("math", 10), ("geo", 6), ("solo", 1)):
        for number in range(count):
            cases.append(Case(f"{tag}-{number:02d}", f"question {tag} {number}", "x", (tag,)))
    return cases


class SplitTests(unittest.TestCase):
    def test_split_is_disjoint_and_complete(self):
        cases = make_cases()
        train, test = split_dataset(cases, 0.3, seed=1)
        self.assertEqual(sorted(c.id for c in train + test), sorted(c.id for c in cases))
        self.assertFalse({c.id for c in train} & {c.id for c in test})

    def test_split_is_stratified_by_the_first_tag(self):
        _, test = split_dataset(make_cases(), 0.3, seed=1)
        tags = [c.tags[0] for c in test]
        self.assertEqual((tags.count("math"), tags.count("geo"), tags.count("solo")), (3, 2, 0))

    def test_same_seed_same_split_and_other_seed_other_split(self):
        cases = make_cases()
        self.assertEqual(split_dataset(cases, 0.3, seed=5), split_dataset(list(reversed(cases)), 0.3, seed=5))
        self.assertNotEqual(split_dataset(cases, 0.3, seed=5)[1], split_dataset(cases, 0.3, seed=6)[1])

    def test_results_are_sorted_by_id(self):
        train, test = split_dataset(make_cases(), 0.3, seed=2)
        self.assertEqual([c.id for c in train], sorted(c.id for c in train))
        self.assertEqual([c.id for c in test], sorted(c.id for c in test))


class AuditTests(unittest.TestCase):
    def test_clean_dataset_has_no_findings(self):
        cases = [Case(f"c{i}", f"question {i}", "yes" if i % 2 else "no") for i in range(6)]
        self.assertEqual(audit_dataset(cases), [])

    def test_duplicates_are_found_after_normalizing(self):
        cases = [Case("a", "What is  2+2?", "4"), Case("b", "what is 2+2?", "4"), Case("c", "other", "5")]
        self.assertEqual(audit_dataset(cases), ["duplicate_input: a, b"])

    def test_missing_expected_and_empty_input(self):
        findings = audit_dataset([Case("a", "q1", None), Case("b", "  ", "x")])
        self.assertEqual(findings, ["empty_input: b", "missing_expected: a"])

    def test_imbalanced_labels(self):
        cases = [Case(f"c{i}", f"q{i}", "no") for i in range(9)] + [Case("c9", "q9", "yes")]
        self.assertEqual(audit_dataset(cases), ["imbalanced_expected: 'no' is 90% of the labels"])

    def test_small_datasets_are_not_checked_for_balance(self):
        self.assertEqual(audit_dataset([Case(f"c{i}", f"q{i}", "no") for i in range(4)]), [])


if __name__ == "__main__":
    unittest.main()
