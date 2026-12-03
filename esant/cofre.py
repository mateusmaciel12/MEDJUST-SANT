"""Cofre local: criptografia em repouso com a DPAPI do Windows.

A DPAPI cifra com uma chave atrelada à conta do Windows do usuário: só
essa conta, neste computador, consegue abrir os arquivos. Não há senha
no programa (regra 2) nem dependência externa.

Cada arquivo é cifrado com uma "entropia" extra igual ao identificador
do caso, de modo que o conteúdo de um caso não abre como se fosse de
outro (isolamento por caso, regra 4).
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import sys
from pathlib import Path

CABECALHO = b"ESANT-DPAPI-1\n"


class CofreIndisponivel(RuntimeError):
    pass


class CofreErro(RuntimeError):
    pass


if sys.platform == "win32":
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_Blob), wintypes.LPCWSTR, ctypes.POINTER(_Blob),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob),
    ]
    _crypt32.CryptProtectData.restype = wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.POINTER(_Blob),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob),
    ]
    _crypt32.CryptUnprotectData.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p
    _SEM_INTERFACE = 0x1  # CRYPTPROTECT_UI_FORBIDDEN

    def _blob(dados: bytes):
        buf = ctypes.create_string_buffer(dados, len(dados) or 1)
        return _Blob(len(dados), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _exigir_windows() -> None:
    if sys.platform != "win32":
        raise CofreIndisponivel(
            "O cofre do e-SANT usa a DPAPI do Windows. Este computador não é Windows."
        )


def proteger(dados: bytes, contexto: str) -> bytes:
    _exigir_windows()
    entrada, _b1 = _blob(dados)
    entropia, _b2 = _blob(contexto.encode("utf-8"))
    saida = _Blob()
    ok = _crypt32.CryptProtectData(
        ctypes.byref(entrada), "e-SANT", ctypes.byref(entropia), None, None, _SEM_INTERFACE, ctypes.byref(saida)
    )
    if not ok:
        raise CofreErro(f"Falha ao cifrar (erro {ctypes.get_last_error()}).")
    try:
        return ctypes.string_at(saida.pbData, saida.cbData)
    finally:
        _kernel32.LocalFree(ctypes.cast(saida.pbData, ctypes.c_void_p))


def abrir(dados: bytes, contexto: str) -> bytes:
    _exigir_windows()
    entrada, _b1 = _blob(dados)
    entropia, _b2 = _blob(contexto.encode("utf-8"))
    saida = _Blob()
    ok = _crypt32.CryptUnprotectData(
        ctypes.byref(entrada), None, ctypes.byref(entropia), None, None, _SEM_INTERFACE, ctypes.byref(saida)
    )
    if not ok:
        raise CofreErro(
            "Não foi possível abrir o arquivo cifrado (outro usuário, outro computador ou outro caso)."
        )
    try:
        return ctypes.string_at(saida.pbData, saida.cbData)
    finally:
        _kernel32.LocalFree(ctypes.cast(saida.pbData, ctypes.c_void_p))


def salvar_json(caminho: Path, obj, contexto: str) -> None:
    """Grava um objeto JSON cifrado, de forma atômica."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    bruto = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    tmp.write_bytes(CABECALHO + proteger(bruto, contexto))
    os.replace(tmp, caminho)


def ler_json(caminho: Path, contexto: str):
    conteudo = Path(caminho).read_bytes()
    if not conteudo.startswith(CABECALHO):
        raise CofreErro(f"Arquivo sem o cabeçalho do cofre: {Path(caminho).name}")
    return json.loads(abrir(conteudo[len(CABECALHO):], contexto).decode("utf-8"))


def anexar_linha(caminho: Path, obj, contexto: str) -> None:
    """Acrescenta um registro cifrado (uma linha base64) a um arquivo de log."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    blob = proteger(json.dumps(obj, ensure_ascii=False).encode("utf-8"), contexto)
    with open(caminho, "ab") as f:
        f.write(base64.b64encode(blob) + b"\n")


def ler_linhas(caminho: Path, contexto: str) -> list:
    caminho = Path(caminho)
    if not caminho.exists():
        return []
    registros = []
    for linha in caminho.read_bytes().splitlines():
        if linha.strip():
            registros.append(json.loads(abrir(base64.b64decode(linha), contexto).decode("utf-8")))
    return registros
