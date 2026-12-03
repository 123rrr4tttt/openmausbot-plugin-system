#!/usr/bin/env bash
set -euo pipefail

# One-command bootstrap for a new device (e.g. Mac mini) to clone/update the private
# OpenMausBot plugin-system repo and pull + apply the latest verified hot-update bundle.
#
# Usage:
#   ./install-from-remote.sh [--dry-run] [--no-reload|--drain-reload] [--install-agent [sec]] [--data-dir <path>]

REMOTE_REPO="${OMB_REMOTE_REPO:-123rrr4tttt/openmausbot-plugin-system}"
INSTALL_DIR="${OMB_PLUGIN_HOME:-$HOME/.openmausbot/plugin-system}"

export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:${PATH:-}"

for cmd in gh git python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Error: Required command not found: $cmd (please install GitHub CLI / Git / Python 3)" >&2
    exit 1
  fi
done

if ! gh auth status >/dev/null 2>&1; then
  echo "Error: GitHub CLI is not authenticated. Run 'gh auth login' first." >&2
  exit 1
fi

mkdir -p "$(dirname "$INSTALL_DIR")"
if [[ -d "$INSTALL_DIR/.git" ]]; then
  echo "==> Updating local plugin-system checkout: $INSTALL_DIR"
  git -C "$INSTALL_DIR" fetch origin main --depth 1
  git -C "$INSTALL_DIR" checkout -B main origin/main
else
  echo "==> Cloning private plugin-system repo ($REMOTE_REPO) -> $INSTALL_DIR"
  gh repo clone "$REMOTE_REPO" "$INSTALL_DIR" -- --depth 1
fi

exec "$INSTALL_DIR/scripts/pull-and-apply.sh" --repo "$REMOTE_REPO" "$@"
