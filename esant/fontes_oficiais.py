"""Fontes oficiais para os campos regulatórios (CLAUDE.md 4.2).

Na Fase 0 o programa NÃO consulta essas fontes: o campo fica amarelo
("a conferir") e mostra onde conferir. Se o médico já tiver conferido o
dado e o registrado em referencias_verificadas.json, o campo usa esse
registro (com fonte e data). Links a revisar antes da Fase 2.
"""

from __future__ import annotations

from datetime import date, timedelta

ANVISA = ("Consulta de produtos registrados — ANVISA", "https://consultas.anvisa.gov.br/#/medicamentos/")
BULARIO = ("Bulário eletrônico — ANVISA", "https://consultas.anvisa.gov.br/#/bulario/")
CONITEC = ("Relatórios de recomendação — CONITEC", "https://www.gov.br/conitec/pt-br")
PCDT = ("PCDT do Ministério da Saúde (página da CONITEC)", "https://www.gov.br/conitec/pt-br")
CMED = ("Tabela de preços CMED — ANVISA", "https://www.gov.br/anvisa/pt-br/assuntos/medicamentos/cmed/precos")
SIGTAP = ("SIGTAP — Tabela de procedimentos do SUS", "http://sigtap.datasus.gov.br/")
RENAME = ("RENAME vigente / CEAF / REMUME do município", "")
RENEM = ("RENEM — Relação Nacional de Equipamentos e Materiais", "")

# Conferências mais antigas que isto ficam amarelas ("conferência antiga").
VALIDADE_DIAS = 180

CAMPOS_MEDICAMENTO = [
    ("registro_anvisa", "Registro na ANVISA? (situação)", ANVISA),
    ("nome_comercial", "Nome comercial", ANVISA),
    ("indicacao_bula", "Indicação em conformidade com a aprovada no registro?", BULARIO),
    ("pcdt", "Previsto em PCDT do Ministério da Saúde para a situação clínica do demandante?", PCDT),
    ("inserido_sus", "O medicamento está inserido no SUS? (RENAME / REMUME / SIGTAP / CIB)", RENAME),
    ("oncologico", "Oncológico?", BULARIO),
    ("opcoes_sus", "Opções disponíveis no SUS e/ou Saúde Suplementar", PCDT),
    ("generico", "Existe genérico?", CMED),
    ("similar", "Existe similar?", CMED),
    ("custo", "Custo da tecnologia (laboratório, apresentação, PF, PMVG, PMC)", CMED),
    ("custo_mensal", "Custo — tratamento mensal (dose diária, PMVG, PMC) e fonte", CMED),
]
CAMPOS_PROCEDIMENTO = [
    ("inserido_sus", "Inserido no SUS? (lista)", SIGTAP),
    ("opcoes_sus", "Opções disponíveis no SUS e/ou Saúde Suplementar", SIGTAP),
    ("custo", "Custo da tecnologia e fonte do custo", SIGTAP),
]
CAMPOS_PRODUTO = [
    ("registro_anvisa", "Registro na ANVISA? (situação)", ANVISA),
    ("inserido_sus", "Inserido no SUS? (lista)", RENAME),
    ("opcoes_sus", "Opções disponíveis no SUS e/ou Saúde Suplementar", RENAME),
    ("custo", "Custo da tecnologia e fonte (sugestão: RENEM)", RENEM),
]


def conferencia_vigente(data_conferencia: str, hoje: date | None = None) -> bool:
    try:
        d = date.fromisoformat(data_conferencia)
    except (TypeError, ValueError):
        return False
    return (hoje or date.today()) - d <= timedelta(days=VALIDADE_DIAS)
