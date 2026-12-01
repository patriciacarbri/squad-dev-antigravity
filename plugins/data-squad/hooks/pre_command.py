#!/usr/bin/env python3
"""Antigravity PreToolUse hook (matcher: run_command) — gate de push + reminder de memória.

Porte nativo em Python do `pre-bash.sh` do data-squad (v0.5.0), adaptado ao protocolo
camelCase do Antigravity e totalmente cross-platform (Windows, macOS, Linux).

Responsabilidades independentes:
  [commit] reminder de memória — avisa (advisory, nunca bloqueia) quando o commit toca
           código de produção sem atualizar `.claude/squad/project/` (ou o repo externo).
  [push]   gate determinístico + UP-01 (PR MERGED/CLOSED em cache local, zero rede
           síncrona, refresh em background). Advisory por padrão; modo enforce opt-in
           via `SQUAD_GATE_ENFORCE=1` ou `.claude/squad/project/gate-enforce`.
           Escape consciente: `SQUAD_SKIP_GATE=1` no env ou inline no comando (UP-04).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

PROD_PREFIX_RE = re.compile(
    r"^(src/|lib/|app/|backend/|frontend/|mobile/|api/|services/|domain/|adapters/|application/|infrastructure/)"
)
MEM_TOUCH_EXT_RE = re.compile(r"(DECISIONS_LOG\.md|ARCHITECTURE\.md|ADR/|agent-memory/)")
MEM_TOUCH_INT_RE = re.compile(
    r"\.claude/squad/project/(DECISIONS_LOG\.md|ARCHITECTURE\.md|ADR/|agent-memory/)"
)
GIT_OPTS = r"(\s+(-C\s+\S+|-c\s+\S+|--[\w-]+(=\S+)?))*"
FLAG_WITH_VALUE = ("--repo", "-o", "--push-option")


def allow(reason: str = "") -> int:
    out: dict = {"decision": "allow"}
    if reason:
        out["reason"] = reason
    print(json.dumps(out, ensure_ascii=False))
    return 0


def deny(reason: str) -> int:
    print(json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False))
    return 0


def git(cwd: Path, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        return r.returncode, r.stdout.strip()
    except Exception:
        return 1, ""


def parse_command(cmd: str) -> tuple[bool, bool, bool, list[str]]:
    """Retorna (is_push, is_commit, skip_inline, refspecs)."""
    stripped = re.sub(
        r"<<-?\s*(['\"]?)(\w+)\1.*?\n\s*\2\s*(\n|$)",
        "\n",
        cmd,
        flags=re.S,
    )

    is_push = False
    is_commit = False
    refspecs: list[str] = []

    for seg in re.split(r"&&|\|\||;|\||\n", stripped):
        seg = seg.strip()
        # Pula atribuições de env no início do segmento (POSIX ou PowerShell $env:X=...)
        while re.match(r"^(?:\$env:)?[A-Za-z_][A-Za-z0-9_]*=\S*\s+", seg):
            seg = re.sub(r"^(?:\$env:)?[A-Za-z_][A-Za-z0-9_]*=\S*\s+", "", seg, count=1)

        m = re.match(r"^(command\s+)?git" + GIT_OPTS + r"\s+push(\s|$)", seg)
        if m:
            is_push = True
            rest = seg[m.end():].split()
            positional: list[str] = []
            skip_next = False
            for tok in rest:
                if skip_next:
                    skip_next = False
                    continue
                if tok.startswith("-"):
                    if tok in FLAG_WITH_VALUE:
                        skip_next = True
                    continue
                positional.append(tok)

            if "--tags" in rest:
                refspecs.append("__TAGS__")
            for spec in positional[1:]:
                src = spec.lstrip("+").split(":", 1)[0]
                if not src:
                    refspecs.append("__DELETE__")
                    continue
                if src.startswith("refs/heads/"):
                    src = src[len("refs/heads/"):]
                refspecs.append(src)
            continue

        if re.match(r"^(command\s+)?git" + GIT_OPTS + r"\s+commit(\s|$)", seg):
            is_commit = True

    skip_inline = bool(re.search(r"(^|\s)(?:\$env:)?SQUAD_SKIP_GATE=1(\s|;|$)", cmd))
    return is_push, is_commit, skip_inline, refspecs


def memory_touched(project_root: Path, external: bool, staged: str) -> bool:
    if external:
        rc, out = git(project_root / ".claude" / "squad" / "project", "status", "--porcelain", "--", ".")
        return rc == 0 and bool(MEM_TOUCH_EXT_RE.search(out))
    return bool(MEM_TOUCH_INT_RE.search(staged))


def refresh_pr_cache_async(project_root: Path, branch: str, pr_cache: Path, now: int) -> None:
    if not shutil.which("gh"):
        return
    script = (
        "import os, subprocess, sys; "
        "r = subprocess.run(['gh', 'pr', 'view', sys.argv[1], '--json', 'state', '--jq', '.state'], "
        "cwd=sys.argv[2], capture_output=True, encoding='utf-8', errors='replace', timeout=15); "
        "st = r.stdout.strip(); "
        "tmp = f'{sys.argv[3]}.{os.getpid()}.tmp'; "
        "(open(tmp, 'w', encoding='utf-8').write(f'{sys.argv[1]}\\t{st}\\t{sys.argv[4]}\\n'), "
        "os.replace(tmp, sys.argv[3])) if r.returncode == 0 and st else None"
    )
    try:
        kw: dict = dict(
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if os.name == "nt":
            kw["creationflags"] = 0x00000008 | 0x00000200
        else:
            kw["start_new_session"] = True
        subprocess.Popen(
            [sys.executable, "-c", script, branch, str(project_root), str(pr_cache), str(now)],
            **kw,
        )
    except Exception:
        pass


def main() -> int:
    try:
        raw = sys.stdin.read()
    except Exception:
        return allow()

    # Early-exit barato: sem substring push/commit -> impossível executar git push/commit
    if "push" not in raw and "commit" not in raw:
        return allow()

    try:
        payload = json.loads(raw)
    except Exception:
        return allow()

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cmd = args.get("CommandLine") or args.get("command") or ""
    if not cmd:
        return allow()

    is_push, is_commit, skip_inline, refspecs = parse_command(cmd)
    if not is_push and not is_commit:
        return allow()

    cwd_str = payload.get("cwd") or ""
    workspaces = payload.get("workspacePaths") or []
    workspace_str = workspaces[0] if workspaces else ""
    project_root = Path(cwd_str or workspace_str or os.getcwd())

    squad_dir = project_root / ".claude" / "squad" / "project"
    ws_squad_dir = Path(workspace_str) / ".claude" / "squad" / "project" if workspace_str else None
    if not squad_dir.is_dir() and not (ws_squad_dir and ws_squad_dir.is_dir()):
        return allow()

    rc, inside = git(project_root, "rev-parse", "--is-inside-work-tree")
    if rc != 0 or inside != "true":
        return allow()

    external = (squad_dir / ".squad-external").is_file() or (
        bool(ws_squad_dir) and (ws_squad_dir / ".squad-external").is_file()
    )

    messages: list[str] = []

    # --- Ramo COMMIT (advisory, nunca bloqueia) ---
    if is_commit:
        _, staged = git(project_root, "diff", "--cached", "--name-only")
        if staged:
            has_prod = any(PROD_PREFIX_RE.match(line) for line in staged.splitlines())
            if has_prod and not memory_touched(project_root, external, staged):
                messages.append(
                    "Reminder: commit inclui mudancas em codigo de producao mas NAO ha atualizacao "
                    "correspondente em .claude/squad/project/ (DECISIONS_LOG.md, ARCHITECTURE.md, ADR/ ou "
                    "agent-memory/). Considere: (a) decisao tecnica relevante -> DECISIONS_LOG.md; "
                    "(b) decisao estrutural -> ADR do projeto; (c) mudanca arquitetural -> ARCHITECTURE.md; "
                    "(d) learning do agente -> agent-memory/{agente}.md. Para handoff, use /squad-handoff."
                )

    if not is_push:
        return allow("\n\n".join(messages))

    # --- Ramo PUSH (gate determinístico + UP-01) ---
    enforce = (
        os.environ.get("SQUAD_GATE_ENFORCE") == "1"
        or (squad_dir / "gate-enforce").is_file()
    )

    if os.environ.get("SQUAD_SKIP_GATE") == "1" or skip_inline:
        messages.append(
            "[pre-command] SQUAD_SKIP_GATE=1 — gate pulado conscientemente (registrar o porque no PR)."
        )
        return allow("\n\n".join(messages))

    rc, git_dir_raw = git(project_root, "rev-parse", "--git-dir")
    if rc != 0 or not git_dir_raw:
        return allow("\n\n".join(messages))
    git_dir = Path(git_dir_raw)
    if not git_dir.is_absolute():
        git_dir = (project_root / git_dir).resolve()

    _, branch = git(project_root, "branch", "--show-current")

    push_warnings: list[str] = []

    # UP-01 + UP-02: branch cujo PR já está MERGED/CLOSED
    check_up01 = True
    if refspecs:
        check_up01 = any(ref in (branch, "HEAD") for ref in refspecs)

    pr_cache = git_dir / "squad-pr-state"
    if check_up01 and branch:
        now = int(time.time())
        # Refresh em background ANTES de qualquer aviso
        refresh_pr_cache_async(project_root, branch, pr_cache, now)

        if pr_cache.is_file():
            try:
                first_line = pr_cache.read_text(encoding="utf-8", errors="replace").splitlines()[0]
                parts = first_line.split("\t")
                if len(parts) >= 3:
                    c_branch, c_state, c_epoch_s = parts[0], parts[1], parts[2]
                    c_epoch = int(c_epoch_s)
                    if (
                        c_branch == branch
                        and (now - c_epoch) < 86400
                        and c_state in ("MERGED", "CLOSED")
                    ):
                        push_warnings.append(
                            f"[pre-command] AVISO (UP-01): a branch '{branch}' tem PR {c_state} — branch morta.\n"
                            "Push aqui tende a ser trabalho invisivel. Crie branch nova a partir da base:\n"
                            "  git fetch origin && git switch -c <nova-branch> origin/<base>\n"
                            "(estado lido do cache local; refresh disparado em background)"
                        )
            except Exception:
                pass

    # Marcador do gate determinístico
    skip_marker_check = external and not (project_root / ".githooks" / "pre-commit-quality").exists()
    if not skip_marker_check:
        rc_tree, head_tree = git(project_root, "rev-parse", "HEAD^{tree}")
        if rc_tree == 0 and head_tree:
            marker_file = git_dir / "squad-gate-ok"
            marker = marker_file.read_text(encoding="utf-8", errors="replace").strip() if marker_file.is_file() else ""
            if marker != head_tree:
                push_warnings.append(
                    "[pre-command] AVISO: o gate deterministico nao validou o HEAD atual.\n"
                    "Recomendado antes do push: rodar o gate completo (format + lint + typecheck + testes):\n"
                    "  .githooks/pre-commit-quality   (grava o marcador ao passar)\n"
                    "Se o hook nao esta instalado neste projeto, instale via /squad-init (passo de gates).\n"
                    "Rebase/amend invalida o marcador — re-rodar o gate e o comportamento esperado."
                )

    if push_warnings:
        if enforce:
            reason = "\n\n".join(push_warnings) + (
                "\n\n[pre-command] BLOQUEADO (modo enforce ativo neste projeto). "
                "Escape consciente: SQUAD_SKIP_GATE=1 inline no comando."
            )
            return deny(reason)
        messages.extend(push_warnings)

    return allow("\n\n".join(messages))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print(json.dumps({"decision": "allow"}))
        sys.exit(0)
