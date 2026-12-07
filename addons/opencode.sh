#!/usr/bin/env bash
# Add-on opencode: OpenCode CLI, pinned, in user space (no sudo). It installs the program only.
# Wire a project for it afterwards with: ees harness add opencode
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
harness_cli opencode "$OPENCODE_PKG" opencode
