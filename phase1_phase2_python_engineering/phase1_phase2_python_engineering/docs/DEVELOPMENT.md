# Development notes: OOP, dependency injection, Git, and environment setup

## OOP example

`examples/oop_dependency_injection.py` defines a `NotificationService` class with one responsibility and an `InMemoryMessageStore` implementation. The service depends on a `MessageStore` protocol rather than a concrete storage class. This demonstrates encapsulation, composition, and substitutability.

## Dependency injection

A dependency is supplied from outside instead of being constructed inside the class. In the example, `NotificationService(store)` receives its storage implementation in the constructor. Tests can inject a fake store; production could inject a database-backed store. This reduces coupling and makes behavior easier to test.

## Suggested Git workflow

```bash
git init
git add .
git commit -m "Build Python engineering starter and framework POCs"
git switch -c feature/<small-change>
# make and test one focused change
git add .
git commit -m "Add <specific-change>"
```

Use `.gitignore` for virtual environments, secrets, generated files, logs, and local databases. Never commit `.env` files containing credentials. Use SSH keys for Git hosting and verify the host fingerprint before accepting a new SSH host key.

## Environment configuration

Copy `.env.example` to `.env.development`. Use the `APP_*` prefix for configuration keys. For staging or production, set `APP_ENV=staging` or `APP_ENV=production` in the process environment so the corresponding `.env.<environment>` file is selected. Production mode requires `APP_DEBUG=false`.

## VS Code setup

1. Open the repository root folder in VS Code.
2. Install the recommended extensions shown in `.vscode/extensions.json` (Python, Pylance, and Ruff).
3. Press `Ctrl+Shift+P` → **Python: Select Interpreter** → choose the repository `.venv` interpreter.
4. Use the integrated terminal (`Terminal` → `New Terminal`) and run `python -m pytest -q` before committing.
5. Use the debugger to set breakpoints in `FileProcessingEngine.process()` and step through reader selection, normalization, and export.

The AI coding assistant is an accelerator, not an authority: give it a small scoped task, ask for a proposed change and tests, inspect the diff, run tests, and review security-sensitive code yourself. Never paste API keys, passwords, customer data, or private production logs into an AI tool unless your organization's policy explicitly permits it.

## Terminal and environment commands

Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[all-frameworks,dev]"
python -m pytest -q
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[all-frameworks,dev]'
python -m pytest -q
```

## SSH key setup (GitHub example)

```bash
ssh-keygen -t ed25519 -C "your-work-email@example.com"
ssh-add ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub
ssh -T git@github.com
```

Add the **public** key (`id_ed25519.pub`) to your Git hosting account. Never share the private key (`id_ed25519`). Verify the host fingerprint when connecting to a new Git server. For Windows, use the OpenSSH agent and `Get-Service ssh-agent` / `Start-Service ssh-agent` in an elevated PowerShell session if the agent is stopped.
