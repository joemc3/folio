# Folio: one command each for checking and tidying. Use the venv directly.
PY := .venv/bin/python

.PHONY: check tidy

# The project has no linter configured; the test suite is the check.
check:
	$(PY) -m pytest -q

# A session here starts no containers or background services
# (`folio preview` is a foreground server; stop it with Ctrl-C or by its PID).
tidy:
	@echo "Nothing to tidy: Folio sessions start no containers or services."
