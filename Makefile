.PHONY: all test
all:
	python3 generate.py template.tex tmp.tex
	pdflatex -halt-on-error -interaction=nonstopmode --jobname=output tmp.tex
	rm -f tmp.tex output.log output.aux

test:
	python3 -m unittest
