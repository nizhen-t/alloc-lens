PYTHON ?= python3
PYTHONPATH := src

INPUT ?= tests/fixtures/guest-allocinfo-ioctl-sample.json
OUTPUT ?= examples/demo.html
NOTE ?= QEMU guest

.PHONY: demo test

demo:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m allocinfo_report.report $(INPUT) -o $(OUTPUT) --note "$(NOTE)"

test:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m unittest discover -s tests -v
