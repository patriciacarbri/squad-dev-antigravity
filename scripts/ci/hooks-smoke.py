#!/usr/bin/env python3
"""Smoke tests cross-platform (Windows/macOS/Linux) dos hooks do plugin data-squad (Antigravity)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "data-squad"
LOAD_MEMORY = PLUGIN / "hooks" / "load_memory.py"
PRE_COMMAND = PLUGIN / "hooks" / "pre_command.py"


def run_hook(script: Path, payload: dict, extra_env: dict | None = None) -> dict:
    env = dict(os.environ, PLUGIN_ROOT=str(PLUGIN), SQUAD_NO_BG_FETCH="1")
    if extra_env:
        env.update(extra_env)
    r = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(payload),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        cwd=str(PLUGIN),
    )
    assert r.returncode == 0, f"{script.name} falhou (rc={r.returncode}): {r.stderr}"
    return json.loads(r.stdout)


def make_fixture(base: Path) -> Path:
    proj = base / ".claude" / "squad" / "project"
    (proj / "ADR").mkdir(parents=True)
    (proj / "ARCHITECTURE.md").write_text("# Arquitetura\n\n> Última atualização: 2026-12-01\n", encoding="utf-8")
    (proj / "TASK_BOARD.md").write_text("## Doing\n- [T1] Exemplo\n\n## Done\n- [T0] Init\n", encoding="utf-8")
    (proj / "DECISIONS_LOG.md").write_text("| Data | Decisão |\n|---|---|\n| 2026-12-01 | Exemplo |\n", encoding="utf-8")
    (proj / "ADR" / "ADR-001-exemplo.md").write_text("# ADR-001\n", encoding="utf-8")
    return base


def main() -> int:
    # 1. Valida JSON de plugin.json e hooks.json
    manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "data-squad"
    hooks_cfg = json.loads((PLUGIN / "hooks.json").read_text(encoding="utf-8"))
    assert "squad-load-memory" in hooks_cfg and "squad-pre-command" in hooks_cfg
    print("[1/4] plugin.json e hooks.json válidos OK")

    # 2. load_memory.py sem squad -> {}
    with tempfile.TemporaryDirectory() as tmp:
        out = run_hook(LOAD_MEMORY, {"cwd": tmp, "workspacePaths": [tmp], "hookEventName": "SessionStart"})
        assert out == {}, f"esperado {{}}, veio: {out}"
    print("[2/4] load_memory.py sem squad -> {} OK")

    # 3. load_memory.py com squad + marcador externo
    with tempfile.TemporaryDirectory() as tmp:
        root = make_fixture(Path(tmp))
        out = run_hook(LOAD_MEMORY, {"cwd": str(root), "workspacePaths": [str(root)], "hookEventName": "SessionStart"})
        ctx = out["injectSteps"][0]["systemMessage"]["systemMessage"]
        assert "VOCE ATUA COMO TECH LEAD" in ctx
        assert "ARCHITECTURE.md (head)" in ctx
        assert "ADR-001-exemplo.md" in ctx
        assert "MEMORIA EXTERNA" not in ctx

        (root / ".claude" / "squad" / "project" / ".squad-external").write_text("projeto: x\n", encoding="utf-8")
        out_ext = run_hook(LOAD_MEMORY, {"cwd": str(root), "workspacePaths": [str(root)], "hookEventName": "SessionStart"})
        ctx_ext = out_ext["injectSteps"][0]["systemMessage"]["systemMessage"]
        assert "MEMORIA EXTERNA" in ctx_ext and "squad-memory.py" in ctx_ext
    print("[3/4] load_memory.py com fixture + memória externa OK")

    # 4. pre_command.py: comando comum -> allow sem aviso; menção a git push em echo -> allow sem aviso
    with tempfile.TemporaryDirectory() as tmp:
        root = make_fixture(Path(tmp))
        out1 = run_hook(PRE_COMMAND, {
            "cwd": str(root),
            "toolCall": {"id": "1", "name": "run_command", "args": {"CommandLine": "ls -la"}},
        })
        assert out1 == {"decision": "allow"}

        out2 = run_hook(PRE_COMMAND, {
            "cwd": str(root),
            "toolCall": {"id": "2", "name": "run_command", "args": {"CommandLine": "echo 'git push origin main'"}},
        })
        assert out2 == {"decision": "allow"}
    print("[4/4] pre_command.py early-exit e não-execução OK")

    print("hooks-smoke: TUDO OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
