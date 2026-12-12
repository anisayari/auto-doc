.PHONY: all test
all:
	python3 generate.py --pdf template.tex output.pdf

test:
	python3 -m unittest
