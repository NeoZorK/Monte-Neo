"""Commit gate: block ``git commit`` of strategy code that Monte-Neo has not verified.

One script, two hook events:

* ``PostToolUse`` on the ``verify_strategy`` / ``verify_grid`` MCP tools, or on a Bash
  ``monte-neo verify --strategy FILE`` call: records the SHA-256 of the strategy file
  that was just verified (per session, in the temp directory).
* ``PreToolUse`` on a Bash ``git commit``: looks at the Python files the commit would
  include. A file that defines ``signal(...)`` (the Monte-Neo strategy contract) whose
  exact content was not verified in this session makes the hook deny the command and
  tell the agent what to run first.

Editing a file after verification changes its hash, so the gate asks for a new
verification. The verdict itself does not matter: a rejected strategy may be committed,
but only after the agent has seen the verdict.

A human can switch the gate off with the environment variable
``MONTE_NEO_COMMIT_GATE=off``; a prefix inside the agent's command does not affect it.
The hook fails open: any unexpected error (no git, not a repository, bad input) lets
the command run.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

STRATEGY = re.compile(r"^[ \t]*def[ \t]+signal[ \t]*\(", re.MULTILINE)
VERIFY_CLI = re.compile(r"\bmonte-neo(?:-verify|\s+verify)\b")


def _store(session_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session_id or "default")
    return Path(tempfile.gettempdir()) / f"monte-neo-verified-{safe}.json"


def _load(path: Path) -> dict[str, dict[str, str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(cwd: str, *args: str) -> bytes:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, check=True, timeout=10).stdout


def _git_commit(command: str) -> tuple[bool, bool]:
    """Return (is a git commit, commits all tracked changes) by splitting words, not by regex."""
    is_commit = commit_all = False
    for part in re.split(r"[;&|()\n]+", command):
        try:
            words = shlex.split(part)
        except ValueError:
            words = part.split()
        while words and "=" in words[0] and not words[0].startswith("-"):
            words = words[1:]  # VAR=value prefixes
        if not words or os.path.basename(words[0]) != "git":
            continue
        i = 1
        while i < len(words) and words[i].startswith("-"):
            i += 2 if words[i] in ("-C", "-c") else 1
        if i < len(words) and words[i] == "commit":
            is_commit = True
            for word in words[i + 1:]:
                if word == "--all" or (word[:1] == "-" and word[1:2] != "-" and word[1:].isalpha() and "a" in word):
                    commit_all = True
    return is_commit, commit_all


def _strategy_from_cli(command: str, cwd: str) -> str | None:
    if not VERIFY_CLI.search(command):
        return None
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    for i, word in enumerate(words):
        if word == "--strategy" and i + 1 < len(words):
            return str(Path(cwd, words[i + 1]))
        if word.startswith("--strategy="):
            return str(Path(cwd, word.split("=", 1)[1]))
    return None


def _verdict(response: object) -> str:
    match = re.search(r"\b(PASS_WITH_WARNINGS|PASS|NEEDS_MORE_EVIDENCE|REJECT)\b", json.dumps(response, default=str))
    return match.group(1) if match else "unknown"


def record(payload: dict, cwd: str) -> None:
    tool = str(payload.get("tool_name") or "")
    tool_input = payload.get("tool_input") or {}
    if tool.startswith("mcp__") and "monte-neo" in tool and tool.endswith(("__verify_strategy", "__verify_grid")):
        target = tool_input.get("strategy_path")
        target = str(Path(cwd, target)) if target else None
    elif tool == "Bash":
        target = _strategy_from_cli(str(tool_input.get("command") or ""), cwd)
    else:
        return
    if not target or not os.path.isfile(target):
        return
    store = _store(str(payload.get("session_id") or ""))
    seen = _load(store)
    seen[_sha(Path(target).read_bytes())] = {"path": target, "verdict": _verdict(payload.get("tool_response"))}
    tmp = store.with_suffix(".tmp")
    tmp.write_text(json.dumps(seen, indent=1), encoding="utf-8")
    tmp.replace(store)


def gate(payload: dict, cwd: str) -> dict | None:
    command = str((payload.get("tool_input") or {}).get("command") or "")
    is_commit, commit_all = _git_commit(command)
    if not is_commit:
        return None
    staged = _git(cwd, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split(b"\0")
    files = {(name.decode(), "index") for name in staged if name}
    if commit_all:
        changed = _git(cwd, "diff", "--name-only", "--diff-filter=ACMR", "-z").split(b"\0")
        files |= {(name.decode(), "worktree") for name in changed if name}
    top = _git(cwd, "rev-parse", "--show-toplevel").decode().strip()
    seen = _load(_store(str(payload.get("session_id") or "")))
    missing = []
    for name, source in sorted(files):
        if not name.endswith(".py"):
            continue
        content = _git(cwd, "show", f":{name}") if source == "index" else Path(top, name).read_bytes()
        if STRATEGY.search(content.decode("utf-8", errors="ignore")) and _sha(content) not in seen:
            missing.append(name)
    if not missing:
        return None
    reason = (
        "Monte-Neo commit gate: these strategy files (they define signal(...)) were not verified in their "
        f"current form: {', '.join(missing)}. Run the verify_strategy tool of the monte-neo MCP server "
        "(or verify_grid if you tuned parameters, or `monte-neo verify --strategy FILE ...`) on each file, "
        "tell the user the verdict and certificate_id, then commit again. If a file is not a trading "
        "strategy, ask the user; only they can switch the gate off (MONTE_NEO_COMMIT_GATE=off)."
    )
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def main() -> int:
    if os.environ.get("MONTE_NEO_COMMIT_GATE", "").lower() in {"off", "0", "false", "no"}:
        return 0
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return 0
        cwd = str(payload.get("cwd") or os.getcwd())
        event = payload.get("hook_event_name")
        if event == "PostToolUse":
            record(payload, cwd)
        elif event == "PreToolUse" and payload.get("tool_name") == "Bash":
            out = gate(payload, cwd)
            if out:
                print(json.dumps(out))
    except Exception:  # noqa: BLE001 - a hook must never break the session; fail open
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
