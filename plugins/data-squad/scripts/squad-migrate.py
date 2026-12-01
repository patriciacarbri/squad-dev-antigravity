#!/usr/bin/env python3
"""squad-migrate — diagnostica e migra um projeto para o plugin data-squad puro (Antigravity).

Compativel com memoria compartilhada (`.claude/squad/project/`) entre Claude Code e Antigravity.

Uso:
    squad-migrate.py [--project DIR] [--apply] [--plugin-root DIR] [--json]

    (sem --apply)  DRY-RUN: inventario + plano, nada e tocado (default)
    --apply        executa as acoes classificadas como SEGURAS
    --json         saida legivel por maquina (para a skill consumir)

Nunca toca: .claude/squad/project/ (memoria do projeto), .env, codigo do produto.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT_DEFAULT = Path(__file__).resolve().parent.parent

DUPLICADOS = [
    (".claude/skills", "skills"),
    (".claude/hooks", "hooks"),
    (".claude/agents", "agents"),
    (".claude/squad/template", "template"),
    (".agents/skills", "skills"),
]


def versao_do_plugin(plugin_root: Path) -> str | None:
    manifest = plugin_root / "plugin.json"
    if not manifest.is_file():
        return None
    try:
        return json.loads(manifest.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError):
        return None


def ler_squad_version(proj: Path) -> str | None:
    f = proj / ".claude/squad/project/SQUAD_VERSION"
    if not f.is_file():
        return None
    m = re.search(r"(\d+\.\d+\.\d+)", f.read_text(encoding="utf-8", errors="replace"))
    return m.group(1) if m else None


def arquivos(base: Path) -> list[Path]:
    return sorted(p for p in base.rglob("*") if p.is_file())


NORMALIZACOES = [
    (re.compile(r"\.claude/squad/template/"), "${PLUGIN_ROOT}/template/"),
    (re.compile(r"\.claude/skills/"), "${PLUGIN_ROOT}/skills/"),
    (re.compile(r"\.claude/hooks/"), "${PLUGIN_ROOT}/hooks/"),
    (re.compile(r"\$\{CLAUDE_PROJECT_DIR\}/\.claude/"), "${PLUGIN_ROOT}/"),
    (re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/"), "${PLUGIN_ROOT}/"),
]

ESTRUTURAL = re.compile(r"^[|\-:\s#*>=_`+.]+$")


def _linhas(p: Path) -> set[str]:
    txt = p.read_text(encoding="utf-8", errors="replace")
    out = set()
    for l in txt.splitlines():
        l = l.strip()
        if not l or ESTRUTURAL.match(l):
            continue
        for pat, rep in NORMALIZACOES:
            l = pat.sub(rep, l)
        l = re.sub(r"\s+", " ", l)
        out.add(l)
    return out


def classificar(local_dir: Path, ref_dirs: list[tuple[str, Path]]) -> dict:
    out: dict = {"defasados": [], "exclusivos": {}, "sem_par": []}
    uniao: set[str] = set()
    tem_par: set[str] = set()
    for _v, d in ref_dirs:
        for pf in arquivos(d):
            uniao |= _linhas(pf)
            tem_par.add(str(pf.relative_to(d)))

    for f in arquivos(local_dir):
        rel = str(f.relative_to(local_dir))
        if rel not in tem_par:
            out["sem_par"].append(rel)
            continue
        sobra = _linhas(f) - uniao
        if sobra:
            out["exclusivos"][rel] = sorted(sobra)[:6]
        else:
            out["defasados"].append(rel)
    return out


def delta_changelog(plugin_root: Path, ver_de: str | None, ver_ate: str | None) -> dict:
    out: dict = {"entradas": [], "breaking": [], "lido_de": None}
    if not (ver_de and ver_ate):
        return out
    readme = plugin_root / "README.md"
    if not readme.is_file():
        return out
    out["lido_de"] = str(readme)
    chave = lambda v: [int(x) for x in v.split(".")]
    atual, corpo = None, []
    for linha in readme.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^###\s+(\d+\.\d+\.\d+)", linha)
        if m:
            if atual and chave(ver_de) < chave(atual) <= chave(ver_ate):
                out["entradas"].append({"versao": atual, "linhas": corpo})
            atual, corpo = m.group(1), []
        elif atual:
            corpo.append(linha)
    if atual and chave(ver_de) < chave(atual) <= chave(ver_ate):
        out["entradas"].append({"versao": atual, "linhas": corpo})

    marcador = re.compile(r"\[BREAKING\]", re.I)
    for e in out["entradas"]:
        for l in e["linhas"]:
            if marcador.search(l):
                out["breaking"].append({"versao": e["versao"], "item": l.strip()[:220]})
    return out


def gravar_versao(proj: Path, nova: str, entradas: list[dict]) -> str:
    f = proj / ".claude/squad/project/SQUAD_VERSION"
    t = f.read_text(encoding="utf-8")
    antiga = re.search(r"(\d+\.\d+\.\d+)", t)
    if antiga:
        t = t.replace(antiga.group(1), nova, 1)
    vs = ", ".join(e["versao"] for e in entradas) or nova
    t = t.rstrip("\n") + (
        f"\n# reconciliacao automatica (squad-migrate): {vs} incorporada(s) — "
        f"nenhum item BREAKING no delta, nada a decidir no projeto\n")
    f.write_text(t, encoding="utf-8")
    return str(f)


def git(proj: Path, *args: str) -> str:
    try:
        r = subprocess.run(["git", "-C", str(proj), *args],
                           capture_output=True, text=True, check=False)
        return r.stdout.strip()
    except Exception:
        return ""


def diagnosticar(proj: Path, plugin_root: Path) -> dict:
    d: dict = {"projeto": str(proj), "achados": [], "acoes_seguras": [], "decisoes": []}

    instalada = versao_do_plugin(plugin_root)
    registrada = ler_squad_version(proj)
    d["versao_instalada"] = instalada
    d["versao_registrada"] = registrada

    tem_memoria = (proj / ".claude/squad/project").is_dir()
    dirs_legado = [(l, p) for l, p in DUPLICADOS if (proj / l).is_dir()]

    if not tem_memoria:
        d["estado"] = "nao-adotado"
        d["achados"].append("sem .claude/squad/project/ — rodar /squad-init, nao migrar")
        return d
    d["estado"] = "hibrido-legado" if dirs_legado else "plugin-puro"
    d["versoes_comparadas"] = [instalada] if instalada else []

    for local, sub in dirs_legado:
        ldir = proj / local
        ref = plugin_root / sub
        refs = [(instalada or "current", ref)] if ref.is_dir() else []
        cls = classificar(ldir, refs)
        n_def, n_exc, n_sp = len(cls["defasados"]), len(cls["exclusivos"]), len(cls["sem_par"])
        d["achados"].append(
            f"{local}: {n_def} copia(s) DEFASADA(S), {n_exc} com linha exclusiva, {n_sp} sem par no plugin")
        if n_def and not (n_exc or n_sp):
            d["acoes_seguras"].append({"tipo": "remover_dir", "alvo": local,
                                       "porque": f"{n_def} arquivos defasados; o plugin fornece versao igual ou mais nova"})
        elif n_def:
            d["acoes_seguras"].append({"tipo": "remover_arquivos", "alvo": local,
                                       "arquivos": cls["defasados"],
                                       "porque": "defasados — o plugin contem tudo que eles tem"})
        if n_exc:
            d["decisoes"].append({"tema": f"{local}: {n_exc} arquivo(s) com conteudo que existe SO ali",
                                  "arquivos": list(cls["exclusivos"].keys()),
                                  "amostras": cls["exclusivos"],
                                  "acao": "ler as linhas exclusivas: se for patch local que o plugin ja resolve, "
                                          "descartar; se for regra que o plugin nao tem, virar lesson/backport ANTES de remover"})
        if n_sp:
            d["decisoes"].append({"tema": f"{local}: {n_sp} arquivo(s) sem par no plugin",
                                  "arquivos": cls["sem_par"],
                                  "acao": "artefato proprio do projeto — confirmar antes de remover"})

    # contratos na memoria (AM-30)
    c = proj / ".claude/squad/project/contracts"
    if c.is_dir() and any(c.iterdir()):
        d["decisoes"].append({"tema": "contratos versionados na memoria da squad (AM-30)",
                              "acao": "fonte unica e o pacote de contratos do repo; se nao existe, "
                                      "mover para o repo ou registrar excecao."})

    # gate local: instalado mas fora da cadeia de hooks?
    if (proj / ".githooks").is_dir():
        hp = git(proj, "config", "core.hooksPath")
        if not hp:
            d["acoes_seguras"].append({"tipo": "git_config", "alvo": "core.hooksPath=.githooks",
                                       "porque": ".githooks existe mas nenhum gerenciador o chama — gate ORFAO (AM-34)"})
        elif Path(hp).is_absolute():
            d["achados"].append(f"core.hooksPath e absoluto ({hp}) — em repo com worktree resolve pro "
                                "principal e o gate nao roda nas worktrees (AM-38); relativo `.githooks` e mais seguro")

    if registrada and instalada and registrada != instalada:
        delta = delta_changelog(plugin_root, registrada, instalada)
        d["delta"] = delta
        if delta["entradas"] and not delta["breaking"]:
            d["acoes_seguras"].append({
                "tipo": "gravar_versao", "alvo": f"SQUAD_VERSION -> {instalada}",
                "versao": instalada, "entradas": delta["entradas"],
                "porque": f"delta {registrada}->{instalada} ({len(delta['entradas'])} versao(oes)) "
                          "sem nenhum item BREAKING no changelog — nada a decidir no projeto"})
        elif delta["breaking"]:
            d["decisoes"].append({
                "tema": f"governanca defasada COM breaking: {registrada} -> {instalada}",
                "arquivos": [f"{b['versao']}: {b['item']}" for b in delta["breaking"]],
                "acao": "cada item BREAKING e uma acao potencial no projeto. Tratar primeiro "
                        "(/squad-resume passo 0b) e so ao final gravar a versao nova"})
        else:
            d["decisoes"].append({
                "tema": f"governanca defasada: projeto {registrada} vs instalada {instalada}",
                "acao": "changelog do delta nao encontrado no plugin instalado — reconciliar "
                        "manualmente (/squad-resume passo 0b)"})
    return d


def aplicar(proj: Path, plano: dict) -> list[str]:
    feitas = []
    for a in plano["acoes_seguras"]:
        t = a["tipo"]
        if t == "remover_dir":
            shutil.rmtree(proj / a["alvo"], ignore_errors=True)
            feitas.append(f"removido {a['alvo']}/")
        elif t == "remover_arquivos":
            base = proj / a["alvo"]
            for rel in a["arquivos"]:
                (base / rel).unlink(missing_ok=True)
            for dirp in sorted((p for p in base.rglob("*") if p.is_dir()), reverse=True):
                if not any(dirp.iterdir()):
                    dirp.rmdir()
            feitas.append(f"removidos {len(a['arquivos'])} arquivo(s) de {a['alvo']}/")
        elif t == "git_config":
            k, v = a["alvo"].split("=", 1)
            subprocess.run(["git", "-C", str(proj), "config", k, v], check=False)
            feitas.append(f"git config {k}={v}")
        elif t == "gravar_versao":
            f = gravar_versao(proj, a["versao"], a["entradas"])
            feitas.append(f"SQUAD_VERSION -> {a['versao']} ({f})")
    return feitas


def imprimir(plano: dict, aplicado: list[str] | None) -> None:
    print(f"=== squad-migrate (Antigravity) — {plano['projeto']} ===")
    print(f"estado: {plano['estado']} | registrada: {plano.get('versao_registrada')} "
          f"| instalada: {plano.get('versao_instalada')}")
    if plano["achados"]:
        print("\nAchados:")
        for a in plano["achados"]:
            print(f"  - {a}")
    if plano["acoes_seguras"]:
        print("\nAcoes SEGURAS (deterministicas):")
        for a in plano["acoes_seguras"]:
            extra = f" ({len(a['arquivos'])} arquivos)" if a.get("arquivos") else ""
            print(f"  - [{a['tipo']}] {a['alvo']}{extra}\n      porque: {a['porque']}")
    if plano["decisoes"]:
        print("\nDECISOES do usuario (nao automatizaveis):")
        for dd in plano["decisoes"]:
            print(f"  - {dd['tema']}")
            print(f"      -> {dd['acao']}")
            amostras = dd.get("amostras") or {}
            for f in (dd.get("arquivos") or [])[:8]:
                print(f"         · {f}")
                for linha in (amostras.get(f) or [])[:3]:
                    print(f"             so-no-local: {linha[:88]}")
    if aplicado is None:
        print("\nDRY-RUN — nada foi tocado. Rode com --apply para executar as acoes seguras.")
    else:
        print("\nAplicado:")
        for f in aplicado:
            print(f"  [OK] {f}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Diagnostica/migra um projeto para o plugin data-squad (Antigravity)")
    ap.add_argument("--project", default=".", help="raiz do projeto (default: cwd)")
    ap.add_argument("--plugin-root", default=str(PLUGIN_ROOT_DEFAULT), help="raiz do plugin data-squad")
    ap.add_argument("--apply", action="store_true", help="executa as acoes seguras")
    ap.add_argument("--json", action="store_true", dest="as_json", help="saida JSON")
    args = ap.parse_args()

    proj = Path(args.project).resolve()
    if not proj.is_dir():
        print(f"projeto nao encontrado: {proj}", file=sys.stderr)
        return 2

    plano = diagnosticar(proj, Path(args.plugin_root).resolve())
    aplicado = aplicar(proj, plano) if args.apply else None
    if args.as_json:
        print(json.dumps({**plano, "aplicado": aplicado}, ensure_ascii=False, indent=2))
    else:
        imprimir(plano, aplicado)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
