import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from generate import fill_template, interactively_substitute_fields


def job_pdf(command):
    job = next(arg.split("=", 1)[1] for arg in command if arg.startswith("-jobname="))
    return job + ".pdf"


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

    def test_interrupted_answers_leave_the_draft_intact(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "in.tex"
            draft = Path(folder) / "draft.tex"
            template.write_text("<Name> and <City>", encoding="utf-8")
            draft.write_text("Old draft", encoding="utf-8")
            with patch("builtins.input", side_effect=["Test", EOFError]), self.assertRaises(EOFError):
                interactively_substitute_fields(template, draft)
            self.assertEqual(draft.read_text(encoding="utf-8"), "Old draft")
            self.assertFalse(list(template.parent.glob(".autodoc-*")))

    def test_hard_link_to_template_is_refused_before_prompting(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "in.tex"
            alias = Path(folder) / "alias.tex"
            template.write_text("<Name>", encoding="utf-8")
            os.link(template, alias)
            with patch("builtins.input", side_effect=AssertionError), self.assertRaises(ValueError):
                interactively_substitute_fields(template, alias)

    def test_compiler_failure_or_empty_document_preserves_previous_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "template.tex"
            template.write_text("<Name>", encoding="utf-8")
            output = Path(folder) / "output.pdf"
            output.write_bytes(b"previous")
            for code, result in [(1, b"partial"), (0, b""), (0, None)]:
                with self.subTest(code=code, result=result):
                    def run(command, *, cwd, code=code, result=result, **_kwargs):
                        if result is not None:
                            (cwd / job_pdf(command)).write_bytes(result)
                        return Mock(returncode=code)

                    with patch("generate.subprocess.run", side_effect=run), \
                         patch("builtins.input", return_value="Test"), \
                         self.assertRaisesRegex(RuntimeError, "destination is unchanged"):
                        interactively_substitute_fields(template, output, pdf=True)
                    self.assertEqual(output.read_bytes(), b"previous")
            self.assertEqual(len(list(Path(folder).glob(".autodoc-*/tmp.tex"))), 3)

    def test_compilation_is_isolated_and_staged_next_to_the_destination(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "template.tex"
            output = Path(folder) / "old file.pdf"
            template.write_text("<Name> <Name>", encoding="utf-8")
            output.write_bytes(b"old")
            other = Path(folder) / "tmp.tex"
            other.write_text("Unrelated", encoding="utf-8")

            def run(command, *, cwd, **_kwargs):
                self.assertIn("-no-shell-escape", command)
                self.assertEqual(cwd.parent, output.parent)
                self.assertEqual(output.read_bytes(), b"old")
                self.assertEqual((cwd / "tmp.tex").read_text(encoding="utf-8"), r"R\&D R\&D")
                (cwd / job_pdf(command)).write_bytes(b"new")
                return Mock(returncode=0)

            with patch("generate.subprocess.run", side_effect=run), patch("builtins.input", return_value="R&D"):
                interactively_substitute_fields(template, output, pdf=True)
            self.assertEqual(output.read_bytes(), b"new")
            self.assertEqual(other.read_text(encoding="utf-8"), "Unrelated")
            self.assertFalse(list(template.parent.glob(".autodoc-*")))

    @unittest.skipUnless(os.name == "posix", "POSIX file modes")
    def test_existing_draft_permissions_and_symbolic_link_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            template = Path(folder) / "in.tex"
            output = Path(folder) / "draft.tex"
            link = Path(folder) / "latest.tex"
            output.write_text("Old", encoding="utf-8")
            output.chmod(0o600)
            link.symlink_to(output.name)
            template.write_text("New", encoding="utf-8")
            interactively_substitute_fields(template, link)
            self.assertTrue(link.is_symlink())
            self.assertEqual(output.read_text(encoding="utf-8"), "New")
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
