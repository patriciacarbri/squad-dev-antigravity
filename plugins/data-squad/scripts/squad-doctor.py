#!/usr/bin/env python3
"""squad-doctor — diagnostica instalacao do plugin data-squad no Antigravity e a frota de projetos.

  (A) MAQUINA — verifica se o plugin `data-squad` esta instalado/habilitado no Antigravity
      (`~/.gemini/config/plugins/data-squad` ou registrado via `agy plugin list`) e alerta
      sobre customizacoes globais em `~/.gemini/config/` que podem sombrear skills/hooks.
  (B) FROTA — descobre TODOS os projetos com `.claude/squad/` sob as raizes dadas e roda
      `squad-migrate.py` em cada um.

Nao toca na configuracao do Claude Code (`~/.claude/`).
Uso:
    squad-doctor.py [--roots DIR ...] [--plugin-src DIR] [--apply] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HOME_GEMINI_CFG = Path.home() / ".gemini" / "config"
GLOBAL_PLUGIN = HOME_GEMINI_CFG / "plugins" / "data-squad"
LOCAL_PLUGIN = Path(__file__).resolve().parent.parent


def sh(*args: str, timeout: int = 180) -> tuple[int, str]:
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except Exception as e:
        return 1, f"{type(e).__name__}: {e}"


def versao_plugin(p: Path) -> str | None:
    mf = p / "plugin.json"
    if not mf.is_file():
        return None
    try:
        return json.loads(mf.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError):
        return None


def diagnostico_maquina(plugin_src: Path) -> dict:
    d: dict = {"achados": [], "acoes_seguras": [], "decisoes": []}
    d["plugin_origem"] = str(plugin_src)
    d["versao_origem"] = versao_plugin(plugin_src)
    d["versao_global"] = versao_plugin(GLOBAL_PLUGIN)

    rc, out = sh("agy", "plugin", "list")
    if rc != 0:
        d["achados"].append("`agy` CLI indisponivel ou sem suporte a `plugin list` neste ambiente")
    elif "data-squad" not in out:
        d["acoes_seguras"].append({
            "tipo": "plugin_install",
            "alvo": str(plugin_src),
            "porque": "plugin data-squad nao listado em `agy plugin list`",
        })
    else:
        d["achados"].append("plugin `data-squad` detectado em `agy plugin list`")

    # Conferir possivel sombreamento em ~/.gemini/config/skills/
    global_skills = HOME_GEMINI_CFG / "skills"
    if global_skills.is_dir():
        squad_global = sorted(p.name for p in global_skills.iterdir() if p.is_dir() and p.name.startswith("squad-"))
        if squad_global:
            d["decisoes"].append({
                "tema": "~/.gemini/config/skills/ contem skills squad-* globais",
                "acao": f"podem sombrear as skills do plugin ({', '.join(squad_global)}). Revisar e remover copias antigas.",
            })

    global_hooks = HOME_GEMINI_CFG / "hooks.json"
    if global_hooks.is_file():
        try:
            if "squad-" in global_hooks.read_text(encoding="utf-8", errors="replace"):
                d["decisoes"].append({
                    "tema": "~/.gemini/config/hooks.json menciona hooks squad-*",
                    "acao": "os hooks do plugin sao carregados automaticamente pelo `hooks.json` do plugin; evitar duplicacao.",
                })
        except OSError:
            pass

    return d


def aplicar_maquina(plano: dict) -> list[str]:
    feito: list[str] = []
    for a in plano["acoes_seguras"]:
        if a["tipo"] == "plugin_install":
            rc, out = sh("agy", "plugin", "install", a["alvo"])
            feito.append(f"[{'OK' if rc == 0 else 'FALHOU'}] agy plugin install {a['alvo']} — {out[:120]}")
    return feito


def descobrir_projetos(roots: list[Path], profundidade: int = 3) -> list[Path]:
    achados: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        base_depth = len(root.parts)
        for dirpath, dirnames, _ in os.walk(root):
            p = Path(dirpath)
            if len(p.parts) - base_depth > profundidade:
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames
                           if d not in {"node_modules", ".git", "worktrees", "archive", "cache"}]
            if (p / ".claude/squad").is_dir():
                achados.add(p)
                dirnames[:] = []
    return sorted(achados)


def diagnosticar_projeto(migrate: Path, plugin_src: Path, proj: Path, apply_: bool) -> dict:
    args = [sys.executable, str(migrate), "--project", str(proj), "--plugin-root", str(plugin_src), "--json"]
    if apply_:
        args.append("--apply")
    rc, out = sh(*args, timeout=300)
    try:
        return json.loads(out[out.index("{"):out.rindex("}") + 1])
    except Exception:
        return {"projeto": str(proj), "estado": "ERRO", "erro": out[:200],
                "achados": 0, "acoes_seguras": 0, "decisoes": 0,
                "versao_registrada": None, "versao_instalada": None}


def imprimir(maquina: dict, projetos: list[dict], feito_maquina: list[str] | None) -> None:
    print("=== squad-doctor (Antigravity) — MAQUINA ===")
    print(f"plugin origem: {maquina['plugin_origem']} (v{maquina.get('versao_origem') or '-'})"
          f" | global: v{maquina.get('versao_global') or '-'}")

    for sec, titulo in (("achados", "Achados"), ("acoes_seguras", "Acoes SEGURAS"), ("decisoes", "DECISOES")):
        itens = maquina[sec]
        if itens:
            print(f"\n{titulo}:")
            for item in itens:
                if isinstance(item, str):
                    print(f"  - {item}")
                elif "tipo" in item:
                    print(f"  - [{item['tipo']}] {item['alvo']} — {item['porque']}")
                else:
                    print(f"  - {item['tema']} -> {item['acao']}")

    if feito_maquina:
        print("\nAplicado (maquina):")
        for f in feito_maquina:
            print(f"  {f}")

    print(f"\n=== squad-doctor — FROTA ({len(projetos)} projeto(s) com squad) ===")
    if projetos:
        largura = max(len(Path(p["projeto"]).name) for p in projetos)
        print(f"  {'projeto'.ljust(largura)}  {'registrada':>10}  {'estado':<14}  pendencias")
        for p in projetos:
            nome = Path(p["projeto"]).name.ljust(largura)
            reg = str(p.get("versao_registrada") or "-").rjust(10)
            est = str(p.get("estado") or "-")[:14].ljust(14)
            def n(campo: str) -> int:
                v = p.get(campo)
                return len(v) if isinstance(v, list) else int(v or 0)
            pend = []
            if n("acoes_seguras"):
                pend.append(f"{n('acoes_seguras')} auto")
            if n("decisoes"):
                pend.append(f"{n('decisoes')} decisao")
            if n("achados"):
                pend.append(f"{n('achados')} achado")
            print(f"  {nome}  {reg}  {est}  {', '.join(pend) or 'nada'}")
    print("\n[!] Mudancas no plugin so entram em vigor na PROXIMA sessao do Antigravity.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Diagnostica plugin data-squad (Antigravity) e frota de projetos")
    ap.add_argument("--roots", nargs="*", default=None, help="diretorios onde procurar projetos")
    ap.add_argument("--plugin-src", default=str(LOCAL_PLUGIN), help="caminho do plugin data-squad")
    ap.add_argument("--apply", action="store_true", help="executa acoes seguras")
    ap.add_argument("--json", action="store_true", dest="as_json", help="saida JSON")
    args = ap.parse_args()

    plugin_src = Path(args.plugin_src).resolve()
    maquina = diagnostico_maquina(plugin_src)
    feito = aplicar_maquina(maquina) if args.apply else None

    migrate = plugin_src / "scripts" / "squad-migrate.py"
    roots = [Path(r).expanduser() for r in args.roots] if args.roots else [
        Path.home() / d for d in ("projetos", "srv", "dev", "projects", "code")
    ]
    projetos: list[dict] = []
    if migrate.is_file():
        for proj in descobrir_projetos(roots):
            projetos.append(diagnosticar_projeto(migrate, plugin_src, proj, args.apply))

    if args.as_json:
        print(json.dumps({"maquina": maquina, "aplicado_maquina": feito, "projetos": projetos},
                         ensure_ascii=False, indent=2))
        return 0

    imprimir(maquina, projetos, feito)
    if not args.apply:
        print("\nDRY-RUN — nada foi tocado. Rode com --apply para executar as acoes seguras.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
