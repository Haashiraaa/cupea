# How I build projects

This is the rule for starting and growing any of my projects. Read all of it before writing code.
It was written on 26 December 2026 from the code of Podi, Kairon and Miharu, so it describes what
those projects really do. Where they differ, section 14 says which way to go.

**For Claude or any other assistant:** treat this as my standing instructions for a new project.
Follow it without asking me to repeat it. If something here does not fit the project, say so and
propose the change before building. What I say in the conversation wins over this file.

---

## 1. The idea in one minute

Every project is a **small core with plug-ins around it** (a plug-in, or "microkernel", architecture).

- **The core** knows the steps and the order. It never knows which exchange, channel, AI or
  service it is talking to.
- **A plug-in kind** is one replaceable job: "somewhere to send a message", "somewhere to read from".
- **A plug-in** is one way to do that job: Telegram, email, console.

Adding a new one means writing one new file and importing it. No other code changes. If adding a
second one would mean editing the core, the design is wrong.

| Project | The core does | Plug-in kinds |
|---|---|---|
| Podi | scans coins and finds signals | sources, strategies, filters, enrichers, notifiers |
| Kairon | turns a message into a protected trade | exchanges, LLM providers, notifiers |
| Miharu | watches a server and reports | sources, checks, sections, notifiers, ai |

## 2. Before any code

1. **Say what the core does in one sentence.** If it needs "and" three times, it is too big.
2. **List the plug-in kinds.** Ask of each outside thing: "could I want a second one of these?" If
   yes, it is a kind. If not, it is an ordinary module. Don't invent kinds for things that will
   never have a second version.
3. **Build the smallest thing that really runs**, usually one command on the terminal. The API, the
   accounts and the screens come after the core works.
4. **For anything people see, show me mockups with options first.** Build only the one I pick.
5. **Decide out loud.** Put the open choices in front of me with a recommendation, then build.

The order that has worked: **core and command line, then database, then API and accounts, then
screens, then deployment.** Podi grew exactly this way, from one scanner script to a service.

## 3. Folder layout

### A product with a server (Podi, Kairon)

```
backend/
  src/
    plugins.py        the base every plug-in kind builds on
    schemas.py        shared data types: enums, dataclasses, pydantic models
    logger.py         the one shared logger
    main.py           the FastAPI app, and serve()
    config/           settings.py: every setting, typed
    exceptions/       errors.py: every custom error
    <core>/           the steps (Podi: engine/, Kairon: core/)
    <kind>/           one folder per plug-in kind (section 4)
    db/               orm/ (base.py, tables.py), session.py, queries.py
    api/              routes/, schemas.py (API models only), deps.py, session.py, limits.py
    security/         passwords.py, tokens.py, crypto.py, ratelimit.py
    workers/          long-running processes, one file each
scripts/
  cli.py              the project's one command
  setup/ check/ jobs/ admin/ test/     one folder per group
frontend/             React app, only if there are screens
alembic/  alembic.ini
docs/
tests/                mirrors backend/ and scripts/
.github/              workflows/ (ci.yml, release.yml), scripts/
.env.example  README.md  CHANGELOG.md  pyproject.toml
release-please-config.json  .release-please-manifest.json
```

Everything is imported by its full path: `from backend.src.logger import logger`.

### A tool people install (Miharu)

The same inside, but the package has the project's name and sits at the top: `miharu/plugins.py`,
`miharu/schemas.py`, `miharu/sources/`, `miharu/scripts/cli.py`. Users add their own plug-ins from
their own modules, and settings come from one TOML file, with secrets left in `.env`.

Create a folder when there is something to put in it. Don't start with empty ones.

## 4. Plug-ins: how they are built

### The base, `plugins.py`

Copy this into every project. It is the heart of the pattern, and it is nearly the same file in all three.

```python
class Plugin(ABC):
    """Base of every plug-in kind."""

    kind: ClassVar[str] = "plugin"
    name: ClassVar[str]
    settings_model: ClassVar[type[BaseModel]] = NoSettings
    registry: ClassVar[dict[str, type[Plugin]]] = {}

    def __init__(self, settings: BaseModel | Mapping[str, Any] | None = None) -> None:
        self.settings = self.settings_model.model_validate(settings or {})

    def __init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401
        super().__init_subclass__(**kwargs)
        if inspect.isabstract(cls):
            return
        name = cls.__dict__.get("name")
        if not name:
            raise PluginDefinitionError(f"{cls.__name__} must set a `name` to be registered")
        if name in cls.registry:
            raise PluginDefinitionError(f"two {cls.kind} plug-ins are named {name!r}")
        cls.registry[name] = cls

    @classmethod
    def get(cls, name: str) -> type[Self]:
        try:
            return cls.registry[name]  # type: ignore[return-value]
        except KeyError:
            known = ", ".join(sorted(cls.registry)) or "none"
            raise UnknownPlugin(f"no {cls.kind} plug-in named {name!r} (known: {known})") from None

    @classmethod
    def names(cls) -> list[str]:
        return sorted(cls.registry)

    @classmethod
    def secret_settings(cls) -> set[str]:
        """Settings typed SecretStr: stored encrypted, never shown."""
        fields = cls.settings_model.model_fields
        return {name for name, f in fields.items() if f.annotation is SecretStr}

    @classmethod
    def from_choice(cls, choice: PluginChoice) -> Self:
        return cls.get(choice.name)(choice.settings)
```

### One folder per kind

```
notifiers/
  __init__.py     imports each plug-in, which is what registers it
  base.py         the abstract kind: what every plug-in of it must do
  telegram.py     one plug-in (a folder instead, once it needs several files)
  registry.py     only if needed: wiring to settings or the database
```

```python
# base.py: the kind
class Notifier(Plugin):
    """Delivers messages somewhere. A new channel only has to write `send()`."""

    kind = "notifier"
    registry: ClassVar = {}          # every kind has its OWN registry

    @abstractmethod
    def send(self, text: str) -> bool:
        """Delivers one message. True when it arrived."""

# telegram.py: a plug-in
class Telegram(Notifier):
    name = "telegram"
    settings_model = TelegramSettings
    settings: TelegramSettings
```

### Rules

- A kind asks for **as few methods as possible**, ideally one. Shared behaviour goes in `base.py`.
- A plug-in never imports another plug-in, and never reads the database or global settings itself. It
  gets what it needs through its settings.
- Forgetting `registry: ClassVar = {}` on a new kind puts its plug-ins in the shared base registry.
- `name` is what gets stored, so **it never changes once it has been used**.
- Secrets in a plug-in's settings are `SecretStr`.
- Each kind has a simple second plug-in when that helps testing, such as `console` for notifiers.

## 5. Where things live (never break these)

| What | Where |
|---|---|
| Dataclasses, enums, shared models, plug-in settings | `schemas.py` |
| Models used only by the web API | `api/schemas.py` |
| Every custom error | `exceptions/errors.py` |
| Every setting read from the environment | `config/settings.py` |
| Every table | `db/orm/tables.py` |
| Database reads and writes shared by modules | `db/queries.py`; the caller owns the session and commits |
| The logger | `logger.py` |

**Never declare one of these inside another module**, even a small one used once.

## 6. Code style

- Python 3.11 or newer. `from __future__ import annotations` at the top of every module.
- Type annotations on every function. `pyright` in standard mode passes.
- **Short functions.** At most 8 branches, complexity 8, 25 statements. Split long logic into small,
  well-named helpers. Ruff enforces it.
- Each module opens with a docstring saying what it is for, in plain words, with an example command if
  it can be run. Docstrings and comments explain *why*, not what the line already says.
- One job per module: command-line parsing, checks and real logic stay apart.
- Pure logic (calculations, decisions) takes values in and gives values out, with no network or
  database, so it can be tested with plain numbers. Pass the clock in instead of reading it.
- Lines up to 100 characters.

```toml
[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "C90", "PLR0912", "PLR0915", "ANN", "FA"]
ignore = ["B008", "E501"]

[tool.ruff.lint.mccabe]
max-complexity = 8

[tool.ruff.lint.pylint]
max-branches = 8
max-statements = 25

[tool.ruff.lint.isort]
required-imports = ["from __future__ import annotations"]

[tool.ruff.lint.per-file-ignores]
"**/__init__.py" = ["I002"]

[tool.pyright]
pythonVersion = "3.11"
typeCheckingMode = "standard"
```

## 7. Settings, errors and logs

**Settings.** One `Settings(BaseSettings)` class with types and limits, read once through a cached
`get_settings()`. Every variable is explained in `.env.example`. A setting that must exist has a
`require_...()` method whose error says **the exact command that fixes it**.

**Errors.** One base error per project (`PodiError`), with every other error under it, grouped by area.
Each also subclasses the built-in it replaces, such as `KeyError`. Messages say what is wrong and what to
do. They never contain a secret.

**Logs.** `haashi`'s `Logger`, created once in `logger.py`. Unexpected errors go through
`report_error(message, exc, context)`, which also saves the traceback to `logs/errors_log.jsonl`. It
never raises. Files the project writes itself are written atomically with haashi's `FileHandler`.

## 8. Commands and scripts

There is one command, named after the project: `<project> <group> <script> [flags]`.

```
kairon                       lists the groups
kairon setup                 lists the scripts in a group
kairon setup jwt-secret      runs one
```

- A script is a file in `scripts/<group>/`. Adding the file adds the command. There is no list to edit.
- The first paragraph of its docstring is its one-line help.
- A file starting with `_` is a helper, not a command.
- Groups in use: `setup`, `check`, `jobs`, `admin`, `test`, `live`. Use only the ones needed.

**Anything the terminal can generate gets a setup script:** databases and their URLs, the login secret, the
encryption key. These write to `.env` and **never replace a value that is already there** unless
`--rotate` is given. Anything that deletes asks for the name first.

## 9. Security

- Passwords are hashed with **argon2**. Nobody can read them, me included.
- Secrets that must be read back (tokens, API keys, Telegram logins) are **encrypted at rest** with Fernet
  and decrypted only at the moment of use. `ENCRYPTION_KEY` takes a list, newest first, so it can be
  rotated.
- Logins are signed JWTs. The web app keeps its token in an HttpOnly cookie and sends a client header on
  changes. Scripts use a Bearer token. A password change signs out every older login.
- Login, sign-up and reset are rate limited, answering 429 with `Retry-After`.
- Emailed links work once and expire, and only their hash is stored. A reset request always gives the same
  answer, so nobody can learn who has an account.
- Secrets never appear in logs, errors, API answers, commits or screenshots.
- Products with an age limit check the date of birth on the server, not only on the screen.
- Ask for the least access that works, such as exchange keys that cannot withdraw.
- Collect only the personal details the product uses.

## 10. Database

- SQLAlchemy 2 with typed columns (`Mapped[...]`), and Alembic for every change.
- **Postgres** for products with several processes or many users. **SQLite** is fine for a small app where
  one process writes.
- A table change always comes with its migration. A migration that is on `main` is never edited; add
  a new one.
- Rules that must always hold are constraints in the database, not only checks in Python.
- Times are stored with a timezone, in UTC.
- If a process can crash halfway, write down what it is about to do **before** it does it.

## 11. Tests

- `pytest`, laid out like the code: `backend/src/notifiers/telegram.py` is tested in
  `tests/backend/notifiers/telegram/`.
- **No test touches the internet.** Outside services are replaced with fakes or recorded answers.
- Database tests use a real database whose name ends in `_test`, and refuse to run on any other.
- Every bug fix comes with a test that fails without the fix.
- Test limits and locks by removing the protection and seeing the test fail.
- Run everything with `pytest -q -n auto`.

## 12. Git, CI and releases

- One branch per topic: `feat/short-name`, `fix/short-name`, `docs/short-name`. Never work on `main`.
- **Pull request titles use Conventional Commits**: `feat: ...`, `fix: ...`, `chore: ...`. They are squash-merged,
  and the title drives the release, so a plain title means no release.
- CI runs ruff, pyright, `alembic upgrade head`, `alembic check` and the tests, only for what changed. One job,
  `ci-ok`, is the check that `main` requires.
- **release-please** writes the changelog and the version. Never edit either by hand. Merging its pull
  request makes the tag, and the server deploys a tag.
- `RELEASE_PLEASE_TOKEN` must be set, or CI does not run on the release pull request.
- Name files when staging. Never `git add .`, and never commit `.env`, sessions, logs or database dumps.
- For a server product, pin exact versions. For a tool others install, give ranges.

Before every push:

```bash
ruff check . && pyright && pytest -q -n auto
alembic check            # if a table changed
```

## 13. Docs and screens

**Docs.**
- The README says what it is, how to set it up, how to run it and how the folders are laid out, with
  commands that can be pasted.
- **Docs change in the same pull request as the code.** A new script, module or setting without docs is
  not finished.
- Be honest about gaps: what is not built, not tested, or known to be weak.

**Screens.**
- React, TypeScript, Vite, Tailwind, TanStack Query. One folder per feature in `src/features/`, shared
  parts in `src/components/`, helpers in `src/lib/`, API calls in `src/api/`.
- Mockup options first, build after I pick.
- Little explanatory text. Explain only what would confuse a newcomer.
- I don't write JavaScript, so when giving me frontend code to paste, give the whole file or block.
- If the product has a "What's new" page, every change users can see adds an entry in the same pull request.

## 14. Where the projects differ, and what to do now

| Topic | What differs | Do this in a new project |
|---|---|---|
| Settings | Kairon uses its own `Settings` class with capital names; Podi uses pydantic-settings | Podi's way |
| Function size limits | Podi enforces them in ruff; Kairon does not | Podi's way |
| Scripts | Podi runs `python -m scripts...`; Kairon and Miharu have one command | One command |
| Tests folder | Podi has `tests/backend/...`; Kairon has `tests/...` | Podi's way |
| Plug-in names | Kairon has some in capitals (`TELEGRAM`); Podi uses lower case | Lower case |
| Package folder | `backend/src` for products; the project's name for installed tools | Depends on which it is |

## 15. Checklist for a new project

- [ ] The core in one sentence, and the list of plug-in kinds
- [ ] Name, checked on PyPI and in app stores
- [ ] Repo, with this file in it as `PROJECT-RULE.md`
- [ ] `pyproject.toml`, ruff, pyright, pytest
- [ ] `plugins.py`, `schemas.py`, `exceptions/errors.py`, `config/settings.py`, `logger.py`
- [ ] The first kind and its first plug-in, with tests
- [ ] The core running from one command
- [ ] `.env.example` and the setup scripts
- [ ] CI with `ci-ok`, release-please, `CHANGELOG.md`
- [ ] README with commands that work when pasted
- [ ] Then: database, API and accounts, mockups, screens, deployment

**A change is finished when** the checks pass, the docs match, a test covers it, and someone new could
add another plug-in of that kind by reading only `base.py`.
