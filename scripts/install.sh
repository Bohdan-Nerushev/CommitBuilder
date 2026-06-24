#!/usr/bin/env bash
set -euo pipefail

APP_NAME="commit-builder"
INSTALL_DIR="/opt/commit-builder"
PYTHON_MIN="3.12"
REPO_URL="https://gitlab.example.com/team/commit-builder.git"
CONFIG_DIR="$HOME/.config/commit-builder"
LOG_DIR="$HOME/.local/share/commit-builder/logs"

check_python() {
    echo "Checking Python version..."
    if ! command -v python3 &> /dev/null; then
        echo "Error: python3 is not installed." >&2
        exit 1
    fi
    local version
    version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    local major minor
    major=$(echo "$version" | cut -d. -f1)
    minor=$(echo "$version" | cut -d. -f2)
    if [ "$major" -lt 3 ] || { [ "$major" -eq 3 ] && [ "$minor" -lt 12 ]; }; then
        echo "Error: Python $PYTHON_MIN+ is required. Found $version." >&2
        exit 1
    fi
    echo "✓ Python $version is installed."
}

check_poetry() {
    echo "Checking Poetry..."
    if ! command -v poetry &> /dev/null; then
        echo "Error: poetry is not installed." >&2
        exit 1
    fi
    echo "✓ Poetry is installed."
}

check_git() {
    echo "Checking git..."
    if ! command -v git &> /dev/null; then
        echo "Error: git is not installed." >&2
        exit 1
    fi
    echo "✓ git is installed."
}

setup_dirs() {
    echo "Setting up directories..."
    sudo mkdir -p "$INSTALL_DIR"
    sudo chown "$USER:$USER" "$INSTALL_DIR"
    mkdir -p "$CONFIG_DIR" "$LOG_DIR"
}

clone_repo() {
    if [ -d ".git" ] && grep -q "commit-builder" pyproject.toml 2>/dev/null; then
        echo "Detected local repository checkout. Copying files to $INSTALL_DIR..."
        rm -rf "$INSTALL_DIR"/* "$INSTALL_DIR"/.venv "$INSTALL_DIR"/.git 2>/dev/null || true
        cp -r . "$INSTALL_DIR"
    else
        echo "Cloning from $REPO_URL..."
        if [ -d "$INSTALL_DIR" ] && [ "$(ls -A "$INSTALL_DIR")" ]; then
            echo "Destination directory $INSTALL_DIR is not empty. Cleaning..."
            rm -rf "${INSTALL_DIR:?}"/* "${INSTALL_DIR:?}"/.* 2>/dev/null || true
        fi
        git clone "$REPO_URL" "$INSTALL_DIR"
    fi
}

install_deps() {
    echo "Installing dependencies..."
    cd "$INSTALL_DIR"
    poetry config virtualenvs.in-project true
    poetry install --only main --no-interaction
}

create_launcher() {
    echo "Creating launcher script..."
    mkdir -p "$INSTALL_DIR/bin"
    cat << 'EOF' > "$INSTALL_DIR/bin/commit-builder"
#!/bin/bash
APP_HOME="/opt/commit-builder"
exec "$APP_HOME/.venv/bin/python" \
    -m commit_builder \
    "$@"
EOF
    chmod +x "$INSTALL_DIR/bin/commit-builder"
}

create_symlinks() {
    echo "Creating symlinks in /usr/local/bin..."
    sudo ln -sf "$INSTALL_DIR/bin/commit-builder" "/usr/local/bin/commit-builder"
    sudo ln -sf "$INSTALL_DIR/bin/commit-builder" "/usr/local/bin/cb"
}

init_config() {
    echo "Initializing configuration..."
    if [ ! -f "$CONFIG_DIR/config.toml" ]; then
        cat << 'EOF' > "$CONFIG_DIR/config.toml"
[general]
version = "0.1.0"
config_version = 1
default_provider = ""

[providers]

[prompts]
default_commit = "commit_naming"
default_review = "code_review"
default_diff = "code_diff"
EOF
    fi
}

verify() {
    echo "Verifying installation..."
    "$INSTALL_DIR/.venv/bin/python" -m commit_builder version
}

main() {
    check_python
    check_poetry
    check_git
    setup_dirs
    clone_repo
    install_deps
    create_launcher
    create_symlinks
    init_config
    verify
    echo "✓ CommitBuilder successfully installed! Try running: cb --help"
}

main "$@"
