"""Thin wrapper around the `gh` CLI. No third-party dependencies."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import time


class GhError(RuntimeError):
    pass


def env_for(user: str | None = None) -> dict:
    """Environment for gh calls. With ``user``, use that account's stored token
    (``gh auth token --user``) without switching the active account."""
    env = dict(os.environ)
    if user and not env.get("GH_TOKEN"):
        tok = subprocess.run(["gh", "auth", "token", "--user", user],
                             capture_output=True, text=True).stdout.strip()
        if tok:
            env["GH_TOKEN"] = tok
    return env


def _run(args: list[str], env: dict, retries: int = 4) -> str:
    for attempt in range(retries):
        p = subprocess.run(["gh", *args], capture_output=True, text=True, env=env)
        if p.returncode == 0:
            return p.stdout
        msg = (p.stdout[:400] + p.stderr).lower()
        if "rate limit" in msg and attempt < retries - 1:
            time.sleep(60)
            continue
        raise GhError(p.stderr.strip() or p.stdout.strip())
    raise GhError("retries exhausted")


def graphql(query: str, env: dict, **variables) -> dict:
    args = ["api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        args += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    data = json.loads(_run(args, env) or "{}")
    return data.get("data") or {}


def file_text(repo: str, path: str, env: dict) -> str | None:
    try:
        out = _run(["api", f"repos/{repo}/contents/{path}", "--jq", ".content"], env, retries=1)
    except GhError:
        return None
    try:
        return base64.b64decode(out.strip()).decode("utf-8", "replace")
    except Exception:
        return None
