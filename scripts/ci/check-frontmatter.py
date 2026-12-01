#!/usr/bin/env python3
"""Valida o YAML frontmatter de todas as skills e subagents do plugin Antigravity."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "data-squad"
SKILLS = PLUGIN / "skills"
AGENTS = PLUGIN / "agents"


def parse_frontmatter(text: str) -> dict | None:
    m = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        return None
    block = m.group(1)
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(block)
        return data if isinstance(data, dict) else None
    except ImportError:
        # Fallback minimalista sem PyYAML: valida campos top-level simples
        data: dict = {}
        current_key = None
        for line in block.splitlines():
            km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
            if km:
                k, v = km.group(1), km.group(2).strip()
                current_key = k
                if v in (">-", "|", ">", "|-"):
                    data[k] = ""
                else:
                    data[k] = v.strip('"').strip("'")
            elif current_key and line.startswith((" ", "\t")):
                data[current_key] = (str(data[current_key]) + " " + line.strip()).strip()
        return data


def main() -> int:
    errors: list[str] = []

    skills = sorted(SKILLS.glob("*/SKILL.md"))
    if not skills:
        errors.append(f"nenhuma skill encontrada em {SKILLS}")
    for f in skills:
        rel = f.relative_to(ROOT)
        data = parse_frontmatter(f.read_text(encoding="utf-8"))
        if not data:
            errors.append(f"{rel}: frontmatter ausente ou inválido")
            continue
        for field in ("name", "description"):
            if not data.get(field) or not isinstance(data[field], str):
                errors.append(f"{rel}: campo obrigatório '{field}' ausente/vazio")
        if data.get("name") and data["name"] != f.parent.name:
            errors.append(f"{rel}: name '{data['name']}' != diretório '{f.parent.name}'")

    agents = sorted(AGENTS.glob("*.md"))
    if not agents:
        errors.append(f"nenhum agente encontrado em {AGENTS}")
    valid_models = {"inherit", "flash_lite", "flash", "pro"}
    for f in agents:
        rel = f.relative_to(ROOT)
        data = parse_frontmatter(f.read_text(encoding="utf-8"))
        if not data:
            errors.append(f"{rel}: frontmatter ausente ou inválido")
            continue
        for field in ("name", "description", "model"):
            if not data.get(field):
                errors.append(f"{rel}: campo obrigatório '{field}' ausente/vazio")
        if data.get("name") and data["name"] != f.stem:
            errors.append(f"{rel}: name '{data['name']}' != arquivo '{f.stem}'")
        if data.get("model") and str(data["model"]) not in valid_models:
            errors.append(f"{rel}: model '{data['model']}' fora de {sorted(valid_models)}")

    if errors:
        print(f"FALHOU — {len(errors)} erro(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(f"OK — {len(skills)} skills e {len(agents)} agents com frontmatter válido")
    return 0


if __name__ == "__main__":
    sys.exit(main())
