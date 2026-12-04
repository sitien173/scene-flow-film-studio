#!/usr/bin/env bash
# Fail if bundled third-party skills differ from tests/bundled.sha256 or lack attribution files.
# After a deliberate upstream update, regenerate with: bash tests/check-bundled.sh --update
set -euo pipefail
cd "$(dirname "$0")/.."

sums() {
  if [ ! -d skills/gflow-cli ] || [ ! -d skills/video-production ]; then
    echo "missing bundled skill directories" >&2
    return 1
  fi
  find skills/gflow-cli skills/video-production -type f \
    ! -path '*/__pycache__/*' ! -name '*.pyc' \
    -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
}

if [ "${1:-}" = "--update" ]; then
  sums > tests/bundled.sha256
  exit 0
fi

test -f LICENSE-gflow-cli
test -f THIRD_PARTY_NOTICES.md
test -f tests/bundled.sha256
diff -u <(sums) tests/bundled.sha256
echo "OK  bundled skills and third-party notices verified"
