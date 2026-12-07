#!/usr/bin/env bash
# One browser check per machine at a time. mkdir is atomic, so the lock is a
# directory; its `owner` file says who holds it and since when.
#
#   browser-lock.sh acquire <label> [--wait SECONDS] [--break-stale]
#   browser-lock.sh refresh <label>     extend the lease during a long drive
#   browser-lock.sh release <label>
#   browser-lock.sh status
#
# The lock is a lease (default 90 min, PR_REVIEW_LOCK_LEASE_MIN), not a forever
# lock: an agent that dies while holding it must not block every later run. A
# lock older than the lease is stale. `acquire --break-stale` removes a stale
# lock; by hand: check `status`, confirm no browser run is alive, then
# `rm -rf ~/.cache/pr-review/browser.lock`.
#
# Exit codes: 0 ok, 1 usage or not the owner, 75 busy (still held after --wait).
set -euo pipefail

LOCK="${PR_REVIEW_LOCK_DIR:-$HOME/.cache/pr-review/browser.lock}"
LEASE_MIN="${PR_REVIEW_LOCK_LEASE_MIN:-90}"

owner_field() { sed -n "s/^$1=//p" "$LOCK/owner" 2>/dev/null || true; }

age_min() {
  local since now
  since="$(owner_field since)"
  now="$(date +%s)"
  [ -n "$since" ] || since="$now"
  echo $(( (now - since) / 60 ))
}

write_owner() {
  printf 'label=%s\nhost=%s\ncwd=%s\nsince=%s\n' \
    "$1" "$(hostname)" "$PWD" "$(date +%s)" >"$LOCK/owner"
}

status() {
  if [ -d "$LOCK" ]; then
    echo "held by: $(owner_field label) (host $(owner_field host), cwd $(owner_field cwd))"
    echo "age: $(age_min) min, lease: $LEASE_MIN min"
    if [ "$(age_min)" -ge "$LEASE_MIN" ]; then
      echo "STALE: older than the lease. If no browser run is alive, clear it with:"
      echo "  rm -rf $LOCK"
    fi
  else
    echo "free"
  fi
}

cmd="${1:-}"; shift || true
case "$cmd" in
  acquire)
    label="${1:?label required, e.g. 'e2e PR 123'}"; shift
    wait_s=600; break_stale=0
    while [ $# -gt 0 ]; do
      case "$1" in
        --wait) wait_s="$2"; shift 2 ;;
        --break-stale) break_stale=1; shift ;;
        *) echo "unknown flag $1" >&2; exit 1 ;;
      esac
    done
    mkdir -p "$(dirname "$LOCK")"
    deadline=$(( $(date +%s) + wait_s ))
    while ! mkdir "$LOCK" 2>/dev/null; do
      if [ "$(age_min)" -ge "$LEASE_MIN" ] && [ "$break_stale" = 1 ]; then
        echo "breaking stale lock held by $(owner_field label)" >&2
        rm -rf "$LOCK"
        continue
      fi
      if [ "$(date +%s)" -ge "$deadline" ]; then
        status >&2
        exit 75
      fi
      sleep 10
    done
    write_owner "$label"
    echo "acquired: $label"
    ;;
  refresh)
    label="${1:?label required}"
    [ "$(owner_field label)" = "$label" ] || { echo "not the owner"; status; exit 1; }
    write_owner "$label"
    echo "refreshed: $label"
    ;;
  release)
    label="${1:?label required}"
    if [ ! -d "$LOCK" ]; then echo "already free"; exit 0; fi
    [ "$(owner_field label)" = "$label" ] || { echo "not the owner"; status; exit 1; }
    rm -rf "$LOCK"
    echo "released: $label"
    ;;
  status) status ;;
  *) sed -n '2,17p' "$0"; exit 1 ;;
esac
