"""Fill a trusted LaTeX template with interactive text answers."""

import argparse
import re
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


def fill_template(template, prompt=input, *, raw=False):
    """Prompt once per field. Never search the answers for more fields."""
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


def interactively_substitute_fields(inputPath, outputPath, *, raw=False):
    source, target = Path(inputPath), Path(outputPath)
    if source.resolve() == target.resolve() or (target.exists() and source.samefile(target)):
        raise ValueError("The output must be different from the template")
    content = fill_template(source.read_text(encoding="utf-8"), raw=raw)
    target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--raw", action="store_true", help="Allow trusted LaTeX answers")
    args = parser.parse_args()
    try:
        interactively_substitute_fields(args.template, args.output, raw=args.raw)
    except EOFError:
        parser.error("Input ended before all fields were filled")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
