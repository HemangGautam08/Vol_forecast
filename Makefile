# Run from the repo root. Run `make panel` once before `make results` or `make dev`.
PY ?= python

.PHONY: results dev report panel checks costs

# baselines, model and test run, then print all results to reports/results.txt
results:
	@$(PY) -m src.baselines
	@$(PY) -m src.model
	@$(PY) -m src.run_test
	@$(PY) -m src.report
	@$(PY) -m src.costs

# development check only (no test period), saved to reports/dev_check.txt
dev:
	@$(PY) -m src.baselines
	@$(PY) -m src.model
	@$(PY) -m src.report dev

# print the saved results again without refitting
report:
	@$(PY) -m src.report

# build the stock-day panel from the raw downloads
panel:
	@$(PY) -m src.build_panel

# data checks, saved to reports/data_checks.txt
checks:
	@$(PY) -m src.checks

# trading cost of each forecast's order sizing, saved to reports/costs.txt
costs:
	@$(PY) -m src.costs
