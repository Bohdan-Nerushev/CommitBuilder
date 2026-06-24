# Architecture Documentation

CommitBuilder is designed around clean, testable, and maintainable software engineering patterns. The architecture relies on **Hexagonal Architecture (Ports & Adapters)** combined with **Domain-Driven Design (DDD)** and strict **SOLID** principles.

---

## 1. Architectural Approach: Hexagonal + Clean Architecture

The codebase is split into four distinct layers, ensuring separation of concerns. Outer layers depend on inner layers, and all interaction with external systems is abstract and testable.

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

### Data Flow Pattern:
```
User Input → CLI Command → Use Case → Domain Service → Port (interface)
                                                           ↓
                                               Infrastructure Adapter
                                                           ↓
                                               External System (Git/LLM/Keyring)
```

---

## 2. SOLID Architectural Principles

We strictly enforce the SOLID design principles to ensure codebase durability:

| Principle | Implementation Details |
|---|---|
| **Single Responsibility (SRP)** | Each use case is encapsulated in its own class, exposing a single `execute()` method. |
| **Open-Closed (OCP)** | New AI model providers or CLI command modules can be registered without modifying existing stable logic. |
| **Liskov Substitution (LSP)** | Adapters strictly implement PEP 544 Protocols (or ABCs) to allow seamless runtime swapping. |
| **Interface Segregation (ISP)** | Ports are minimal, cohesive, and contain only methods directly utilized by application use cases. |
| **Dependency Inversion (DIP)** | Use cases and domain logic only depend on abstract Ports (interfaces), never on concrete infrastructure Adapters. |
| **Design Patterns** | Implements the **Strategy Pattern** for AI completions and the **Factory Pattern** for adapter assembly. |

---

## 3. Domain Model Design

The core domain model encapsulates business entities, rules, and value objects:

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
├── is_system: bool (read-only system templates)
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
