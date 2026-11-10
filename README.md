# Exportador de arquivo bancário de largura fixa

![python](https://img.shields.io/badge/python-stdlib-3776AB) ![vba](https://img.shields.io/badge/VBA-Excel-5C2D91) ![testes](https://img.shields.io/badge/testes-pytest-0A9EDC)

Gera e confere arquivos de **remessa de pagamentos em largura fixa** (200 posições por linha, com registros de **header**, **detalhe** e **trailer**), no mesmo modelo dos layouts que os bancos usam para pagamentos em lote. O layout é **declarativo** (JSON): trocar de banco significa trocar o arquivo de layout, sem mexer no código.

> O layout `ALFA-200 v1` e todos os pagamentos são **fictícios**. Os CPFs/CNPJs têm dígitos verificadores válidos, mas os números foram inventados.

## Por que existe

Na rotina, os pagamentos eram digitados numa planilha e exportados por macro para o TXT que o sistema bancário importa. Um caractere a mais, um acento ou um valor com vírgula deslocava todas as colunas, e o arquivo era **rejeitado inteiro**. Este projeto reúne:

- **Python** (biblioteca padrão, sem dependências): gera, valida e **lê de volta** o arquivo para conferir campo a campo;
- **VBA** (`vba/mdlRemessa.bas`): a mesma lógica dentro do Excel, para quem não pode instalar nada.

## Layout (resumo)

| Registro | Posições | Campos principais |
|---|---|---|
| `0` Header | 1–200 | convênio, nome da empresa, data de geração (DDMMAAAA), sequencial do arquivo |
| `1` Detalhe | 1–200 | documento, CPF/CNPJ, favorecido, banco/agência/conta, data, **valor (2 decimais implícitas)**, finalidade |
| `9` Trailer | 1–200 | quantidade de detalhes e **valor total** |

As posições 195–200 de todo registro trazem o sequencial da linha. O layout completo está em [`layouts/alfa200_v1.json`](layouts/alfa200_v1.json).

## Garantias

| Regra | Onde |
|---|---|
| O layout cobre exatamente as posições 1–200, sem buracos nem sobreposição | `Layout.validar()` (o layout é rejeitado ao carregar) |
| Texto em maiúsculas, **sem acentos**, truncado/completado com espaços | `formatar()` tipo `A` |
| Numéricos com zeros à esquerda; valor com decimais implícitos e arredondamento comercial (`Decimal`) | tipos `N` e `V` |
| CPF/CNPJ com dígito verificador válido, valor > 0, favorecido preenchido | `validacao.py`: **um erro em qualquer linha bloqueia o arquivo inteiro** |
| Trailer = soma e quantidade dos detalhes; sequencial contínuo; 200 posições por linha | `conferir_remessa()`, executado antes de gravar |
| Arquivo ASCII com quebra CRLF | gravação final |

## Como usar

```bash
python scripts/gerar_pagamentos_ficticios.py               # cria data/pagamentos_exemplo.csv
PYTHONPATH=src python -m arquivo_bancario data/pagamentos_exemplo.csv --saida saida/REMESSA.txt
pytest -q
```

Trecho do arquivo gerado ([`docs/REMESSA_exemplo.txt`](docs/REMESSA_exemplo.txt)):

```
00001234567COOPERATIVA DE CREDITO ALFA LTDA        10112026000001          ...          000001
1NF2026001      78778932000157FORNECEDOR AGUA LIMPA LTDA    75607795000000670479918112026000000000242556PAGAMENTO A FORNECEDOR ... 000002
```

### Versão VBA

Importe `vba/mdlRemessa.bas` em uma planilha com a aba **Pagamentos** (mesmas colunas do CSV) e rode `GerarRemessa`. A macro traz duas correções aprendidas na versão original:

- usa `GetSaveAsFilename` para escolher o destino, o que evita o **erro 52** em pastas do OneDrive (onde `ThisWorkbook.Path` devolve uma URL);
- confere `Len(linha) = 200` em todos os registros **antes** de gravar. Se algo falhar, nenhum arquivo parcial é salvo.

## Estrutura

```
├── layouts/alfa200_v1.json         # layout declarativo
├── src/arquivo_bancario/
│   ├── layout.py                   # campos, formatação e leitura inversa
│   ├── validacao.py                # CPF/CNPJ, valores, datas
│   └── remessa.py                  # gerar / ler / conferir + CLI
├── vba/mdlRemessa.bas
├── scripts/gerar_pagamentos_ficticios.py
└── tests/test_remessa.py           # formatação, layout inválido, ida-e-volta, bloqueio de erros
```

---
Autor: **Gabriel Antônio Ribeiro**, Analista Financeiro · [LinkedIn](https://www.linkedin.com/in/gabriel-ant%C3%B4nio-ribeiro-017808210)
