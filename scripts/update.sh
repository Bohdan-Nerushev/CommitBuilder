#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="/opt/commit-builder"
CONFIG_DIR="$HOME/.config/commit-builder"

backup_config() {
    echo "Backing up configuration..."
    if [ -f "$CONFIG_DIR/config.toml" ]; then
        local timestamp
        timestamp=$(date +%Y%m%d%H%M%S)
        cp "$CONFIG_DIR/config.toml" "$CONFIG_DIR/config.toml.bak.$timestamp"
        echo "✓ Configuration backed up to config.toml.bak.$timestamp."
    fi
}

main() {
    local target_version=""
    if [ $# -ge 1 ]; then
        target_version="$1"
    else
        echo "Usage: $0 <version-tag | --latest>" >&2
        exit 1
    fi

    backup_config

    if [ ! -d "$INSTALL_DIR/.git" ]; then
        echo "Error: $INSTALL_DIR is not a git repository. Cannot update via git." >&2
        exit 1
    fi

    echo "Navigating to application directory..."
    cd "$INSTALL_DIR"

    echo "Fetching tags..."
    git fetch --tags --prune

    local checkout_target=""
    if [ "$target_version" = "--latest" ]; then
        checkout_target=$(git describe --tags "$(git rev-list --tags --max-count=1)" 2>/dev/null || true)
        if [ -z "$checkout_target" ]; then
            echo "No tags found. Pulling latest code..."
            local default_branch
            default_branch=$(git symbolic-ref refs/remotes/origin/HEAD | sed 's@^refs/remotes/origin/@@' 2>/dev/null || echo "master")
            checkout_target="origin/$default_branch"
        fi
    else
        checkout_target="$target_version"
    fi

    echo "Checking out $checkout_target..."
    git checkout "$checkout_target"
    if [[ "$checkout_target" == origin/* ]]; then
        git pull || true
    fi

    echo "Installing updated dependencies..."
    poetry install --only main --no-interaction

    echo "Running configuration updates/migrations..."
    if command -v cb &> /dev/null; then
        cb update
    else
        "$INSTALL_DIR/.venv/bin/python" -m commit_builder update
    fi

    echo "Verifying installation version..."
    if command -v cb &> /dev/null; then
        cb version
    else
        "$INSTALL_DIR/.venv/bin/python" -m commit_builder version
    fi

    echo "✓ CommitBuilder successfully updated to $checkout_target."
}

main "$@"
