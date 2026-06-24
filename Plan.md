# CommitBuilder — Покроковий план реалізації

> Версія: 1.0 | Дата: 2026-06-24 | Основа: ToDo.md v1.0

---

## Невизначеності в ToDo.md та прийняті припущення

| # | Невизначеність | Прийняте припущення |
|---|---|---|
| 1 | Вміст системних промптів не описано | Реалістичні промпти будуть написані під час Етапу 9 на основі best practices Conventional Commits та OWASP Code Review |
| 2 | `cb config backup` не описана в CLI Design | Команда планується, але реалізується в останню чергу як допоміжна |
| 3 | Copilot endpoint не описано детально | Реалізується як OpenAI-сумісний endpoint через LiteLLM, URL задається при `cb provider add` |
| 4 | `cryptography.Fernet` для headless fallback відсутня в таблиці залежностей | Додається як необов'язкова залежність `cryptography>=42.0` |
| 5 | GitLab URL репозиторію не визначений | Placeholder `https://gitlab.example.com/team/commit-builder.git` замінюється реальним URL перед публікацією |

---

## Загальна карта етапів

```
Е1 → Е2 → Е3 → Е4 → Е5 → Е6 → Е7 → Е8 → Е9 → Е10 → Е11 → Е12 → Е13 → Е14 → Е15
```

| Етап | Назва | Шар |
|---|---|---|
| Е1 | Ініціалізація проєкту та інструментів | Infrastructure |
| Е2 | Domain Layer: Value Objects | Domain |
| Е3 | Domain Layer: Entities | Domain |
| Е4 | Domain Layer: Ports (інтерфейси) | Domain |
| Е5 | Domain Layer: Exceptions та Services | Domain |
| Е6 | Infrastructure: SubprocessGitAdapter | Infrastructure |
| Е7 | Infrastructure: KeyringAdapter | Infrastructure |
| Е8 | Infrastructure: TomlConfigAdapter | Infrastructure |
| Е9 | Infrastructure: Системні промпти та TomlPromptAdapter | Infrastructure |
| Е10 | Infrastructure: LiteLLMAdapter | Infrastructure |
| Е11 | Infrastructure: AdapterFactory та Logger | Infrastructure |
| Е12 | Application Layer: DTO та Use Cases | Application |
| Е13 | CLI Layer: команди та форматери | CLI |
| Е14 | Тестування: Unit → Integration → E2E → Contract | All |
| Е15 | Bash-скрипти та фінальна документація | DevOps |

---

## ЕТАП 1 — Ініціалізація проєкту та налаштування інструментів

**Задача:** Створити повну структуру каталогів проєкту, налаштувати Poetry, pyproject.toml, ruff, mypy та git-репозиторій.

**Залежності:** відсутні (початковий етап).

### Дії:

1. Перевірити наявність Python 3.13+ та Poetry 2.1+:
```bash
python3 --version   # >= 3.13
poetry --version    # >= 2.1
```

2. Ініціалізувати проєкт через Poetry:
```bash
mkdir commit-builder && cd commit-builder
poetry new . --name commit_builder --src
```

3. Замінити згенерований `pyproject.toml` на фінальну версію:
```toml
[tool.poetry]
name = "commit-builder"
version = "0.1.0"
description = "AI-powered CLI for commit naming and code review"
authors = []
packages = [{include = "commit_builder", from = "src"}]

[tool.poetry.scripts]
commit-builder = "commit_builder.__main__:app"
cb = "commit_builder.__main__:app"

[tool.poetry.dependencies]
python = "^3.13"
typer = "^0.15"
rich = "^13.9"
litellm = "^1.83"
keyring = "^25.6"
secretstorage = "^3.3"
tomli-w = "^1.1"
pydantic = "^2.11"
pydantic-settings = "^2.8"
structlog = "^24.3"
cryptography = "^42.0"

[tool.poetry.group.dev.dependencies]
pytest = "^8.3"
pytest-asyncio = "^0.24"
pytest-mock = "^3.14"
pytest-cov = "^6.0"
respx = "^0.22"
ruff = "^0.9"
mypy = "^1.14"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
```

4. Створити файл `.python-version`:
```bash
echo "3.13" > .python-version
```

5. Створити `ruff.toml`:
```toml
line-length = 120
target-version = "py313"

[lint]
select = ["E", "F", "I", "N", "UP", "ANN", "S", "B", "A", "C4", "RUF"]
ignore = ["ANN101", "ANN102"]

[lint.per-file-ignores]
"tests/**" = ["ANN", "S101"]
```

6. Створити `mypy.ini`:
```ini
[mypy]
python_version = 3.13
strict = true
ignore_missing_imports = true
exclude = tests/
```

7. Створити повну структуру каталогів:
```bash
mkdir -p src/commit_builder/{cli/{commands,formatters},application/{use_cases,dto},domain/{entities,value_objects,ports,services},infrastructure/{adapters,factories,logging},config,prompts}
mkdir -p tests/{unit/{domain,application,infrastructure},integration,e2e,contract}
mkdir -p scripts docs

# Створити всі __init__.py
find src tests -type d -exec touch {}/__init__.py \;
```

8. Створити базові файли:
```bash
touch src/commit_builder/__main__.py
touch src/commit_builder/version.py
touch .gitignore README.md LICENSE CHANGELOG.md
```

9. Вміст `.gitignore`:
```
__pycache__/
*.pyc
.venv/
dist/
.mypy_cache/
.ruff_cache/
.pytest_cache/
htmlcov/
*.log
secrets.enc
```

10. Встановити залежності:
```bash
poetry config virtualenvs.in-project true
poetry install
```

11. Ініціалізувати git:
```bash
git init
git add .
git commit -m "chore: initialize project structure"
```

### Очікуваний результат:
Повна файлова структура проєкту відповідно до ToDo.md розділу 4. Poetry-середовище встановлене в `.venv/`.

### Критерії перевірки:
```bash
poetry run python --version           # Python 3.13.x
poetry run ruff check src/            # No errors
poetry run mypy src/                  # No errors (порожні файли)
tree src/ --dirsfirst | head -50      # Структура відповідає ToDo.md
```

---

## ЕТАП 2 — Domain Layer: Value Objects

**Задача:** Реалізувати незмінні Value Objects домену: `GitChange`, `LLMRequest`, `LLMResponse`.

**Залежності:** Е1 завершено.

### Дії:

1. `src/commit_builder/domain/value_objects/git_change.py`:
```python
from dataclasses import dataclass, field


@dataclass(frozen=True)
class GitChange:
    status: str
    diff: str
    staged_diff: str
    files_changed: tuple[str, ...] = field(default_factory=tuple)

    def is_empty(self) -> bool:
        return not self.diff and not self.staged_diff
```

2. `src/commit_builder/domain/value_objects/llm_request.py`:
```python
from __future__ import annotations
from dataclasses import dataclass
from commit_builder.domain.entities.provider import Provider


@dataclass(frozen=True)
class LLMRequest:
    system_prompt: str
    user_message: str
    provider: Provider
    user_description: str | None = None
```

3. `src/commit_builder/domain/value_objects/llm_response.py`:
```python
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model_used: str
    prompt_used: str
    tokens_used: int | None = None
    duration_ms: int = 0
```

4. Заповнити `__init__.py` для value_objects з публічним експортом.

### Очікуваний результат:
Три незмінні dataclass-и з повною анотацією типів.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/domain/value_objects/
poetry run python -c "from commit_builder.domain.value_objects.git_change import GitChange; print('OK')"
```

---

## ЕТАП 3 — Domain Layer: Entities

**Задача:** Реалізувати сутності `Provider` та `Prompt` з відповідними enum-типами.

**Залежності:** Е2 завершено.

### Дії:

1. `src/commit_builder/domain/entities/provider.py`:
```python
from dataclasses import dataclass, field


@dataclass
class Provider:
    name: str
    model: str
    key_ref: str
    is_default: bool = False

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Provider name cannot be empty")
        if not self.model:
            raise ValueError("Provider model cannot be empty")
```

2. `src/commit_builder/domain/entities/prompt.py`:
```python
from dataclasses import dataclass
from enum import Enum


class PromptType(str, Enum):
    COMMIT_NAME = "COMMIT_NAME"
    CODE_REVIEW = "CODE_REVIEW"
    CODE_DIFF = "CODE_DIFF"
    CUSTOM = "CUSTOM"


@dataclass
class Prompt:
    name: str
    content: str
    prompt_type: PromptType
    is_system: bool = False
    is_active: bool = True

    def is_editable(self) -> bool:
        return not self.is_system
```

### Очікуваний результат:
Entities з валідацією та бізнес-методами.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/domain/entities/
poetry run python -c "from commit_builder.domain.entities.prompt import PromptType; print(list(PromptType))"
```

---

## ЕТАП 4 — Domain Layer: Ports (інтерфейси)

**Задача:** Оголосити всі порти (абстракції) як Python Protocols. Це ключовий елемент архітектури — жоден код поза Domain не повинен писатися до завершення цього етапу.

**Залежності:** Е2, Е3 завершено.

### Дії:

1. `src/commit_builder/domain/ports/llm_port.py`:
```python
from typing import Protocol
from commit_builder.domain.value_objects.llm_request import LLMRequest
from commit_builder.domain.value_objects.llm_response import LLMResponse


class LLMPort(Protocol):
    def send_request(self, request: LLMRequest) -> LLMResponse: ...
    def validate_connection(self) -> bool: ...
```

2. `src/commit_builder/domain/ports/git_port.py`:
```python
from typing import Protocol
from commit_builder.domain.value_objects.git_change import GitChange


class GitPort(Protocol):
    def get_changes(self) -> GitChange: ...
    def get_diff_between_commits(self, hash1: str, hash2: str) -> str: ...
    def is_git_repository(self) -> bool: ...
```

3. `src/commit_builder/domain/ports/secret_port.py`:
```python
from typing import Protocol


class SecretPort(Protocol):
    def store(self, service: str, key: str, value: str) -> None: ...
    def retrieve(self, service: str, key: str) -> str | None: ...
    def delete(self, service: str, key: str) -> None: ...
```

4. `src/commit_builder/domain/ports/config_port.py`:
```python
from typing import Any, Protocol


class ConfigPort(Protocol):
    def load(self) -> dict[str, Any]: ...
    def save(self, data: dict[str, Any]) -> None: ...
    def backup(self) -> None: ...
```

5. `src/commit_builder/domain/ports/prompt_port.py`:
```python
from typing import Protocol
from commit_builder.domain.entities.prompt import Prompt


class PromptPort(Protocol):
    def list_all(self) -> list[Prompt]: ...
    def find_by_name(self, name: str) -> Prompt | None: ...
    def save(self, prompt: Prompt) -> None: ...
    def delete(self, name: str) -> None: ...
```

### Очікуваний результат:
П'ять Protocol-інтерфейсів, що є єдиним контрактом між Domain та Infrastructure шарами.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/domain/ports/
# Жоден порт не імпортує з infrastructure/ або cli/ — перевірити вручну
```

---

## ЕТАП 5 — Domain Layer: Exceptions та Domain Services

**Задача:** Визначити ієрархію доменних виключень та реалізувати `ProviderService` і `PromptService`.

**Залежності:** Е3, Е4 завершено.

### Дії:

1. `src/commit_builder/domain/exceptions.py` — ієрархія:
```python
class CommitBuilderError(Exception):
    pass

class GitRepositoryNotFoundError(CommitBuilderError):
    pass

class ProviderNotFoundError(CommitBuilderError):
    pass

class ProviderAlreadyExistsError(CommitBuilderError):
    pass

class PromptNotFoundError(CommitBuilderError):
    pass

class PromptNotEditableError(CommitBuilderError):
    pass

class LLMConnectionError(CommitBuilderError):
    pass

class LLMTimeoutError(CommitBuilderError):
    pass

class ConfigurationError(CommitBuilderError):
    pass

class SecretNotFoundError(CommitBuilderError):
    pass
```

2. `src/commit_builder/domain/services/provider_service.py` — CRUD провайдерів через порти (без прямого звернення до БД/файлів). Методи: `add`, `remove`, `update`, `list_all`, `get_default`, `set_default`, `find_by_name`.

3. `src/commit_builder/domain/services/prompt_service.py` — Методи: `list_all`, `show`, `create`, `edit`, `delete` (з перевіркою `is_editable()`), `copy`.

### Очікуваний результат:
Domain Services з повною бізнес-логікою, що залежать лише від портів (DIP).

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/domain/
poetry run pytest tests/unit/domain/ -v   # (тести пишуться паралельно)
```


---

## ЕТАП 6 — Infrastructure: SubprocessGitAdapter

**Задача:** Реалізувати адаптер взаємодії з Git через `subprocess` stdlib. Адаптер повинен реалізовувати `GitPort`.

**Залежності:** Е4 завершено (GitPort визначено).

### Дії:

1. `src/commit_builder/infrastructure/adapters/subprocess_git_adapter.py`:

```python
import re
import subprocess
from pathlib import Path

from commit_builder.domain.exceptions import GitRepositoryNotFoundError
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.value_objects.git_change import GitChange

_COMMIT_HASH_RE = re.compile(r"^[0-9a-f]{7,40}$", re.IGNORECASE)


class SubprocessGitAdapter:
    def __init__(self, working_dir: Path | None = None) -> None:
        self._cwd = working_dir or Path.cwd()

    def _run(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            cwd=self._cwd,
        )
        return result.stdout.strip()

    def is_git_repository(self) -> bool:
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            cwd=self._cwd,
        )
        return result.returncode == 0

    def get_changes(self) -> GitChange:
        if not self.is_git_repository():
            raise GitRepositoryNotFoundError(
                f"Not a git repository: {self._cwd}"
            )
        status = self._run("status", "--short")
        diff = self._run("diff")
        staged_diff = self._run("diff", "--staged")
        changed_files = [
            line.strip().split()[-1]
            for line in status.splitlines()
            if line.strip()
        ]
        return GitChange(
            status=status,
            diff=diff,
            staged_diff=staged_diff,
            files_changed=tuple(changed_files),
        )

    def get_diff_between_commits(self, hash1: str, hash2: str) -> str:
        if not _COMMIT_HASH_RE.match(hash1) or not _COMMIT_HASH_RE.match(hash2):
            raise ValueError(f"Invalid commit hash format: {hash1!r} or {hash2!r}")
        return self._run("diff", hash1, hash2)
```

2. Перевірити статичну відповідність порту:
```python
from typing import runtime_checkable
# SubprocessGitAdapter має відповідати протоколу GitPort
```

### Очікуваний результат:
Адаптер що відповідає `GitPort`, повністю ізолює виклики `subprocess` від решти коду.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/infrastructure/adapters/subprocess_git_adapter.py
poetry run pytest tests/integration/test_git_integration.py -v
```
Інтеграційний тест: створити тимчасовий git-репозиторій у `tmp`, зробити зміни, перевірити `get_changes()` повертає коректний `GitChange`.

---

## ЕТАП 7 — Infrastructure: KeyringAdapter

**Задача:** Реалізувати безпечне зберігання API-ключів через `keyring` + `SecretStorage` з fallback на `cryptography.Fernet` для headless-середовищ.

**Залежності:** Е4 завершено (SecretPort визначено).

### Дії:

1. `src/commit_builder/infrastructure/adapters/keyring_adapter.py`:

```python
import keyring
from keyring.errors import NoKeyringError

from commit_builder.domain.exceptions import SecretNotFoundError
from commit_builder.domain.ports.secret_port import SecretPort

_SERVICE_PREFIX = "commit-builder"


class KeyringAdapter:
    def store(self, service: str, key: str, value: str) -> None:
        try:
            keyring.set_password(f"{_SERVICE_PREFIX}/{service}", key, value)
        except NoKeyringError as exc:
            raise RuntimeError("No system keyring available") from exc

    def retrieve(self, service: str, key: str) -> str | None:
        try:
            return keyring.get_password(f"{_SERVICE_PREFIX}/{service}", key)
        except NoKeyringError as exc:
            raise RuntimeError("No system keyring available") from exc

    def delete(self, service: str, key: str) -> None:
        try:
            keyring.delete_password(f"{_SERVICE_PREFIX}/{service}", key)
        except NoKeyringError as exc:
            raise RuntimeError("No system keyring available") from exc
```

2. Окремо реалізувати `FernetSecretAdapter` як fallback для headless-середовищ. Ключ шифрування зберігається у `~/.config/commit-builder/.master.key` з правами `600`.

3. Клас `SecretAdapterFactory` — повертає `KeyringAdapter` якщо доступний keyring, інакше `FernetSecretAdapter`.

### Очікуваний результат:
Безпечне зберігання ключів. API-ключі не доступні з файлової системи у відкритому вигляді.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/infrastructure/adapters/keyring_adapter.py
poetry run pytest tests/unit/infrastructure/test_keyring_adapter.py -v
# Тест: store → retrieve → delete з мокованим keyring backend
```

---

## ЕТАП 8 — Infrastructure: TomlConfigAdapter

**Задача:** Реалізувати адаптер для читання та запису конфігурації у TOML-форматі. Реалізувати Pydantic-модель конфігурації та механізм міграцій.

**Залежності:** Е4 завершено, Е3 завершено.

### Дії:

1. `src/commit_builder/config/settings.py` — Pydantic-моделі:

```python
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings


class GeneralConfig(BaseModel):
    version: str = "0.1.0"
    config_version: int = 1
    default_provider: str = ""
    log_level: str = "INFO"
    input_timeout_seconds: int = 7


class ProviderConfig(BaseModel):
    model: str
    key_ref: str
    is_default: bool = False


class PromptsConfig(BaseModel):
    default_commit: str = "commit_naming"
    default_review: str = "code_review"
    default_diff: str = "code_diff"


class AppConfig(BaseModel):
    general: GeneralConfig = GeneralConfig()
    providers: dict[str, ProviderConfig] = {}
    prompts: PromptsConfig = PromptsConfig()
```

2. `src/commit_builder/config/defaults.py` — шлях конфігураційної директорії:
```python
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "commit-builder"
CONFIG_FILE = CONFIG_DIR / "config.toml"
PROMPTS_DIR = CONFIG_DIR / "prompts"
LOGS_DIR = Path.home() / ".local" / "share" / "commit-builder" / "logs"
```

3. `src/commit_builder/infrastructure/adapters/toml_config_adapter.py`:
- `load() -> dict` — читати `config.toml`, валідувати через `AppConfig`
- `save(data: dict) -> None` — записувати через `tomli_w`
- `backup() -> None` — копіювати у `config.toml.bak.{timestamp}`
- Міграційна система: словник `MIGRATIONS: dict[int, Callable]` — функції v1→v2→v3...
- При `load()` перевіряти `config_version`, застосовувати міграції послідовно

4. Автоматично ініціалізувати `~/.config/commit-builder/` при першому запуску.

### Очікуваний результат:
Надійна система конфігурації з автоматичними міграціями та backup.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/infrastructure/adapters/toml_config_adapter.py
poetry run pytest tests/integration/test_config_integration.py -v
# Тест: write → read → validate cycle з тимчасовою директорією
```

---

## ЕТАП 9 — Infrastructure: Системні промпти та TomlPromptAdapter

**Задача:** Написати реалістичний вміст трьох системних промптів. Реалізувати адаптер для читання промптів із вбудованих TOML-файлів та з директорії користувача.

**Залежності:** Е3 (Prompt entity), Е4 (PromptPort), Е8 (конфігурація директорій).

### Дії:

1. `src/commit_builder/prompts/commit_naming.toml`:
```toml
[prompt]
name = "commit_naming"
type = "COMMIT_NAME"
is_system = true
description = "Default prompt for generating commit names"
content = """
You are an expert software engineer. Generate a concise, descriptive git commit message following Conventional Commits specification (https://www.conventionalcommits.org).

Format: <type>(<scope>): <description>

Types: feat, fix, docs, style, refactor, perf, test, chore, ci, build
Rules:
- Use imperative mood in description
- Description max 72 characters
- No period at end
- Scope is optional but recommended

Output ONLY the commit message. No explanations, no alternatives, no markdown.
"""
```

2. `src/commit_builder/prompts/code_review.toml` — промпт для code review відповідно до OWASP, SOLID, Clean Code: аналіз безпеки, якості, читабельності, потенційних помилок.

3. `src/commit_builder/prompts/code_diff.toml` — промпт для аналізу різниці між комітами: що змінилось, потенційний вплив, breaking changes.

4. `src/commit_builder/infrastructure/adapters/toml_prompt_adapter.py`:
- `list_all()` — об'єднати системні промпти (з `src/commit_builder/prompts/`) + користувацькі (з `~/.config/commit-builder/prompts/`)
- `find_by_name(name)` — пошук спочатку в системних, потім в користувацьких
- `save(prompt)` — зберігати лише користувацькі; перевірка `prompt.is_editable()`
- `delete(name)` — видаляти лише користувацькі; перевірка `prompt.is_editable()`

### Очікуваний результат:
Три системні промпти з реалістичним вмістом. Адаптер що захищає системні промпти від модифікації.

### Критерії перевірки:
```bash
poetry run pytest tests/integration/test_prompt_integration.py -v
# Тест 1: системний промпт доступний для читання
# Тест 2: спроба видалити системний промпт → PromptNotEditableError
# Тест 3: CRUD для користувацького промпту
```

---

## ЕТАП 10 — Infrastructure: LiteLLMAdapter

**Задача:** Реалізувати адаптер до LLM API через бібліотеку LiteLLM. Адаптер повинен реалізовувати `LLMPort`.

**Залежності:** Е4 (LLMPort, LLMRequest, LLMResponse), Е7 (KeyringAdapter для отримання ключів).

### Дії:

1. `src/commit_builder/infrastructure/adapters/litellm_adapter.py`:

```python
import time
from typing import Any

import litellm

from commit_builder.domain.exceptions import LLMConnectionError, LLMTimeoutError
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.domain.value_objects.llm_request import LLMRequest
from commit_builder.domain.value_objects.llm_response import LLMResponse


class LiteLLMAdapter:
    _CONNECT_TIMEOUT: float = 10.0
    _READ_TIMEOUT: float = 120.0
    _MAX_RETRIES: int = 3

    def __init__(self, secret_port: SecretPort) -> None:
        self._secret_port = secret_port

    def send_request(self, request: LLMRequest) -> LLMResponse:
        api_key = self._secret_port.retrieve(
            request.provider.name, "api_key"
        )
        messages = self._build_messages(request)
        start = time.monotonic()
        try:
            response = litellm.completion(
                model=request.provider.model,
                messages=messages,
                api_key=api_key,
                timeout=self._READ_TIMEOUT,
                num_retries=self._MAX_RETRIES,
            )
        except litellm.Timeout as exc:
            raise LLMTimeoutError("LLM request timed out") from exc
        except litellm.APIConnectionError as exc:
            raise LLMConnectionError("Cannot connect to LLM API") from exc
        duration_ms = int((time.monotonic() - start) * 1000)
        content = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else None
        return LLMResponse(
            content=content,
            model_used=request.provider.model,
            prompt_used=request.system_prompt,
            tokens_used=tokens,
            duration_ms=duration_ms,
        )

    def validate_connection(self) -> bool:
        return True  # LiteLLM validates lazily

    def _build_messages(self, request: LLMRequest) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": request.system_prompt}
        ]
        if request.user_description:
            messages.append(
                {"role": "user", "content": f"User note: {request.user_description}"}
            )
        messages.append({"role": "user", "content": request.user_message})
        return messages
```

2. Розмір `user_message` обмежити до 10,000 символів на рівні адаптера (validation guard).

### Очікуваний результат:
LLM-адаптер з retry/timeout, що ніколи не логує API-ключ.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/infrastructure/adapters/litellm_adapter.py
poetry run pytest tests/unit/infrastructure/test_litellm_adapter.py -v
# Тест з respx: перехопити HTTP-запит LiteLLM, перевірити формат
```

---

## ЕТАП 11 — Infrastructure: AdapterFactory та Logger

**Задача:** Реалізувати фабрику адаптерів (DI-container) та систему структурованого логування.

**Залежності:** Е6–Е10 завершено.

### Дії:

1. `src/commit_builder/infrastructure/factories/adapter_factory.py`:

```python
from commit_builder.config.defaults import CONFIG_DIR
from commit_builder.domain.ports.config_port import ConfigPort
from commit_builder.domain.ports.git_port import GitPort
from commit_builder.domain.ports.llm_port import LLMPort
from commit_builder.domain.ports.prompt_port import PromptPort
from commit_builder.domain.ports.secret_port import SecretPort
from commit_builder.infrastructure.adapters.keyring_adapter import KeyringAdapter
from commit_builder.infrastructure.adapters.litellm_adapter import LiteLLMAdapter
from commit_builder.infrastructure.adapters.subprocess_git_adapter import SubprocessGitAdapter
from commit_builder.infrastructure.adapters.toml_config_adapter import TomlConfigAdapter
from commit_builder.infrastructure.adapters.toml_prompt_adapter import TomlPromptAdapter


class AdapterFactory:
    def create_secret_port(self) -> SecretPort:
        return KeyringAdapter()

    def create_config_port(self) -> ConfigPort:
        return TomlConfigAdapter(CONFIG_DIR)

    def create_git_port(self) -> GitPort:
        return SubprocessGitAdapter()

    def create_prompt_port(self) -> PromptPort:
        return TomlPromptAdapter(CONFIG_DIR)

    def create_llm_port(self) -> LLMPort:
        return LiteLLMAdapter(self.create_secret_port())
```

2. `src/commit_builder/infrastructure/logging/logger_config.py`:

```python
import logging
import logging.handlers
from pathlib import Path

import structlog

from commit_builder.config.defaults import LOGS_DIR

_MAX_BYTES = 5 * 1024 * 1024  # 5 MB
_BACKUP_COUNT = 5


def configure_logging(debug: bool = False) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_level = logging.DEBUG if debug else logging.INFO
    handler = logging.handlers.RotatingFileHandler(
        LOGS_DIR / "commit-builder.log",
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
    )
    logging.basicConfig(level=log_level, handlers=[handler])
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
    )
```

### Очікуваний результат:
Єдина точка створення всіх адаптерів. Логування налаштоване в JSON-форматі з ротацією.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/infrastructure/
poetry run python -c "from commit_builder.infrastructure.factories.adapter_factory import AdapterFactory; f = AdapterFactory(); print('OK')"
```


---

## ЕТАП 12 — Application Layer: DTO та Use Cases

**Задача:** Реалізувати всі Use Cases як окремі класи з методом `execute()`. Use Cases оркеструють порти та domain services.

**Залежності:** Е5 (Domain Services), Е11 (AdapterFactory).

### Дії:

1. DTO-файли в `src/commit_builder/application/dto/`:

- `create_request.py`: `CreateCommitNameRequest(user_description, ai_override, prompt_override, with_review)`
- `review_request.py`: `ReviewCommitsRequest(hash1, hash2, user_description, ai_override, prompt_override)`
- `llm_response_dto.py`: `LLMResponseDTO(content, model_used, prompt_used, tokens_used, duration_ms)`

2. `create_commit_name.py` — Use Case сценарій (розділ 5.1 ToDo.md):
```python
class CreateCommitNameUseCase:
    def __init__(
        self,
        git_port: GitPort,
        llm_port: LLMPort,
        prompt_port: PromptPort,
        config_port: ConfigPort,
    ) -> None: ...

    def execute(self, request: CreateCommitNameRequest) -> LLMResponseDTO:
        # 1. Отримати git changes
        # 2. Знайти промпт (дефолтний або з request.prompt_override)
        # 3. Знайти провайдера (дефолтний або request.ai_override)
        # 4. Сформувати LLMRequest
        # 5. Надіслати через llm_port
        # 6. Якщо request.with_review — виконати додатково review
        # 7. Повернути DTO
```

3. `review_code.py` — Use Case для `cb create name --review`.
4. `review_commits.py` — Use Case для `cb review <hash1> <hash2>` (розділ 5.2).
5. `run_custom_prompt.py` — Use Case для `cb prompt run custom` (без перевірки git, без таймауту).
6. `manage_provider.py` — Use Case для всіх `cb provider *` команд (add/remove/update/list/select).
7. `manage_prompt.py` — Use Case для всіх `cb prompt *` команд (list/show/create/edit/delete/copy).

### Очікуваний результат:
Кожен Use Case — один клас, один метод `execute()`, що повністю відповідає SRP.

### Критерії перевірки:
```bash
poetry run mypy src/commit_builder/application/
poetry run pytest tests/unit/application/ -v
# Тести: всі порти замокані через pytest-mock
# Перевірити: git не репозиторій → GitRepositoryNotFoundError для відповідних use cases
```

---

## ЕТАП 13 — CLI Layer: команди, форматери та точка входу

**Задача:** Реалізувати всі CLI-команди через Typer. Реалізувати форматований вивід через Rich. Налаштувати точку входу застосунку.

**Залежності:** Е12 завершено.

### Дії:

1. `src/commit_builder/version.py`:
```python
__version__ = "0.1.0"
```

2. `src/commit_builder/__main__.py` — головний Typer app з `--debug` прапорцем:
```python
import typer
from commit_builder.cli.app import app

if __name__ == "__main__":
    app()
```

3. `src/commit_builder/cli/app.py` — реєстрація всіх sub-apps:
```python
import typer
from commit_builder.cli.commands import create, review, provider, prompt, version_cmd, update

app = typer.Typer(name="commit-builder", help="AI-powered git commit assistant")
app.add_typer(create.app, name="create")
app.add_typer(provider.app, name="provider")
app.add_typer(prompt.app, name="prompt")
app.command(name="review")(review.review_command)
app.command(name="version")(version_cmd.version_command)
app.command(name="update")(update.update_command)
```

4. `src/commit_builder/cli/commands/create.py` — підкоманди `cb create name`:
   - Таймаут 7 секунд для вводу опису через `select` або thread + Event
   - Прапорці: `--review/-rev`, `--ai`, `--prompt`, `--verbose/-v`

5. `src/commit_builder/cli/commands/review.py` — `cb review <hash1> <hash2>`:
   - Валідація формату хешів regex-паттерном перед передачею в use case
   - Прапорці: `--ai`, `--prompt`

6. `src/commit_builder/cli/commands/provider.py` — Typer sub-app з командами:
   - `add --name --model --key`
   - `list` (з позначкою `[default]`)
   - `remove --name`
   - `update --name --model --key`
   - `select --name`

7. `src/commit_builder/cli/commands/prompt.py` — Typer sub-app:
   - `list`, `show <name>`, `create <name>`, `edit <name>` (відкриває `$EDITOR`), `delete <name>`, `copy <source> <dest>`, `run custom`

8. `src/commit_builder/cli/formatters/output_formatter.py` — Rich-форматування:
   - `print_llm_response(response: LLMResponseDTO) -> None` — виводить результат, промпт та модель
   - `print_error(message: str) -> None`

9. `src/commit_builder/cli/formatters/table_formatter.py`:
   - `print_provider_table(providers: list[Provider], default_name: str) -> None`
   - `print_prompt_table(prompts: list[Prompt]) -> None`

### Очікуваний результат:
Повністю функціональний CLI. Команди `cb` та `commit-builder` доступні через `poetry run`.

### Критерії перевірки:
```bash
poetry run cb --help
poetry run cb create --help
poetry run cb provider --help
poetry run cb prompt --help
# Перевірити вивід довідки для кожної команди

poetry run pytest tests/e2e/ -v
# E2E: CliRunner викликає кожну команду, перевіряє exit code та вивід
```

---

## ЕТАП 14 — Тестування: Unit → Integration → E2E → Contract

**Задача:** Написати повний тестовий набір для всіх шарів. Досягти мінімум 85% code coverage.

**Залежності:** Е12, Е13 завершено.

### 14.1 Unit тести (tests/unit/)

**domain/test_provider.py:**
- `test_provider_name_cannot_be_empty` → `ValueError`
- `test_provider_model_cannot_be_empty` → `ValueError`

**domain/test_prompt.py:**
- `test_system_prompt_is_not_editable`
- `test_custom_prompt_is_editable`

**domain/test_prompt_service.py:**
- `test_copy_system_prompt_creates_custom_copy`
- `test_delete_system_prompt_raises_error`

**application/test_create_commit_name.py:**
- `test_execute_returns_llm_response` (всі порти замокані)
- `test_execute_with_empty_git_changes_still_succeeds`
- `test_execute_with_review_flag_calls_review_use_case`

**infrastructure/test_litellm_adapter.py:**
- `test_send_request_returns_response` (respx mock)
- `test_send_request_on_timeout_raises_llm_timeout_error`

**infrastructure/test_keyring_adapter.py:**
- `test_store_and_retrieve` (мокований keyring backend)
- `test_retrieve_nonexistent_returns_none`

**infrastructure/test_toml_config_adapter.py:**
- `test_load_creates_default_config_if_not_exists`
- `test_save_and_load_roundtrip`
- `test_migration_v1_to_v2` (при наявності другої версії схеми)

### 14.2 Integration тести (tests/integration/)

**test_git_integration.py:**
```python
# Фікстура: tmp_path з ініціалізованим git-репо
# Тест: get_changes() після git add повертає staged_diff
# Тест: get_diff_between_commits() між двома реальними комітами
```

**test_config_integration.py:**
```python
# tmp_path як CONFIG_DIR
# Тест: save → load → validate cycle
# Тест: backup створює файл з timestamp
```

**test_prompt_integration.py:**
```python
# Тест: системний промпт завжди доступний
# Тест: створений користувацький промпт з'являється в list_all()
```

### 14.3 E2E тести (tests/e2e/)

Використовувати `typer.testing.CliRunner`:
```python
from typer.testing import CliRunner
from commit_builder.cli.app import app

runner = CliRunner()

def test_version_command():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output

def test_provider_list_empty():
    result = runner.invoke(app, ["provider", "list"])
    assert result.exit_code == 0
```

### 14.4 Contract тести (tests/contract/)

- Запускаються лише при наявності `CB_TEST_OPENAI_KEY` в env
- Перевіряють формат відповіді реального API
- Фіксують response schema для regression testing

### Запуск та перевірка покриття:

```bash
# Всі тести
poetry run pytest --cov=src/commit_builder --cov-report=html --cov-fail-under=85 -v

# Лінтер
poetry run ruff check src/ tests/

# Типи
poetry run mypy src/
```

### Критерії перевірки:
- `pytest` завершується з exit code 0
- Coverage report показує ≥ 85%
- `ruff check` — 0 помилок
- `mypy` — 0 помилок

---

## ЕТАП 15 — Bash-скрипти та фінальна документація

**Задача:** Реалізувати `install.sh`, `update.sh`, `uninstall.sh`. Написати `README.md`. Верифікувати повний сценарій встановлення.

**Залежності:** Е13, Е14 завершено.

### Дії:

1. `scripts/install.sh` — повна реалізація відповідно до розділу 12.1 ToDo.md:
```bash
#!/usr/bin/env bash
set -euo pipefail

APP_NAME="commit-builder"
INSTALL_DIR="/opt/commit-builder"
BIN_DIR="$INSTALL_DIR/bin"
PYTHON_MIN="3.13"
REPO_URL="https://gitlab.example.com/team/commit-builder.git"
CONFIG_DIR="$HOME/.config/commit-builder"
LOG_DIR="$HOME/.local/share/commit-builder/logs"

# 1. Перевірка Python
check_python() { ... }
# 2. Перевірка Poetry
check_poetry() { ... }
# 3. Перевірка git
check_git() { ... }
# 4. Створення директорій
setup_dirs() { ... }
# 5. Клонування
clone_repo() { git clone "$REPO_URL" "$INSTALL_DIR"; }
# 6. Встановлення залежностей
install_deps() {
    cd "$INSTALL_DIR"
    poetry config virtualenvs.in-project true
    poetry install --only main --no-interaction
}
# 7. Launcher script
create_launcher() { ... }
# 8. Symlinks
create_symlinks() { ... }
# 9. Ініціалізація конфігурації
init_config() { ... }
# 10. Верифікація
verify() { "$INSTALL_DIR/.venv/bin/python" -m commit_builder version; }

main() {
    check_python; check_poetry; check_git
    setup_dirs; clone_repo; install_deps
    create_launcher; create_symlinks; init_config; verify
    echo "✓ CommitBuilder встановлено. Запустіть: cb --help"
}
main "$@"
```

2. `scripts/update.sh` — сценарій оновлення до конкретного тегу або `--latest`:
```bash
#!/usr/bin/env bash
set -euo pipefail
# 1. Backup конфігурації
# 2. git fetch --tags
# 3. git checkout $VERSION
# 4. poetry install --only main --no-interaction
# 5. cb version (перевірка)
```

3. `scripts/uninstall.sh` — інтерактивне видалення з підтвердженням.

4. `README.md` — повна документація CLI (розділ 5 ToDo.md):
   - Installation (wget + bash)
   - Usage (всі команди з прикладами)
   - Provider setup
   - Prompt management
   - Update / Uninstall

5. `CHANGELOG.md` — початковий запис `## [0.1.0] - 2026-06-24`.

6. `docs/architecture.md` — копія архітектурних діаграм з ToDo.md.

7. Перевірка встановлення у тестовій VM або Docker-контейнері.

### Очікуваний результат:
Повністю функціональний інсталятор. Після `bash install.sh` команда `cb version` працює глобально.

### Критерії перевірки:
```bash
# В чистому docker-контейнері Ubuntu 22.04:
wget -O install.sh "<repo_url>/scripts/install.sh"
bash install.sh
which cb                  # /usr/local/bin/cb
cb version                # 0.1.0
cb --help                 # показує всі команди
cb provider list          # порожній список без помилок
```

---

## Зведена таблиця прогресу

| Етап | Шар | Файли | Статус |
|---|---|---|---|
| Е1 | — | pyproject.toml, ruff.toml, mypy.ini, структура | ☐ |
| Е2 | Domain | git_change.py, llm_request.py, llm_response.py | ☐ |
| Е3 | Domain | provider.py, prompt.py (entities) | ☐ |
| Е4 | Domain | llm_port.py, git_port.py, secret_port.py, config_port.py, prompt_port.py | ☐ |
| Е5 | Domain | exceptions.py, provider_service.py, prompt_service.py | ☐ |
| Е6 | Infrastructure | subprocess_git_adapter.py | ☐ |
| Е7 | Infrastructure | keyring_adapter.py, fernet_adapter.py | ☐ |
| Е8 | Infrastructure | toml_config_adapter.py, settings.py, defaults.py | ☐ |
| Е9 | Infrastructure | commit_naming.toml, code_review.toml, code_diff.toml, toml_prompt_adapter.py | ☐ |
| Е10 | Infrastructure | litellm_adapter.py | ☐ |
| Е11 | Infrastructure | adapter_factory.py, logger_config.py | ☐ |
| Е12 | Application | DTO (3 файли), use cases (6 файлів) | ☐ |
| Е13 | CLI | app.py, commands (6 файлів), formatters (2 файли), __main__.py | ☐ |
| Е14 | Tests | unit (9), integration (3), e2e (3), contract (3) | ☐ |
| Е15 | DevOps | install.sh, update.sh, uninstall.sh, README.md | ☐ |

**Легенда:** ☐ — не розпочато | ⚡ — в процесі | ✓ — завершено

---

> **Plan.md підготовлено:** 2026-06-24
> **Версія плану:** 1.0
