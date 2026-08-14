#!/usr/bin/env bash
# Zentry Global Test & Coverage Runner
# Runs each package test suite from its own root so same-named tests packages do not collide.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHON_BIN="${ROOT_DIR}/.venv/bin/python"
COMMON_PYTHONPATH="${ROOT_DIR}/zentry_core/src:${ROOT_DIR}/zentry_market_data/src:${ROOT_DIR}/zentry_ingestion/src:${ROOT_DIR}/zentry_app/src"
APP_PYTHONPATH="${COMMON_PYTHONPATH}:${ROOT_DIR}/zentry_app/src/zentry_app"

if [ ! -x "$PYTHON_BIN" ]; then
    echo "Expected virtual environment at .venv. Create it and install dependencies first."
    echo "Try: uv venv && uv pip install -r requirements.txt"
    exit 1
fi

run_package_tests() {
    local package_dir="$1"
    local package_name="$2"
    local pythonpath="$3"

    echo "-------------------------------------------"
    echo " Running tests for: ${package_name}"
    echo "-------------------------------------------"

    (
        cd "${ROOT_DIR}/${package_dir}"
        PYTHONPATH="$pythonpath" "$PYTHON_BIN" -m pytest tests --cov="$package_name" --cov-report=term-missing
    )
}

echo "==========================================="
echo " ZENTRY GLOBAL TEST & COVERAGE SUITE "
echo "==========================================="

run_package_tests "zentry_core" "zentry_core" "$COMMON_PYTHONPATH"
run_package_tests "zentry_ingestion" "zentry_ingestion" "$COMMON_PYTHONPATH"
run_package_tests "zentry_market_data" "zentry_market_data" "$COMMON_PYTHONPATH"
run_package_tests "zentry_app" "zentry_app" "$APP_PYTHONPATH"

echo "==========================================="
echo " ALL TESTS COMPLETED "
echo "==========================================="
