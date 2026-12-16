#!/usr/bin/env python3
"""Busca as contribuições do GitHub (GraphQL) e estatísticas do perfil (GraphQL) e grava
data/contributions.json e data/stats.json.

Só stdlib. Variáveis de ambiente:
  GITHUB_TOKEN  obrigatória (token com leitura do perfil).
  USERNAME      login a consultar (padrão: CamposCodes).

Em caso de falha da API, sai com código 1 e não toca no JSON existente.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API_URL = "https://api.github.com/graphql"
DEFAULT_LOGIN = "CamposCodes"
WINDOW_DAYS = 365
ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "contributions.json"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


STATS_PATH = ROOT / "data" / "stats.json"
TOP_LANGUAGES = 5

STATS_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


def aggregate_languages(repositories, top=TOP_LANGUAGES):
    """Função pura. Soma bytes por linguagem e devolve as `top` maiores mais "Other".

    repositories: lista de nós do GraphQL com languages.edges.
    Os percentuais são inteiros que somam exatamente 100 (maior resto), para
    que cada quadrado da grade de 100 represente 1%. Lista vazia sem código.
    """
    sizes, colors = {}, {}
    for repo in repositories:
        for edge in (repo.get("languages") or {}).get("edges") or []:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + int(edge["size"])
            colors.setdefault(name, edge["node"].get("color") or "#8b949e")
    total = sum(sizes.values())
    if not total:
        return []
    ranked = sorted(sizes.items(), key=lambda item: (-item[1], item[0]))
    groups = [(name, size, colors[name]) for name, size in ranked[:top]]
    rest = sum(size for _, size in ranked[top:])
    if rest:
        groups.append(("Other", rest, "#8b949e"))
    exact = [size * 100 / total for _, size, _ in groups]
    percents = [int(value) for value in exact]
    order = sorted(range(len(groups)), key=lambda i: -(exact[i] - percents[i]))
    for i in order[:100 - sum(percents)]:
        percents[i] += 1
    return [{"name": name, "color": color, "percent": percent}
            for (name, _, color), percent in zip(groups, percents) if percent > 0]


def build_stats(user):
    """Função pura. Converte o nó `user` do STATS_QUERY no contrato de data/stats.json."""
    collection = user["contributionsCollection"]
    repositories = user["repositories"]["nodes"]
    return {
        "commits": int(collection["totalCommitContributions"]) + int(collection["restrictedContributionsCount"]),
        "pull_requests": int(collection["totalPullRequestContributions"]),
        "issues": int(collection["totalIssueContributions"]),
        "stars": sum(int(repo["stargazerCount"]) for repo in repositories),
        "repositories": int(user["repositories"]["totalCount"]),
        "languages": aggregate_languages(repositories),
    }


class FetchError(RuntimeError):
    """Falha ao obter dados da API."""


def compute_metrics(days, today):
    """Função pura. Calcula métricas a partir dos dias do calendário.

    days: iterável de {"date": "YYYY-MM-DD", "count": int}, em qualquer ordem.
    today: datetime.date de referência. Dias após `today` são ignorados.
    Retorna days (últimos 365, crescente), months (crescente), streak_current,
    streak_longest, active_days e busiest. Se hoje tem 0 contribuições, a
    sequência atual conta a partir de ontem. busiest.date é None quando não
    há nenhuma contribuição.
    """
    entries = sorted(
        (
            {"date": d["date"], "count": int(d["count"])}
            for d in days
            if date.fromisoformat(d["date"]) <= today
        ),
        key=lambda d: d["date"],
    )[-WINDOW_DAYS:]

    counts = {d["date"]: d["count"] for d in entries}

    # Sequência atual: anda para trás a partir de hoje (ou de ontem, se hoje é 0).
    cursor = today if counts.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    streak_current = 0
    while counts.get(cursor.isoformat(), 0) > 0:
        streak_current += 1
        cursor -= timedelta(days=1)

    # Maior sequência: dias consecutivos com contribuição.
    streak_longest = 0
    run = 0
    prev = None
    for d in entries:
        current = date.fromisoformat(d["date"])
        if d["count"] > 0:
            if run > 0 and prev is not None and current - prev == timedelta(days=1):
                run += 1
            else:
                run = 1
            streak_longest = max(streak_longest, run)
        else:
            run = 0
        prev = current

    active_days = sum(1 for d in entries if d["count"] > 0)

    by_month = {}
    for d in entries:
        key = d["date"][:7]
        by_month[key] = by_month.get(key, 0) + d["count"]
    months = [{"month": m, "count": by_month[m]} for m in sorted(by_month)]

    if entries:
        top = max(entries, key=lambda d: d["count"])  # empate: o primeiro dia
    else:
        top = None
    if top and top["count"] > 0:
        busiest = {"date": top["date"], "count": top["count"]}
    else:
        busiest = {"date": None, "count": 0}

    return {
        "days": entries,
        "months": months,
        "streak_current": streak_current,
        "streak_longest": streak_longest,
        "active_days": active_days,
        "busiest": busiest,
    }


def build_payload(total, restricted, days, today, generated_at):
    """Monta o documento no contrato de data/contributions.json."""
    metrics = compute_metrics(days, today)
    return {
        "generated_at": generated_at,
        "total": total,
        "restricted": restricted,
        "days": metrics["days"],
        "months": metrics["months"],
        "streak_current": metrics["streak_current"],
        "streak_longest": metrics["streak_longest"],
        "active_days": metrics["active_days"],
        "busiest": metrics["busiest"],
    }


def post_graphql(query, login, token):
    """Executa uma consulta GraphQL e devolve o nó `user`, ou levanta FetchError."""
    body = json.dumps({"query": query, "variables": {"login": login}}).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-cards-fetch",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        raise FetchError(f"API respondeu HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"falha de rede: {exc.reason}") from exc

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise FetchError("resposta da API não é JSON") from exc

    if payload.get("errors"):
        messages = "; ".join(str(e.get("message", "")) for e in payload["errors"])
        raise FetchError(f"GraphQL retornou erro: {messages}")

    try:
        user = payload["data"]["user"]
    except (KeyError, TypeError) as exc:
        raise FetchError("resposta da API fora do formato esperado") from exc
    if user is None:
        raise FetchError(f"usuário '{login}' não encontrado")
    return user


def fetch_collection(login, token):
    """Consulta o calendário. Devolve (total, restricted, dias) ou levanta FetchError."""
    user = post_graphql(QUERY, login, token)
    try:
        collection = user["contributionsCollection"]
        calendar = collection["contributionCalendar"]
        total = int(calendar["totalContributions"])
        restricted = int(collection["restrictedContributionsCount"])
        days = [
            {"date": day["date"], "count": int(day["contributionCount"])}
            for week in calendar["weeks"]
            for day in week["contributionDays"]
        ]
    except (KeyError, TypeError, ValueError) as exc:
        raise FetchError("resposta da API fora do formato esperado") from exc

    return total, restricted, days


def write_atomic(path, payload):
    """Grava o JSON via arquivo temporário, para nunca deixar um arquivo pela metade."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def main():
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        print("erro: GITHUB_TOKEN não definido", file=sys.stderr)
        return 1
    login = os.environ.get("USERNAME", "").strip() or DEFAULT_LOGIN

    now = datetime.now(timezone.utc)
    try:
        total, restricted, days = fetch_collection(login, token)
        stats = build_stats(post_graphql(STATS_QUERY, login, token))
    except (KeyError, TypeError, ValueError) as exc:
        print(f"erro: estatísticas fora do formato esperado ({exc}). Nada foi alterado.", file=sys.stderr)
        return 1
    except FetchError as exc:
        print(f"erro: {exc}. data/contributions.json não foi alterado.", file=sys.stderr)
        return 1

    payload = build_payload(total, restricted, days, now.date(), now.isoformat(timespec="seconds"))
    write_atomic(OUT_PATH, payload)
    write_atomic(STATS_PATH, stats)
    print(
        f"ok: {login} total={payload['total']} restricted={payload['restricted']} "
        f"dias={len(payload['days'])} sequencia_atual={payload['streak_current']} "
        f"maior_sequencia={payload['streak_longest']} dias_ativos={payload['active_days']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
