#!/usr/bin/env python3
"""Busca as contribuições do GitHub (GraphQL) e grava data/contributions.json.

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


def fetch_collection(login, token):
    """Consulta o GraphQL. Devolve (total, restricted, dias) ou levanta FetchError."""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode("utf-8")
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
        if user is None:
            raise FetchError(f"usuário '{login}' não encontrado")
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
    except FetchError as exc:
        print(f"erro: {exc}. data/contributions.json não foi alterado.", file=sys.stderr)
        return 1

    payload = build_payload(total, restricted, days, now.date(), now.isoformat(timespec="seconds"))
    write_atomic(OUT_PATH, payload)
    print(
        f"ok: {login} total={payload['total']} restricted={payload['restricted']} "
        f"dias={len(payload['days'])} sequencia_atual={payload['streak_current']} "
        f"maior_sequencia={payload['streak_longest']} dias_ativos={payload['active_days']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
