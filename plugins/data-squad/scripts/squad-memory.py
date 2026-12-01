#!/usr/bin/env python3
"""squad-memory — memória da squad FORA do repositório do projeto.

Compatível 1:1 com o plugin data-squad do Claude Code e do Antigravity:
ambos compartilham o mesmo repositório privado de memória (`~/.claude/squad/config.json`)
e o mesmo link local `.claude/squad/project` em cada projeto.

A memória de cada projeto vive num repo próprio do usuário (ex.: squad-memory,
privado no GitHub), uma pasta por projeto:

    <memory-root>/projetos/<nome>/   (TASK_BOARD, DECISIONS_LOG, agent-memory, ...)

No projeto fica só um LINK local `.claude/squad/project` -> pasta acima
(junction no Windows, symlink no resto), listado em `.git/info/exclude` —
nada da squad entra no git do projeto, nem o .gitignore muda.

Subcomandos:
  init-root --path P        cria/registra o repo de memória (git init se preciso)
  root                      imprime o memory-root configurado (exit 2 se não há)
  list                      lista as pastas de projeto existentes
  status  [--project DIR]   estado do link no projeto
  link    --name N [--project DIR] [--create]
                            liga o projeto à pasta N (--create cria pasta nova)
  migrate --name N [--project DIR] [--apply]
                            move memória versionada no projeto para o repo de
                            memória e troca por link (dry-run sem --apply)
  sync    [--message M] [--push]
                            commit (e push) das mudanças no repo de memória

Resolução do memory-root: env SQUAD_MEMORY_ROOT > ~/.claude/squad/config.json.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

LINK_REL = Path(".claude") / "squad" / "project"
EXCLUDE_LINE = "/.claude/squad/"
MARKER = ".squad-external"
CONFIG = Path.home() / ".claude" / "squad" / "config.json"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def die(msg, code=1):
    print(f"[squad-memory] ERRO: {msg}", file=sys.stderr)
    sys.exit(code)


def info(msg):
    print(f"[squad-memory] {msg}")


def git(*args, cwd=None, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        die(f"git {' '.join(args)} falhou: {r.stderr.strip()}")
    return r.stdout.strip()


# --- memory root ----------------------------------------------------------

def memory_root(required=True):
    env = os.environ.get("SQUAD_MEMORY_ROOT")
    if env:
        return Path(env).expanduser()
    if CONFIG.is_file():
        try:
            val = json.loads(CONFIG.read_text(encoding="utf-8")).get("memory_root")
        except (OSError, ValueError):
            val = None
        if val:
            return Path(val).expanduser()
    if required:
        die("memory-root não configurado. Rode: squad-memory.py init-root --path <pasta>", 2)
    return None


def projects_dir(root):
    return root / "projetos"


# --- link (junction/symlink) ---------------------------------------------

def is_link(p):
    if os.path.islink(p):
        return True
    isj = getattr(os.path, "isjunction", None)
    return bool(isj and isj(p))


def make_link(link, target):
    link.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        # junction: não exige admin nem Developer Mode
        # saída do cmd vem na codepage OEM (cp850 etc.), não UTF-8
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                           capture_output=True, encoding="oem", errors="replace")
        if r.returncode != 0:
            die(f"mklink /J falhou: {(r.stdout + r.stderr).strip()}")
    else:
        os.symlink(str(target), str(link), target_is_directory=True)


def link_target(link):
    try:
        return Path(os.path.realpath(link))
    except OSError:
        return None


# --- git do projeto -------------------------------------------------------

def project_root(path):
    top = git("rev-parse", "--show-toplevel", cwd=path, check=False)
    if not top:
        die(f"{path} não é um repositório git")
    return Path(top)


def ensure_excluded(proj):
    common = git("rev-parse", "--git-common-dir", cwd=proj)
    common = Path(common) if Path(common).is_absolute() else proj / common
    exclude = common / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    lines = exclude.read_text(encoding="utf-8").splitlines() if exclude.exists() else []
    if EXCLUDE_LINE in lines:
        return exclude, False
    with exclude.open("a", encoding="utf-8") as f:
        if lines and lines[-1] != "":
            f.write("\n")
        f.write("# squad (memoria externa, local)\n" + EXCLUDE_LINE + "\n")
    return exclude, True


def tracked_squad_files(proj):
    out = git("ls-files", "--", str(LINK_REL).replace("\\", "/"), cwd=proj, check=False)
    return [l for l in out.splitlines() if l]


def write_marker(folder, name):
    (folder / MARKER).write_text(
        f"projeto: {name}\nlink criado: {date.today().isoformat()}\n", encoding="utf-8")


def check_name(name):
    if not NAME_RE.match(name):
        die(f"nome inválido '{name}': use minúsculas, números, '.', '_' ou '-'")


# --- subcomandos ----------------------------------------------------------

def cmd_init_root(a):
    root = Path(a.path).expanduser().resolve()
    projects_dir(root).mkdir(parents=True, exist_ok=True)
    readme = root / "README.md"
    if not readme.exists():
        readme.write_text(
            "# squad-memory\n\n"
            "Memória privada da squad (compartilhada entre Claude Code e Antigravity), "
            "uma pasta por projeto em `projetos/`.\n"
            "Ligada aos projetos por link local (`.claude/squad/project`), "
            "nunca versionada no repo do projeto.\n", encoding="utf-8")
    keep = projects_dir(root) / ".gitkeep"
    if not any(projects_dir(root).iterdir()):
        keep.touch()
    if not (root / ".git").exists():
        git("init", "-q", cwd=root)
        info(f"git init em {root}")
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    cfg = {}
    if CONFIG.is_file():
        try:
            cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        except ValueError:
            cfg = {}
    cfg["memory_root"] = str(root)
    CONFIG.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    info(f"memory-root = {root} (gravado em {CONFIG})")


def cmd_root(a):
    print(memory_root())


def cmd_list(a):
    pd = projects_dir(memory_root())
    names = sorted(p.name for p in pd.iterdir() if p.is_dir()) if pd.is_dir() else []
    if not names:
        info("nenhuma pasta de projeto ainda")
    for n in names:
        print(n)


def cmd_status(a):
    proj = project_root(a.project)
    link = proj / LINK_REL
    root = memory_root(required=False)
    print(f"projeto:     {proj}")
    print(f"memory-root: {root or '(não configurado)'}")
    if is_link(link):
        tgt = link_target(link)
        ok = tgt is not None and tgt.is_dir()
        print(f"link:        {link} -> {tgt} {'[OK]' if ok else '[!] alvo inexistente'}")
    elif link.is_dir():
        n = len(tracked_squad_files(proj))
        print(f"link:        [!] memória DENTRO do repo ({n} arquivo(s) versionado(s)) — usar migrate")
    else:
        print("link:        (ausente) — usar link")


def cmd_link(a):
    check_name(a.name)
    proj = project_root(a.project)
    root = memory_root()
    folder = projects_dir(root) / a.name
    link = proj / LINK_REL

    if is_link(link):
        cur = link_target(link)
        if cur and cur.resolve() == folder.resolve():
            info(f"já ligado: {link} -> {folder}")
            ensure_excluded(proj)
            return
        die(f"{link} já é link para {cur}. Remova o link antes de religar.")
    if link.exists():
        die(f"{link} é uma pasta real (memória dentro do repo). Use: migrate --name {a.name}")

    if folder.exists():
        if a.create:
            die(f"pasta '{a.name}' já existe no memory-root — rode sem --create para reutilizar")
    else:
        if not a.create:
            die(f"pasta '{a.name}' não existe. Use --create para criar, ou 'list' para ver as existentes")
        folder.mkdir(parents=True)
        info(f"pasta criada: {folder}")

    make_link(link, folder)
    if not (folder / MARKER).exists():
        write_marker(folder, a.name)
    exclude, added = ensure_excluded(proj)
    info(f"link: {link} -> {folder}")
    info(f"exclude local {'atualizado' if added else 'já cobria'}: {exclude}")


def cmd_migrate(a):
    check_name(a.name)
    proj = project_root(a.project)
    root = memory_root()
    folder = projects_dir(root) / a.name
    link = proj / LINK_REL

    if is_link(link):
        die(f"{link} já é link — nada a migrar")
    if not link.is_dir():
        die(f"{link} não existe — nada a migrar (use link --create)")
    if folder.exists():
        die(f"destino {folder} já existe — escolha outro nome ou remova a pasta")
    tracked = tracked_squad_files(proj)

    print("Plano de migração:")
    print(f"  1. copiar {link} -> {folder}")
    print(f"  2. git rm -r --cached {len(tracked)} arquivo(s) de {LINK_REL.as_posix()} (fica STAGED, sem commit)")
    print(f"  3. apagar a pasta local e criar link -> {folder}")
    print(f"  4. acrescentar '{EXCLUDE_LINE}' ao .git/info/exclude")
    print("  Obs.: o HISTÓRICO do git do projeto continua com a memória antiga;")
    print("        limpar exige reescrever histórico (decisão separada).")
    if not a.apply:
        print("\nDry-run. Rode com --apply para executar.")
        return

    shutil.copytree(link, folder)
    src = sorted(p.relative_to(link) for p in link.rglob("*") if p.is_file())
    dst = sorted(p.relative_to(folder) for p in folder.rglob("*") if p.is_file())
    if src != dst:
        die(f"cópia incompleta ({len(dst)}/{len(src)} arquivos) — nada foi apagado; revise {folder}")
    if tracked:
        git("rm", "-r", "-q", "--cached", "--", LINK_REL.as_posix(), cwd=proj)
    shutil.rmtree(link)
    make_link(link, folder)
    write_marker(folder, a.name)
    exclude, _ = ensure_excluded(proj)
    info(f"migrado: {len(src)} arquivo(s) em {folder}")
    info(f"link: {link} -> {folder}; exclude: {exclude}")
    if tracked:
        info("pendente no PROJETO: commitar a remoção staged (git status para conferir)")
    info("pendente no MEMORY-ROOT: squad-memory.py sync --message 'migra <projeto>'")


def cmd_sync(a):
    root = memory_root()
    if not git("status", "--porcelain", cwd=root):
        info("memória sem mudanças")
    else:
        git("add", "-A", cwd=root)
        git("commit", "-q", "-m", a.message, cwd=root)
        info(f"commit no memory-root: {a.message}")
    if a.push:
        if not git("remote", cwd=root, check=False):
            info("sem remote configurado — push pulado")
            return
        r = subprocess.run(["git", "push", "-q"], cwd=root, capture_output=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            die(f"push falhou: {r.stderr.strip()}")
        info("push OK")


def main():
    p = argparse.ArgumentParser(description="Memória da squad fora do repo do projeto")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init-root"); s.add_argument("--path", required=True); s.set_defaults(fn=cmd_init_root)
    s = sub.add_parser("root"); s.set_defaults(fn=cmd_root)
    s = sub.add_parser("list"); s.set_defaults(fn=cmd_list)
    s = sub.add_parser("status"); s.add_argument("--project", default="."); s.set_defaults(fn=cmd_status)
    s = sub.add_parser("link")
    s.add_argument("--name", required=True); s.add_argument("--project", default=".")
    s.add_argument("--create", action="store_true"); s.set_defaults(fn=cmd_link)
    s = sub.add_parser("migrate")
    s.add_argument("--name", required=True); s.add_argument("--project", default=".")
    s.add_argument("--apply", action="store_true"); s.set_defaults(fn=cmd_migrate)
    s = sub.add_parser("sync")
    s.add_argument("--message", default=f"memoria: sessao {date.today().isoformat()}")
    s.add_argument("--push", action="store_true"); s.set_defaults(fn=cmd_sync)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
