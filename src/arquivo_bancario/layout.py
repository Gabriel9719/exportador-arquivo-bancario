"""Formatação de campos de largura fixa a partir de um layout declarativo (JSON).

Tipos de campo:
  N  numérico: só dígitos, zeros à esquerda
  V  valor: numérico com casas decimais implícitas (1234,5 -> 000000000123450)
  D  data: DDMMAAAA
  A  alfanumérico: maiúsculas, sem acentos, alinhado à esquerda, completado com espaços
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


class ErroLayout(ValueError):
    pass


@dataclass(frozen=True)
class Campo:
    campo: str
    inicio: int
    tamanho: int
    tipo: str
    fixo: str | None = None
    decimais: int = 0

    @property
    def fim(self) -> int:
        return self.inicio + self.tamanho - 1


@dataclass
class Layout:
    nome: str
    tamanho_linha: int
    registros: dict[str, list[Campo]]

    @classmethod
    def carregar(cls, caminho: str | Path) -> "Layout":
        bruto = json.loads(Path(caminho).read_text(encoding="utf-8"))
        regs = {k: [Campo(**c) for c in v] for k, v in bruto["registros"].items()}
        lay = cls(bruto["nome"], bruto["tamanho_linha"], regs)
        lay.validar()
        return lay

    def validar(self) -> None:
        """O layout precisa cobrir as posições 1..N sem buracos nem sobreposição."""
        for nome, campos in self.registros.items():
            pos = 1
            for c in sorted(campos, key=lambda c: c.inicio):
                if c.inicio != pos:
                    raise ErroLayout(f"{nome}.{c.campo}: esperado início {pos}, encontrado {c.inicio}")
                pos = c.fim + 1
            if pos - 1 != self.tamanho_linha:
                raise ErroLayout(f"{nome}: cobre {pos - 1} posições, esperado {self.tamanho_linha}")


def sem_acentos(txt: str) -> str:
    nfkd = unicodedata.normalize("NFKD", txt)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def formatar(c: Campo, valor) -> str:
    if c.fixo is not None:
        valor = c.fixo
    if c.tipo == "A":
        txt = re.sub(r"[^A-Z0-9 .,/&-]", " ", sem_acentos(str(valor or "")).upper())
        return txt[: c.tamanho].ljust(c.tamanho)
    if c.tipo == "D":
        if isinstance(valor, str):
            valor = datetime.strptime(valor[:10], "%Y-%m-%d" if "-" in valor else "%d/%m/%Y").date()
        if not isinstance(valor, date):
            raise ErroLayout(f"{c.campo}: data inválida ({valor!r})")
        return valor.strftime("%d%m%Y")
    if c.tipo == "V":
        d = Decimal(str(valor).replace(",", ".")) if not isinstance(valor, Decimal) else valor
        if d < 0:
            raise ErroLayout(f"{c.campo}: valor negativo não permitido ({valor})")
        txt = str(int((d * (10 ** c.decimais)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)))
    else:  # N
        txt = re.sub(r"\D", "", str(valor if valor is not None else ""))
    if len(txt) > c.tamanho:
        raise ErroLayout(f"{c.campo}: '{txt}' excede {c.tamanho} posições")
    return txt.zfill(c.tamanho)


def montar_linha(campos: list[Campo], dados: dict, tamanho: int) -> str:
    linha = "".join(formatar(c, dados.get(c.campo)) for c in sorted(campos, key=lambda c: c.inicio))
    assert len(linha) == tamanho, f"linha com {len(linha)} posições"
    return linha


def ler_linha(campos: list[Campo], linha: str) -> dict:
    """Operação inversa: útil para conferir um arquivo gerado (ou recebido) campo a campo."""
    out = {}
    for c in campos:
        bruto = linha[c.inicio - 1: c.fim]
        if c.tipo == "V":
            out[c.campo] = Decimal(bruto) / (10 ** c.decimais)
        elif c.tipo == "D":
            out[c.campo] = datetime.strptime(bruto, "%d%m%Y").date()
        elif c.tipo == "N":
            out[c.campo] = bruto.lstrip("0") or "0"
        else:
            out[c.campo] = bruto.rstrip()
    return out
