#!/usr/bin/env bash
# CI jobs "container" and "addons": run the README one-liner inside a brand new container, the closest thing to a fresh
# WSL2 Ubuntu. Usage: TAG=c2404 container.sh <image> <profile> <evidence dir> [extra install args]
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMG="$1"; PROFILE="$2"; EV="$3"; shift 3
mkdir -p "$EV"; chmod 777 "$EV"
# WSL2 kernels do not restrict unprivileged user namespaces through AppArmor; make the container host behave the same.
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0 > "$EV/host_sysctl.txt" 2>&1 || true
docker run --rm --privileged -e GH_TOKEN -e GITHUB_REPOSITORY -e GITHUB_SHA -e PROFILE="$PROFILE" -e EXTRA="$*" -e TAG="${TAG:-c}" \
  -v "$EV:/ev" -v "$SRC/tools/ci/in_container.sh:/in_container.sh:ro" "$IMG" bash /in_container.sh > "$EV/docker.txt" 2>&1
echo "docker rc=$?" | tee "$EV/rc.txt"
tail -n 40 "$EV/docker.txt"
exit 0
