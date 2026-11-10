"""Geração e leitura do arquivo de remessa (header + detalhes + trailer)."""
from __future__ import annotations

import argparse
import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from .layout import Layout, ler_linha, montar_linha
from .validacao import validar_pagamento


def gerar_remessa(pagamentos: list[dict], layout: Layout, empresa: dict, data_geracao: date | None = None,
                  validar: bool = True) -> list[str]:
    data_geracao = data_geracao or date.today()
    if validar:
        problemas = {i: e for i, p in enumerate(pagamentos, start=1) if (e := validar_pagamento(p))}
        if problemas:
            msg = "\n".join(f"  linha {i}: {'; '.join(e)}" for i, e in problemas.items())
            raise ValueError(f"Pagamentos com erro (nada foi gerado):\n{msg}")
    n = layout.tamanho_linha
    seq = 1
    linhas = [montar_linha(layout.registros["header"], {**empresa, "data_geracao": data_geracao, "seq_registro": seq}, n)]
    total = Decimal("0")
    for p in pagamentos:
        seq += 1
        total += Decimal(str(p["valor"]).replace(",", "."))
        linhas.append(montar_linha(layout.registros["detalhe"], {**p, "seq_registro": seq}, n))
    seq += 1
    linhas.append(montar_linha(layout.registros["trailer"],
                               {"qtd_detalhes": len(pagamentos), "valor_total": total, "seq_registro": seq}, n))
    return linhas


def ler_remessa(linhas: list[str], layout: Layout) -> dict:
    tipos = {"0": "header", "1": "detalhe", "9": "trailer"}
    out = {"header": None, "detalhes": [], "trailer": None}
    for l in linhas:
        reg = tipos[l[0]]
        dados = ler_linha(layout.registros[reg], l)
        if reg == "detalhe":
            out["detalhes"].append(dados)
        else:
            out[reg] = dados
    return out


def conferir_remessa(linhas: list[str], layout: Layout) -> list[str]:
    """Checagens de integridade do arquivo pronto (as mesmas que o banco faria)."""
    erros = []
    for i, l in enumerate(linhas, start=1):
        if len(l) != layout.tamanho_linha:
            erros.append(f"linha {i}: {len(l)} posições")
        if int(l[194:200]) != i:
            erros.append(f"linha {i}: sequencial {l[194:200]}")
    r = ler_remessa(linhas, layout)
    soma = sum(d["valor"] for d in r["detalhes"])
    if r["trailer"]["valor_total"] != soma:
        erros.append(f"trailer: total {r['trailer']['valor_total']} ≠ soma {soma}")
    if int(r["trailer"]["qtd_detalhes"]) != len(r["detalhes"]):
        erros.append("trailer: quantidade de detalhes divergente")
    return erros


def _ler_csv(caminho: Path) -> list[dict]:
    with caminho.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    for r in rows:
        r["data_pagamento"] = datetime.strptime(r["data_pagamento"], "%d/%m/%Y").date()
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="arquivo_bancario", description="Gera remessa de pagamentos em largura fixa.")
    ap.add_argument("entrada", type=Path, help="CSV (;) com os pagamentos")
    ap.add_argument("--layout", type=Path, default=Path("layouts/alfa200_v1.json"))
    ap.add_argument("--convenio", default="1234567")
    ap.add_argument("--empresa", default="COOPERATIVA DE CREDITO ALFA LTDA")
    ap.add_argument("--sequencial", type=int, default=1)
    ap.add_argument("--saida", type=Path, default=None)
    a = ap.parse_args(argv)
    lay = Layout.carregar(a.layout)
    linhas = gerar_remessa(_ler_csv(a.entrada), lay, {"codigo_convenio": a.convenio, "nome_empresa": a.empresa,
                                                      "sequencial_arquivo": a.sequencial})
    erros = conferir_remessa(linhas, lay)
    if erros:
        print("\n".join(erros)); return 1
    saida = a.saida or Path("saida") / f"REMESSA_{date.today():%Y%m%d}_{a.sequencial:03d}.txt"
    saida.parent.mkdir(parents=True, exist_ok=True)
    # CRLF e ASCII: padrão esperado pela maioria dos sistemas bancários
    saida.write_bytes(("\r\n".join(linhas) + "\r\n").encode("ascii"))
    print(f"{len(linhas) - 2} pagamentos | arquivo conferido sem erros -> {saida}")
    return 0
