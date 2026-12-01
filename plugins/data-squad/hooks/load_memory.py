#!/usr/bin/env python3
"""Antigravity SessionStart hook: carrega memória viva da squad no contexto inicial.

Compatível com Windows, macOS e Linux (sem dependência de bash).
Compartilha o mesmo diretório de memória do plugin Claude Code (`.claude/squad/project/`).
Retorna `{}` silenciosamente em projetos sem squad inicializada.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path


def resolve_project_root(payload: dict) -> Path:
    cwd = payload.get("cwd")
    if cwd:
        return Path(cwd)
    workspaces = payload.get("workspacePaths") or []
    if workspaces:
        return Path(workspaces[0])
    env_dir = os.environ.get("SQUAD_PROJECT_DIR")
    if env_dir:
        return Path(env_dir)
    return Path.cwd()


def resolve_plugin_root() -> Path:
    env_root = os.environ.get("PLUGIN_ROOT")
    if env_root:
        return Path(env_root)
    return Path(__file__).resolve().parent.parent


def git_run(repo_dir: str, *args: str) -> str | None:
    try:
        r = subprocess.run(
            ["git", "-C", repo_dir, *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
        )
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except Exception:
        payload = {}

    project_root = resolve_project_root(payload)
    project_dir = project_root / ".claude" / "squad" / "project"

    # Projeto sem squad inicializada -> no-op silencioso
    if not project_dir.is_dir():
        print("{}")
        return 0

    plugin_root = resolve_plugin_root()
    plugin_root_str = plugin_root.as_posix()
    template_adr_dir = plugin_root / "template" / "memory" / "ADR"
    if not template_adr_dir.is_dir():
        template_adr_dir = project_root / ".claude" / "squad" / "template" / "memory" / "ADR"

    parts = ["=== SQUAD ATIVA (plugin data-squad para Antigravity) ==="]

    persona = [
        "VOCE ATUA COMO TECH LEAD desta squad (salvo instrucao contraria em AGENTS.md/GEMINI.md do projeto):",
        "- Orquestra os agentes especializados; nao implementa direto — delega e valida quality gates",
        f"- Spec completa do papel: {plugin_root_str}/template/agents/tech-lead.md",
        "- Specs main-thread (PO, PD, Architect, SE) no mesmo diretorio; executores/reviewers/advisor sao subagents nativos do plugin (invoke_subagent); skills /squad-* disponiveis",
        "- Retomada de sessao: rodar /squad-resume ANTES de qualquer trabalho",
        "",
        "=== SQUAD MEMORY LOADED (SessionStart) ===",
    ]
    parts.extend(persona)

    # Memória externa (compartilhada com Claude Code via squad-memory.py)
    if (project_dir / ".squad-external").exists():
        resolved_mem = str(project_dir.resolve())
        parts.append(
            "MEMORIA EXTERNA: .claude/squad/project e link local para "
            + resolved_mem
            + " (repo de memoria do usuario, fora do git do projeto, compartilhado com Claude Code). "
            "Nao criar/editar CLAUDE.md, GEMINI.md ou AGENTS.md nem commitar nada da squad no projeto; "
            f"salvar memoria com: python3 \"{plugin_root_str}/scripts/squad-memory.py\" sync --message '<msg>' --push"
        )

        # Frescor da memória externa (uso em 2+ máquinas) — zero rede síncrona
        gitdir = git_run(resolved_mem, "rev-parse", "--absolute-git-dir")
        upstream = git_run(resolved_mem, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
        if gitdir and upstream:
            avisos: list[str] = []
            counts = git_run(resolved_mem, "rev-list", "--left-right", "--count", "HEAD...@{u}")
            try:
                ahead, behind = (int(x) for x in (counts or "").split())
            except Exception:
                ahead = behind = 0
            if behind:
                avisos.append(
                    f"{behind} commit(s) no remoto que NAO estao aqui (memoria gravada em outra maquina)"
                    " -> rodar /squad-resume (faz pull) ANTES de ler ou editar a memoria"
                )
            if ahead:
                avisos.append(
                    f"{ahead} commit(s) de memoria locais NAO enviados -> squad-memory.py sync --push"
                )
            if git_run(resolved_mem, "status", "--porcelain"):
                avisos.append(
                    "mudancas de memoria sem commit (handoff/sync nao rodou?) -> squad-memory.py sync --push"
                )
            fh = Path(gitdir) / "FETCH_HEAD"
            idade = (time.time() - fh.stat().st_mtime) / 3600 if fh.exists() else None
            if idade is None or idade > 12:
                quando = "nunca" if idade is None else f"ha {int(idade)}h"
                avisos.append(
                    f"ultima consulta ao remoto: {quando} -- o estado acima pode estar velho; /squad-resume faz pull"
                )
            if avisos:
                parts.append(f"AVISO MEMORIA (repo {resolved_mem}):")
                parts.extend(f"- {a}" for a in avisos)

            if os.environ.get("SQUAD_NO_BG_FETCH") != "1":
                try:
                    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
                    kw: dict = dict(
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env=env,
                    )
                    if os.name == "nt":
                        kw["creationflags"] = 0x00000008 | 0x00000200
                    else:
                        kw["start_new_session"] = True
                    subprocess.Popen(["git", "-C", resolved_mem, "fetch", "-q"], **kw)
                except Exception:
                    pass

    # ARCHITECTURE.md (head)
    arch = project_dir / "ARCHITECTURE.md"
    if arch.is_file():
        content = arch.read_text(encoding="utf-8", errors="replace").splitlines()[:50]
        parts.append("\n--- project/ARCHITECTURE.md (head) ---")
        parts.extend(content)

    # TASK_BOARD.md (Doing/Review/Blocked)
    tb = project_dir / "TASK_BOARD.md"
    if tb.is_file():
        lines = tb.read_text(encoding="utf-8", errors="replace").splitlines()
        flag = False
        section_lines: list[str] = []
        for line in lines:
            if line.startswith("## ") and any(s in line for s in ("Doing", "Review", "Blocked")):
                flag = True
                section_lines.append(line)
            elif line.startswith("## "):
                flag = False
            elif flag:
                section_lines.append(line)
        if section_lines:
            parts.append("\n--- project/TASK_BOARD.md (Doing/Review/Blocked) ---")
            parts.extend(section_lines[:50])

    # DECISIONS_LOG.md (last 10 table rows)
    dl = project_dir / "DECISIONS_LOG.md"
    if dl.is_file():
        lines = [
            l for l in dl.read_text(encoding="utf-8", errors="replace").splitlines()
            if l.startswith("|")
        ]
        if lines:
            parts.append("\n--- project/DECISIONS_LOG.md (recent) ---")
            parts.extend(lines[-10:])

    # Project-specific ADRs
    project_adr = project_dir / "ADR"
    if project_adr.is_dir():
        adrs = sorted(p.name for p in project_adr.glob("*.md"))
        if adrs:
            parts.append("\n--- project/ADR/ (project-specific) ---")
            parts.extend(adrs)

    # Template ADRs (squad defaults)
    if template_adr_dir.is_dir():
        adrs = sorted(p.name for p in template_adr_dir.glob("*.md") if "template" not in p.name)
        if adrs:
            parts.append("\n--- template/ADR/ (squad defaults) ---")
            parts.extend(adrs)

    context = "\n".join(parts)
    output = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": context,
                }
            }
        ]
    }
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        print("{}")
        sys.exit(0)
