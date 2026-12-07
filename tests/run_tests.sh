#!/usr/bin/env bash
# Run every Pantheon test on a fresh knowledge folder built in a temporary directory.
# Usage: bash tests/run_tests.sh   (exit 0 when every suite passes)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(dirname "$HERE")"
SKILL="$REPO/pantheon"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/pantheon_tests.XXXXXX")"
unset RULES_DIR RULES_UNLOCK
status=0

if ! python3 -I -B "$SKILL/scripts/scaffold.py" --target "$WORK/folder" --owner "Test Owner" \
    --with research,papers,coverage --tools claude,codex,gemini,cursor > "$WORK/scaffold.txt" 2>&1; then
  echo "FAIL scaffold: see $WORK/scaffold.txt"
  exit 1
fi

run() {
  name=$1
  shift
  if python3 -I -B "$@" > "$WORK/$name.txt" 2>&1; then
    echo "PASS $name: $(tail -1 "$WORK/$name.txt")"
  else
    echo "FAIL $name: $(tail -1 "$WORK/$name.txt") (full output in $WORK/$name.txt)"
    status=1
  fi
}

run test_promote "$HERE/test_promote.py" "$SKILL" "$WORK/promote"
run test_guard "$HERE/test_guard.py" "$WORK/folder"
run test_guard_probes "$HERE/test_guard_probes.py" "$WORK/folder"
run test_folder_checks "$HERE/test_folder_checks.py" "$WORK/folder" "$WORK/checks"
run test_scaffold "$HERE/test_scaffold.py" "$SKILL" "$WORK/scaffold"

if cmp -s "$REPO/PANTHEON_BLUEPRINT.md" "$SKILL/references/BLUEPRINT.md"; then
  echo "PASS blueprint: PANTHEON_BLUEPRINT.md is identical to pantheon/references/BLUEPRINT.md"
else
  echo "FAIL blueprint: PANTHEON_BLUEPRINT.md differs from pantheon/references/BLUEPRINT.md"
  status=1
fi

echo "outputs kept in $WORK"
exit $status
