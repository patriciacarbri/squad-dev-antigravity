#!/usr/bin/env python3
"""squad-metrics — métricas de saúde da squad coletadas do GitHub (cross-platform).

Uso:
    python3 squad-metrics.py [--repo owner/nome] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time

MAX_RUNS_INSPECIONADOS = 20


def gh(*args: str, tentativas: int = 3) -> str:
    ultimo = None
    for _ in range(tentativas):
        r = subprocess.run(["gh", *args], capture_output=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return r.stdout.strip()
        ultimo = (r.returncode, r.stderr.strip()[:200])
        time.sleep(1.5)
    raise RuntimeError(f"gh falhou {tentativas}x: {ultimo}")


def falha_com_trabalho_real(repo: str, run_id: int) -> bool:
    try:
        steps = gh(
            "api", f"repos/{repo}/actions/runs/{run_id}/jobs",
            "--jq", "[.jobs[].steps | length] | add // 0",
        )
        return int(steps or 0) > 0
    except Exception:
        return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Métricas de saúde da squad via GitHub CLI")
    ap.add_argument("--repo", default="", help="owner/nome (default: repo do diretório atual)")
    ap.add_argument("--limit", type=int, default=10, help="últimos N PRs mergeados (default: 10)")
    args = ap.parse_args()

    if not shutil.which("gh"):
        print("gh CLI não disponível — usar auto-relato como fallback (handoff 5d)")
        return 3

    repo = args.repo
    if not repo:
        try:
            repo = gh("repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner", tentativas=1)
        except Exception:
            print("não é repo GitHub — informe --repo")
            return 2

    prs = json.loads(
        gh(
            "pr", "list", "--repo", repo, "--state", "merged", "--limit", str(args.limit),
            "--json", "number,title,headRefName,createdAt,mergedAt",
            "--jq", "sort_by(.number)",
        ) or "[]"
    )
    if not prs:
        print("nenhum PR mergeado encontrado")
        return 0

    rows, tot_ach, tot_cic, tot_rev = [], 0, 0, 0
    infra_desc, truncados, tot_bot = 0, 0, 0

    for pr in prs:
        n = pr["number"]
        comentarios = json.loads(
            gh("api", f"repos/{repo}/pulls/{n}/comments", "--jq", "[.[] | {tipo: .user.type}]") or "[]"
        )
        reviews_todas = json.loads(
            gh("api", f"repos/{repo}/pulls/{n}/reviews", "--jq", "[.[] | {state, tipo: .user.type}]") or "[]"
        )
        inline = sum(1 for c in comentarios if c.get("tipo") != "Bot")
        reviews = [r for r in reviews_todas if r.get("tipo") != "Bot"]
        tot_bot += (len(comentarios) - inline) + (len(reviews_todas) - len(reviews))
        changes_req = sum(1 for r in reviews if r.get("state") == "CHANGES_REQUESTED")
        achados = inline + changes_req
        revisoes = len(reviews)
        branch = pr["headRefName"]
        ini, fim = pr.get("createdAt") or "", pr.get("mergedAt") or "9999"
        try:
            ids = json.loads(
                gh(
                    "api", f"repos/{repo}/actions/runs?head_branch={branch}&per_page=100",
                    "--jq", '[.workflow_runs[] | select(.conclusion=="failure") | {id, created_at}]',
                ) or "[]"
            )
            ids = [r["id"] for r in ids if ini <= r.get("created_at", "") <= fim]
            if len(ids) > MAX_RUNS_INSPECIONADOS:
                truncados += len(ids) - MAX_RUNS_INSPECIONADOS
                ids = ids[:MAX_RUNS_INSPECIONADOS]
            reais = [i for i in ids if falha_com_trabalho_real(repo, i)]
            infra_desc += len(ids) - len(reais)
            ciclos = len(reais) + 1
        except Exception:
            ciclos = 1
        rows.append((n, pr["title"][:52], achados, revisoes, ciclos))
        tot_ach += achados
        tot_cic += ciclos
        tot_rev += revisoes

    nums = {r[0] for r in rows}
    retrab = 0
    try:
        fixes = json.loads(
            gh(
                "pr", "list", "--repo", repo, "--state", "merged", "--limit", "50",
                "--search", "revert in:title", "--json", "number,body,title",
            ) or "[]"
        )
        for f in fixes:
            text = (f.get("body") or "") + (f.get("title") or "")
            if any(f"#{n}" in text for n in nums):
                retrab += 1
    except Exception:
        pass

    print(f"{'PR':>5}  {'achados':>7}  {'revisoes':>8}  {'ciclos-ci':>9}  título")
    for n, t, a, rv, c in rows:
        print(f"#{n:>4}  {a:>7}  {rv:>8}  {c:>9}  {t}")
    media = tot_cic / len(rows)
    print()
    print(f"saude: achados-review={tot_ach} revisoes={tot_rev} ciclos-ci-media={media:.1f} "
          f"retrabalho={retrab} (base: {len(rows)} PRs)")

    if tot_bot:
        print(f"[i] {tot_bot} review(s)/comentario(s) de bot fora de achados e revisoes — TS-04")
    if infra_desc:
        print(f"[i] {infra_desc} run(s) failure descartado(s): 0 steps executados "
              "(billing/runner, nao qualidade) — AM-39")
    if truncados:
        print(f"[i] {truncados} run(s) failure NAO inspecionado(s) (teto de {MAX_RUNS_INSPECIONADOS}/PR) "
              "— ciclos-ci pode estar subestimado")

    if tot_rev == 0:
        print("[!] ZERO revisoes registradas no GitHub. Se o review rodou em sessao (subagent "
              "code-reviewer), os achados NAO estao neste numero — registrar a contagem real no "
              "Session Log a mao.")
    elif tot_ach == 0:
        print("[!] ALARME: revisoes rodaram e produziram ZERO achados. Em PR nao-trivial isso e "
              "sinal de gate morto (reviewer complacente) — exigir 'Caca documentada'")
    else:
        print(f"[OK] gate de review produzindo sinal ({tot_ach} achados em {tot_rev} revisoes).")
    if media > 1.05:
        print(f"[!] ciclos-ci {media:.1f} acima da meta (1) — investigar causa real")
    if retrab:
        print(f"[!] retrabalho={retrab} (meta 0) — revert indica falha que passou por todos os gates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
