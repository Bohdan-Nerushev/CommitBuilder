# CommitBuilder

[![Python Version](https://img.shields.io/badge/python-3.13%2B-blue.svg)](https://www.python.org/downloads/release/python-3130/)
[![Poetry](https://img.shields.io/badge/poetry-package%20manager-blueviolet.svg)](https://python-poetry.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](#)
[![Code Coverage](https://img.shields.io/badge/coverage-86%25-brightgreen.svg)](#)

CommitBuilder is an enterprise-grade, AI-powered CLI tool designed to automate Git commit naming and code review workflows. By analyzing code diffs and integrating with state-of-the-art LLMs (OpenAI, Gemini, Claude, etc. via LiteLLM), CommitBuilder ensures descriptive, standardized, and clean commit messages conforming to conventional commit formats.

---

## Features

- **Automated Commit Naming**: Generates high-quality conventional commit names based on your staged/unstaged changes and optional user descriptions.
- **In-CLI Code Review**: Analyzes code modifications for potential bugs, security issues, performance bottlenecks, and code smell directly in the terminal.
- **AI Provider Management**: Add, update, delete, and configure multiple LLM providers (e.g., OpenAI, Gemini, Anthropic) using secure local keystores (cryptography/fernet and keyring).
- **Custom Prompt Workflows**: Complete CRUD for customizing LLM system templates for naming, code review, diff analysis, and custom requests.
- **Robust Local Configuration**: Multi-version schema migrations, automatic backups, and structured TOML storage.
- **Interactive Stdin Timeout**: Create names instantly. Input descriptions with an optional non-blocking 7-second timeout for headless environments.

---

## Architectural Overview

CommitBuilder strictly follows **Clean Architecture** and **Domain-Driven Design (DDD)** principles:

```
[CLI Layer] -> [Application Layer (Use Cases)] -> [Domain Layer (Entities & Services)]
                                                        ^
[Infrastructure Adapters (Keyring, LiteLLM, TOML, Git)] -|
```

- **Domain Layer**: Contains business models (`Provider`, `Prompt`), exceptions, and services (`ProviderService`, `PromptService`) without external library dependencies.
- **Application Layer**: Contains use cases like `CreateCommitNameUseCase`, `ReviewCommitsUseCase`, defining command actions and mapping DTOs.
- **Infrastructure Layer**: Adapter implementations of domain ports (e.g., `LiteLLMAdapter` for LLM connection, `SubprocessGitAdapter` for Git integrations).
- **CLI Layer**: The terminal interface built with `Typer` and visually formatted using `Rich`.

---

## Installation

### Installation via wget (Global CLI)
```bash
wget --no-check-certificate -O install.sh "https://gitlab.example.com/team/commit-builder/-/raw/main/scripts/install.sh"
bash install.sh
```

This script:
1. Validates Python (>= 3.13), Git, and Poetry.
2. Clones or installs the application to `/opt/commit-builder`.
3. Sets up a Python virtual environment and installs dependencies.
4. Generates a launcher binary at `/opt/commit-builder/bin/commit-builder`.
5. Symlinks `/usr/local/bin/commit-builder` and `/usr/local/bin/cb` for global access.
6. Initializes configuration file under `~/.config/commit-builder/config.toml`.

---

## Quick Start Tutorial

Follow these three simple steps to start using CommitBuilder:

### Step 1: Configure your AI Provider
Set up your LLM provider. For example, to configure Google Gemini 3.1 Flash-Lite:
```bash
# If running locally using Poetry:
poetry run cb provider add --name gemini --model gemini/gemini-3.1-flash-lite --key "YOUR_GEMINI_API_KEY" --default

# Or globally (if installed):
cb provider add --name gemini --model gemini/gemini-3.1-flash-lite --key "YOUR_GEMINI_API_KEY" --default
```
*(Replace `YOUR_GEMINI_API_KEY` with your actual Google AI Studio API key)*

### Step 2: Generate your first commit name
Make changes in your git repository, stage them, and run the assistant:
```bash
git add .
poetry run cb create name
```
You will be prompted to enter an optional description (with a 7-second timeout). The AI will generate a Conventional Commit name based on your changes.

### Step 3: Run an automated code review
To analyze your staged changes for potential bugs and security issues before creating a commit, run:
```bash
poetry run cb create name --review
```

---

## Usage Guide

CommitBuilder registers two global commands: `commit-builder` and its short alias `cb`.

### 1. Generating Commit Names

Analyze current git working tree modifications and generate a conventional commit name.
```bash
# Generate name (asks for optional description, defaults to 7s timeout)
cb create name

# Generate name with immediate code review feedback
cb create name --review

# Generate name utilizing a specific AI provider and custom prompt template
cb create name --ai openai --prompt custom-naming-style

# Verbose output (displays prompt, model, tokens consumed, duration)
cb create name --verbose
```

### 2. Code Review Between Commits

Perform static analysis and code review between two specific git commit hashes.
```bash
cb review <commit-hash-1> <commit-hash-2>

# Customize the model and review template
cb review abc123 def456 --ai claude --prompt strict-security
```

### 3. Managing AI Providers

Manage configured LLMs and their secure API keys.
```bash
# Add a provider
cb provider add --name openai --model openai/gpt-4o --key sk-proj-xxxx

# List all providers (current default is highlighted)
cb provider list

# Select default provider
cb provider select --name openai

# Update provider model or credentials
cb provider update --name openai --model openai/gpt-4o-mini

# Remove a provider
cb provider remove --name openai
```

### 4. Customizing Prompts

Manage system templates for naming, review, and generic instructions.
```bash
# List all templates
cb prompt list

# Show the raw content of a prompt template
cb prompt show my-prompt

# Create a new prompt template
cb prompt create custom-style

# Edit a prompt template (opens in your default $EDITOR)
cb prompt edit custom-style

# Copy system or user prompt to a new name
cb prompt copy commit_naming my-style

# Delete a custom prompt
cb prompt delete custom-style
```

### 5. Running Custom Prompts (Generic LLM client)

Execute free-form queries directly to the active LLM. Does not require a Git repository.
```bash
cb prompt run custom
```
*Note: Type your query and press Ctrl+D or Double Enter to execute.*

---

## Configuration Schema

Configured details are persisted in `~/.config/commit-builder/config.toml`. Sensitive keys (API credentials) are automatically separated and encrypted inside your system's keyring (or fallback encrypted file key-store if keyring is unavailable).

Example `config.toml`:
```toml
[general]
version = "0.1.0"
config_version = 1
default_provider = "openai"

[providers]
openai = { model = "openai/gpt-4o", key_ref = "openai", is_default = true }

[prompts]
default_commit = "commit_naming"
default_review = "code_review"
default_diff = "code_diff"
```

---

## Development Setup

### Prerequisities
- Python >= 3.13
- Poetry

### Installation
```bash
# Clone the repository
git clone https://gitlab.example.com/team/commit-builder.git
cd commit-builder

# Install dev dependencies
poetry install
```

### Running Tests
We enforce strict unit, integration, and E2E test quality:
```bash
# Run entire test suite
poetry run pytest -v

# Run with test coverage reports
poetry run pytest --cov=src/commit_builder --cov-report=term --cov-fail-under=85
```

### Code Formatting and Static Analysis
We adhere to PEP8, SOLID, and explicit typing rules:
```bash
# Check code style with Ruff
poetry run ruff check .

# Validate strict typing with Mypy
poetry run mypy src/ --explicit-package-bases
```

---

## Uninstallation

To completely remove CommitBuilder from your local computer:
```bash
bash scripts/uninstall.sh
```

---

## License

This project is licensed under the MIT License.
