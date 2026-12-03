"""Repositório local de casos: uma pasta cifrada por nota técnica.

Estrutura (dentro da pasta de dados, por padrão %LOCALAPPDATA%\\e-SANT):

    casos/<caso_id>/caso.bin            solicitação, documentos e estado (cifrado)
    casos/<caso_id>/tabela_codigos.bin  código -> dado real (cifrado, nunca sai daqui)
    casos/<caso_id>/auditoria.log       registros cifrados, um por linha
    clientes_medjust.json               lista de clientes para a checagem de conflito
    referencias_verificadas.json        fontes oficiais já conferidas pelo médico

Nenhum arquivo de um caso referencia outro caso (isolamento, regra 4).
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from . import cofre

ID_RE = re.compile(r"^C-[0-9a-f]{12}$")

STATUS = ["nova", "pré-pronta", "revisada", "emitida", "juntada"]


def pasta_padrao() -> Path:
    base = os.environ.get("ESANT_DADOS")
    if base:
        return Path(base)
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "e-SANT" / "dados"


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Caso:
    id: str
    solicitacao: dict
    documentos: dict[str, str]
    estado: dict = field(default_factory=dict)

    @property
    def status(self) -> str:
        return self.estado.get("status", "nova")

    @property
    def data_referencia(self) -> date:
        bruto = self.solicitacao.get("data_solicitacao")
        try:
            return date.fromisoformat(bruto)
        except (TypeError, ValueError):
            return date.today()

    def para_dict(self) -> dict:
        return {"id": self.id, "solicitacao": self.solicitacao, "documentos": self.documentos, "estado": self.estado}


class Repositorio:
    def __init__(self, raiz: Path | str | None = None):
        self.raiz = Path(raiz) if raiz else pasta_padrao()
        (self.raiz / "casos").mkdir(parents=True, exist_ok=True)
        clientes = self.raiz / "clientes_medjust.json"
        if not clientes.exists():
            clientes.write_text(
                json.dumps(
                    {
                        "observacao": "Clientes da MEDJUST (entes públicos ou empresas). "
                        "Em 20/11/2026: nenhum cliente. Acrescente um nome por item, "
                        "ex.: \"Município de Exemplo\".",
                        "clientes": [],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        refs = self.raiz / "referencias_verificadas.json"
        if not refs.exists():
            refs.write_text(
                json.dumps(
                    {
                        "observacao": "Dados de fontes oficiais já conferidos pelo médico, por princípio ativo "
                        "ou tecnologia. Cada campo precisa de valor, fonte e data_conferencia (AAAA-MM-DD).",
                        "tecnologias": {},
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

    # ---------- caminhos ----------
    def _pasta(self, caso_id: str) -> Path:
        if not ID_RE.match(caso_id or ""):
            raise ValueError("Identificador de caso inválido.")
        return self.raiz / "casos" / caso_id

    # ---------- casos ----------
    def ids(self) -> list[str]:
        return sorted(p.name for p in (self.raiz / "casos").iterdir() if p.is_dir() and ID_RE.match(p.name))

    def importar(self, pasta_origem: Path | str) -> str:
        """Importa um caso (solicitacao.json + documentos/*.txt) para o cofre."""
        pasta_origem = Path(pasta_origem)
        solicitacao = json.loads((pasta_origem / "solicitacao.json").read_text(encoding="utf-8"))
        documentos = {}
        for arq in sorted((pasta_origem / "documentos").glob("*.txt")):
            documentos[arq.name] = arq.read_text(encoding="utf-8")
        caso_id = "C-" + secrets.token_hex(6)
        caso = Caso(caso_id, solicitacao, documentos, {"status": "nova", "criado_em": agora(), "correcoes": {}})
        self.salvar(caso)
        self.registrar(caso_id, {"evento": "importação", "documentos": sorted(documentos)})
        return caso_id

    def carregar(self, caso_id: str) -> Caso:
        dados = cofre.ler_json(self._pasta(caso_id) / "caso.bin", caso_id)
        return Caso(dados["id"], dados["solicitacao"], dados["documentos"], dados.get("estado", {}))

    def salvar(self, caso: Caso) -> None:
        cofre.salvar_json(self._pasta(caso.id) / "caso.bin", caso.para_dict(), caso.id)

    def excluir(self, caso_id: str) -> None:
        shutil.rmtree(self._pasta(caso_id))

    # ---------- tabela de códigos ----------
    def ler_tabela(self, caso_id: str) -> dict:
        caminho = self._pasta(caso_id) / "tabela_codigos.bin"
        return cofre.ler_json(caminho, caso_id) if caminho.exists() else {}

    def salvar_tabela(self, caso_id: str, dados: dict) -> None:
        cofre.salvar_json(self._pasta(caso_id) / "tabela_codigos.bin", dados, caso_id)

    # ---------- auditoria ----------
    def registrar(self, caso_id: str, evento: dict) -> None:
        registro = {"quando": agora(), "caso": caso_id, **evento}
        cofre.anexar_linha(self._pasta(caso_id) / "auditoria.log", registro, caso_id)

    def auditoria(self, caso_id: str) -> list[dict]:
        return cofre.ler_linhas(self._pasta(caso_id) / "auditoria.log", caso_id)

    # ---------- configuração local ----------
    def clientes(self) -> list[str]:
        try:
            dados = json.loads((self.raiz / "clientes_medjust.json").read_text(encoding="utf-8"))
            return [c for c in dados.get("clientes", []) if isinstance(c, str) and c.strip()]
        except (OSError, ValueError):
            return []

    def referencias(self) -> dict:
        try:
            dados = json.loads((self.raiz / "referencias_verificadas.json").read_text(encoding="utf-8"))
            return dados.get("tecnologias", {})
        except (OSError, ValueError):
            return {}

    # ---------- retenção ----------
    def apagar_expirados(self, dias: int = 30, hoje: date | None = None) -> list[str]:
        """Apaga casos emitidos há mais de `dias` dias (prazo ainda a definir pelo usuário)."""
        hoje = hoje or date.today()
        apagados = []
        for caso_id in self.ids():
            caso = self.carregar(caso_id)
            emitida = caso.estado.get("emitida_em")
            if caso.status in ("emitida", "juntada") and emitida:
                if date.fromisoformat(emitida[:10]) + timedelta(days=dias) < hoje:
                    self.excluir(caso_id)
                    apagados.append(caso_id)
        return apagados
