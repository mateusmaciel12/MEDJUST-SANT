"""Generalização dos quase-identificadores (CLAUDE.md 4.1, camada 2).

- datas exatas  -> intervalos relativos ("há cerca de 2 anos");
- idade exata   -> faixa etária;
- data de nascimento -> omitida.

Durações clínicas ("há 2 anos", "por 6 meses", "2 anos de evolução") e
doses ("2000 UI", "1/2 comprimido") são preservadas.
"""

from __future__ import annotations

import re
from datetime import date

from .texto import sem_acento

MESES = {
    "janeiro": 1, "fevereiro": 2, "marco": 3, "março": 3, "abril": 4, "maio": 5, "junho": 6,
    "julho": 7, "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
    "jan": 1, "fev": 2, "mar": 3, "abr": 4, "mai": 5, "jun": 6, "jul": 7, "ago": 8,
    "set": 9, "out": 10, "nov": 11, "dez": 12,
}
_MES_RE = r"(janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro|jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)\.?"

_PREP = r"(?:\b(?:em|no dia|dia|na data de)\s+)?"

DATA_EXTENSO = re.compile(_PREP + r"\b(\d{1,2})(?:º|°)?\s+de\s+" + _MES_RE + r"\s+de\s+(\d{4})\b", re.I)
DATA_NUM = re.compile(_PREP + r"(?<![\d/.\-])(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4}|\d{2})(?![\d/\-]|\.\d)")
DATA_ISO = re.compile(_PREP + r"(?<![\d\-])(\d{4})-(\d{1,2})-(\d{1,2})(?![\d\-])")
MES_ANO = re.compile(_PREP + r"\b" + _MES_RE + r"\s*(?:de\s+|/\s*)(\d{4})\b", re.I)
MES_ANO_NUM = re.compile(_PREP + r"(?<![\d/.])(0?[1-9]|1[0-2])/((?:19|20)\d{2})(?![\d/])")
ANO_CONTEXTO = re.compile(
    r"\b(em|desde|no ano de|ano de|até|ate|início de|inicio de|final de|fim de|meados de)\s+((?:19|20)\d{2})\b"
    r"(?!\s*(?:mg|mcg|µg|ug|g\b|kg|ml|UI|U\b|unidades|%|cm|mm|comprimidos|cápsulas|capsulas))",
    re.I,
)
ANO_PARENTESES = re.compile(r"\(\s*((?:19|20)\d{2})\s*\)")
DIA_MES_CONTEXTO = re.compile(r"\b(em|dia|desde|no dia|até|ate)\s+(\d{1,2})/(\d{1,2})(?![\d/])", re.I)

_DURACAO_ANTES = re.compile(
    r"(?:há|ha|por|durante|após|apos|depois de|a cada|últimos|ultimos|nos últimos|nos ultimos|cerca de|mais de|menos de|até|ate)\s*$",
    re.I,
)
_DURACAO_DEPOIS = re.compile(
    r"^\s*(?:de\s+(?:evolução|evolucao|tratamento|uso|doença|doenca|diagnóstico|diagnostico|acompanhamento|"
    r"seguimento|história|historia|duração|duracao|sintomas|queixa|dor|insulinoterapia|terapia)|atrás|atras|antes|após|apos|depois)",
    re.I,
)
_CONTEXTO_IDADE = re.compile(
    r"(?:paciente|pcte\.?|pct\.?|menor|criança|crianca|idos[oa]|senhor[a]?|sr\.?|sra\.?|homem|mulher|"
    r"masculino|feminino|sexo|masc\.?|fem\.?|aos|idade|com|de|tem|possui|contando)\s*[:,]?\s*$",
    re.I,
)
IDADE_ANOS = re.compile(r"(?<![\d,.])(\d{1,3})\s*(anos|ano)\b(\s+de\s+idade)?", re.I)
IDADE_ROTULO = re.compile(r"\b(idade)\s*[:\-]?\s*(\d{1,3})(?:\s*anos?)?\b", re.I)
IDADE_ABREV = re.compile(r"\b((?:masc|fem|m|f)\.?,?\s*)(\d{1,3})\s?a\b", re.I)
IDADE_MESES = re.compile(r"\b(\d{1,2})\s*(?:meses|mês|mes)\s+de\s+(?:vida|idade)\b", re.I)


def _mes(nome: str) -> int:
    return MESES.get(sem_acento(nome).lower().rstrip("."), 6)


def faixa_etaria(idade: int) -> str:
    """Faixa etária escrita sem o padrão "N anos", para não ser confundida com idade exata."""
    if idade < 2:
        faixa = "0–1"
    elif idade < 12:
        faixa = "2–11"
    elif idade < 18:
        faixa = "12–17"
    elif idade < 30:
        faixa = "18–29"
    elif idade >= 90:
        faixa = "90 ou mais"
    else:
        base = (idade // 10) * 10
        faixa = f"{base}–{base + 9}"
    return f"faixa etária em anos: {faixa}"


def idade_em(nascimento: date, ref: date) -> int:
    return ref.year - nascimento.year - ((ref.month, ref.day) < (nascimento.month, nascimento.day))


def relativo(d: date, ref: date) -> str:
    dias = (ref - d).days
    if dias < 0:
        meses = round(-dias / 30.44)
        if meses < 1:
            return "nas próximas semanas"
        return f"daqui a cerca de {meses} {'mês' if meses == 1 else 'meses'}"
    if dias < 31:
        return "há menos de 1 mês"
    if dias < 350:
        meses = max(1, round(dias / 30.44))
        return f"há cerca de {meses} {'mês' if meses == 1 else 'meses'}"
    anos = max(1, round(dias / 365.25))
    return f"há cerca de {anos} {'ano' if anos == 1 else 'anos'}"


class Generalizador:
    def __init__(self, data_ref: date, nascimento: date | None = None):
        self.ref = data_ref
        self.nascimento = nascimento
        self.idade = idade_em(nascimento, data_ref) if nascimento else None

    # ----- datas -----
    def _data(self, d: date | None) -> str:
        if d is None:
            return "[data omitida]"
        if self.nascimento and d == self.nascimento:
            return "[data de nascimento omitida]"
        return relativo(d, self.ref)

    @staticmethod
    def _criar(a: int, m: int, d: int) -> date | None:
        try:
            return date(a, m, d)
        except ValueError:
            return None

    def _ano2(self, a: str) -> int:
        n = int(a)
        if len(a) == 2:
            return 2000 + n if n <= (self.ref.year % 100) + 1 else 1900 + n
        return n

    def generalizar_datas(self, t: str) -> str:
        t = DATA_EXTENSO.sub(
            lambda m: self._data(self._criar(int(m.group(3)), _mes(m.group(2)), int(m.group(1)))), t
        )
        t = DATA_NUM.sub(
            lambda m: self._data(self._criar(self._ano2(m.group(3)), int(m.group(2)), int(m.group(1)))), t
        )
        t = DATA_ISO.sub(
            lambda m: self._data(self._criar(int(m.group(1)), int(m.group(2)), int(m.group(3)))), t
        )
        t = MES_ANO.sub(lambda m: self._mes_ano(_mes(m.group(1)), int(m.group(2))), t)
        t = MES_ANO_NUM.sub(lambda m: self._mes_ano(int(m.group(1)), int(m.group(2))), t)
        t = ANO_CONTEXTO.sub(self._ano_contexto, t)
        t = DIA_MES_CONTEXTO.sub(lambda m: m.group(1) + " [data omitida]", t)
        t = ANO_PARENTESES.sub(lambda m: "(" + self._ano_relativo(int(m.group(1))) + ")", t)
        return t

    def _mes_ano(self, mes: int, ano: int) -> str:
        if self.nascimento and (ano, mes) == (self.nascimento.year, self.nascimento.month):
            return "[data de nascimento omitida]"
        d = self._criar(ano, mes, 15)
        return relativo(d, self.ref) if d else "[data omitida]"

    def _ano_relativo(self, ano: int) -> str:
        n = self.ref.year - ano
        if n == 0:
            return "no ano corrente"
        if n < 0:
            return "no próximo ano"
        return f"há cerca de {n} {'ano' if n == 1 else 'anos'}"

    def _ano_contexto(self, m: re.Match) -> str:
        ano = int(m.group(2))
        if not 1900 <= ano <= self.ref.year + 2:
            return m.group(0)
        prep = m.group(1).lower()
        if self.nascimento and ano == self.nascimento.year and prep in ("em", "no ano de", "ano de"):
            return "[data de nascimento omitida]"
        n = self.ref.year - ano
        if n <= 0:
            rel = "no ano corrente" if n == 0 else "no próximo ano"
        else:
            rel = f"há cerca de {n} {'ano' if n == 1 else 'anos'}"
        if prep in ("desde", "até", "ate"):
            return f"{m.group(1)} {rel}"
        return rel

    # ----- idade -----
    def generalizar_idades(self, t: str) -> str:
        t = IDADE_ROTULO.sub(lambda m: f"{m.group(1)}: ({faixa_etaria(int(m.group(2)))})", t)
        t = IDADE_ABREV.sub(lambda m: f"{m.group(1)}({faixa_etaria(int(m.group(2)))})", t)
        t = IDADE_MESES.sub("(faixa etária em anos: 0–1)", t)

        def anos(m: re.Match) -> str:
            n = int(m.group(1))
            antes = t[max(0, m.start() - 30): m.start()]
            depois = t[m.end(): m.end() + 40]
            if m.group(3):  # "N anos de idade" é sempre idade
                return f"({faixa_etaria(n)})"
            if _DURACAO_ANTES.search(antes) or _DURACAO_DEPOIS.search(depois):
                return m.group(0)
            if n == self.idade or _CONTEXTO_IDADE.search(antes):
                return f"({faixa_etaria(n)})"
            return m.group(0)

        return IDADE_ANOS.sub(anos, t)

    def aplicar(self, t: str) -> str:
        return self.generalizar_idades(self.generalizar_datas(t))


# ----- detecção (usada pela guarda de saída) -----
DETECTORES_DATA = [
    ("data completa", DATA_EXTENSO),
    ("data numérica", DATA_NUM),
    ("data ISO", DATA_ISO),
    ("mês/ano", MES_ANO),
    ("mês/ano numérico", MES_ANO_NUM),
    ("dia/mês", DIA_MES_CONTEXTO),
]


def idade_exata_presente(t: str, idade: int | None) -> list[str]:
    """Procura a idade exata do paciente que tenha escapado da generalização."""
    achados = []
    for m in IDADE_ROTULO.finditer(t):
        achados.append(m.group(0))
    for m in IDADE_ANOS.finditer(t):
        n = int(m.group(1))
        antes = t[max(0, m.start() - 30): m.start()]
        depois = t[m.end(): m.end() + 40]
        if m.group(3):
            achados.append(m.group(0))
        elif idade is not None and n == idade and not (_DURACAO_ANTES.search(antes) or _DURACAO_DEPOIS.search(depois)):
            achados.append(m.group(0))
    return achados
