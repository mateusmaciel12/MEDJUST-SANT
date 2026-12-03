"""Único ponto de saída de texto para a IA.

``preparar_envio_ia`` monta o pacote de UM caso: só documentos clínicos,
linhas de identificação removidas, pseudonimização, generalização e, por
fim, a guarda de saída (que também procura dados de OUTROS casos).
Qualquer resquício identificável bloqueia o envio. Cada preparação fica
registrada no log de auditoria cifrado do caso.

Na Fase 0 nada é enviado: o pacote é só exibido na tela para conferência.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date

from .caso import Caso, Repositorio
from .documentos import CLINICOS, NOMES_TIPO, LeitorCaso
from .generalizacao import MESES, Generalizador, faixa_etaria, idade_em
from .municipios import MUNICIPIOS
from .protecao import (
    Entidade,
    GuardaDeSaida,
    Pseudonimizador,
    TabelaCodigos,
    VazamentoBloqueado,
)
from .texto import nomes_compativeis


@dataclass
class PacoteIA:
    texto: str
    sha256: str
    finalidade: str
    documentos_incluidos: list[str] = field(default_factory=list)
    documentos_excluidos: list[str] = field(default_factory=list)


def _nascimento(caso: Caso) -> date | None:
    try:
        return date.fromisoformat(caso.solicitacao.get("paciente", {}).get("data_nascimento", ""))
    except ValueError:
        return None


def _formatos_data(d: date | None) -> list[str]:
    if not d:
        return []
    nomes = [k for k, v in MESES.items() if v == d.month and len(k) > 3]
    return [
        d.strftime("%d/%m/%Y"), f"{d.day}/{d.month}/{d.year}", d.strftime("%d/%m/%y"), d.isoformat(),
        d.strftime("%d.%m.%Y"), d.strftime("%d-%m-%Y"),
    ] + [f"{d.day} de {n} de {d.year}" for n in nomes]


def entidades_do_caso(caso: Caso) -> list[Entidade]:
    """Tudo o que identifica o paciente e o processo, a partir da solicitação e dos documentos."""
    s = caso.solicitacao
    leitor = LeitorCaso(caso.documentos)
    ents: list[Entidade] = []
    pac = s.get("paciente", {})
    if pac.get("nome"):
        ents.append(Entidade("PACIENTE", pac["nome"]))
    for a in leitor.nomes_paciente():
        if not pac.get("nome") or not nomes_compativeis(pac["nome"], a.valor):
            ents.append(Entidade("PESSOA", a.valor))
    rep = s.get("representacao", {})
    if rep.get("nome"):
        ents.append(Entidade("ADVOGADO", rep["nome"]))
    if rep.get("oab"):
        ents.append(Entidade("OAB", rep["oab"]))
    for a in leitor.advogados():
        nome, _, oab = a.valor.partition(" | ")
        if nome.strip() and len(nome.split()) >= 2:
            ents.append(Entidade("ADVOGADO", nome.strip()))
        if oab:
            ents.append(Entidade("OAB", re.sub(r"(?i)^OAB[\s/\-]*[A-Z]{0,2}[\s:\-]*", "", oab)))
    proc = s.get("processo", {})
    if proc.get("numero"):
        ents.append(Entidade("PROCESSO", proc["numero"]))
    for a in leitor.processos():
        ents.append(Entidade("PROCESSO", a.valor))
    for a in leitor.medicos():
        ents.append(Entidade("MEDICO_ASSISTENTE", a.valor))
    for a in leitor.familiares():
        if len(a.valor.split()) >= 1 and a.valor[:1].isupper():
            ents.append(Entidade("FAMILIAR", a.valor))
    for cat, achados in leitor.identificadores().items():
        for a in achados:
            valor = a.valor
            if cat == "RG":
                valor = re.sub(r"(?i)\s*(?:SSP|SEJUSP)?\s*/?\s*[A-Z]{2}$", "", valor)
            ents.append(Entidade(cat, valor))
    for nome in caso.documentos:
        for a in leitor.crms(nome):
            ents.append(Entidade("CRM", re.sub(r"(?i)^CRM[\s/\-]*[A-Z]{0,2}[\s:\-]*", "", a.valor)))
    # nomes: corta observações como "(filha)" ou ", CPF ..."
    for e in ents:
        if e.eh_pessoa:
            e.valor = re.split(r"\s*[(,;–—]|\s+-\s+|\s{2,}", e.valor)[0].strip()
    return [e for e in ents if e.valor]


def municipios_do_caso(caso: Caso) -> list[str]:
    s = caso.solicitacao
    extras = [s.get("paciente", {}).get("cidade", ""), s.get("processo", {}).get("comarca", "")]
    extras += [a.valor for a in LeitorCaso(caso.documentos).cidades()]
    return [m for m in extras if m] + MUNICIPIOS


def entidades_chave(caso: Caso) -> list[Entidade]:
    """Identificadores principais, usados para garantir que não vazem em OUTRO caso."""
    return [e for e in entidades_do_caso(caso) if e.categoria in ("PACIENTE", "PROCESSO", "CPF", "CNS", "RG", "FAMILIAR")]


def resumo_clinico(caso: Caso, leitor: LeitorCaso) -> str:
    s = caso.solicitacao
    pac = s.get("paciente", {})
    nasc = _nascimento(caso)
    linhas = ["RESUMO CLÍNICO ESTRUTURADO"]
    linhas.append(f"Faixa etária: {faixa_etaria(idade_em(nasc, caso.data_referencia)) if nasc else 'não informada'}")
    linhas.append(f"Sexo: {pac.get('sexo') or 'não informado'}")
    cids = []
    for a in leitor.cids():
        if a.valor not in cids:
            cids.append(a.valor)
    linhas.append(f"CID-10 citado(s) nos documentos: {', '.join(cids) if cids else 'não informado'}")
    diag = leitor.diagnosticos()
    if diag:
        linhas.append(f"Diagnóstico descrito: {diag[0].valor}")
    linhas.append("Tecnologia(s) solicitada(s):")
    itens = leitor.itens_prescritos()
    for i, tec in enumerate(s.get("tecnologias", []), 1):
        linhas.append(f"  {i}. [{tec.get('tipo', '?')}] {tec.get('descricao', '')}")
        for item in itens:
            if item.nome and tec.get("descricao") and item.nome.split()[0].lower() in tec["descricao"].lower():
                for campo, valor in item.campos.items():
                    linhas.append(f"     {campo.replace('_', ' ')}: {valor}")
                break
    linhas.append(f"Urgência alegada na solicitação: {'Sim' if s.get('urgente') else 'Não'}")
    return "\n".join(linhas)


def preparar_envio_ia(repo: Repositorio, caso_id: str, finalidade: str, verificar_outros: bool = True) -> PacoteIA:
    caso = repo.carregar(caso_id)
    leitor = LeitorCaso(caso.documentos)
    nasc = _nascimento(caso)
    tabela = TabelaCodigos(repo.ler_tabela(caso_id))
    entidades = entidades_do_caso(caso)
    municipios = municipios_do_caso(caso)
    pseudo = Pseudonimizador(tabela, entidades, Generalizador(caso.data_referencia, nasc))

    incluidos, excluidos, partes = [], [], [resumo_clinico(caso, leitor), "", "DOCUMENTOS CLÍNICOS (pseudonimizados e generalizados)"]
    for nome, texto in caso.documentos.items():
        tipo = leitor.tipos[nome]
        if tipo not in CLINICOS:
            excluidos.append(nome)
            continue
        incluidos.append(nome)
        partes.append(f"\n--- {NOMES_TIPO.get(tipo, tipo)} ---")
        partes.append(texto)
    bruto = "\n".join(partes)
    final = pseudo.processar(bruto, municipios)

    outros = {}
    if verificar_outros:
        for outro_id in repo.ids():
            if outro_id != caso_id:
                outros[outro_id] = entidades_chave(repo.carregar(outro_id))
    guarda = GuardaDeSaida(
        pseudo.entidades,
        municipios,
        idade_em(nasc, caso.data_referencia) if nasc else None,
        _formatos_data(nasc),
        outros,
    )
    achados = guarda.verificar(final)
    repo.salvar_tabela(caso_id, tabela.para_dict())
    sha = hashlib.sha256(final.encode("utf-8")).hexdigest()
    if achados:
        repo.registrar(caso_id, {
            "evento": "envio à IA BLOQUEADO pela guarda de saída",
            "finalidade": finalidade,
            "achados": achados,
        })
        raise VazamentoBloqueado(achados)
    repo.registrar(caso_id, {
        "evento": "pacote para IA preparado",
        "finalidade": finalidade,
        "destino": "nenhum (Fase 0: nada é enviado)",
        "sha256": sha,
        "documentos_incluidos": incluidos,
        "documentos_excluidos": excluidos,
        "conteudo_pseudonimizado": final,
    })
    return PacoteIA(final, sha, finalidade, incluidos, excluidos)
