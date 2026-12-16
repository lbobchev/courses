import unittest

from dflint.parser import parse


class ParserTest(unittest.TestCase):
    def test_keywords_are_upper_case_and_lines_are_one_based(self):
        result = parse("from alpine:3.21\nrun echo hi\n")
        self.assertEqual([(i.keyword, i.line) for i in result.instructions], [("FROM", 1), ("RUN", 2)])

    def test_comments_and_blank_lines_are_skipped(self):
        result = parse("# one\n\nFROM alpine:3.21\n\n# two\nRUN true\n")
        self.assertEqual([(i.keyword, i.line) for i in result.instructions], [("FROM", 3), ("RUN", 6)])

    def test_line_continuation_joins_lines(self):
        result = parse("RUN apt-get update \\\n && apt-get install -y curl\n")
        instruction = result.instructions[0]
        self.assertEqual(instruction.args, "apt-get update  && apt-get install -y curl".replace("  ", " "))
        self.assertEqual((instruction.line, instruction.end_line), (1, 2))

    def test_comment_inside_a_continuation_is_dropped(self):
        result = parse("RUN a \\\n  # note\n  && b\nUSER app\n")
        self.assertEqual(result.instructions[0].args, "a && b")
        self.assertEqual(result.instructions[1].line, 4)

    def test_stages_and_names(self):
        result = parse("FROM golang:1.27 AS build\nRUN go build\nFROM scratch\nCOPY --from=build /a /a\n")
        stages = result.stages()
        self.assertEqual([(s.name, s.image, s.line) for s in stages], [("build", "golang:1.27", 1), (None, "scratch", 3)])
        self.assertEqual([i.keyword for i in stages[0].instructions], ["RUN"])

    def test_flags_and_body(self):
        instruction = parse("RUN --mount=type=cache,target=/c pip install x\n").instructions[0]
        self.assertEqual(instruction.flags, ["--mount=type=cache,target=/c"])
        self.assertEqual(instruction.body, "pip install x")

    def test_json_form_words(self):
        instruction = parse('CMD ["python", "-m", "app"]\n').instructions[0]
        self.assertTrue(instruction.is_json_form)
        self.assertEqual(instruction.words(), ["python", "-m", "app"])

    def test_empty_text(self):
        self.assertEqual(parse("").instructions, ())


if __name__ == "__main__":
    unittest.main()
