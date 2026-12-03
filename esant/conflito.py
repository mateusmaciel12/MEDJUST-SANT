"""Checagem de conflito de interesse (regra 12).

Compara o(s) requerido(s) da ação com a lista local de clientes da
MEDJUST (clientes_medjust.json). Havendo coincidência, o caso fica com
bloqueio crítico (vermelho) até o médico registrar a própria avaliação de
impedimento/suspeição (CPC, art. 148). Tirar o nome da empresa da nota
não resolve um eventual impedimento.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .texto import normalizar

_GENERICOS = {"MUNICIPIO", "ESTADO", "DE", "DO", "DA", "DOS", "DAS", "E", "MATO", "GROSSO", "SUL", "MS", "UNIAO"}


def _partes(requerido: str) -> list[str]:
    partes = re.split(r"\s*(?:,|;|\be\b)\s*(?=(?i:munic|estado|uni[aã]o)|[A-ZÁ-Ú])", requerido)
    return [p.strip(" .") for p in partes if p and p.strip(" .")]


def _nucleo(nome: str) -> str:
    n = normalizar(re.sub(r"/\s*MS\b", "", nome, flags=re.I))
    n = re.sub(r"\b(MUNICIPIO|PREFEITURA MUNICIPAL|PREFEITURA)\s+(DE|DO|DA)\s+", "MUNICIPIO DE ", n)
    return n.strip()


def coincide(requerido: str, cliente: str) -> bool:
    a, b = _nucleo(requerido), _nucleo(cliente)
    if not a or not b:
        return False
    if a == b:
        return True
    # Evita casar só por palavras genéricas ("Estado de Mato Grosso do Sul" × "Município de ...").
    sig_b = [t for t in b.split() if t not in _GENERICOS]
    if not sig_b:
        return a == b
    return re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", a) is not None or (
        re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", b) is not None and any(t not in _GENERICOS for t in a.split())
    )


@dataclass
class ResultadoConflito:
    requeridos: list[str]
    clientes_verificados: int
    coincidencias: list[tuple[str, str]] = field(default_factory=list)  # (requerido, cliente)
    avaliacao: dict | None = None

    @property
    def ha_conflito(self) -> bool:
        return bool(self.coincidencias)

    @property
    def bloqueia(self) -> bool:
        return self.ha_conflito and not (self.avaliacao and self.avaliacao.get("justificativa"))


def checar(requeridos: list[str], clientes: list[str], avaliacao: dict | None = None) -> ResultadoConflito:
    partes: list[str] = []
    for r in requeridos:
        for p in _partes(r) or [r]:
            if normalizar(p) not in {normalizar(x) for x in partes}:
                partes.append(p)
    res = ResultadoConflito(partes, len(clientes), [], avaliacao)
    for p in partes:
        for c in clientes:
            if coincide(p, c):
                res.coincidencias.append((p, c))
    return res
