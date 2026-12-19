PYTHON ?= python3

.PHONY: test check run seed

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

check: test
	$(PYTHON) -m compileall -q splitpot tests

run:
	$(PYTHON) -m splitpot serve

seed:
	$(PYTHON) -m splitpot seed --reset
