import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from generate import fill_template, interactively_substitute_fields


class TemplateTest(unittest.TestCase):
    def test_prompts_once_in_source_order(self):
        prompt = Mock(side_effect=["Café", "Paris"])
        self.assertEqual(fill_template("<N> in <City> (<N>)", prompt), "Café in Paris (Café)")
        self.assertEqual([call.args[0] for call in prompt.call_args_list], ["N: ", "City: "])

    def test_reserved_characters_and_placeholder_in_answer(self):
        answer = r"R&D 50% #1_$ {x} ~ ^ \ <X>"
        expected = (r"R\&D 50\% \#1\_\$ \{x\} \textasciitilde{} "
                    r"\textasciicircum{} \textbackslash{} \textless{}X\textgreater{}")
        self.assertEqual(fill_template("<X>", lambda _: answer), expected)

    def test_raw_answer_remains_literal(self):
        self.assertEqual(fill_template("<X>", lambda _: r"\emph{<X>}", raw=True), r"\emph{<X>}")

    def test_automatic_date_and_unmatched_delimiters(self):
        result = fill_template("<a\nb> <WRITING DATE>", Mock(side_effect=AssertionError))
        self.assertRegex(result, r"^<a\nb> Le \d{1,2} \w+ \d{4}$")

    def test_refuses_to_overwrite_template(self):
        with tempfile.TemporaryDirectory() as directory:
            template = Path(directory) / "in.tex"
            template.write_text("<X>", encoding="utf-8")
            with self.assertRaises(ValueError):
                interactively_substitute_fields(template, template)
            self.assertEqual(template.read_text(encoding="utf-8"), "<X>")
