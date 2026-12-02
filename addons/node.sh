#!/usr/bin/env bash
# Add-on node: user-space Node.js LTS (no sudo, checksum verified). Needed by the re and browser add-ons.
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
ensure_node || exit 1
dry && exit 0
ees_record addon "node=$(node --version 2>/dev/null)"
