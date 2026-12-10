#!/usr/bin/env bash
set -euo pipefail

APP_NAME="commit-builder"
INSTALL_DIR="/opt/commit-builder"
PYTHON_MIN="3.12"
REPO_URL="https://github.com/Bohdan-Nerushev/CommitBuilder.git"

# Detect the actual user and their group/home directory when run with sudo
REAL_USER="${SUDO_USER:-$USER}"
if command -v getent &> /dev/null; then
    REAL_HOME=$(getent passwd "$REAL_USER" | cut -d: -f6)
else
    REAL_HOME=$(eval echo "~$REAL_USER")
fi
REAL_GROUP=$(id -gn "$REAL_USER")

CONFIG_DIR="$REAL_HOME/.config/commit-builder"
LOG_DIR="$REAL_HOME/.local/share/commit-builder/logs"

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
        echo "Poetry is not installed globally (will be bootstrapped in virtual environment)."
    else
        echo "✓ Poetry is installed."
    fi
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
    mkdir -p "$INSTALL_DIR"
    chown -R "$REAL_USER:$REAL_GROUP" "$INSTALL_DIR"
    
    mkdir -p "$CONFIG_DIR" "$LOG_DIR"
    chown -R "$REAL_USER:$REAL_GROUP" "$CONFIG_DIR" "$(dirname "$LOG_DIR")"
}

clone_repo() {
    if [ -f "pyproject.toml" ] && grep -q "commit-builder" pyproject.toml 2>/dev/null; then
        echo "Detected local source files. Copying files to $INSTALL_DIR..."
        rm -rf "$INSTALL_DIR"/* "$INSTALL_DIR"/.venv 2>/dev/null || true
        cp -r . "$INSTALL_DIR"
    else
        echo "Cloning from $REPO_URL..."
        if [ -d "$INSTALL_DIR" ] && [ "$(ls -A "$INSTALL_DIR")" ]; then
            echo "Destination directory $INSTALL_DIR is not empty. Cleaning..."
            rm -rf "${INSTALL_DIR:?}"/* "${INSTALL_DIR:?}"/.* 2>/dev/null || true
        fi
        git clone "$REPO_URL" "$INSTALL_DIR"
    fi
    chown -R "$REAL_USER:$REAL_GROUP" "$INSTALL_DIR"
    
    # Configure git safe directory to prevent exit code 128 ownership issues
    if command -v git &> /dev/null; then
        sudo -u "$REAL_USER" git config --global --add safe.directory "$INSTALL_DIR" || true
    fi
}

install_deps() {
    echo "Installing dependencies..."
    cd "$INSTALL_DIR"
    if command -v poetry &> /dev/null; then
        sudo -u "$REAL_USER" poetry config virtualenvs.in-project true
        sudo -u "$REAL_USER" poetry install --only main --no-interaction
    else
        echo "Poetry not found globally. Bootstrapping inside a virtual environment..."
        sudo -u "$REAL_USER" python3 -m venv .venv
        sudo -u "$REAL_USER" .venv/bin/pip install --upgrade pip setuptools
        sudo -u "$REAL_USER" .venv/bin/pip install poetry
        sudo -u "$REAL_USER" .venv/bin/poetry config virtualenvs.in-project true --local || true
        sudo -u "$REAL_USER" .venv/bin/poetry install --only main --no-interaction
    fi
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
    chown "$REAL_USER:$REAL_GROUP" "$INSTALL_DIR/bin/commit-builder"
}

create_symlinks() {
    echo "Creating symlinks in /usr/local/bin..."
    mkdir -p "/usr/local/bin"
    sudo ln -sf "$INSTALL_DIR/bin/commit-builder" "/usr/local/bin/commit-builder"
    sudo ln -sf "$INSTALL_DIR/bin/commit-builder" "/usr/local/bin/cb"
}

init_config() {
    echo "Initializing configuration..."
    if [ ! -f "$CONFIG_DIR/config.toml" ]; then
        cat << 'EOF' > "$CONFIG_DIR/config.toml"
[general]
version = "0.2.4"
config_version = 1
default_provider = ""

[providers]

[prompts]
default_commit = "commit_naming"
default_review = "code_review"
default_diff = "code_diff"
EOF
        chown "$REAL_USER:$REAL_GROUP" "$CONFIG_DIR/config.toml"
    fi
}

verify() {
    echo "Verifying installation..."
    sudo -u "$REAL_USER" "$INSTALL_DIR/.venv/bin/python" -m commit_builder version
}

main() {
    # Ensure script is run with sudo/root privileges
    if [ "$EUID" -ne 0 ]; then
        echo "Error: Please run this script with sudo or as root." >&2
        exit 1
    fi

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
