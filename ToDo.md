# CommitBuilder — Технічний Проєктний Документ

## 1. Executive Summary

**CommitBuilder** — CLI-застосунок корпоративного рівня для Linux, що використовує AI для генерації назв комітів, проведення code review та роботи з кастомними промптами. Доступний глобально через команди `cb` або `commit-builder`.

**Цільова платформа:** Linux (Ubuntu 22.04+, Fedora 38+, Arch)
**Мова:** Python 3.13+
**Архітектура:** Clean/Hexagonal Architecture з принципами SOLID та DDD

---

## 2. Technology Stack

### 2.1 Python

| Параметр | Значення |
|---|---|
| Версія | Python 3.13.x (рекомендована), сумісність 3.12+ |
| Причина | Покращена продуктивність, підтримка `tomllib` в stdlib, pattern matching, поліпшені error messages |
| Альтернативи | Python 3.12 (стабільна, але менш продуктивна) |
| Компроміси | Потребує встановлення Python 3.13 на старих дистрибутивах |

### 2.2 Менеджер пакетів та система збірки

| Параметр | Значення |
|---|---|
| Інструмент | **Poetry** (версія 2.x, рекомендовано 2.1+) |
| Причина вибору | Стандарт для Python-розробки корпоративного рівня. Забезпечує детерміноване вирішення залежностей за допомогою `poetry.lock`, спрощує керування віртуальними середовищами, підтримує новітні стандарти PEP (включаючи pyproject.toml) та полегшує публікацію в PyPI або корпоративні репозиторії. |


### 2.3 CLI Framework

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **Typer** | 0.15.x+ | Активна підтримка | Побудований на Click, використовує type hints, автоматично генерує --help та підтримує вкладені команди (subcommands). |
| **Rich** | 13.9.x+ | Активна підтримка | Забезпечує форматування консольного виводу (кольори, таблиці, markdown, progress bars) для сучасного UX. |

### 2.4 Системні команди (Git)

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **subprocess** (stdlib) | — | Вбудована | Використовується як єдиний механізм взаємодії з Git через прямий виклик системного бінарного файлу `git`. Це гарантує максимальну сумісність з будь-якими системними конфігураціями Git, виключає ризики безпеки сторонніх обгорток та запобігає витоку пам'яті. **GitPython свідомо не використовується** з метою мінімізації сторонніх залежностей та уникнення відомих вразливостей. |

### 2.5 LLM API

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **LiteLLM** | 1.83.x+ | Активна розробка | Надає єдиний OpenAI-сумісний інтерфейс для інтеграції з OpenAI, Google Gemini, Claude, Copilot та іншими провайдерами. Дозволяє уникнути встановлення конкурентних офіційних SDK від кожного розробника окремо (як-от `openai`, `google-generativeai` тощо), чим забезпечує консистентність коду. |

### 2.6 Безпечне зберігання секретів

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **keyring** | 25.6.x+ | Стабільна | Основний Python API для доступу до системного сховища ключів ОС (GNOME Keyring, KWallet). |
| **SecretStorage** | 3.3.x+ | Стабільна | Необхідна бібліотека-backend для keyring на Linux через D-Bus. |

### 2.7 Конфігурація

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **tomllib** (stdlib) | — | Вбудована (Python 3.11+) | Безпечне та швидке читання TOML-конфігурацій без сторонніх бібліотек. |
| **tomli-w** | 1.1.x+ | Стабільна | Єдиний стандартний інструмент для запису/збереження TOML-конфігурацій (оскільки stdlib `tomllib` підтримує лише читання). |
| **pydantic** | 2.11.x+ | Активна розробка | Сувора валідація схем конфігурації на основі type hints, серіалізація та безпека типів. |
| **pydantic-settings** | 2.8.x+ | Активна розробка | Завантаження та валідація налаштувань з env, файлів конфігурації та системних секретів. |

### 2.8 Логування

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **structlog** | 24.3.x+ | Стабільна | Структуроване, контекстне логування (JSON для файлів, кольоровий вивід для debug). |
| **logging** (stdlib) | — | Вбудована | Стандартний backend логування, інтегрований із structlog. |

### 2.9 Тестування та якість коду

| Бібліотека | Рекомендована версія | Статус підтримки | Причина вибору |
|---|---|---|---|
| **pytest** | 8.3.x+ | Стабільна | Головний фреймворк для написання та запуску всіх типів тестів (unit, integration, e2e, contract). |
| **pytest-asyncio** | 0.24.x+ | Стабільна | Підтримка асинхронних тестових сценаріїв (для httpx запитів до LLM). |
| **pytest-mock** | 3.14.x+ | Стабільна | Тонке мокування залежностей та портів у тестах. |
| **pytest-cov** | 6.0.x+ | Стабільна | Генерація звітів про покриття коду тестами (мінімум 85%). |
| **respx** | 0.22.x+ | Стабільна | Спеціалізоване мокування HTTP-запитів до LLM API (для LiteLLM). |
| **ruff** | 0.9.x+ | Активна розробка | Надшвидкий статичний аналізатор (лінтер та форматер), що замінює застарілі та конфліктуючі flake8, black, isort. |
| **mypy** | 1.14.x+ | Стабільна | Статична перевірка типів у проєкті. |

---

## 3. Architecture

### 3.1 Архітектурний підхід: Hexagonal (Ports & Adapters) + Clean Architecture

```
┌─────────────────────────────────────────────────┐
│                  CLI Layer (Typer)               │
│         Adapters: commands, formatters           │
├─────────────────────────────────────────────────┤
│              Application Layer                   │
│     Use Cases: CreateCommitName, ReviewCode,     │
│     RunCustomPrompt, ManageProviders             │
├─────────────────────────────────────────────────┤
│               Domain Layer                       │
│  Entities: Provider, Prompt, GitChange, Config   │
│  Ports: LLMPort, GitPort, SecretPort, ConfigPort │
│  Services: PromptService, ProviderService        │
├─────────────────────────────────────────────────┤
│           Infrastructure Layer                   │
│  Adapters: LiteLLMAdapter, SubprocessGitAdapter, │
│  KeyringAdapter, TomlConfigAdapter               │
└─────────────────────────────────────────────────┘
```

**Потік даних:**
```
User Input → CLI Command → Use Case → Domain Service → Port (interface)
                                                           ↓
                                              Infrastructure Adapter
                                                           ↓
                                              External System (Git/LLM/Keyring)
```

### 3.2 Принципи

| Принцип | Реалізація |
|---|---|
| **SRP** | Кожен use case — один клас з одним методом `execute()` |
| **OCP** | Нові провайдери/команди додаються без зміни існуючого коду |
| **LSP** | Всі адаптери реалізують спільні порти (Protocol/ABC) |
| **ISP** | Порти містять лише необхідні методи |
| **DIP** | Use cases залежать від портів (абстракцій), не від адаптерів |
| **Strategy** | Вибір AI-провайдера через Strategy Pattern |
| **Factory** | Створення адаптерів через Factory Pattern |

### 3.3 Domain Model

```
Provider (Entity)
├── name: str
├── model: str
├── is_default: bool
└── api_key_ref: str (reference in keyring)

Prompt (Entity)
├── name: str
├── content: str
├── type: PromptType (COMMIT_NAME | CODE_REVIEW | CODE_DIFF | CUSTOM)
├── is_system: bool (захист від редагування)
└── is_active: bool

GitChange (Value Object)
├── status: str
├── diff: str
├── staged_diff: str
└── files_changed: list[str]

LLMRequest (Value Object)
├── system_prompt: str
├── user_message: str
├── provider: Provider
└── user_description: str | None

LLMResponse (Value Object)
├── content: str
├── model_used: str
├── prompt_used: str
├── tokens_used: int | None
└── duration_ms: int
```

---

## 4. Directory Structure

```
commit-builder/
├── pyproject.toml
├── poetry.lock
├── README.md
├── LICENSE
├── CHANGELOG.md
├── .gitignore
├── .python-version
├── ruff.toml
├── mypy.ini
│
├── scripts/
│   ├── install.sh
│   ├── uninstall.sh
│   └── update.sh
│
├── src/
│   └── commit_builder/
│       ├── __init__.py
│       ├── __main__.py
│       ├── version.py
│       │
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── commands/
│       │   │   ├── __init__.py
│       │   │   ├── create.py
│       │   │   ├── review.py
│       │   │   ├── provider.py
│       │   │   ├── prompt.py
│       │   │   ├── version_cmd.py
│       │   │   └── update.py
│       │   └── formatters/
│       │       ├── __init__.py
│       │       ├── output_formatter.py
│       │       └── table_formatter.py
│       │
│       ├── application/
│       │   ├── __init__.py
│       │   ├── use_cases/
│       │   │   ├── __init__.py
│       │   │   ├── create_commit_name.py
│       │   │   ├── review_code.py
│       │   │   ├── review_commits.py
│       │   │   ├── run_custom_prompt.py
│       │   │   ├── manage_provider.py
│       │   │   └── manage_prompt.py
│       │   └── dto/
│       │       ├── __init__.py
│       │       ├── create_request.py
│       │       ├── review_request.py
│       │       └── llm_response_dto.py
│       │
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── entities/
│       │   │   ├── __init__.py
│       │   │   ├── provider.py
│       │   │   └── prompt.py
│       │   ├── value_objects/
│       │   │   ├── __init__.py
│       │   │   ├── git_change.py
│       │   │   ├── llm_request.py
│       │   │   └── llm_response.py
│       │   ├── ports/
│       │   │   ├── __init__.py
│       │   │   ├── llm_port.py
│       │   │   ├── git_port.py
│       │   │   ├── secret_port.py
│       │   │   ├── config_port.py
│       │   │   └── prompt_port.py
│       │   ├── services/
│       │   │   ├── __init__.py
│       │   │   ├── provider_service.py
│       │   │   └── prompt_service.py
│       │   └── exceptions.py
│       │
│       ├── infrastructure/
│       │   ├── __init__.py
│       │   ├── adapters/
│       │   │   ├── __init__.py
│       │   │   ├── litellm_adapter.py
│       │   │   ├── subprocess_git_adapter.py
│       │   │   ├── keyring_adapter.py
│       │   │   ├── toml_config_adapter.py
│       │   │   └── toml_prompt_adapter.py
│       │   ├── factories/
│       │   │   ├── __init__.py
│       │   │   └── adapter_factory.py
│       │   └── logging/
│       │       ├── __init__.py
│       │       └── logger_config.py
│       │
│       ├── config/
│       │   ├── __init__.py
│       │   ├── settings.py
│       │   └── defaults.py
│       │
│       └── prompts/
│           ├── __init__.py
│           ├── commit_naming.toml
│           ├── code_review.toml
│           └── code_diff.toml
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── domain/
│   │   │   ├── test_provider.py
│   │   │   ├── test_prompt.py
│   │   │   └── test_prompt_service.py
│   │   ├── application/
│   │   │   ├── test_create_commit_name.py
│   │   │   ├── test_review_code.py
│   │   │   └── test_run_custom_prompt.py
│   │   └── infrastructure/
│   │       ├── test_litellm_adapter.py
│   │       ├── test_keyring_adapter.py
│   │       └── test_toml_config_adapter.py
│   ├── integration/
│   │   ├── __init__.py
│   │   ├── test_git_integration.py
│   │   ├── test_config_integration.py
│   │   └── test_prompt_integration.py
│   ├── e2e/
│   │   ├── __init__.py
│   │   ├── test_create_flow.py
│   │   ├── test_review_flow.py
│   │   └── test_provider_flow.py
│   └── contract/
│       ├── __init__.py
│       ├── test_openai_contract.py
│       ├── test_gemini_contract.py
│       └── test_claude_contract.py
│
└── docs/
    ├── architecture.md
    └── prompts.md
```

### Призначення директорій

| Директорія | Призначення |
|---|---|
| `src/commit_builder/cli/` | Команди Typer, форматування виводу |
| `src/commit_builder/application/` | Use Cases, DTO — оркестрація бізнес-логіки |
| `src/commit_builder/domain/` | Сутності, Value Objects, Порти (інтерфейси), Domain Services |
| `src/commit_builder/infrastructure/` | Адаптери до зовнішніх систем, фабрики, логування |
| `src/commit_builder/config/` | Pydantic-моделі конфігурації, дефолтні значення |
| `src/commit_builder/prompts/` | Системні промпти у форматі TOML |
| `tests/unit/` | Юніт-тести з моками |
| `tests/integration/` | Інтеграційні тести з реальними залежностями |
| `tests/e2e/` | End-to-end тести CLI-команд |
| `tests/contract/` | Контрактні тести для AI-провайдерів |
| `scripts/` | Bash-скрипти встановлення/оновлення/видалення |


---

## 5. CLI Design — Повний набір команд

### 5.1 Генерація назви коміту

```bash
cb create name
commit-builder create name

# З code review
cb create name --review
cb create name -rev

# З вибором AI-провайдера
cb create name --ai openai
cb create name --ai gemini

# З кастомним промптом
cb create name --prompt my-custom-prompt
```

**Параметри:**
- `name` — підкоманда для генерації назви коміту
- `--review`, `-rev` — додатково виконати code review
- `--ai <provider>` — використати конкретного AI-провайдера замість дефолтного
- `--prompt <name>` — використати кастомний промпт замість дефолтного
- `--verbose`, `-v` — розширений вивід (промпт, модель, токени)

**Сценарій:**
1. Виконати `git status`, `git diff`, `git diff --staged`
2. Показати: "Опишіть мету змін (необов'язково):" (таймаут 7 сек або Enter)
3. Сформувати запит до AI (опис + git дані + системний промпт)
4. Вивести результат + використаний промпт + AI модель

### 5.2 Рев'ю між комітами

```bash
cb review <commit-hash-1> <commit-hash-2>
commit-builder review abc123 def456

# З кастомним промптом
cb review abc123 def456 --prompt strict-review

# З вибором AI
cb review abc123 def456 --ai claude
```

**Параметри:**
- `<commit-hash-1>`, `<commit-hash-2>` — хеші комітів для порівняння
- `--ai <provider>` — конкретний AI-провайдер
- `--prompt <name>` — кастомний промпт для ревю

**Сценарій:**
1. Виконати `git diff <hash1> <hash2>`
2. Використати дефолтний промпт для аналізу різниці коду + промпт для ревю
3. Запитати коментарі користувача (необов'язково)
4. Надіслати запит до AI
5. Вивести результат + промпт + модель

### 5.3 Управління провайдерами

```bash
# Додати провайдера
cb provider add --name openai --model gpt-4o --key sk-xxx

# Список провайдерів (з позначкою поточного)
cb provider list

# Видалити провайдера
cb provider remove --name openai

# Оновити провайдера
cb provider update --name openai --model gpt-4o-mini --key sk-new

# Обрати дефолтного провайдера
cb provider select --name gemini
```

### 5.4 Управління промптами

```bash
# Список промптів
cb prompt list

# Показати вміст промпту
cb prompt show <prompt-name>

# Створити промпт
cb prompt create <prompt-name>

# Редагувати промпт (відкриє у $EDITOR)
cb prompt edit <prompt-name>

# Видалити промпт
cb prompt delete <prompt-name>

# Скопіювати промпт
cb prompt copy <source-name> <copy-name>

# Запуск довільного запиту (без перевірки Git)
cb prompt run custom
```

**Правила промптів:**
- Системні промпти (commit_naming, code_review, code_diff) — заборонено редагувати/видаляти
- Системні промпти можна скопіювати через `cb prompt copy`
- Користувацькі промпти — повний CRUD

### 5.5 Режим довільного запиту

```bash
cb prompt run custom
```

**UX-сценарій:**
1. Не перевіряти наявність Git-репозиторію
2. Вивести: "Введіть ваш запит:"
3. Користувач вводить довільний текст (без таймауту 7 сек)
4. Підтвердження введення — подвійний Enter або Ctrl+D
5. Надіслати до AI з мінімальним системним промптом
6. Вивести відповідь + модель

### 5.6 Версія та оновлення

```bash
# Поточна версія
cb version

# Оновлення до конкретної версії з GitLab
cb update v1.2.0

# Оновлення до останньої версії
cb update --latest
```

---

## 6. Security Design

### 6.1 Зберігання API-ключів

**Рекомендація:** `keyring` бібліотека з Linux Secret Service backend.

```
Архітектура безпеки ключів:

User → cb provider add → SecretPort (interface) → KeyringAdapter → Linux Secret Service
                                                                         ↓
                                                               GNOME Keyring / KWallet
```

**Правила:**
- API-ключі НІКОЛИ не зберігаються у конфігураційних файлах
- API-ключі НІКОЛИ не логуються
- Конфігурація зберігає лише `key_ref` (ідентифікатор у keyring)
- Fallback для headless: зашифрований файл у `~/.config/commit-builder/secrets.enc` з використанням `cryptography.Fernet`

### 6.2 Валідація вхідних даних

- Всі аргументи CLI валідуються через Typer + Pydantic
- Git-хеші перевіряються regex-паттерном
- Промпт-імена — alphanumeric + дефіс, максимум 64 символи
- Розмір тексту користувача — обмеження 10,000 символів

### 6.3 Мережева безпека

- Всі HTTP-запити через HTTPS
- Таймаути: connect=10s, read=120s
- Retry з exponential backoff (3 спроби)
- Чутливі дані виключені з логів та error messages

---

## 7. Prompt Management

### 7.1 Системні промпти (захищені)

Зберігаються у `src/commit_builder/prompts/` як TOML-файли:

**commit_naming.toml:**
```toml
[prompt]
name = "commit_naming"
type = "COMMIT_NAME"
is_system = true
description = "Default prompt for generating commit names"
```

**code_review.toml:**
```toml
[prompt]
name = "code_review"
type = "CODE_REVIEW"
is_system = true
description = "Default prompt for code review"
```

**code_diff.toml:**
```toml
[prompt]
name = "code_diff"
type = "CODE_DIFF"
is_system = true
description = "Default prompt for code difference analysis"
```

### 7.2 Користувацькі промпти

Зберігаються у `~/.config/commit-builder/prompts/` як TOML-файли.
Повний CRUD через CLI-команди.

### 7.3 Вибір активного промпту

- Дефолтний промпт для кожного типу операції визначений у конфігурації
- Прапорець `--prompt <name>` дозволяє обрати інший промпт для конкретного виклику

---

## 8. Provider Management

### 8.1 Архітектура провайдерів (Strategy + Factory)

```
LLMPort (Protocol/ABC)
├── send_request(request: LLMRequest) -> LLMResponse
└── validate_connection() -> bool

LiteLLMAdapter implements LLMPort
├── Підтримує всі провайдери через єдиний інтерфейс LiteLLM
├── OpenAI (gpt-4o, gpt-4o-mini, o1, o3)
├── Google Gemini (gemini-2.0-flash, gemini-2.5-pro)
├── Claude (claude-sonnet-4, claude-opus-4)
└── Copilot (через OpenAI-сумісний endpoint)

ProviderFactory
└── create_adapter(provider: Provider) -> LLMPort
```

### 8.2 Додавання нового провайдера

Завдяки LiteLLM, додавання нового провайдера = додавання конфігурації (назва, модель, формат ключа). Не потребує зміни коду адаптера.

---

## 9. Configuration Management

### 9.1 Розташування

```
~/.config/commit-builder/
├── config.toml          # Основна конфігурація
├── config.toml.bak      # Автоматичний backup перед міграцією
├── prompts/             # Користувацькі промпти
│   └── *.toml
└── secrets.enc          # Fallback для headless (зашифровані ключі)
```

### 9.2 Формат конфігурації (config.toml)

```toml
[general]
version = "1.0.0"
config_version = 1
default_provider = "openai"
log_level = "INFO"
input_timeout_seconds = 7

[providers.openai]
model = "gpt-4o"
key_ref = "commit-builder/openai"
is_default = true

[providers.gemini]
model = "gemini-2.5-pro"
key_ref = "commit-builder/gemini"
is_default = false

[prompts]
default_commit = "commit_naming"
default_review = "code_review"
default_diff = "code_diff"
```

### 9.3 Міграція конфігурації

- Поле `config_version` визначає схему конфігурації
- При оновленні застосунку — автоматична міграція:
  1. Створити backup `config.toml.bak`
  2. Прочитати поточну конфігурацію
  3. Застосувати міграційні функції послідовно (v1→v2→v3)
  4. Записати оновлену конфігурацію

### 9.4 Резервне копіювання

- Автоматичний backup при кожній міграції
- Команда `cb config backup` — ручний backup
- Backup зберігається як `config.toml.bak` з timestamp

---

## 10. Logging

### 10.1 Конфігурація

| Параметр | Значення |
|---|---|
| Бібліотека | structlog + stdlib logging |
| Формат | JSON (для файлів), human-readable (для консолі) |
| Рівні | DEBUG, INFO, WARNING, ERROR |
| Зберігання | `~/.local/share/commit-builder/logs/` |
| Ротація | 5 файлів по 5 MB |
| Debug mode | `cb --debug <command>` або `CB_DEBUG=1` |

### 10.2 Правила логування

- **INFO:** виконані команди, обраний провайдер, час відповіді AI
- **WARNING:** таймаути, fallback-сценарії, deprecated конфігурація
- **ERROR:** невдалі запити до AI, помилки Git, помилки конфігурації
- **DEBUG:** повний запит/відповідь (без ключів), git diff metadata
- **ЗАБОРОНЕНО:** API-ключі, повний вміст diff (у production), PII

---

## 11. Testing Strategy

### 11.1 Unit Tests

- Покриття: domain entities, value objects, services, use cases
- Всі зовнішні залежності — замокані через порти
- Мінімум 85% code coverage

### 11.2 Integration Tests

- Реальна взаємодія з Git (тимчасовий репозиторій у tmp)
- Реальне читання/запис TOML-конфігурації
- Реальна робота з keyring (test backend)

### 11.3 E2E Tests

- Виклик CLI-команд через `typer.testing.CliRunner`
- Повний сценарій: create name, review, provider management
- Мокування лише AI-провайдера (respx)

### 11.4 Contract Tests

- Перевірка формату запитів/відповідей для кожного AI-провайдера
- Запуск на CI з реальними API-ключами (secrets у CI)
- Фіксація формату відповідей для regression testing

### 11.5 Структура запуску

```bash
# Всі тести
poetry run pytest

# Тільки unit
poetry run pytest tests/unit/

# З покриттям
poetry run pytest --cov=src/commit_builder --cov-report=html

# Лінтер + типи
poetry run ruff check src/
poetry run mypy src/
```


---

## 12. Installation Strategy

### 12.1 Структура інсталятора (install.sh)

```bash
#!/usr/bin/env bash
set -euo pipefail

APP_NAME="commit-builder"
INSTALL_DIR="/opt/commit-builder"
BIN_NAME_PRIMARY="commit-builder"
BIN_NAME_ALIAS="cb"
REPO_URL="https://gitlab.example.com/team/commit-builder.git"
PYTHON_MIN_VERSION="3.13"
CONFIG_DIR="$HOME/.config/commit-builder"
LOG_DIR="$HOME/.local/share/commit-builder/logs"

# 1. Перевірка залежностей (Python, git, poetry)
# 2. Створення директорій
#    sudo mkdir -p "$INSTALL_DIR"
#    sudo chown "$USER:$USER" "$INSTALL_DIR"
#    mkdir -p "$CONFIG_DIR" "$LOG_DIR"
# 3. Клонування репозиторію
#    git clone "$REPO_URL" "$INSTALL_DIR"
# 4. Налаштування Poetry та встановлення залежностей
#    cd "$INSTALL_DIR"
#    poetry config virtualenvs.in-project true
#    poetry install --only main --no-interaction
# 5. Створення launcher script
#    /opt/commit-builder/bin/commit-builder
# 6. Symlinks
#    sudo ln -sf "$INSTALL_DIR/bin/$BIN_NAME_PRIMARY" "/usr/local/bin/$BIN_NAME_PRIMARY"
#    sudo ln -sf "$INSTALL_DIR/bin/$BIN_NAME_PRIMARY" "/usr/local/bin/$BIN_NAME_ALIAS"
# 7. Ініціалізація конфігурації
#    Копіювання дефолтного config.toml у ~/.config/commit-builder/
# 8. Перевірка
#    cb version
```

**Launcher script** (`/opt/commit-builder/bin/commit-builder`):
```bash
#!/bin/bash
APP_HOME="/opt/commit-builder"
exec "$APP_HOME/.venv/bin/python" \
    -m commit_builder \
    "$@"
```

### 12.2 Сценарій оновлення (update.sh / cb update)

```bash
# cb update v1.2.0
# 1. Backup конфігурації
# 2. cd /opt/commit-builder && git fetch --tags
# 3. git checkout v1.2.0
# 4. poetry install --only main --no-interaction
# 5. Міграція конфігурації (якщо потрібно)
# 6. Перевірка: cb version

# cb update --latest
# 1. git fetch --tags
# 2. Визначити останній тег
# 3. git checkout <latest-tag>
# 4. Решта аналогічно
```

### 12.3 Сценарій видалення (uninstall.sh)

```bash
# 1. Видалити symlinks
#    sudo rm -f /usr/local/bin/commit-builder /usr/local/bin/cb
# 2. Видалити директорію застосунку
#    sudo rm -rf /opt/commit-builder
# 3. Запитати: видалити конфігурацію? (y/n)
#    rm -rf ~/.config/commit-builder
# 4. Запитати: видалити логи? (y/n)
#    rm -rf ~/.local/share/commit-builder
# 5. Видалити ключі з keyring (опціонально)
```

### 12.4 Встановлення через wget

```bash
wget --no-check-certificate -O install.sh "https://gitlab.example.com/team/commit-builder/-/raw/main/scripts/install.sh"
bash install.sh
```

---

## 13. Масштабованість та майбутній розвиток

### 13.1 Додавання нових команд

Створити новий файл у `src/commit_builder/cli/commands/`, зареєструвати в `app.py` через `app.add_typer()`. Не потребує зміни існуючих команд.

### 13.2 Додавання нових AI-провайдерів

Через LiteLLM — лише конфігурація. Для провайдерів не підтриманих LiteLLM — створити новий адаптер, що реалізує `LLMPort`.

### 13.3 Додавання нових типів промптів

Додати значення у `PromptType` enum, створити TOML-файл промпту. Не потребує зміни існуючої логіки.

### 13.4 CI/CD

```yaml
stages:
  - lint
  - test
  - build
  - release

lint:
  script:
    - poetry run ruff check src/
    - poetry run mypy src/

test:
  script:
    - poetry run pytest --cov=src/commit_builder

build:
  script:
    - poetry build

release:
  script:
    - git tag v$VERSION
    - git push --tags
```

---

## 14. Діаграма залежностей між шарами

```
    CLI Layer (Typer commands)
         │
         ▼
    Application Layer (Use Cases)
         │
         ▼
    Domain Layer (Entities, Ports, Services)
         ▲
         │
    Infrastructure Layer (Adapters)
         │
         ▼
    External Systems (Git, LLM APIs, Keyring, Filesystem)
```

**Правило залежностей:** стрілки вказують напрямок залежності.
- CLI → Application → Domain ← Infrastructure
- Domain НЕ залежить від жодного іншого шару
- Infrastructure реалізує порти Domain через Dependency Inversion

---

> **Документ підготовлено:** 2026-06-24
> **Версія документа:** 1.0
> **Автор:** CommitBuilder Architecture Team
