# Convenient commands for development
.PHONY: help clean test test-all install dev-install lint format type-check docs

help:
	@echo "Available commands:"
	@echo "  make install       Install package in production mode"
	@echo "  make dev-install   Install package in development mode"
	@echo "  make test          Run tests"
	@echo "  make test-all      Run tests on all Python versions"
	@echo "  make lint          Run linting checks"
	@echo "  make format        Format code with black"
	@echo "  make type-check    Run type checking with mypy"
	@echo "  make docs          Build documentation"
	@echo "  make clean         Clean build artifacts"

install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"

test:
	pytest --cov=ecocash --cov-report=term-missing

test-all:
	tox

lint:
	flake8 ecocash tests
	black --check ecocash tests examples

format:
	black ecocash tests examples

type-check:
	mypy ecocash

docs:
	cd docs && sphinx-build -b html . _build

clean:
	rm -rf build dist *.egg-info
	rm -rf .pytest_cache .coverage coverage.xml
	rm -rf .tox .mypy_cache
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete