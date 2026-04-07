.PHONY: format lint test ci

format:
	ruff format --check .

lint:
	ruff check .

test:
	python manage.py test

ci: format lint test
