"""The `cupea` command: one short way to run every script.

    cupea                                  # the groups
    cupea setup                            # the scripts in a group, one line each
    cupea setup channels                   # run one
    cupea jobs copy --dry-run              # flags go straight to the script
    cupea setup channels -h                # that script's own help

A script is any module in scripts/<group>/ whose name does not start with "_"; dashes and
underscores in its name are the same thing. Adding a file to a group folder is all it takes to
get a command: nothing here lists them. `python -m scripts.<group>.<name>` still works too.
"""

from __future__ import annotations

import ast
import difflib
import importlib.util
import pkgutil
import runpy
import sys
from pathlib import Path

from backend.src.exceptions.errors import CupeaError, NotSignedIn

SCRIPTS = Path(__file__).resolve().parent
# the order `cupea` lists them in: roughly the order a server meets them
GROUPS = ("setup", "check", "jobs", "admin")


def summary(path: Path) -> str:
    """The first paragraph of a file's docstring, on one line, read without importing it (some scripts do their
    work at import)."""
    try:
        doc = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
    except (OSError, SyntaxError):
        return ""
    first = doc.strip().split("\n\n")[0]
    return " ".join(first.split())


def command(name: str) -> str:
    return name.replace("_", "-")


def scripts_in(group: str) -> dict[str, str]:
    """command name -> module, for every script in the group, sorted by name."""
    found = {
        command(m.name): f"scripts.{group}.{m.name}"
        for m in pkgutil.iter_modules([str(SCRIPTS / group)])
        if not m.name.startswith("_") and not m.ispkg
    }
    return dict(sorted(found.items()))


def module_file(module: str) -> Path:
    spec = importlib.util.find_spec(module)
    assert spec is not None and spec.origin is not None
    return Path(spec.origin)


def list_groups() -> str:
    lines = ["usage: cupea <group> <script> [flags]", ""]
    width = max(len(g) for g in GROUPS)
    for group in GROUPS:
        lines.append(f"  {group:<{width}}  {summary(SCRIPTS / group / '__init__.py')}")
    lines += ["", "cupea <group> lists the scripts in a group."]
    return "\n".join(lines)


def list_scripts(group: str) -> str:
    scripts = scripts_in(group)
    lines = [f"usage: cupea {group} <script> [flags]", ""]
    width = max((len(name) for name in scripts), default=0)
    for name, module in scripts.items():
        lines.append(f"  {name:<{width}}  {summary(module_file(module))}")
    lines += ["", f"cupea {group} <script> -h shows a script's own help."]
    return "\n".join(lines)


def unknown(kind: str, given: str, known: list[str]) -> str:
    close = difflib.get_close_matches(given, known, n=1)
    hint = f" Did you mean {close[0]!r}?" if close else ""
    return f"cupea: no {kind} named {given!r}.{hint} Known: {', '.join(known)}"


def run_script(module: str) -> int:
    """Runs a script as if it was started by itself, and returns its exit code."""
    try:
        runpy.run_module(module, run_name="__main__")
    except SystemExit as exc:
        code = exc.code
        if code is None or isinstance(code, int):
            return code or 0
        print(code, file=sys.stderr)
        return 1
    except NotSignedIn as exc:  # the same message is shown in the app, so the command is added here
        print(f"cupea: {exc}\nConnect it with\n  cupea setup telegram", file=sys.stderr)
        return 1
    except CupeaError as exc:  # says what to do itself, so no traceback
        print(f"cupea: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        return 130
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help", "help"):
        print(list_groups())
        return 0
    group = args[0]
    if group not in GROUPS:
        print(unknown("group", group, list(GROUPS)), file=sys.stderr)
        return 2
    if len(args) == 1 or args[1] in ("-h", "--help"):
        print(list_scripts(group))
        return 0
    scripts = scripts_in(group)
    name = command(args[1])
    if name not in scripts:
        print(unknown(f"{group} script", name, list(scripts)), file=sys.stderr)
        return 2
    # the script sees its own flags, and argparse names it the way it was typed
    sys.argv = [f"cupea {group} {name}", *args[2:]]
    return run_script(scripts[name])


if __name__ == "__main__":
    raise SystemExit(main())
