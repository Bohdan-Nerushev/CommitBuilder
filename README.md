# CommitBuilder

**CommitBuilder** is an AI-powered CLI tool that generates standardized Git commit names and performs automated code reviews directly from the terminal. It integrates with multiple LLM providers (Google Gemini, OpenAI, Anthropic Claude, and others) via [LiteLLM](https://github.com/BerriAI/litellm), ensuring your commit messages follow Conventional Commit format every time.

---

## Table of Contents

- [Installation](#installation)
  - [Option A: Local Development (Poetry)](#option-a-local-development-poetry)
  - [Option B: Global System Installation](#option-b-global-system-installation)
- [Updating](#updating)
- [Uninstalling](#uninstalling)
- [Command Reference](#command-reference)
  - [Global Options](#global-options)
  - [create name](#create-name)
  - [review](#review)
  - [provider](#provider)
  - [prompt](#prompt)
  - [version](#version)
  - [update](#update)
- [Tutorial](#tutorial)
  - [1. Setting Up an AI Provider](#1-setting-up-an-ai-provider)
  - [2. Managing Providers](#2-managing-providers)
  - [3. Generating Commit Names](#3-generating-commit-names)
  - [4. Running Code Review Between Commits](#4-running-code-review-between-commits)
  - [5. Working with Prompts](#5-working-with-prompts)
  - [6. Using the Free-Form LLM Client](#6-using-the-free-form-llm-client)
- [Configuration](#configuration)
- [Development Setup](#development-setup)
- [Architecture](#architecture)
- [License](#license)

---

## Installation

CommitBuilder supports installation methods: a quick one-liner (recommended), local development (from source), and manual global system installation.

### Option: Quick One-Line Installation (Recommended)

You can download and execute the installer globally using one of the following commands:

**Latest Development Version (from master):**
```bash
curl -fsSL "https://gitlab.azubi.server.lan/bnerushev/commit-builder/-/raw/master/scripts/install.sh?ref_type=heads" | sudo bash
```

**Specific Release Version (e.g., v0.1.1):**
```bash
curl -fsSL "https://gitlab.azubi.server.lan/bnerushev/commit-builder/-/raw/v0.1.1/scripts/install.sh?ref_type=tags" | sudo bash
```

### Option: Local Installation (Poetry)

Use this approach to run CommitBuilder within an isolated local virtual environment. This is recommended if you do not have root (`sudo`) access or wish to contribute to the code.

```bash
# 1. Clone the repository
git clone https://gitlab.example.com/team/commit-builder.git
cd commit-builder

# 2. Install all dependencies inside a local virtual environment (.venv)
poetry install

# 3. Verify the installation
poetry run cb version
```

When using this method, all commands must be prefixed with `poetry run` so Python knows where to find the installed packages:
```bash
poetry run cb create name
poetry run commit-builder create name
```

### Option: Global System Installation (From Source)

This method installs CommitBuilder system-wide, creating launcher scripts in your system's `PATH`. This enables running the `cb` and `commit-builder` commands globally from any directory or Git repository.

```bash
# 1. Make the install script executable
chmod +x scripts/install.sh

# 2. Run the installer (requires sudo for copying files and symlinking)
sudo ./scripts/install.sh
```

**What the Installer Does under the hood:**
1. **System Checks**: Validates that Python (>= 3.13), Git, and Poetry are present.
2. **Global Application Directory**: Copies the source code files to `/opt/commit-builder` (owned by root).
3. **Isolated Dependencies**: Initializes a dedicated virtual environment inside `/opt/commit-builder` and installs all project dependencies. This isolates CommitBuilder from any global Python packages on your system, avoiding version conflicts.
4. **Global Launchers**: Generates launcher scripts and symlinks (`cb`, `commit-builder`) in `/usr/local/bin` using sudo permissions.
5. **User Configuration**: Initializes a default configuration directory and file at `~/.config/commit-builder/config.toml` for the current user.

After successful installation, open a new terminal session and verify:
```bash
cb version
```

---

## Updating

Updating a global installation ensures you have the latest features, security patches, and database/configuration schemas.

To update an existing global system installation:
```bash
# Update to the latest tagged release on the remote origin branch
cb update --latest

# Update to a specific version tag
cb update v0.2.0
```

**How the update process works:**
1. **Repository Pull**: The command changes directories to `/opt/commit-builder` and fetches/pulls the target version or latest release tag from the Git remote repository.
2. **Dependency Update**: It runs `poetry install` in `/opt/commit-builder` to install any new dependencies introduced in the updated version.
3. **Configuration Backup**: It automatically creates a backup of your configuration file (`config.toml.bak`) in `~/.config/commit-builder/`.
4. **Schema Migrations**: It runs internal migrations to update your local config schema (e.g., migrating from v1 to v2) without losing your configured providers and settings.

---

## Uninstalling

If you need to remove CommitBuilder from your system, the uninstallation process is clean and ensures no orphan files or configuration settings are left behind.

To completely remove a global CommitBuilder installation:
```bash
cb uninstall
```

**How the uninstallation process works:**
When you run `cb uninstall`, the CLI guides you through the process with interactive confirmation prompts:
1. **API Keys Deletion**: Prompt: `Do you want to delete the API keys from the secure key store?`. If you confirm, it securely deletes all stored provider credentials/API keys from your system keyring (GNOME Keyring, KWallet, etc.).
2. **Symlinks Removal**: Removes the launcher files (`/usr/local/bin/cb` and `/usr/local/bin/commit-builder`) using `sudo`.
3. **Application Files Removal**: Deletes the entire `/opt/commit-builder` application directory using `sudo`.
4. **User Configuration Cleanup**: Prompt: `Do you want to delete user configuration at ~/.config/commit-builder?`. If confirmed, it deletes the config files.
5. **Logs Cleanup**: Prompt: `Do you want to delete logs at ~/.local/share/commit-builder?`. If confirmed, it removes all diagnostic and activity logs.

---

## Command Reference

CommitBuilder registers two equivalent commands: `commit-builder` (full name) and `cb` (short alias).

> **Note:** If running from source via Poetry, prefix every command with `poetry run`, e.g. `poetry run cb create name`.

### Quick Commands Reference

Here is a complete list of all commands, their arguments, options, and descriptions:

| Command | Arguments | Options / Flags | Description |
|---------|-----------|-----------------|-------------|
| `cb` | None | `--debug`, `--help` | Show global options and help menu. |
| `cb version` | None | None | Display the current installed version of CommitBuilder. |
| `cb update` | `[TAG]` (Optional) | `--latest` | Pull code changes from git, update dependencies, backup config, and run migrations. |
| `cb uninstall` | None | None | Completely uninstall the application, clean up system directories, configurations, logs, and optionally clear keyring API keys. |
| `cb create name` | None | `--review` / `-rev`, `--ai TEXT`, `--prompt TEXT`, `--verbose` / `-v`, `--copy` / `--no-copy` | Analyze staged changes and generate a Conventional Commit name. Can optionally review the changes. |
| `cb review` | `<hash1>`, `<hash2>` (Required) | `--ai TEXT`, `--prompt TEXT` | Perform a code review comparing the diff between two commits. |
| `cb provider add` | None | `--name TEXT` (Required), `--model TEXT` (Required), `--key TEXT` (Required), `--default` | Register a new AI provider (key is encrypted). |
| `cb provider list` | None | None | List all registered AI providers and indicate the default provider. |
| `cb provider update`| None | `--name TEXT` (Required), `--model TEXT`, `--key TEXT` | Update the model or API key for an existing provider. |
| `cb provider select`| None | `--name TEXT` (Required) | Set a registered provider as the default one. |
| `cb provider remove`| None | `--name TEXT` (Required) | Remove a provider and prompt whether to delete its API key from keyring. |
| `cb prompt list` | None | None | List all configured system and custom prompt templates. |
| `cb prompt show` | `<NAME>` (Required) | None | Display the system instruction contents of a prompt template. |
| `cb prompt create` | `<NAME>` (Required) | None | Create a new custom prompt template. |
| `cb prompt edit` | `<NAME>` (Required) | None | Open a custom prompt template in the default `$EDITOR` for modification. |
| `cb prompt delete` | `<NAME>` (Required) | None | Permanently delete a custom prompt template. |
| `cb prompt copy` | `<SOURCE>`, `<DEST>` (Required) | None | Duplicate a prompt template. Useful for customizing system prompts. |
| `cb prompt run` | `<USER_MESSAGE>` (Required) | `--system-prompt TEXT`, `--ai TEXT` | Send a free-form message to the AI provider with optional system prompt override. |


### Global Options

| Option                 | Description                           |
|------------------------|---------------------------------------|
| `--debug`              | Enable debug logging                  |
| `--install-completion` | Install shell tab-completion          |
| `--show-completion`    | Print shell completion script         |
| `--help`               | Show help and exit                    |

### `create name`

Generate a Conventional Commit name based on the current Git diff.

```
cb create name [OPTIONS]
```

| Option                 | Description                    |
|------------------------|--------------------------------|
| `--review`, `-rev`     | Also run code review on diff   |
| `--ai TEXT`            | Override the default provider   |
| `--prompt TEXT`        | Override the prompt template    |
| `--verbose`, `-v`      | Show detailed output (tokens, duration) |
| `--copy` / `--no-copy` | Automatically copy generated commit command to clipboard (default: enabled) |

### `review`

Perform a code review on the diff between two Git commits.

```
cb review <hash1> <hash2> [OPTIONS]
```

| Argument  | Description                            |
|-----------|----------------------------------------|
| `hash1`   | First commit hash (required)           |
| `hash2`   | Second commit hash (required)          |

| Option         | Description                    |
|----------------|--------------------------------|
| `--ai TEXT`    | Override the default provider   |
| `--prompt TEXT`| Override the prompt template    |

### `provider`

Manage AI provider configurations and API keys.

| Subcommand          | Description                      |
|---------------------|----------------------------------|
| `provider add`      | Register a new AI provider       |
| `provider list`     | List all configured providers    |
| `provider update`   | Update model or API key          |
| `provider select`   | Set the default provider         |
| `provider remove`   | Delete a provider                |

**`provider add` options:**

| Option       | Required | Description                        |
|--------------|----------|------------------------------------|
| `--name`     | Yes      | Unique name for the provider       |
| `--model`    | Yes      | LiteLLM model identifier           |
| `--key`      | Yes      | API key (stored encrypted)         |
| `--default`  | No       | Set as the default provider        |

**`provider update` options:**

| Option    | Required | Description                   |
|-----------|----------|-------------------------------|
| `--name`  | Yes      | Provider name to update       |
| `--model` | No       | New model identifier          |
| `--key`   | No       | New API key                   |

**`provider select` options:**

| Option    | Required | Description                   |
|-----------|----------|-------------------------------|
| `--name`  | Yes      | Provider to set as default    |

**`provider remove` options:**

| Option    | Required | Description                   |
|-----------|----------|-------------------------------|
| `--name`  | Yes      | Provider name to delete       |

### `prompt`

Manage LLM prompt templates used for commit naming, code review, and custom queries.

| Subcommand       | Description                              |
|------------------|------------------------------------------|
| `prompt list`    | List all available prompt templates      |
| `prompt show`    | Display the content of a prompt          |
| `prompt create`  | Create a new custom prompt               |
| `prompt edit`    | Edit a prompt in your default `$EDITOR`  |
| `prompt delete`  | Delete a custom prompt                   |
| `prompt copy`    | Copy an existing prompt to a new name    |
| `prompt run`     | Send a free-form message to the LLM      |

**`prompt show` / `prompt create` / `prompt edit` / `prompt delete`:**

| Argument | Required | Description            |
|----------|----------|------------------------|
| `NAME`   | Yes      | Prompt template name   |

**`prompt copy`:**

| Argument | Required | Description              |
|----------|----------|--------------------------|
| `SOURCE` | Yes      | Source prompt name        |
| `DEST`   | Yes      | Destination prompt name   |

**`prompt run`:**

| Argument          | Required | Description                        |
|-------------------|----------|------------------------------------|
| `USER_MESSAGE`    | Yes      | The message to send to the LLM    |

| Option              | Required | Description                             |
|---------------------|----------|-----------------------------------------|
| `--system-prompt`   | No       | Custom system prompt (default: generic) |
| `--ai`              | No       | Override AI provider                    |

### `version`

Display the current CommitBuilder version.

```
cb version
```

### `update`

Run internal configuration migrations after updating the application.

```
cb update
```

---

## Tutorial

For a detailed step-by-step guide with examples, refer to the [Tutorial](Tutorial.md).

This section walks you through every feature of CommitBuilder, from initial setup to daily use.

### 1. Setting Up an AI Provider

Before generating commit names or running reviews, you must configure at least one AI provider. CommitBuilder supports any provider available through [LiteLLM](https://docs.litellm.ai/docs/providers), including OpenAI, Google Gemini, Anthropic Claude, and many others.

**Example: Adding Google Gemini**

1. Obtain an API key from [Google AI Studio](https://aistudio.google.com/).
   > [!NOTE]
   > Free tier keys are available but have lower limits on the number of tokens/characters accepted by the model. Consequently, they only work with smaller volumes of input data.
2. Register the provider:

```bash
cb provider add \
  --name gemini \
  --model gemini/gemini-3.1-flash-lite \
  --key "YOUR_API_KEY" \
  --default
```

**Example: Adding OpenAI**

```bash
cb provider add \
  --name openai \
  --model openai/gpt-4o \
  --key "sk-proj-xxxx" \
  --default
```

> **Important:** Always wrap your API key in double quotes (`"..."`) to prevent the shell from interpreting special characters.

The `--default` flag sets this provider as the active one for all subsequent commands. If you add a provider without `--default`, the first registered provider automatically becomes the default.

### 2. Managing Providers

**List all configured providers:**

```bash
cb provider list
```

The output highlights which provider is currently set as the default.

**Switch the default provider:**

If you have multiple providers, switch between them:

```bash
cb provider select --name openai
```

**Update a provider's API key or model:**

```bash
# Update the API key only
cb provider update --name gemini --key "NEW_API_KEY"

# Update the model only
cb provider update --name gemini --model gemini/gemini-2.5-flash

# Update both at once
cb provider update --name gemini --model gemini/gemini-2.5-flash --key "NEW_KEY"
```

**Remove a provider:**

```bash
cb provider remove --name openai
```

This deletes the provider configuration and prompts you to choose whether to delete the securely stored API key.

### 3. Generating Commit Names

This is the core feature. CommitBuilder analyzes your Git changes and generates a [Conventional Commit](https://www.conventionalcommits.org/) message.

**Basic usage:**

```bash
# Stage your changes
git add .

# Generate a commit name
cb create name
```

You will be prompted to enter an optional description of your changes. This description helps the AI produce a more accurate commit name. If you do not type anything within 7 seconds, the tool proceeds without a description.

**Generate a commit name with code review:**

```bash
cb create name --review
```

This generates the commit name and additionally provides a code review analysis of your changes, highlighting potential bugs, security issues, and code smells.

**Override the AI provider for a single command:**

```bash
cb create name --ai openai
```

**Use a custom prompt template:**

```bash
cb create name --prompt my-custom-naming-style
```

**Enable verbose output:**

```bash
cb create name --verbose
```

Verbose mode displays the model used, token consumption, and response time.

**Using the generated name in a Git commit:**

By default, CommitBuilder automatically copies the generated `git commit` command directly to your system clipboard (supporting Wayland, X11, and macOS). You can immediately paste it into your terminal using `Ctrl+Shift+V` or `Cmd+V`.

To disable this behavior and prevent copying to the clipboard, use the `--no-copy` option:
```bash
cb create name --no-copy
```

If clipboard integration is disabled or not supported in your environment, you can copy the command manually from the console output.


### 4. Running Code Review Between Commits

Compare two specific commits and get an AI-generated code review of all changes between them.

```bash
cb review abc1234 def5678
```

This command:
1. Extracts the diff between the two commit hashes.
2. Sends the diff to the AI for analysis.
3. Returns a detailed review covering bugs, security issues, performance, and code quality.

**Override the provider or prompt for a review:**

```bash
cb review abc1234 def5678 --ai claude --prompt strict-security
```

### 5. Working with Prompts

CommitBuilder ships with built-in system prompts for commit naming (`commit_naming`), code review (`code_review`), and diff analysis (`code_diff`). You can also create custom prompts.

**List all available prompts:**

```bash
cb prompt list
```

This shows both system (built-in) and user-created prompts.

**View the content of a prompt:**

```bash
cb prompt show commit_naming
```

**Create a new custom prompt:**

```bash
cb prompt create my-naming-style
```

This opens your default text editor (`$EDITOR`) where you can write the prompt template.

**Edit an existing custom prompt:**

```bash
cb prompt edit my-naming-style
```

> **Note:** System prompts (`commit_naming`, `code_review`, `code_diff`) cannot be edited directly. To customize them, copy a system prompt first and then edit the copy.

**Copy a prompt to a new name:**

```bash
cb prompt copy commit_naming my-naming-style
```

This is the recommended approach for customizing built-in behavior — copy the system prompt, then edit your copy.

**Delete a custom prompt:**

```bash
cb prompt delete my-naming-style
```

> **Note:** System prompts cannot be deleted.

**Use a custom prompt with commit generation:**

```bash
cb create name --prompt my-naming-style
```

### 6. Using the Free-Form LLM Client

CommitBuilder can act as a generic LLM client. Send any message directly to the configured AI provider, regardless of whether you are in a Git repository.

```bash
cb prompt run "Explain the difference between rebase and merge in Git"
```

**With a custom system prompt:**

```bash
cb prompt run "Review this SQL query for performance" \
  --system-prompt "You are a database performance expert."
```

**Override the AI provider:**

```bash
cb prompt run "Translate to German: Hello World" --ai gemini
```

---

## Configuration

All settings are stored in `~/.config/commit-builder/config.toml`. API keys are **not** stored in this file — they are saved securely in your system's keyring (or in an encrypted fallback file if the keyring is unavailable).

Example `config.toml`:

```toml
[general]
version = "0.2.1"
config_version = 1
default_provider = "gemini"

[providers]
gemini = { model = "gemini/gemini-3.1-flash-lite", key_ref = "commit-builder/gemini", is_default = true }

[prompts]
default_commit = "commit_naming"
default_review = "code_review"
default_diff = "code_diff"
```

---

## Development Setup

### Updating Global Executable

To apply your local code changes to the global system installation (updating the global launcher and files in `/opt/commit-builder`), run:

```bash
sudo ./scripts/install.sh
```


### Running Tests

```bash
# Run the full test suite
poetry run pytest -v

# Run with coverage report (minimum threshold: 85%)
poetry run pytest --cov=src/commit_builder --cov-report=term --cov-fail-under=85
```

### Static Analysis

```bash
# Check code style
poetry run ruff check .

# Check strict typing
poetry run mypy src/ --explicit-package-bases
```

---

## Architecture

CommitBuilder follows **Clean Architecture** with **Hexagonal (Ports & Adapters)** design:

```
[CLI Layer (Typer)] → [Application Layer (Use Cases)] → [Domain Layer (Entities & Services)]
                                                               ↑
         [Infrastructure Adapters (Keyring, LiteLLM, TOML, Git)] ─┘
```

- **Domain Layer**: Business models (`Provider`, `Prompt`), services, exceptions, and port interfaces — zero external dependencies.
- **Application Layer**: Use cases (`CreateCommitNameUseCase`, `ReviewCommitsUseCase`, `RunCustomPromptUseCase`) orchestrating domain logic.
- **Infrastructure Layer**: Concrete adapter implementations (`LiteLLMAdapter`, `SubprocessGitAdapter`, `TomlConfigAdapter`, `KeyringSecretAdapter`).
- **CLI Layer**: Terminal interface built with Typer and formatted with Rich.

---
