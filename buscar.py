"""Roda as buscas de casos.json no buscador novo e no antigo, e grava o placar na pasta da rodada
(saida/AAAA-MM-DD/resultados.json; RODADA=AAAA-MM-DD escolhe outra).

Novo:   GET https://xvia-api-gateway.dev.pgd.ms.gov.br/v1/services/search?q=...&limit=10
        (mesma rota que o portal novo usa em /servicos?q=; sem token).
Antigo: os 10 primeiros títulos lidos da tela de www.ms.gov.br por gravar.mjs (saida/gravacoes.json).
        Sem gravação boa, simula a regra do código do EDS (k0802-admin/gerenciamento/filters/
        service_search_filter.py) sobre a planilha de cartas.

Uso: python buscar.py
"""
import csv
import json
import os
import sys
import unicodedata
from datetime import date
from pathlib import Path

import requests

AQUI = Path(__file__).parent
GATEWAY = "https://xvia-api-gateway.dev.pgd.ms.gov.br/v1/services/search"
PLANILHA = Path(r"D:\SETDIG\2026\Projetos\cruzamento-carta\planilha_cartas.csv")
LIMITE = 10


def normalizar(texto):
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().split())


def posicao(nomes, esperado):
    """Posição (1..n) do primeiro nome que contém algum trecho esperado; None se não achou."""
    alvos = [normalizar(e) for e in esperado]
    for i, nome in enumerate(nomes, 1):
        if any(a in normalizar(nome) for a in alvos):
            return i
    return None


def classificar(nomes, esperado):
    if not esperado:
        return "certo" if not nomes else "falso positivo"
    p = posicao(nomes, esperado)
    if p == 1:
        return "1º lugar"
    if p and p <= 3:
        return "top 3"
    if p and p <= LIMITE:
        return "até o 10º"
    return "não achou"


def buscar_novo(termo):
    try:
        r = requests.get(GATEWAY, params={"q": termo, "limit": LIMITE}, timeout=30)
        r.raise_for_status()
        d = r.json()
        return {"nomes": [x["name"] for x in d.get("results", [])],
                "total": d.get("meta", {}).get("filter_count", len(d.get("results", []))),
                "modo": d.get("mode"), "erro": None}
    except Exception as e:  # falha aparece na página, nunca vira zero silencioso
        return {"nomes": [], "total": 0, "modo": None, "erro": f"{type(e).__name__}: {e}"[:200]}


def carregar_cartas():
    with open(PLANILHA, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def buscar_antigo(termo, cartas):
    """Regra do EDS: perfil exato > icontains (com acento) > icontains sem acento; ordem alfabética.

    ponytail: a planilha não tem nome do órgão nem tema; a regra usa só a sigla. Pode trazer um pouco
    menos que o EDS real em buscas pelo nome do órgão.
    """
    baixo = normalizar(termo)
    if baixo == "cidadao":
        baixo = "cidadão"
    if baixo in ("gestao pública", "gestão publica", "gestao publica"):
        baixo = "gestão pública"

    perfil = [c for c in cartas if baixo in (c["publico_especifico"] or "").lower()]
    if perfil:
        achados = perfil
    else:
        t = termo.lower()
        achados = [c for c in cartas if any(t in (c[k] or "").lower()
                                            for k in ("titulo_servico", "nome_popular", "palavra_chave", "siglaorgao"))]
        if not achados:
            achados = [c for c in cartas if any(baixo in normalizar(c[k])
                                                for k in ("titulo_servico", "nome_popular", "palavra_chave"))]
    nomes = sorted((c["titulo_servico"] for c in achados), key=str.lower)
    return {"nomes": nomes[:LIMITE], "total": len(nomes), "modo": "simulado", "erro": None}


def antigo_real(termo, gravacoes):
    """Títulos lidos da tela do portal antigo por gravar.mjs; None se não houver gravação boa."""
    g = gravacoes.get(termo, {}).get("antigo")
    if not g or g.get("erro"):
        return None
    return {"nomes": g["titulos"], "total": len(g["titulos"]), "modo": "real", "erro": None}


def main():
    casos = json.loads((AQUI / "casos.json").read_text(encoding="utf-8"))
    cartas = carregar_cartas()
    rodada = AQUI / "saida" / os.environ.get("RODADA", f"{date.today():%Y-%m-%d}")
    rodada.mkdir(parents=True, exist_ok=True)
    arq = rodada / "gravacoes.json"
    gravacoes = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    linhas = []
    for c in casos["casos"]:
        novo = buscar_novo(c["termo"])
        antigo = antigo_real(c["termo"], gravacoes) or buscar_antigo(c["termo"], cartas)
        g = gravacoes.get(c["termo"], {})
        novo["video"] = g.get("novo", {}).get("video")
        antigo["video"] = g.get("antigo", {}).get("video")
        for lado in (novo, antigo):
            lado["resultado"] = "erro" if lado["erro"] else classificar(lado["nomes"], c["esperado"])
        linhas.append({**c, "novo": novo, "antigo": antigo})
        print(f'{c["termo"]:28} antigo ({antigo["modo"]}): {antigo["resultado"]:15} novo: {novo["resultado"]}')

    saida = rodada / "resultados.json"
    data = date.fromisoformat(rodada.name)
    saida.write_text(json.dumps({"data": f"{data:%d/%m/%Y}", "cartas_planilha": len(cartas),
                                 "casos": linhas}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("gravado:", saida)
    if any(l["novo"]["erro"] for l in linhas):
        sys.exit("atenção: houve erro no buscador novo (ver o JSON)")


if __name__ == "__main__":
    main()
