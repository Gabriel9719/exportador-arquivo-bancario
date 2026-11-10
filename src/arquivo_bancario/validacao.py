"""Validações de negócio antes de gerar a remessa."""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal


def _dv_cpf(base: str) -> str:
    for n in (9, 10):
        s = sum(int(d) * p for d, p in zip(base[:n], range(n + 1, 1, -1)))
        base += str((s * 10 % 11) % 10)
    return base[-2:]


def cpf_valido(cpf: str) -> bool:
    d = re.sub(r"\D", "", cpf)
    return len(d) == 11 and len(set(d)) > 1 and _dv_cpf(d[:9]) == d[-2:]


def cnpj_valido(cnpj: str) -> bool:
    d = re.sub(r"\D", "", cnpj)
    if len(d) != 14 or len(set(d)) == 1:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1
    calc = d[:12]
    for pesos in (pesos1, pesos2):
        r = sum(int(x) * p for x, p in zip(calc, pesos)) % 11
        calc += "0" if r < 2 else str(11 - r)
    return calc == d


def validar_pagamento(p: dict, hoje: date | None = None) -> list[str]:
    erros = []
    doc = re.sub(r"\D", "", str(p.get("cpf_cnpj", "")))
    if not (cpf_valido(doc) if len(doc) == 11 else cnpj_valido(doc)):
        erros.append(f"CPF/CNPJ inválido: {p.get('cpf_cnpj')}")
    try:
        if Decimal(str(p.get("valor")).replace(",", ".")) <= 0:
            erros.append("valor deve ser maior que zero")
    except Exception:
        erros.append(f"valor inválido: {p.get('valor')}")
    if not str(p.get("nome_favorecido", "")).strip():
        erros.append("nome do favorecido vazio")
    dp = p.get("data_pagamento")
    if isinstance(dp, date) and hoje and dp < hoje:
        erros.append(f"data de pagamento no passado: {dp:%d/%m/%Y}")
    return erros
