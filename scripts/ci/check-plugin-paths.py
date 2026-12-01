#!/usr/bin/env python3
"""Valida que referências ${PLUGIN_ROOT}/... nos arquivos do plugin apontam para alvos existentes
e garante que não sobraram referências ${CLAUDE_PLUGIN_ROOT} acidentais."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "data-squad"

REF = re.compile(r"\$\{PLUGIN_ROOT\}/([A-Za-z0-9_\-./]+)")
CLAUDE_REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}")
PLACEHOLDER = re.compile(r"\{|\*|/xxx|/NNN|\.\.\.")

errors: list[str] = []
checked = 0

for f in sorted(PLUGIN.rglob("*")):
    if f.suffix not in (".md", ".py", ".sh", ".json", ".example", ".template") or not f.is_file():
        continue
    rel = f.relative_to(ROOT)
    text = f.read_text(encoding="utf-8", errors="replace")

    # squad-migrate.py normaliza ${CLAUDE_PLUGIN_ROOT} intencionalmente
    if f.name != "squad-migrate.py" and CLAUDE_REF.search(text):
        errors.append(f"{rel}: referência residual a ${{CLAUDE_PLUGIN_ROOT}}")

    for m in REF.finditer(text):
        path = m.group(1).rstrip(".")
        if PLACEHOLDER.search(path):
            continue
        checked += 1
        target = PLUGIN / path
        if path.endswith("/"):
            if not target.is_dir():
                errors.append(f"{rel}: diretório inexistente -> {path}")
        elif not target.exists():
            errors.append(f"{rel}: alvo inexistente -> {path}")

if errors:
    seen, uniq = set(), []
    for e in errors:
        if e not in seen:
            seen.add(e)
            uniq.append(e)
    print(f"FALHOU — {len(uniq)} erro(s):")
    for e in uniq:
        print(f"  - {e}")
    sys.exit(1)

print(f"OK — {checked} referências ${{PLUGIN_ROOT}} verificadas")
