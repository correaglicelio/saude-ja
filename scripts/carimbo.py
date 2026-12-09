#!/usr/bin/env python3
"""Controle de frescor das coletas (só biblioteca padrão).

  python scripts/carimbo.py precisa   -> escreve rapidas=true/false e lentas=true/false no GITHUB_OUTPUT
  python scripts/carimbo.py ok cnes agua ...  -> grava a data/hora de agora para cada módulo

Arquivo: public/data/coleta.json  {"modulos": {"dengue": "2026-12-09T20:05:56+00:00", ...}}
O app lê esse arquivo para mostrar "atualizado em" e avisar quando um módulo está atrasado.
"""
import json, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ARQ = Path(__file__).resolve().parent.parent / "public" / "data" / "coleta.json"
RAPIDAS = ["dengue", "srag"]
LENTAS = ["cnes", "agua", "remedios", "sangue", "transparencia", "vacinas"]
BRT = timezone(timedelta(hours=-4))  # Mato Grosso


def ler() -> dict:
    try:
        return json.loads(ARQ.read_text(encoding="utf-8"))
    except Exception:
        return {"modulos": {}}


def idade_h(d: dict, ids: list[str]) -> float:
    """horas desde a coleta mais antiga do grupo (infinito se faltar algum)"""
    agora = datetime.now(timezone.utc)
    pior = 0.0
    for i in ids:
        t = d["modulos"].get(i)
        if not t:
            return float("inf")
        pior = max(pior, (agora - datetime.fromisoformat(t)).total_seconds() / 3600)
    return pior


def saida(chave: str, valor: bool) -> None:
    linha = f"{chave}={'true' if valor else 'false'}"
    print(linha)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(linha + "\n")


def main() -> int:
    if len(sys.argv) < 2:
        return 2
    d = ler()
    if sys.argv[1] == "precisa":
        manual = os.environ.get("EVENTO") != "schedule"      # botão "Run workflow": roda tudo
        segunda = datetime.now(BRT).weekday() == 0
        saida("rapidas", manual or idade_h(d, RAPIDAS) > 5)  # até 3 vezes por dia
        # lentas: segunda-feira (se ainda não rodou hoje) ou, de reserva, se passou de 8 dias
        saida("lentas", manual or (segunda and idade_h(d, LENTAS) > 20) or idade_h(d, LENTAS) > 8 * 24)
        return 0
    if sys.argv[1] == "ok":
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for i in sys.argv[2:]:
            d["modulos"][i] = agora
        ARQ.parent.mkdir(parents=True, exist_ok=True)
        ARQ.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
