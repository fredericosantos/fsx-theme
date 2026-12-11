#!/usr/bin/env bash
# comment
set -euo pipefail
NAME="fsx"
COUNT=42
export PATH="$HOME/bin:$PATH"

greet() {
  local who="${1:-world}"
  echo "hello, $who" >&2
}

if [[ -f "$NAME.txt" && $COUNT -gt 3 ]]; then
  greet "$NAME"
elif grep -q 'pattern' file.txt; then
  cat file.txt | sed -e 's/a/b/' --in-place > out.txt
fi

for f in *.py; do
  echo "$(basename "$f")"
done
