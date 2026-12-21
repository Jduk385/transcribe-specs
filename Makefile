PYTEST ?= pytest

.PHONY: test test-unit test-integration

test:
	python -m pytest

test-unit:
	python -m pytest tests -k "not integration"

test-integration:
	RUN_LIVE_TESTS=1 python -m pytest tests/test_github_models.py -k integration
