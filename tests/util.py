"""Utilidades comuns dos testes (todos os dados são fictícios)."""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from esant.caso import Repositorio

RAIZ = Path(__file__).resolve().parent.parent
EXEMPLOS = RAIZ / "exemplos" / "casos"
CASOS = sorted(p for p in EXEMPLOS.iterdir() if p.is_dir())


def carregar_exemplo(nome: str) -> tuple[dict, dict[str, str]]:
    pasta = EXEMPLOS / nome
    sol = json.loads((pasta / "solicitacao.json").read_text(encoding="utf-8"))
    docs = {f.name: f.read_text(encoding="utf-8") for f in sorted((pasta / "documentos").glob("*.txt"))}
    return sol, docs


def escrever_caso(destino: Path, solicitacao: dict, documentos: dict[str, str]) -> Path:
    (destino / "documentos").mkdir(parents=True, exist_ok=True)
    (destino / "solicitacao.json").write_text(json.dumps(solicitacao, ensure_ascii=False), encoding="utf-8")
    for nome, texto in documentos.items():
        (destino / "documentos" / nome).write_text(texto, encoding="utf-8")
    return destino


class TesteComRepositorio(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="esant-teste-"))
        self.repo = Repositorio(self.tmp / "dados")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def importar(self, solicitacao: dict, documentos: dict[str, str], nome: str = "caso") -> str:
        pasta = escrever_caso(self.tmp / "origem" / nome, copy.deepcopy(solicitacao), documentos)
        return self.repo.importar(pasta)

    def importar_exemplo(self, nome: str, **alteracoes) -> str:
        sol, docs = carregar_exemplo(nome)
        for chave, valor in alteracoes.items():
            alvo = sol
            partes = chave.split("__")
            for p in partes[:-1]:
                alvo = alvo[p]
            alvo[partes[-1]] = valor
        return self.importar(sol, docs, nome)
