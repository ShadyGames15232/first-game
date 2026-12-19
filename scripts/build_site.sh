#!/usr/bin/env bash
# Builds the whole arcade into the _site folder.
# - A folder with main.py is a Python game: pygbag turns it into a web game.
# - A folder with index.html is a JavaScript game: copied as it is.
set -euo pipefail
cd "$(dirname "$0")/.."

rm -rf _site
mkdir -p _site
cp index.html _site/

for dir in */; do
  name="${dir%/}"
  case "$name" in _site|scripts|tests) continue ;; esac
  if [ -f "$name/main.py" ]; then
    echo "Building Python game: $name"
    rm -rf "$name/build"
    # let the game show which version it is
    echo "${GITHUB_RUN_NUMBER:-dev}" > "$name/version.txt"
    python -m pygbag --build "$name"
    rm -f "$name/version.txt"
    mkdir -p "_site/$name"
    cp -r "$name/build/web/." "_site/$name/"
    python scripts/style_start_screen.py "_site/$name/index.html" "$name"
  elif [ -f "$name/index.html" ]; then
    echo "Copying web game: $name"
    cp -r "$name" "_site/$name"
  fi
done

echo "Site contents:"
find _site -maxdepth 2 | sort
