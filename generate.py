"""Fill a trusted LaTeX template with interactive text answers."""

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from babel.dates import format_date

FIELD = re.compile(r"<([^<>\r\n]+)>")
LATEX_TEXT = str.maketrans({
    "\\": r"\textbackslash{}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "<": r"\textless{}",
    ">": r"\textgreater{}",
    **{char: "\\" + char for char in "#$%&_{}"},
})


def fill_template(template, prompt=None, *, raw=False):
    """Prompt once per field. Never search the answers for more fields."""
    if prompt is None:
        prompt = input
    answers = {}

    def replace(match):
        name = match[1]
        if name not in answers:
            if name == "WRITING DATE":
                value = "Le " + format_date(date.today(), format="long", locale="fr")
            else:
                value = prompt(f"{name}: ")
            answers[name] = value if raw else value.translate(LATEX_TEXT)
        return answers[name]

    return FIELD.sub(replace, template)


def _publish(staged, target):
    # Replacing a restricted document must not make it readable by others.
    if target.is_file():
        staged.chmod(target.stat().st_mode & 0o666)
    staged.replace(target)


def _publish_pdf(content, template, target):
    """Compile privately and replace the old document only after a successful run."""
    work = Path(tempfile.mkdtemp(prefix=".autodoc-", dir=target.parent))
    keep_diagnostics = False
    try:
        (work / "tmp.tex").write_text(content, encoding="utf-8")
        # Keep relative includes working while isolating the job's auxiliary files.
        env = os.environ.copy()
        env["TEXINPUTS"] = os.pathsep.join(
            [".", str(template.resolve().parent), env.get("TEXINPUTS", "")]
        )
        # TeX may read stale .aux or .toc files through TEXINPUTS, even
        # when the working directory is empty. Use a unique job name.
        job = work.name.lstrip(".")
        result = subprocess.run(
            [
                "pdflatex", "-no-shell-escape", "-halt-on-error",
                "-interaction=nonstopmode", f"-jobname={job}", "tmp.tex",
            ],
            cwd=work, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, check=False,
        )
        document = work / f"{job}.pdf"
        if result.returncode or not document.is_file() or document.stat().st_size == 0:
            keep_diagnostics = True
            raise RuntimeError(
                "pdfLaTeX did not produce a usable PDF. The destination is unchanged. "
                f"Check {work} for diagnostics. These files may contain your answers."
            )
        _publish(document, target)
    finally:
        if not keep_diagnostics:
            shutil.rmtree(work)


def interactively_substitute_fields(inputPath, outputPath, *, raw=False, pdf=False):
    source, target = Path(inputPath), Path(outputPath).resolve()
    if source.resolve() == target or (target.exists() and source.samefile(target)):
        raise ValueError("The output must be different from the template")
    content = fill_template(source.read_text(encoding="utf-8"), raw=raw)
    if pdf:
        _publish_pdf(content, source, target)
    else:
        # Keep an existing draft intact on interruption or a failed write.
        with tempfile.TemporaryDirectory(prefix=".autodoc-", dir=target.parent) as folder:
            draft = Path(folder) / "draft.tex"
            draft.write_text(content, encoding="utf-8")
            _publish(draft, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pdf", action="store_true", help="Compile a PDF using pdfLaTeX")
    parser.add_argument("--raw", action="store_true", help="Allow trusted LaTeX answers")
    args = parser.parse_args()
    try:
        interactively_substitute_fields(args.template, args.output, raw=args.raw, pdf=args.pdf)
    except EOFError:
        parser.error("Input ended before all fields were filled")
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))
