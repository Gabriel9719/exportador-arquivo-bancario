"""Gera um CSV de pagamentos FICTÍCIOS com CPF/CNPJ de dígitos verificadores válidos (números inventados)."""
from __future__ import annotations

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from arquivo_bancario.validacao import _dv_cpf  # noqa: E402

FAVORECIDOS = ["FORNECEDOR ÁGUA LIMPA LTDA", "JOÃO DA SILVA SAURO", "PAPELARIA PONTO & VÍRGULA ME",
               "SERVIÇOS GERAIS CERRADO LTDA", "MARIA APARECIDA CONCEIÇÃO", "TECNOLOGIA NUVEM AZUL S.A.",
               "MANUTENÇÃO PREDIAL ÔMEGA EIRELI", "ANTÔNIO CARLOS DE ASSUNÇÃO"]


def cpf(rng):
    b = "".join(str(rng.randint(0, 9)) for _ in range(9))
    return b + _dv_cpf(b)


def cnpj(rng):
    b = "".join(str(rng.randint(0, 9)) for _ in range(8)) + "0001"
    for pesos in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        r = sum(int(x) * p for x, p in zip(b, pesos)) % 11
        b += "0" if r < 2 else str(11 - r)
    return b


def main(saida="data/pagamentos_exemplo.csv", seed=11):
    rng = random.Random(seed)
    rows = []
    for i, nome in enumerate(FAVORECIDOS, start=1):
        pj = "LTDA" in nome or "S.A." in nome or "ME" in nome or "EIRELI" in nome
        rows.append({
            "num_documento": f"NF{2026000 + i}",
            "cpf_cnpj": cnpj(rng) if pj else cpf(rng),
            "nome_favorecido": nome,
            "banco": rng.choice(["001", "104", "237", "341", "756"]),
            "agencia": f"{rng.randint(1, 9999):04d}",
            "conta": str(rng.randint(10000, 999999)),
            "dv_conta": str(rng.randint(0, 9)),
            "data_pagamento": f"{date(2026, 11, 16) + timedelta(days=rng.randint(0, 10)):%d/%m/%Y}",
            "valor": f"{rng.uniform(80, 25000):.2f}".replace(".", ","),
            "finalidade": "PAGAMENTO A FORNECEDOR" if pj else "REEMBOLSO DE DESPESAS",
        })
    Path(saida).parent.mkdir(parents=True, exist_ok=True)
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter=";"); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} pagamentos fictícios -> {saida}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
