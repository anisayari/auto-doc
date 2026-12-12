# Autodoc

Fill a LaTeX template interactively and compile a PDF.

## Quick start

Install Python 3.8 or later, GNU Make and pdfLaTeX with the `geometry` package.
Install Latin Modern (`lmodern`) for better copy and paste of accented text
in the example template. Run the following commands in this directory.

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
To name the PDF yourself, run `python3 generate.py --pdf template.tex report.pdf`.
Use a template you trust. Each build runs pdfLaTeX with shell escape disabled
in its own directory beside the destination. Relative includes are looked up
beside the template.

An interrupted prompt, a failed compilation or a document with no pages leaves
the previous PDF intact. If compilation fails, the error message identifies
a private `.autodoc-…` folder with the filled `tmp.tex` and compiler log.
These files may contain your answers. Remove the folder after diagnosis.
Successful builds clean up their own temporary files.

## Generate LaTeX without compiling

```sh
python3 generate.py template.tex draft.tex
```

Files use UTF-8. Answers such as `R&D` and `50%` are escaped for LaTeX text.
Angle brackets in an answer never trigger new prompts. To enter LaTeX commands
as in earlier versions, pass `--raw` to the script. Only compile trusted
templates, and only use raw mode with trusted answers.

Run `make test` to check substitution and file handling with a simulated compiler.
