#!/usr/bin/env bash
# Build a single-file sweatsheet executable with PyInstaller.
#
#   ./build.sh          build into dist/sweatsheet
#   ./build.sh clean    delete build/, dist/ and the .spec file
#
# The executable only runs on the OS you build it on.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ "${1:-}" == "clean" ]]; then
    rm -rf build dist sweatsheet.spec
    echo "Removed build/, dist/ and sweatsheet.spec"
    exit 0
fi

if ! command -v uv >/dev/null 2>&1; then
    echo "error: uv is not installed. See https://docs.astral.sh/uv/getting-started/installation/" >&2
    exit 1
fi

# Install the project and PyInstaller (the "build" group) into .venv
uv sync --group build

# Start from a clean slate so old files never end up in the build
rm -rf build dist sweatsheet.spec

uv run pyinstaller \
    --onefile \
    --name sweatsheet \
    --paths src \
    --collect-all garmin_fit_sdk \
    src/sweatsheet/__main__.py

# Remove the leftovers, keep only dist/
rm -rf build sweatsheet.spec

echo
echo "Built dist/sweatsheet"
echo "Try it: ./dist/sweatsheet --help"