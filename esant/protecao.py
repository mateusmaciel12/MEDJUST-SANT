"""M2 — Proteção de dados: pseudonimização local, minimização e guarda de saída.

Termo correto (LGPD, art. 13, §4º): trocar nomes por códigos reversíveis é
PSEUDONIMIZAÇÃO, não anonimização. Por isso, além dos códigos, os
quase-identificadores são generalizados (generalizacao.py) e uma guarda
de saída verifica o texto final antes de qualquer envio. Se a guarda
encontrar qualquer resquício, o envio é BLOQUEADO (exceção
VazamentoBloqueado). Não existe caminho que pule a guarda.

A tabela código -> dado real só existe neste computador, cifrada
(caso.py / cofre.py). A reidentificação é feita por substituição
determinística (função ``reidentificar``), nunca pela IA (regra 8).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from .generalizacao import Generalizador, idade_exata_presente
from .nomes_comuns import PRENOMES
from .texto import (
    MAIUSC,
    MINUSC,
    nomes_compativeis,
    normalizar,
    padrao_digitos,
    padrao_letras,
    padrao_nome,
    padrao_texto,
    so_digitos,
    tokens_nome,
)

CODIGO_RE = re.compile(r"\[[A-Z]+(?:_[A-Z]+)*_\d{2,}\]")


class VazamentoBloqueado(RuntimeError):
    """O texto ainda contém dado identificável: nada é enviado."""

    def __init__(self, achados: list[str]):
        self.achados = achados
        super().__init__("Envio bloqueado pela guarda de saída: " + "; ".join(achados))


# ================================================================ tabela

DIGITOS = {"CPF", "RG", "CNS", "PROCESSO", "TELEFONE", "CEP", "CRM", "OAB", "PRONTUARIO", "IDENTIFICADOR"}
PESSOAS = {"PACIENTE", "FAMILIAR", "MEDICO_ASSISTENTE", "ADVOGADO", "PESSOA"}


class TabelaCodigos:
    """Mapa código <-> dado real, próprio de um único caso."""

    def __init__(self, dados: dict | None = None):
        dados = dados or {}
        self.codigo_para_real: dict[str, str] = dict(dados.get("codigos", {}))
        self.chave_para_codigo: dict[str, str] = dict(dados.get("chaves", {}))
        self.contadores: dict[str, int] = dict(dados.get("contadores", {}))

    @staticmethod
    def chave(categoria: str, valor: str) -> str:
        base = so_digitos(valor) if categoria in DIGITOS else normalizar(valor)
        return f"{categoria}|{base or normalizar(valor)}"

    def codigo(self, categoria: str, valor: str, chave: str | None = None) -> str:
        chave = chave or self.chave(categoria, valor)
        if chave in self.chave_para_codigo:
            return self.chave_para_codigo[chave]
        n = self.contadores.get(categoria, 0) + 1
        self.contadores[categoria] = n
        codigo = f"[{categoria}_{n:02d}]"
        self.chave_para_codigo[chave] = codigo
        self.codigo_para_real[codigo] = valor.strip()
        return codigo

    def para_dict(self) -> dict:
        return {"codigos": self.codigo_para_real, "chaves": self.chave_para_codigo, "contadores": self.contadores}


def reidentificar(texto: str, tabela: TabelaCodigos) -> str:
    """Troca os códigos pelos dados reais (substituição local e determinística)."""
    return CODIGO_RE.sub(lambda m: tabela.codigo_para_real.get(m.group(0), m.group(0)), texto)


# ================================================================ entidades

@dataclass
class Entidade:
    categoria: str              # PACIENTE, CPF, MUNICIPIO, SERVICO_SAUDE...
    valor: str                  # dado real
    chave: str | None = None    # agrupa variações sob o mesmo código

    @property
    def eh_pessoa(self) -> bool:
        return self.categoria in PESSOAS

    def padroes_completos(self) -> list[re.Pattern]:
        return _padroes(self.categoria, self.valor)[0]

    def padroes_parciais(self) -> list[re.Pattern]:
        """Partes soltas de um nome ("Oliveira"); só valem com inicial maiúscula."""
        return _padroes(self.categoria, self.valor)[1]


@lru_cache(maxsize=4096)
def _padroes(categoria: str, valor: str) -> tuple[list[re.Pattern], list[re.Pattern]]:
    completos: list[re.Pattern] = []
    parciais: list[re.Pattern] = []
    if categoria in PESSOAS:
        p = padrao_nome(valor)
        if p:
            completos.append(re.compile(p, re.I))
        for tok in tokens_nome(valor):
            tok = tok.strip(".")
            if len(tok) >= 3:
                parciais.append(re.compile(r"(?<!\w)" + padrao_letras(tok) + r"(?!\w)", re.I))
    elif categoria in DIGITOS:
        p = padrao_digitos(valor)
        if p:
            completos.append(re.compile(p, re.I))
        if categoria == "TELEFONE":
            d = so_digitos(valor)
            for n in (9, 8):  # o mesmo número escrito sem o DDD
                if len(d) > n:
                    completos.append(re.compile(padrao_digitos(d[-n:])))
    else:
        completos.append(re.compile(r"(?<!\w)" + padrao_texto(valor) + r"(?!\w)", re.I))
    return completos, parciais


def aplicar_fora_de_codigos(texto: str, func) -> str:
    """Aplica `func` só aos trechos que ainda não são códigos."""
    partes, pos = [], 0
    for m in CODIGO_RE.finditer(texto):
        partes.append(func(texto[pos:m.start()]))
        partes.append(m.group(0))
        pos = m.end()
    partes.append(func(texto[pos:]))
    return "".join(partes)


def buscar_fora_de_codigos(texto: str, regex: re.Pattern) -> list[str]:
    achados: list[str] = []

    def coletar(s: str) -> str:
        achados.extend(m.group(0) for m in regex.finditer(s))
        return s

    aplicar_fora_de_codigos(texto, coletar)
    return achados


# ================================================================ padrões genéricos

_PAL = rf"(?:[{MAIUSC}][{MINUSC}'´]+|[{MAIUSC}]{{2,}}|[{MAIUSC}]\.)"
_CON = r"(?:d[aeo]s?|e|D[AEO]S?|E)"
NOME_SEQ = rf"{_PAL}(?:[ ]+(?:{_CON}[ ]+)?{_PAL})*"

PARADAS = {
    "CPF", "RG", "CNS", "SUS", "CID", "CRM", "OAB", "DATA", "IDADE", "SEXO", "NASCIMENTO", "DN", "MASCULINO",
    "FEMININO", "ENDERECO", "TELEFONE", "PRONTUARIO", "MS", "DIAGNOSTICO", "HD", "HOSPITAL", "CLINICA", "UBS",
    "UPA", "CARTAO", "CNPJ", "RQE", "CEP", "TEL", "EMAIL", "E-MAIL", "COM", "APRESENTA", "PORTADOR", "PORTADORA",
    "NATURAL", "RESIDENTE", "SOLICITO", "SOLICITA", "MEDICO", "MEDICA", "ASSISTENTE", "PACIENTE", "NOME",
    "RELATORIO", "RECEITA", "RECEITUARIO", "LAUDO", "EXAME", "CONCLUSAO", "CARDIOLOGISTA", "ONCOLOGISTA",
}

# Rótulos que antecedem nomes de pessoas. "(?=\s*:)" exige dois-pontos
# (evita "RELATÓRIO MÉDICO" ser lido como rótulo de nome).
ROTULOS_PESSOA = [
    (r"paciente|pcte\.?|pct\.?|requerente|autor[a]?|menor|benefici[aá]ri[oa]|nome(?:\s+do\s+paciente|\s+completo)?(?=\s*:)", "PACIENTE"),
    (r"m[aã]e|pai|genitor[a]?|respons[aá]vel(?:\s+legal)?|acompanhante|filh[oa]|espos[oa]|marido|c[oô]njuge|"
     r"companheir[oa]|irm[aã]o?|net[oa]|av[oóô]|tutor[a]?|curador[a]?|cuidador[a]?", "FAMILIAR"),
    (r"dr\.?|dra\.?|doutor[a]?|assinado\s+por|m[eé]dic[oa](?:\s+assistente|\s+respons[aá]vel)?(?=\s*:)|"
     r"enfermeir[oa]|fisioterapeuta|nutricionista|psic[oó]log[oa]", "MEDICO_ASSISTENTE"),
    (r"advogad[oa]|procurador[a]?|defensor[a]?(?:\s+p[uú]blic[oa])?|promotor[a]?(?:\s+de\s+justi[cç]a)?", "ADVOGADO"),
    (r"sr\.?|sra\.?|senhor[a]?", "PESSOA"),
]
_N_ROT = len(ROTULOS_PESSOA)
ROTULO_PESSOA_RE = re.compile(
    r"(?<!\w)(?i:(" + "|".join(f"(?P<g{i}>{r})" for i, (r, _) in enumerate(ROTULOS_PESSOA)) + r"))"
    r"([ \t]*[:\-–]?[ \t]*)(" + NOME_SEQ + ")"
)
_PRENOMES_RE = "|".join(padrao_letras(p) for p in sorted(PRENOMES, key=len, reverse=True))
PRENOME_SEQ_RE = re.compile(
    rf"(?<!\w)((?i:{_PRENOMES_RE})(?:[ ]+(?:{_CON}[ ]+)?{_PAL})+)"
)

EMAIL_RE = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
CNJ_RE = re.compile(r"(?<!\d)\d{7}-?\d{2}\.?\d{4}\.?\d\.?\d{2}\.?\d{4}(?!\d)")
CNS_RE = re.compile(r"(?<!\d)[1-9]\d{2}[ .]?\d{4}[ .]?\d{4}[ .]?\d{4}(?!\d)")
CPF_RE = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
TELEFONES_RE = [
    re.compile(r"\(\d{2}\)\s?9?\s?\d{4}[-\s]?\d{4}(?!\d)"),
    re.compile(r"(?<!\d)\d{2}\s9\d{4}[-\s]?\d{4}(?!\d)"),
    re.compile(r"(?<![\d/])9\d{4}-\d{4}(?!\d)"),
    re.compile(r"(?<![\d/])\d{4}-\d{4}(?!\d)"),
]
TELEFONE_ROTULO_RE = re.compile(
    r"(?i:\b(?:tel(?:efone)?|cel(?:ular)?|fone|whats(?:app)?|contato)\b\.?\s*[:\-]?\s*)([\d\s()+\-.]{8,}\d)"
)
CEP_RE = re.compile(r"(?<!\d)\d{5}-\d{3}(?!\d)|(?i:\bCEP\b)\s*[:\-]?\s*\d{5}-?\d{3}")
RG_RE = re.compile(
    r"(?i:\bRG\b|\bR\.G\.|carteira de identidade)\s*(?:n[º°o.]?\s*)?[:\-]?\s*([\dXx][\d.\-Xx]{4,}(?:\s?(?:SSP|SEJUSP)?/?[A-Z]{2}\b)?)"
)
CRM_RE = re.compile(r"(?i:\bCRM\b)[\s\-/]*(?:[A-Z]{2})?[\s\-/:]*(?:n[º°o.]?\s*)?\d[\d.]*")
RQE_RE = re.compile(r"(?i:\bRQE\b)[\s\-/:]*(?:n[º°o.]?\s*)?\d[\d.]*")
OAB_RE = re.compile(r"(?i:\bOAB\b)[\s\-/]*(?:[A-Z]{2})?[\s\-/:]*(?:n[º°o.]?\s*)?\d[\d.]*[A-Z]?")
PRONTUARIO_RE = re.compile(
    r"(?i:\b(?:prontu[aá]rio|registro|matr[ií]cula|atendimento|protocolo)\b)\s*(?:n[º°o.]?\s*)?[:\-]?\s*(\d[\d.\-/]{3,})"
)
NUMERO_LONGO_RE = re.compile(r"(?<![\d.,])\d{8,}(?![\d.,])")
ENDERECO_RE = re.compile(
    rf"(?<!\w)(?:Rua|R\.|Avenida|Av\.|Travessa|Tv\.|Alameda|Rodovia|Estrada|Praça|Quadra|Bairro|Residencial|"
    rf"Conjunto|Chácara|Fazenda|Sítio|Assentamento|Aldeia|Loteamento|Condomínio)\s+[{MAIUSC}0-9][^\n;]*?"
    rf"(?=\s*(?:[;\n]|$|\.\s)|,\s*(?:CEP|telefone|tel|celular|nesta|neste|em\s))"
)
_SERV = (
    r"hospital|santa\s+casa|pronto[\s\-]socorro|maternidade|policl[ií]nica|cl[ií]nica|laborat[oó]rio|instituto|"
    r"ambulat[oó]rio|hemocentro|funda[cç][aã]o|associa[cç][aã]o|unidade\s+b[aá]sica\s+de\s+sa[uú]de|"
    r"posto\s+de\s+sa[uú]de|centro|ubsf?|usf|upa|esf|caps(?:[\s\-]?(?:ad|i{1,3}|ij))?|cem|cer|apae|hu"
)
SERVICO_RE = re.compile(
    rf"(?<!\w)(?i:({_SERV}))(?!\w)((?:[ \-]+(?:{_CON}[ ]+)?(?:{_PAL}|\d+|24h))*)"
)
_SERV_SIGLAS = {"UBS", "UBSF", "USF", "UPA", "ESF", "CAPS", "CEM", "CER", "APAE", "HU"}
_SERV_ESPECIALIDADES = {"MEDICA", "GERAL", "CIRURGICA", "PEDIATRICA", "MEDICA E CIRURGICA", "DA DOR", "DE DOR",
                        "CIRURGICO", "OBSTETRICO", "DE TERAPIA INTENSIVA"}

LINHAS_IDENTIFICACAO_RE = re.compile(
    r"^[ \t\-•*]*(?i:cpf|rg|cns|cart[aã]o\s+(?:sus|nacional\s+de\s+sa[uú]de)|endere[cç]o|residente|domic[ií]lio|"
    r"telefone|tel\.?|celular|fone|e-?mail|nome\s+da\s+m[aã]e|m[aã]e|pai|filia[cç][aã]o|naturalidade|"
    r"data\s+de\s+nascimento|nascimento|d\.?n\.?|prontu[aá]rio|cep|bairro|nome\s+social|estado\s+civil|"
    r"profiss[aã]o|respons[aá]vel(?:\s+legal)?)"
    r"\s*[:\-].*$",
    re.M,
)


def remover_linhas_identificacao(texto: str) -> str:
    """Minimização: linhas só de identificação (CPF, endereço, mãe...) não vão à IA."""
    return LINHAS_IDENTIFICACAO_RE.sub("", texto)


def colapsar_codigos(texto: str) -> str:
    """"[PACIENTE_01] [PACIENTE_01]" (sobra de nomes invertidos) vira um só código."""
    padrao = re.compile(r"(\[[A-Z_]+_\d{2,}\])(?:[ ,]+(?:(?:d[aeo]s?|e)\s+)?\1)+")
    anterior = None
    while anterior != texto:
        anterior, texto = texto, padrao.sub(r"\1", texto)
    return texto


def limpar_nome(seq: str) -> str:
    saida = []
    for tok in seq.split():
        if normalizar(tok).strip(".") in PARADAS:
            break
        saida.append(tok)
    while saida and saida[-1].lower() in ("da", "de", "do", "das", "dos", "e"):
        saida.pop()
    return " ".join(saida)


def _nome_valido(nome: str) -> bool:
    toks = tokens_nome(nome)
    return bool(toks) and any(len(t.strip(".")) >= 2 for t in toks)


def regex_municipios(nomes: list[str]) -> re.Pattern:
    nomes = sorted(set(nomes), key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:" + "|".join(padrao_texto(n) for n in nomes) + r")(?!\w)", re.I)


def servico_identifica(m: re.Match) -> bool:
    """True se o trecho nomeia um serviço de saúde específico (não só "hospital", "clínica médica")."""
    chave, resto = m.group(1), m.group(2).strip(" -")
    resto_limpo = re.sub(rf"(?:\s+{_CON})+$", "", resto)
    sigla = normalizar(chave).split()[0] in _SERV_SIGLAS
    if sigla:
        return chave.isupper()
    return bool(resto_limpo) and normalizar(resto_limpo) not in _SERV_ESPECIALIDADES


# ================================================================ pseudonimizador

class Pseudonimizador:
    """Pseudonimiza e generaliza os textos de UM caso."""

    def __init__(self, tabela: TabelaCodigos, entidades: list[Entidade], generalizador: Generalizador):
        self.tabela = tabela
        self.entidades: list[Entidade] = []
        self._chaves: set[str] = set()
        self.generalizador = generalizador
        for e in entidades:
            self.adicionar(e)

    def adicionar(self, e: Entidade) -> Entidade | None:
        if not e.valor or not e.valor.strip():
            return None
        if e.eh_pessoa and not _nome_valido(e.valor):
            return None
        chave = e.chave or TabelaCodigos.chave(e.categoria, e.valor)
        for outra in self.entidades:
            if outra.chave == chave:
                return outra
            # Variação abreviada de uma pessoa já conhecida: mesmo código.
            if e.eh_pessoa and outra.eh_pessoa and nomes_compativeis(outra.valor, e.valor):
                return outra
        e.chave = chave
        self.tabela.codigo(e.categoria, e.valor.strip(), chave)
        self.entidades.append(e)
        return e

    def _codigo(self, e: Entidade) -> str:
        return self.tabela.codigo(e.categoria, e.valor.strip(), e.chave)

    def _registrar(self, categoria: str, valor: str) -> str:
        e = self.adicionar(Entidade(categoria, valor.strip()))
        if e is None:
            return valor
        return self._codigo(e)

    # -- passo A: entidades conhecidas (formas completas e variações)
    def substituir_completos(self, texto: str) -> str:
        for e in sorted(self.entidades, key=lambda x: -len(x.valor)):
            codigo = self._codigo(e)
            for regex in e.padroes_completos():
                texto = aplicar_fora_de_codigos(texto, lambda s, r=regex, c=codigo: r.sub(c, s))
        return texto

    # -- passo C: partes soltas de nomes ("Oliveira", "JOÃO"), com inicial maiúscula
    def substituir_parciais(self, texto: str) -> str:
        for e in sorted(self.entidades, key=lambda x: -len(x.valor)):
            codigo = self._codigo(e)
            for regex in e.padroes_parciais():
                def troca(m: re.Match, c=codigo) -> str:
                    return c if m.group(0)[0].isupper() else m.group(0)
                texto = aplicar_fora_de_codigos(texto, lambda s, r=regex, f=troca: r.sub(f, s))
        return texto

    # -- passo B: rede de segurança para identificadores ainda não conhecidos
    def padroes_genericos(self, texto: str) -> str:
        def sub(regex: re.Pattern, categoria: str, grupo: int = 0) -> None:
            nonlocal texto

            def troca(m: re.Match) -> str:
                codigo = self._registrar(categoria, m.group(grupo))
                if grupo == 0:
                    return codigo
                ini, fim = m.start(grupo) - m.start(), m.end(grupo) - m.start()
                return m.group(0)[:ini] + codigo + m.group(0)[fim:]

            texto = aplicar_fora_de_codigos(texto, lambda s: regex.sub(troca, s))

        sub(EMAIL_RE, "EMAIL")
        sub(CNJ_RE, "PROCESSO")
        sub(CNS_RE, "CNS")
        sub(CPF_RE, "CPF")
        sub(TELEFONE_ROTULO_RE, "TELEFONE", 1)
        for r in TELEFONES_RE:
            sub(r, "TELEFONE")
        sub(CEP_RE, "CEP")
        sub(RG_RE, "RG", 1)
        sub(CRM_RE, "CRM")
        sub(RQE_RE, "CRM")
        sub(OAB_RE, "OAB")
        sub(PRONTUARIO_RE, "PRONTUARIO", 1)
        sub(NUMERO_LONGO_RE, "IDENTIFICADOR")
        sub(ENDERECO_RE, "ENDERECO")
        texto = aplicar_fora_de_codigos(texto, lambda s: SERVICO_RE.sub(self._troca_servico, s))
        texto = aplicar_fora_de_codigos(texto, lambda s: ROTULO_PESSOA_RE.sub(self._troca_rotulo_pessoa, s))
        texto = aplicar_fora_de_codigos(texto, lambda s: PRENOME_SEQ_RE.sub(self._troca_prenome, s))
        return texto

    def _troca_servico(self, m: re.Match) -> str:
        if not servico_identifica(m):
            return m.group(0)
        chave, resto = m.group(1), m.group(2).strip(" -")
        resto_limpo = re.sub(rf"(?:\s+{_CON})+$", "", resto)
        return self._registrar("SERVICO_SAUDE", f"{chave} {resto_limpo}".strip()) + resto[len(resto_limpo):]

    def _troca_rotulo_pessoa(self, m: re.Match) -> str:
        rotulo, sep, seq = m.group(1), m.group(_N_ROT + 2), m.group(_N_ROT + 3)
        nome = limpar_nome(seq)
        if not _nome_valido(nome):
            return m.group(0)
        categoria = next(cat for i, (_, cat) in enumerate(ROTULOS_PESSOA) if m.group(f"g{i}"))
        if categoria == "PACIENTE":
            categoria = "PESSOA"  # se for o paciente, adicionar() reconhece a variação e usa o código dele
        return rotulo + sep + self._registrar(categoria, nome) + seq[len(nome):]

    def _troca_prenome(self, m: re.Match) -> str:
        if not m.group(1)[0].isupper():
            return m.group(0)
        nome = limpar_nome(m.group(1))
        if len(tokens_nome(nome)) < 2:
            return m.group(0)
        return self._registrar("PESSOA", nome) + m.group(1)[len(nome):]

    # -- passo D: municípios (só os que aparecem entram na tabela)
    def substituir_municipios(self, texto: str, municipios: list[str]) -> str:
        nomes = sorted({n for n in municipios if n and n.strip()}, key=len, reverse=True)
        if not nomes:
            return texto
        regex = regex_municipios(nomes)

        def troca(m: re.Match) -> str:
            if not m.group(0)[0].isupper():
                return m.group(0)
            nome = next((n for n in nomes if normalizar(n) == normalizar(m.group(0))), m.group(0))
            return self._registrar("MUNICIPIO", nome)

        return aplicar_fora_de_codigos(texto, lambda s: regex.sub(troca, s))

    def processar(self, texto: str, municipios: list[str]) -> str:
        t = remover_linhas_identificacao(texto)
        t = self.substituir_completos(t)
        t = self.padroes_genericos(t)
        t = self.substituir_completos(t)  # nomes descobertos no passo B aparecem em outros pontos
        t = self.substituir_parciais(t)
        t = self.substituir_municipios(t, municipios)
        t = self.substituir_completos(t)
        t = aplicar_fora_de_codigos(t, self.generalizador.aplicar)
        t = colapsar_codigos(t)
        t = re.sub(r"[ \t]+\n", "\n", t)
        t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip()


# ================================================================ guarda de saída

# A guarda usa detectores próprios, mais largos que os da generalização,
# para não repetir um eventual ponto cego do passo anterior.
GUARDA_DATAS = [
    re.compile(r"(?<!\d)\d{1,2}\s*[/.\-]\s*\d{1,2}\s*[/.\-]\s*\d{2,4}(?!\d)"),
    re.compile(r"(?<!\d)\d{4}\s*-\s*\d{1,2}\s*-\s*\d{1,2}(?!\d)"),
    re.compile(r"(?i)\b\d{1,2}(?:º|°)?\s+de\s+(?:janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b"),
    re.compile(r"(?i)\b(?:janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)\.?\s*(?:de\s+|/\s*)(?:19|20)\d{2}\b"),
    re.compile(r"(?<![\d/.])(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}(?![\d/])"),
    re.compile(r"(?i)\b(?:em|dia|desde|no dia)\s+\d{1,2}/\d{1,2}(?![\d/])"),
    re.compile(r"\(\s*(?:19|20)\d{2}\s*\)"),
    re.compile(r"(?i)\b(?:em|desde|no ano de|ano de|até)\s+(?:19|20)\d{2}\b(?!\s*(?:mg|mcg|g\b|ml|UI|U\b|unidades|%))"),
]


class GuardaDeSaida:
    """Última barreira: procura qualquer resquício identificável no texto final."""

    def __init__(self, entidades: list[Entidade], municipios: list[str], idade: int | None,
                 nascimento_formatos: list[str] | None = None,
                 outros_casos: dict[str, list[Entidade]] | None = None):
        self.entidades = entidades
        self.municipios = municipios
        self.idade = idade
        self.nascimento_formatos = nascimento_formatos or []
        self.outros_casos = outros_casos or {}

    @staticmethod
    def _procurar_entidade(texto: str, e: Entidade) -> list[str]:
        achados = []
        for regex in e.padroes_completos():
            achados += buscar_fora_de_codigos(texto, regex)
        for regex in e.padroes_parciais():
            achados += [t for t in buscar_fora_de_codigos(texto, regex) if t[:1].isupper()]
        return achados

    def verificar(self, texto: str) -> list[str]:
        achados: list[str] = []

        def procurar(rotulo: str, regex: re.Pattern, exige_maiuscula: bool = False) -> None:
            for trecho in buscar_fora_de_codigos(texto, regex):
                if exige_maiuscula and not trecho[:1].isupper():
                    continue
                achados.append(f"{rotulo}: «{trecho.strip()}»")

        for e in self.entidades:
            for trecho in self._procurar_entidade(texto, e):
                achados.append(f"{e.categoria.lower()} do caso: «{trecho.strip()}»")
        for ents in self.outros_casos.values():
            for e in ents:
                for trecho in self._procurar_entidade(texto, e):
                    achados.append(f"DADO DE OUTRO CASO ({e.categoria.lower()}): «{trecho.strip()}»")
        if self.municipios:
            procurar("município", regex_municipios(self.municipios), True)
        for rotulo, regex in [
            ("e-mail", EMAIL_RE), ("nº de processo", CNJ_RE), ("cartão SUS", CNS_RE), ("CPF", CPF_RE),
            ("CEP", CEP_RE), ("CRM", CRM_RE), ("OAB", OAB_RE), ("número longo", NUMERO_LONGO_RE),
            ("endereço", ENDERECO_RE), ("telefone", TELEFONE_ROTULO_RE),
        ] + [("telefone", r) for r in TELEFONES_RE] + [("data", r) for r in GUARDA_DATAS]:
            procurar(rotulo, regex)
        for f in self.nascimento_formatos:
            procurar("data de nascimento", re.compile(re.escape(f)))
        for trecho in idade_exata_presente(texto, self.idade):
            achados.append(f"idade exata: «{trecho}»")
        for m in SERVICO_RE.finditer(texto):
            if servico_identifica(m):
                achados.append(f"serviço de saúde: «{m.group(0).strip()}»")
        for m in ROTULO_PESSOA_RE.finditer(texto):
            if _nome_valido(limpar_nome(m.group(_N_ROT + 3))):
                achados.append(f"nome após rótulo: «{m.group(0).strip()}»")
        for m in PRENOME_SEQ_RE.finditer(texto):
            nome = limpar_nome(m.group(1))
            if m.group(1)[0].isupper() and len(tokens_nome(nome)) >= 2:
                achados.append(f"possível nome de pessoa: «{nome}»")
        return sorted(set(achados))
