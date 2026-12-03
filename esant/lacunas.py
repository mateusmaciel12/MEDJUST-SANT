"""M10 — Detector de lacunas (CLAUDE.md 4.8 e regra 13).

Aponta a informação médica ausente: o que falta, por que importa para a
conclusão e de onde deveria vir. Nunca preenche a lacuna com suposição.
Quando necessário, rascunha o pedido de complementação ou sugere a
devolução à serventia.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .caso import Caso
from .documentos import LeitorCaso, normalizar

GRAVIDADE = re.compile(
    r"(?i)estadiamento|est[aá]dio|classe funcional|nyha|escore|score|escala|[ií]ndice de|grau\b|cdr\b|"
    r"fra[cç][aã]o de eje[cç][aã]o|hba1c|hemoglobina glicada|a1c|cha2ds2|has-bled|barthel|mini-exame|"
    r"crises? (?:por|ao) (?:dia|semana|m[eê]s)|\d+\s*crises|eva\b|ecog|karnofsky|tnm|c?t\d|interna[cç][oõ]es"
)


@dataclass
class Lacuna:
    codigo: str
    o_que_falta: str
    por_que_importa: str
    de_onde: str
    critica: bool

    def para_dict(self) -> dict:
        return self.__dict__.copy()


def detectar(caso: Caso, leitor: LeitorCaso | None = None) -> list[Lacuna]:
    leitor = leitor or LeitorCaso(caso.documentos)
    s = caso.solicitacao
    tecs = s.get("tecnologias", [])
    relatorios = leitor.docs("relatorio_medico")
    receitas = leitor.docs("receita")
    lacunas: list[Lacuna] = []

    def add(*args):
        lacunas.append(Lacuna(*args))

    if not relatorios:
        add("sem_relatorio", "Relatório médico", "Sem relatório não há como conhecer a indicação, a gravidade e o histórico.",
            "Médico assistente do autor", True)
    if not receitas:
        add("sem_receita", "Receita ou Pedido Referência Médica", "Via, posologia e duração devem ser preenchidas conforme o solicitado no processo.",
            "Médico assistente (receita / pedido referência médica)", True)
    if not leitor.cids():
        add("sem_cid", "CID-10 do diagnóstico", "O CID é campo obrigatório da nota e define PCDT, CONITEC e alternativas do SUS.",
            "Relatório médico ou receita", True)
    if not leitor.exames():
        add("sem_exame", "Exame ou avaliação que confirme o diagnóstico",
            "Sem meio confirmatório, a nota não pode afirmar o diagnóstico (campo obrigatório).",
            "Laudos de exames / relatório médico com resultados", True)
    tem_medicamento = any(t.get("tipo") == "medicamento" for t in tecs)
    if tem_medicamento and not leitor.tratamentos_previos():
        add("sem_tratamento_previo", "Tratamentos prévios (sobretudo as alternativas do SUS), com dose, tempo de uso e resultado",
            "Define se as alternativas disponíveis no SUS foram usadas ou esgotadas (fundamento 2 da conclusão).",
            "Relatório médico / prontuário", True)
    for nome, texto in relatorios:
        if not leitor.datas_documento(nome):
            add("relatorio_sem_data", f"Data do relatório médico ({nome})",
                "Sem data não se sabe se o quadro descrito é atual.", "Médico assistente", False)
        if not leitor.crms(nome):
            add("relatorio_sem_crm", f"Identificação do médico com CRM ({nome})",
                "Relatório sem CRM não permite confirmar a autoria nem a habilitação do prescritor.", "Médico assistente", False)
        if not GRAVIDADE.search(texto):
            add("sem_gravidade", "Critérios de gravidade, estadiamento ou escalas da doença",
                "A gravidade orienta a indicação, a urgência e a comparação com os critérios do PCDT.",
                "Relatório médico", False)
    itens = leitor.itens_prescritos()
    for i, tec in enumerate(tecs):
        desc = tec.get("descricao", "")
        item = encontrar_item(desc, itens)
        if item is None:
            if receitas:
                add(f"tec{i}_fora_receita", f"Prescrição de «{desc}»",
                    "A tecnologia pedida na solicitação não foi encontrada na receita anexada.", "Receita / pedido médico", True)
            continue
        if tec.get("tipo") == "medicamento":
            for campo, rotulo, critica in [("posologia", "posologia (dose e frequência)", True), ("via", "via de administração", True),
                                          ("duracao", "duração do tratamento", False)]:
                if not item.campos.get(campo) and not (campo == "duracao" and item.campos.get("uso_continuo")):
                    add(f"tec{i}_{campo}", f"{rotulo.capitalize()} de «{desc}»",
                        "O formulário exige o campo conforme o solicitado no processo.", "Receita / pedido médico", critica)
        if tec.get("tipo") == "produto":
            if not (item.campos.get("quantidade") or item.campos.get("posologia")):
                add(f"tec{i}_quantidade", f"Quantidade e frequência de uso de «{desc}»",
                    "Sem quantidade não há como descrever o produto nem estimar o custo.", "Receita / pedido médico", True)
            if not item.campos.get("duracao"):
                add(f"tec{i}_duracao", f"Tempo de uso de «{desc}»", "A descrição do produto deve incluir o tempo de uso.",
                    "Receita / pedido médico", False)
    if s.get("urgente") and not URGENCIA_VIDA.search(leitor.texto_relatorio()) and not URGENCIA_FUNCAO.search(leitor.texto_relatorio()):
        add("urgencia_sem_fundamento", "Descrição clínica que fundamente a urgência alegada",
            "A urgência é analisada pela definição da Res. CFM 1451/95, com base nos autos.", "Relatório médico", False)
    return lacunas


URGENCIA_VIDA = re.compile(r"(?i)risco (?:de|iminente de) (?:morte|[oó]bito|vida)|risco de vida|risco iminente|amea[cç]a [àa] vida")
URGENCIA_FUNCAO = re.compile(
    r"(?i)perda (?:de|da) fun[cç][aã]o|les[aã]o de [oó]rg[aã]o|comprometer|comprometimento|sequela|amputa[cç][aã]o|"
    r"perda visual|cegueira|progress[aã]o da doen[cç]a|janela (?:de )?tratamento"
)


def encontrar_item(descricao: str, itens):
    """Item da receita que corresponde à tecnologia da solicitação (pela palavra principal)."""
    palavras = [p for p in normalizar(descricao).split() if len(p) > 3 and not p[0].isdigit()]
    for item in itens:
        alvo = normalizar(item.nome)
        if palavras and palavras[0] in alvo.split():
            if palavras[0] in ("INSULINA", "TIRAS", "FRALDAS") and len(palavras) > 1 and palavras[1] not in alvo:
                continue
            return item
    return None


def pedido_complementacao(caso: Caso, lacunas: list[Lacuna]) -> str:
    if not lacunas:
        return ""
    proc = caso.solicitacao.get("processo", {})
    vara = proc.get("vara", "")
    comarca = proc.get("comarca", "")
    linhas = [
        f"Ao Juízo da {vara}{' da Comarca de ' + comarca if comarca else ''}.",
        f"Processo nº {proc.get('numero', '')}.",
        "",
        "Para a elaboração da Nota Técnica solicitada, este Núcleo solicita a juntada dos seguintes documentos "
        "ou informações médicas, ausentes ou incompletos nos autos:",
        "",
    ]
    for i, l in enumerate(sorted(lacunas, key=lambda x: not x.critica), 1):
        linhas.append(f"{i}. {l.o_que_falta} — {l.de_onde}. Justificativa: {l.por_que_importa}")
    linhas += ["", "Esta solicitação restringe-se aos aspectos técnico-científicos necessários à análise."]
    return "\n".join(linhas)


def sugestao_devolucao(lacunas: list[Lacuna]) -> str | None:
    codigos = {l.codigo for l in lacunas}
    if {"sem_relatorio", "sem_receita"} & codigos:
        return "Solicitação com documentos faltantes ou corrompidos"
    criticas = [l for l in lacunas if l.critica]
    if len(criticas) >= 3:
        return "Solicitação com documentos faltantes ou corrompidos (considerar: várias informações essenciais ausentes)"
    return None
