RUN := conda run --no-capture-output -n pommerman_student
AGENT_DIR := pommerman_students/student_agents/group187
SRC := $(AGENT_DIR)/group187 arena tests

.PHONY: fmt lint typecheck test test-slow check stress resources submission export web-bundle paper

fmt:
	$(RUN) ruff format $(SRC)
	$(RUN) ruff check --fix $(SRC)

lint:
	$(RUN) ruff format --check $(SRC)
	$(RUN) ruff check $(SRC)

typecheck:
	$(RUN) pyright

test:
	$(RUN) python -m pytest -q

test-slow:
	$(RUN) python -m pytest -q -m slow

check: lint typecheck test

stress:
	$(RUN) python -m arena.stress

resources:
	$(RUN) python -W ignore -m arena.resources

submission:
	cd pommerman_students/student_agents && $(RUN) python check_submission.py --gn 187
	$(RUN) python -m arena.package

export:
	$(RUN) python -m arena.export

web-bundle:
	$(RUN) python -m arena.webbundle

paper: export
	@! grep -l NotAvailable paper/generated/*.tex || (echo "generated numbers still n/a"; exit 1)
	cd paper && tectonic -X compile main.tex
