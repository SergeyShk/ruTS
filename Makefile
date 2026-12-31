.PHONY: help uv deps lock lint ruff format mypy test test-cov test-examples clean clean-build clean-pyc clean-test build publish publish-test docs-core docs-build docs-serve docs-deploy notebooks demo demo-login demo-upload
.DEFAULT_GOAL := help
APP_PATH := ruts
TESTS_PATH := tests
DEMO_PATH := demo
EXAMPLES_PATH := examples
# Python в блоках кода Markdown форматирует и хук ruff-format pre-commit
MARKDOWN_FILES := $(shell git ls-files '*.md')
HF_SPACE := SergeyShk/ruTS

help: ## Показать список команд
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-20s %s\n", $$1, $$2}'

uv: ## Проверить наличие uv
	@which uv >/dev/null 2>&1 || { \
		echo "uv не установлен. Выполните 'curl -LsSf https://astral.sh/uv/install.sh | sh' или 'brew install uv'"; \
		exit 1; \
	}

deps: uv ## Установить зависимости
ifeq ($(MODE), ci)
	uv sync --locked --all-groups --no-group examples
else
	uv sync --all-groups --no-group examples
endif

lock: uv ## Обновить lock-файл до последних версий зависимостей
	uv lock --upgrade

lint: ruff mypy ## Запустить все проверки кода

ruff: deps ## Проверить и отформатировать код с помощью ruff
ifeq ($(MODE), ci)
	uv run ruff check $(APP_PATH) $(TESTS_PATH) $(DEMO_PATH) $(EXAMPLES_PATH) scripts conftest.py
	uv run ruff format $(APP_PATH) $(TESTS_PATH) $(DEMO_PATH) $(EXAMPLES_PATH) scripts conftest.py $(MARKDOWN_FILES) --check
else
	uv run ruff check $(APP_PATH) $(TESTS_PATH) $(DEMO_PATH) $(EXAMPLES_PATH) scripts conftest.py --fix
	uv run ruff format $(APP_PATH) $(TESTS_PATH) $(DEMO_PATH) $(EXAMPLES_PATH) scripts conftest.py $(MARKDOWN_FILES)
endif

format: deps ## Отформатировать код
	uv run ruff format $(APP_PATH) $(TESTS_PATH) $(DEMO_PATH) $(EXAMPLES_PATH) scripts conftest.py $(MARKDOWN_FILES)

mypy: deps ## Проверить типы с помощью mypy
	uv run mypy

test: docs-core ## Запустить тесты
	uv run pytest -m "not network and not examples"

test-cov: docs-core ## Запустить тесты с проверкой покрытия
	uv run pytest -m "not network and not examples" --cov $(APP_PATH)

test-examples: deps ## Сверить результаты примеров документации
	uv run pytest -m examples

clean: clean-build clean-pyc clean-test ## Удалить все артефакты
	rm -f .coverage coverage.xml

clean-build: ## Удалить артефакты сборки
	rm -fr build/ dist/ .eggs/ target/
	find . -name '*.egg-info' -exec rm -fr {} +
	find . -name '*.egg' -exec rm -f {} +

clean-pyc: ## Удалить артефакты компиляции
	find . -name '*.pyc' -delete
	find . -name '*.pyo' -delete
	find . -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true

clean-test: ## Удалить артефакты тестирования и линтинга
	rm -fr .pytest_cache .mypy_cache .ruff_cache

build: clean uv ## Собрать дистрибутив
	uv build
	ls -l dist

publish: build ## Опубликовать релиз на PyPI
	uv publish

publish-test: build ## Опубликовать релиз на TestPyPI
	uv publish --index testpypi

docs-core: deps ## Загрузить страницы anyTS, которые подключает документация; ANYTS_DIR=../anyTS берет локальный клон
	uv run python scripts/core_docs.py $(ANYTS_DIR)

docs-build: docs-core ## Собрать документацию
	rm -fr site/
	uv run mkdocs build --strict

notebooks: uv ## Выполнить ноутбуки из examples/ и записать вывод в файлы
	uv sync --group examples
	uv run pytest --nbmake --overwrite $(EXAMPLES_PATH) -p no:cacheprovider
	uv run nbstripout --keep-output --keep-count --extra-keys metadata.language_info.version $(EXAMPLES_PATH)/*.ipynb

docs-serve: docs-core ## Запустить сервер документации
	uv run mkdocs serve

docs-deploy: docs-core ## Задеплоить документацию
	uv run mkdocs gh-deploy --strict

demo: deps ## Запустить демо локально
	uv run --with "gradio>=6.33,<7" python $(DEMO_PATH)/app.py

demo-login: uv ## Войти в Hugging Face для заливки демо
	uvx --from huggingface_hub hf auth login

demo-upload: uv ## Залить демо в Space на Hugging Face
	uvx --from huggingface_hub hf upload $(HF_SPACE) $(DEMO_PATH) . --repo-type space --delete "__pycache__/*" --exclude "__pycache__/*"
