from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "commit-builder"
CONFIG_FILE = CONFIG_DIR / "config.toml"
PROMPTS_DIR = CONFIG_DIR / "prompts"
LOGS_DIR = Path.home() / ".local" / "share" / "commit-builder" / "logs"
