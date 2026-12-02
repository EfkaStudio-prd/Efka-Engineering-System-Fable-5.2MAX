#!/usr/bin/env bash
# Add-on gh: GitHub CLI from the distro repository.
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
have gh || apt_install gh || exit 1
dry && exit 0
have gh || { warn "gh belum ada setelah apt"; exit 1; }
log "  $(gh --version | head -1). Login: gh auth login"
ees_record addon "gh=$(gh --version | head -1 | awk '{print $3}')"
