# Run from the repo root. Run `make panel` once before `make results`.
PY ?= python

.PHONY: results report panel checks

# baselines, model and test run, then print all results
results:
	@$(PY) -m src.baselines
	@$(PY) -m src.model
	@$(PY) -m src.run_test
	@$(PY) -m src.report

# print the saved results again without refitting
report:
	@$(PY) -m src.report

# build the stock-day panel from the raw downloads
panel:
	@$(PY) -m src.build_panel

# data checks, saved to reports/data_checks.txt
checks:
	@$(PY) -m src.checks