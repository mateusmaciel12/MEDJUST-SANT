"""Funções de texto: normalização e expressões regulares insensíveis a acento."""

from __future__ import annotations

import re
import unicodedata

_VARIANTES = {
    "a": "aáàâãä",
    "e": "eéèêë",
    "i": "iíìîï",
    "o": "oóòôõö",
    "u": "uúùûü",
    "c": "cç",
    "n": "nñ",
}

CONECTORES = {"da", "de", "do", "das", "dos", "e", "d"}

MAIUSC = "A-ZÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇÑ"
MINUSC = "a-záàâãäéèêëíìîïóòôõöúùûüçñ"


def sem_acento(s: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFD", s or "") if unicodedata.category(ch) != "Mn"
    )


def normalizar(s: str | None) -> str:
    """Maiúsculas, sem acento e com espaços simples (para comparar)."""
    return re.sub(r"\s+", " ", sem_acento(s or "").upper()).strip()


def so_digitos(s: str | None) -> str:
    return re.sub(r"\D", "", s or "")


def padrao_letras(palavra: str) -> str:
    """Regex de uma palavra que aceita a forma com ou sem acento (usar com re.I)."""
    partes = []
    for ch in sem_acento(palavra).lower():
        if ch in _VARIANTES:
            partes.append("[" + _VARIANTES[ch] + "]")
        elif ch.isspace():
            partes.append(r"\s+")
        else:
            partes.append(re.escape(ch))
    return "".join(partes)


def padrao_texto(texto: str) -> str:
    """Regex de um trecho de texto, insensível a acento e com espaços flexíveis."""
    palavras = [p for p in re.split(r"\s+", texto.strip()) if p]
    return r"\s+".join(padrao_letras(p) for p in palavras)


def padrao_digitos(valor: str) -> str | None:
    """Regex que encontra um identificador com ou sem máscara (pontos, traços, espaços)."""
    chars = [c for c in valor if c.isalnum()]
    if len(chars) < 4:
        return None
    corpo = r"[\s.\-/()]*".join(re.escape(c) for c in chars)
    return r"(?<![0-9A-Za-z])" + corpo + r"(?![0-9A-Za-z])"


def tokens_nome(nome: str) -> list[str]:
    """Partes significativas de um nome (sem conectores)."""
    return [t for t in re.split(r"[\s,]+", nome.strip()) if t and sem_acento(t).lower().strip(".") not in CONECTORES]


def padrao_nome(nome: str) -> str | None:
    """Regex de um nome de pessoa e de suas variações comuns.

    Aceita: maiúsculas/minúsculas, com ou sem acento, nomes do meio
    abreviados ("João P. da Silva"), omitidos ("João Silva") ou só a
    inicial do primeiro nome ("J. Silva"). Usar com re.IGNORECASE.
    """
    sig = tokens_nome(nome)
    if not sig:
        return None
    conector = r"(?:(?:d[aeo]s?|e)\s+)?"

    def cheio(t: str) -> str:
        return padrao_letras(t.strip("."))

    def inicial(t: str) -> str:
        return padrao_letras(t[0]) + r"\.?"

    primeiro, resto = sig[0], sig[1:]
    if not resto:
        return r"\b" + cheio(primeiro) + r"\b"
    meio = "(?:" + "|".join([cheio(t) for t in resto] + [inicial(t) for t in resto]) + ")"
    ultimo = "(?:" + "|".join(cheio(t) for t in resto) + ")"
    return (
        r"(?<![\w])(?:" + cheio(primeiro) + "|" + inicial(primeiro) + r")"
        r"(?:\s+" + conector + meio + r")*\s+" + conector + ultimo + r"\b"
    )


def nomes_compativeis(a: str, b: str) -> bool:
    """True se um nome é variação abreviada do outro (mesma pessoa, provavelmente)."""
    if normalizar(a) == normalizar(b):
        return True
    pa, pb = padrao_nome(a), padrao_nome(b)
    return bool(
        (pa and re.fullmatch(pa, b.strip(), re.I)) or (pb and re.fullmatch(pb, a.strip(), re.I))
    )
