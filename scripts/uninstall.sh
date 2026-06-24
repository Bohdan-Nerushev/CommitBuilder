#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="/opt/commit-builder"
CONFIG_DIR="$HOME/.config/commit-builder"
LOG_DIR="$HOME/.local/share/commit-builder"

confirm() {
    local prompt="$1"
    local reply
    read -p "$prompt [y/N]: " reply
    case "$reply" in
        [yY][eE][sS]|[yY]) return 0 ;;
        *) return 1 ;;
    esac
}

main() {
    echo "========================================="
    echo "   CommitBuilder Uninstall Tool"
    echo "========================================="

    if ! confirm "Are you sure you want to uninstall CommitBuilder?"; then
        echo "Aborted."
        exit 0
    fi

    echo "Removing symlinks..."
    sudo rm -f "/usr/local/bin/commit-builder" "/usr/local/bin/cb"

    echo "Removing application files from $INSTALL_DIR..."
    if [ -d "$INSTALL_DIR" ]; then
        sudo rm -rf "$INSTALL_DIR"
    fi

    if [ -d "$CONFIG_DIR" ]; then
        if confirm "Do you want to delete user configuration at $CONFIG_DIR?"; then
            rm -rf "$CONFIG_DIR"
            echo "✓ Configuration deleted."
        fi
    fi

    if [ -d "$LOG_DIR" ]; then
        if confirm "Do you want to delete logs at $LOG_DIR?"; then
            rm -rf "$LOG_DIR"
            echo "✓ Logs deleted."
        fi
    fi

    echo "✓ CommitBuilder successfully uninstalled."
}

main "$@"
