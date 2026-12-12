# Autodoc

Fill a LaTeX template interactively and compile a PDF.

## Quick start

Install Python 3.8 or later, GNU Make and pdfLaTeX with the `geometry` package.
Run the following commands in this directory.

```sh
python3 -m pip install Babel
make
```

Edit `template.tex` to change the document. Each field is a name between angle
brackets on one line, such as `<FULL NAME>`. Autodoc asks for each distinct
name once, in order of appearance. Reuse a name for identical values, or
number the names to ask for different values. `<WRITING DATE>` automatically
inserts the current date in French.

The result is `output.pdf`. Running `make` again prompts for new answers.
A compilation failure leaves `tmp.tex` and `output.log` available for diagnosis.
These files may contain your answers.

## Generate LaTeX without compiling

```sh
python3 generate.py template.tex draft.tex
```

Files use UTF-8. Answers such as `R&D` and `50%` are escaped for LaTeX text.
Angle brackets in an answer never trigger new prompts. To enter LaTeX commands
as in earlier versions, pass `--raw` to the script. Only compile trusted
templates, and only use raw mode with trusted answers.

Run `make test` to check the substitution logic without pdfLaTeX.
