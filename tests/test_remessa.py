import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from arquivo_bancario.layout import Campo, ErroLayout, Layout, formatar
from arquivo_bancario.remessa import conferir_remessa, gerar_remessa, ler_remessa
from arquivo_bancario.validacao import cnpj_valido, cpf_valido

RAIZ = Path(__file__).resolve().parents[1]
LAYOUT = Layout.carregar(RAIZ / "layouts/alfa200_v1.json")
EMPRESA = {"codigo_convenio": "1234567", "nome_empresa": "Cooperativa Alfa", "sequencial_arquivo": 3}
PAG = {"num_documento": "NF1", "cpf_cnpj": "529.982.247-25", "nome_favorecido": "José Conceição",
       "banco": "756", "agencia": "1234", "conta": "98765", "dv_conta": "X",
       "data_pagamento": date(2026, 11, 20), "valor": "1.234,56".replace(".", ""), "finalidade": "Pagamento"}


def test_formatacao_dos_tipos():
    assert formatar(Campo("x", 1, 10, "A"), "Ação & Cia") == "ACAO & CIA"
    assert formatar(Campo("x", 1, 6, "N"), "12-3") == "000123"
    assert formatar(Campo("x", 1, 10, "V", decimais=2), "1234,5") == "0000123450"
    assert formatar(Campo("x", 1, 8, "D"), date(2026, 1, 5)) == "05012026"


def test_campo_maior_que_o_layout_gera_erro():
    with pytest.raises(ErroLayout):
        formatar(Campo("x", 1, 3, "N"), "12345")


def test_layout_com_buraco_e_rejeitado(tmp_path):
    bruto = json.loads((RAIZ / "layouts/alfa200_v1.json").read_text(encoding="utf-8"))
    bruto["registros"]["header"][1]["tamanho"] = 9
    p = tmp_path / "ruim.json"; p.write_text(json.dumps(bruto), encoding="utf-8")
    with pytest.raises(ErroLayout):
        Layout.carregar(p)


def test_remessa_ida_e_volta():
    pags = [PAG, {**PAG, "num_documento": "NF2", "valor": "10,01"}]
    linhas = gerar_remessa(pags, LAYOUT, EMPRESA, date(2026, 11, 10))
    assert all(len(l) == 200 for l in linhas)
    assert [l[0] for l in linhas] == ["0", "1", "1", "9"]
    assert conferir_remessa(linhas, LAYOUT) == []
    r = ler_remessa(linhas, LAYOUT)
    assert r["trailer"]["valor_total"] == Decimal("1244.57")
    assert r["detalhes"][0]["nome_favorecido"] == "JOSE CONCEICAO"


def test_bloqueia_pagamento_invalido():
    with pytest.raises(ValueError, match="CPF/CNPJ inválido"):
        gerar_remessa([{**PAG, "cpf_cnpj": "111.111.111-11"}], LAYOUT, EMPRESA)


def test_digitos_verificadores():
    assert cpf_valido("529.982.247-25") and not cpf_valido("529.982.247-26")
    assert cnpj_valido("11.222.333/0001-81") and not cnpj_valido("11.222.333/0001-82")
