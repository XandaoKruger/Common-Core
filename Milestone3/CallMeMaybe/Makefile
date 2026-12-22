SGOINFRE ?= /sgoinfre/$(USER)/callmemaybe

ifeq ($(WAY),sgoinfre)
export UV_PROJECT_ENVIRONMENT = $(SGOINFRE)/venv
export UV_CACHE_DIR = $(SGOINFRE)/uv-cache
export HF_HOME = $(SGOINFRE)/hf
endif

FLAGS =  --warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

FLAKE8_EXCLUDE = .venv,.git,__pycache__,.mypy_cache,llm_sdk
MYPY_EXCLUDE = '(\.venv|llm_sdk)/'

ARGS ?= 
IN ?= /sgoinfre/$(USER)/moulinette/data/input

ifeq ($(ARGS),on)
override ARGS = --functions_definition $(IN)/functions_definition.json --input $(IN)/function_calling_tests.json --output data/output/moulinette.json
endif

install:
	@echo "\033[0;36mSynchronizing dependencies\033[0m"
	@uv sync

run:
	@echo "\033[0;32mInitializing processes\033[0m"
	@uv run python -m src ${ARGS}

debug:
	@uv run python3 -m pdb -m src ${ARGS}

clean:
	@rm -rf .mypy_cache .pytest_cache
	@rm -rf __pycache__ src/__pycache__ llm_sdk/__pycache__
	@echo "\033[0;31m All caches removed.\033[0m"

lint:
	@echo "\033[0;35mRunning mypy with flags\033[0m"
	@uv run mypy . --exclude ${MYPY_EXCLUDE} ${FLAGS}

	@echo " "

	@echo "\033[0;35mRunning flake8 .\033[0m"
	@uv run flake8 --exclude=${FLAKE8_EXCLUDE} .

lint-strict:
	@echo "\033[0;35mRunning mypy --strict .\033[0m"
	@uv run mypy . --exclude $(MYPY_EXCLUDE) --strict

	@echo " "

	@echo "\033[0;35mRunning flake8 .\033[0m"
	@uv run flake8 --exclude=${FLAKE8_EXCLUDE} .

.PHONY: install run debug clean lint lint-strict
