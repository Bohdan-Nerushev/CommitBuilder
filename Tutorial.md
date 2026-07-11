# CommitBuilder Comprehensive Tutorial

Welcome to the CommitBuilder Tutorial! This guide walks you through the complete lifecycle of using CommitBuilder, from the very first configuration to daily development workflows.

---

## Prerequisites
Before you start, make sure you have:
1. Installed CommitBuilder (either locally via Poetry or globally as a system command).
2. A working Git repository where you want to run commands.

---

## Logical Flow at a Glance

```mermaid
graph TD
    A[Start: Install CLI] --> B[Step 1: Register AI Provider]
    B --> C[Step 2: Set Default Provider]
    C --> D[Step 3: Stage Git Changes]
    D --> E[Step 4: Generate Commit Name]
    E --> F[Step 5: Perform Code Reviews]
    F --> G[Step 6: Customize Prompt Templates]
    G --> H[Step 7: Run Free-Form AI Queries]
```

---

## Step 1: Registering your first AI Provider

To perform commit naming and reviews, CommitBuilder needs access to an AI Large Language Model (LLM). It connects to APIs securely, storing your keys in the operating system's secure keyring/key store.

### Why do we need this?
The CLI does not run models locally on your CPU; instead, it uses cloud providers via **LiteLLM** (e.g., Google Gemini, OpenAI GPT, Anthropic Claude). This ensures high-quality reasoning and fast generation times.

### Registering Google Gemini (Free Tier)
1. Go to [Google AI Studio](https://aistudio.google.com/) and obtain a free API key.
2. Register the provider using `provider add`:
   ```bash
   cb provider add \
     --name gemini \
     --model gemini/gemini-3.1-flash-lite \
     --key "YOUR_API_KEY" \
     --default
   ```
   > [!NOTE]
   > Free tier keys from Google AI Studio have limits on the context size and requests per minute. They are perfect for small/medium commits.

### Registering OpenAI (Alternative)
If you prefer OpenAI, register it as follows:
```bash
cb provider add \
  --name openai \
  --model openai/gpt-4o-mini \
  --key "YOUR_OPENAI_KEY"
```

> [!IMPORTANT]
> Always wrap your API key in double quotes (`"..."`) to prevent the shell from interpreting special characters.

The `--default` flag sets this provider as the active one for all subsequent commands. If you add a provider without `--default`, the first registered provider automatically becomes the default.

---

## Step 2: Managing your Registered Providers

Now that you have registered a provider, you can manage your settings.

### Listing configured providers
To view all registered providers and verify which one is marked as the default:
```bash
cb provider list
```
*Output Example:*
```
                                AI Providers                                
┏━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Default ┃ Name   ┃ Model                        ┃ Key Ref               ┃
┡━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━┩
│    *    │ gemini │ gemini/gemini-3.1-flash-lite │ commit-builder/gemini │
│         │ openai │ openai/gpt-4o-mini           │ commit-builder/openai │
└─────────┴────────┴──────────────────────────────┴───────────────────────┘
```

### Selecting the default provider
If you want to switch your default provider to OpenAI:
```bash
cb provider select --name openai
```

### Updating a provider
To update the model or API key for a provider without deleting and recreating it:
```bash
cb provider update --name gemini --model gemini/gemini-2.5-flash --key <your_new_api_key>
```

### Removing a provider
To remove a provider and delete its configuration:
```bash
cb provider remove --name openai
```
This deletes the provider configuration and prompts you to choose whether to delete the securely stored API key from your system keyring.

---

## Step 3: Preparing your Code for Commit Naming

CommitBuilder analyzes changes in your repository. To generate a name, you must **stage** your files first.

```bash
# 1. Make some changes to your code
echo 'print("Hello World")' > app.py

# 2. Stage the changes
git add app.py
```

---

## Step 4: Generating Conventional Commit Names

With changes staged and the AI provider set up, you can now generate commit messages automatically.

### Basic Generation
Run `create name` to generate a commit message according to the [Conventional Commits](https://www.conventionalcommits.org/) specification:
```bash
cb create name
```
*Output Example:*
```
feat(app): add hello world print statement
```

During execution, you will be prompted to enter an optional description of your changes. This description helps the AI produce a more accurate commit name. If you do not type anything within 7 seconds, the tool proceeds without a description.

### Advanced Generation: Naming and Code Review combined
You can generate a commit name and get feedback on code quality/security issues in a single step using the `--review` or `-rev` option:
```bash
cb create name --review
```

### Overriding the AI Provider
To override the default provider for a single naming command:
```bash
cb create name --ai openai
```

### Using a Custom Prompt Template
To use a specific prompt template for naming:
```bash
cb create name --prompt my-custom-naming-style
```

### Verbose Output
To display details about the model used, token consumption, and response time:
```bash
cb create name --verbose
```

### Automatic Clipboard Integration
To save you time and prevent accidentally copying the decorative terminal borders, CommitBuilder automatically copies the final `git commit` command directly to your system clipboard (supporting Wayland, X11, and macOS).

Upon successful copy, you will see a confirmation message:
```
📋 Commit command copied to clipboard!
```
You can immediately paste the command into your terminal using `Ctrl+Shift+V` or `Cmd+V`.

To disable this behavior and bypass copying to the clipboard, use the `--no-copy` option:
```bash
cb create name --no-copy
```

---

## Step 5: Performing Code Reviews between Commits

You can run automated code reviews between any two Git commits in your history.

```bash
# Compare the last commit (HEAD) with its predecessor (HEAD~1)
cb review HEAD~1 HEAD
```

You can override the model used for review:
```bash
cb review HEAD~1 HEAD --ai openai
```

You can also override the prompt template used for the review:
```bash
cb review HEAD~1 HEAD --ai claude --prompt strict-security
```

---

## Step 6: Customizing Prompt Templates

CommitBuilder uses prompt templates for commit naming and code reviews. You can view, copy, and modify these templates.

### Listing available prompts
```bash
cb prompt list
```

### Viewing a prompt template
To see the system instructions passed to the AI:
```bash
cb prompt show commit_naming
```

### Customizing a prompt
You cannot edit system-default prompts directly, but you can copy and customize them:
```bash
# 1. Copy the system prompt to a custom name
cb prompt copy commit_naming my_custom_naming

# 2. Edit the custom prompt (opens in your default $EDITOR, e.g. nano or vim)
cb prompt edit my_custom_naming
```

### Using your custom prompt
Once modified, tell CommitBuilder to use your prompt:
```bash
cb create name --prompt my_custom_naming
```

### Creating a new custom prompt
To create a new custom prompt template from scratch:
```bash
cb prompt create my-naming-style
```
This opens your default text editor (`$EDITOR`) where you can write the template.

### Deleting a custom prompt
To permanently delete a custom prompt template:
```bash
cb prompt delete my-naming-style
```

> [!NOTE]
> System prompts (e.g., `commit_naming`, `code_review`, `code_diff`) cannot be edited or deleted.

---

## Step 7: Running Free-Form Queries

You can also use CommitBuilder as a direct CLI client to ask questions or test prompts.

```bash
cb prompt run "Explain the SOLID principles in 3 bullet points."
```

Specify a custom system prompt:
```bash
cb prompt run "Check this code for memory leaks." --system-prompt "You are a C++ security auditor."
```

Override the AI provider:
```bash
cb prompt run "Translate to German: Hello World" --ai gemini
```

---

## Maintenance and Cleanup

### Checking Updates
If you installed CommitBuilder globally, pull the latest changes and run configuration migrations:
```bash
cb update --latest
```

### Complete Uninstallation
To completely remove all launcher files, configurations, logs, and API keys:
```bash
cb uninstall
```
It will guide you through confirmation prompts:
1. **API Keys deletion**: `Do you want to delete the API keys from the secure key store?`
2. **System configuration**: `Do you want to delete user configuration at ~/.config/commit-builder?`
3. **Application logs**: `Do you want to delete logs at ~/.local/share/commit-builder?`
