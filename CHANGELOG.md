# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-06-24

### Added

- **Core Core & Use Cases**:
  - Implemented Domain Entities (`Provider`, `Prompt`).
  - Added Value Objects for Git modifications and LLM inputs/outputs.
  - Implemented Use Cases (`CreateCommitName`, `ReviewCommits`, `RunCustomPrompt`, `ManagePrompt`, `ManageProvider`).
- **Infrastructure Integrations**:
  - Added `LiteLLMAdapter` for generic model completions support.
  - Implemented `SubprocessGitAdapter` for robust git interactions.
  - Added `TomlConfigAdapter` for local configurations with schema validations and automatic configuration file migrations.
  - Added encrypted API secret key storage utilizing cryptography Fernet key fallback and native system Keyrings (`keyring`).
- **Command Line Interface (CLI)**:
  - Typer-based CLI application with `cb` and `commit-builder` commands.
  - Visual output styling (errors, confirmations, tables) using `Rich` library.
  - Added interactive prompt inputs with fallback timeouts for headless execution environments.
- **Testing Suites**:
  - Established unit tests for Domain Entities, Domain Services, Use Cases, Keyring, Config, and LLM adapters.
  - Configured E2E CLI command testing utilizing Typer `CliRunner`.
  - Added API contract validation tests (`test_openai_contract.py`).
  - Achieved 86% overall code coverage.
- **Setup & Automation Scripts**:
  - Built shell script `install.sh` for global execution integration.
  - Built shell script `update.sh` to update packages to specific tags or `--latest` version.
  - Built shell script `uninstall.sh` for complete cleanup.
