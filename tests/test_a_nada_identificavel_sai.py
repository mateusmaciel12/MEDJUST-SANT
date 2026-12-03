"""(a) Nenhum dado identificável sai para a IA, inclusive em variações de grafia."""

from __future__ import annotations

import re
import unittest

from esant.envio_ia import preparar_envio_ia
from esant.protecao import (
    Entidade,
    GuardaDeSaida,
    TabelaCodigos,
    VazamentoBloqueado,
    reidentificar,
)
from esant.texto import normalizar, sem_acento, so_digitos

from .util import CASOS, TesteComRepositorio

SOLICITACAO = {
    "nt_numero": "9001",
    "data_solicitacao": "2026-11-10",
    "prazo": "2026-11-30",
    "urgente": False,
    "processo": {"numero": "0809999-11.2026.8.12.0001", "vara": "2ª Vara de Fazenda Pública", "comarca": "Campo Grande"},
    "requerido": "Estado de Mato Grosso do Sul",
    "paciente": {"nome": "João Antônio da Conceição Brandão", "data_nascimento": "1979-04-21", "sexo": "Masculino", "cidade": "Sidrolândia"},
    "representacao": {"tipo": "advogado", "nome": "Cláudia Regina Fontes", "oab": "MS 24680"},
    "tecnologias": [{"tipo": "medicamento", "descricao": "Adalimumabe 40 mg"}],
}

RELATORIO = """RELATÓRIO MÉDICO
Paciente: João Antônio da Conceição Brandão     Data de nascimento: 21/04/1979     Sexo: Masculino
CPF: 321.654.987-00
RG: 7.654.321 SSP/MS
Cartão SUS: 700 1234 5678 9012
Endereço: Rua Fictícia das Palmeiras, 45, Bairro Centro, Sidrolândia/MS
Telefone: (67) 99123-4567
E-mail: joao.ficticio@exemplo.com.br
Mãe: Rosângela Brandão Vieira

Diagnóstico: Espondilite anquilosante.
CID-10: M45

JOÃO ANTÔNIO DA CONCEIÇÃO BRANDÃO, 47 anos, natural de Sidrolândia, em acompanhamento no Hospital Regional Fictício de Sidrolândia.
Joao Antonio da Conceicao Brandao (sem acento, como no sistema antigo) relata dor lombar inflamatória desde 2019.
O paciente J. A. C. Brandão já usou naproxeno e sulfassalazina. Sr. Brandão refere piora em março de 2026.
Contato alternativo: 67 99123-4567 ou 99123-4567. CPF sem pontos: 32165498700. Processo sem máscara: 08099991120268120001.
Também consta o processo 0809999-11.2026.8.12.0001 e a idade: 47 anos.
Acompanhado pela esposa Marta Helena Brandão. Registro interno: prontuário nº 556677.
Exames complementares:
- Ressonância de sacroilíacas (12/02/2026): sacroiliíte bilateral ativa.
Tratamentos prévios:
- Naproxeno 500 mg 2x/dia por 6 meses, sem resposta.
- Sulfassalazina 2 g/dia por 4 meses, sem resposta.

Sidrolândia, 30 de setembro de 2026.
Dr. Otávio Mendes Carvalho — CRM-MS 13579
"""

RECEITA = """RECEITUÁRIO
Paciente: JOAO ANTONIO DA CONCEICAO BRANDAO
1) Medicamento: Adalimumabe 40 mg
Via: subcutânea
Posologia: 40 mg a cada 14 dias
Duração: uso contínuo
Data: 30/09/2026
Dr. Otávio Mendes Carvalho — CRM-MS 13579
"""

PETICAO = """JOÃO ANTÔNIO DA CONCEIÇÃO BRANDÃO, brasileiro, CPF 321.654.987-00, residente e domiciliado em Sidrolândia/MS,
por sua advogada, propõe ação em face do ESTADO DE MATO GROSSO DO SUL.
Cláudia Regina Fontes
OAB/MS 24.680
"""

IDENTIFICADORES_TEXTO = [
    "João", "Joao", "JOÃO", "Brandão", "Brandao", "BRANDÃO", "Conceição", "Conceicao", "Rosângela", "Vieira",
    "Marta", "Otávio", "Carvalho", "Cláudia", "Fontes", "Sidrolândia", "Sidrolandia", "Palmeiras",
    "joao.ficticio", "Hospital Regional", "SSP",
]
IDENTIFICADORES_DIGITOS = [
    "32165498700", "7654321", "700123456789012", "67991234567", "991234567", "08099991120268120001",
    "13579", "24680", "556677", "21041979",
]


class TestNadaIdentificavelSai(TesteComRepositorio):
    def preparar(self):
        caso_id = self.importar(SOLICITACAO, {
            "relatorio_medico.txt": RELATORIO, "receita.txt": RECEITA, "peticao_inicial.txt": PETICAO})
        return caso_id, preparar_envio_ia(self.repo, caso_id, "teste")

    def test_nomes_e_variacoes_nao_saem(self):
        _, pacote = self.preparar()
        texto = pacote.texto
        for ident in IDENTIFICADORES_TEXTO:
            self.assertNotIn(normalizar(ident), normalizar(texto), f"vazou: {ident}")

    def test_numeros_com_e_sem_mascara_nao_saem(self):
        _, pacote = self.preparar()
        digitos = so_digitos(pacote.texto)
        for ident in IDENTIFICADORES_DIGITOS:
            self.assertNotIn(ident, digitos, f"vazou o número {ident}")

    def test_conteudo_clinico_preservado(self):
        _, pacote = self.preparar()
        for termo in ["Espondilite anquilosante", "M45", "sacroiliíte bilateral ativa", "Naproxeno 500 mg",
                      "Sulfassalazina 2 g/dia por 4 meses", "40 mg a cada 14 dias", "subcutânea"]:
            self.assertIn(termo, pacote.texto)

    def test_peticao_nao_vai_para_ia(self):
        _, pacote = self.preparar()
        self.assertIn("peticao_inicial.txt", pacote.documentos_excluidos)
        self.assertNotIn("peticao_inicial.txt", pacote.documentos_incluidos)
        self.assertNotIn("em face do", pacote.texto)

    def test_reidentificacao_deterministica_e_local(self):
        caso_id, pacote = self.preparar()
        tabela = TabelaCodigos(self.repo.ler_tabela(caso_id))
        self.assertIn("[PACIENTE_01]", pacote.texto)
        volta = reidentificar("Paciente [PACIENTE_01], processo [PROCESSO_01].", tabela)
        self.assertEqual(volta, "Paciente João Antônio da Conceição Brandão, processo 0809999-11.2026.8.12.0001.")
        # Mesma entrada, mesmos códigos (determinístico) — e a tabela persiste entre execuções.
        pacote2 = preparar_envio_ia(self.repo, caso_id, "teste 2")
        self.assertEqual(pacote.texto, pacote2.texto)

    def test_tabela_e_log_cifrados_no_disco(self):
        caso_id, _ = self.preparar()
        pasta = self.repo.raiz / "casos" / caso_id
        for arquivo in pasta.iterdir():
            bruto = arquivo.read_bytes()
            for alvo in ("João".encode("utf-8"), b"Brand", b"321.654.987", b"PACIENTE_01"):
                self.assertNotIn(alvo, bruto, f"{arquivo.name} contém dado em claro")
        eventos = [r["evento"] for r in self.repo.auditoria(caso_id)]
        self.assertIn("pacote para IA preparado", eventos)

    def test_guarda_bloqueia_resquicio(self):
        ents = [Entidade("PACIENTE", "Maria Fictícia Souza"), Entidade("CPF", "111.222.333-44")]
        guarda = GuardaDeSaida(ents, ["Campo Grande"], idade=50)
        for vazado in ["paciente MARIA FICTICIA SOUZA", "CPF 11122233344", "mora em Campo Grande", "nasceu em 03/04/1976",
                       "contato (67) 3333-4444", "e-mail x@y.com", "autos 0801234-56.2026.8.12.0001", "tem 50 anos",
                       "Dr. Fulano Beltrano", "Maria F. Souza", "Hospital Santa Fictícia", "cartão 898 0012 3456 7890"]:
            self.assertTrue(guarda.verificar(vazado), f"a guarda não pegou: {vazado}")
        self.assertEqual(guarda.verificar("[PACIENTE_01], (faixa etária em anos: 50–59), há cerca de 2 anos."), [])

    def test_guarda_sempre_executa_e_bloqueia_envio(self):
        caso_id, _ = self.preparar()
        caso = self.repo.carregar(caso_id)
        # Um nome que nenhuma regra conhece, mas aparece colado a um rótulo: deve ser pseudonimizado.
        caso.documentos["relatorio_medico.txt"] += "\nResponsável legal: Teodoro Quintino Ambrósio.\n"
        self.repo.salvar(caso)
        pacote = preparar_envio_ia(self.repo, caso_id, "teste")
        self.assertNotIn("Teodoro", pacote.texto)
        self.assertNotIn("Ambrósio", pacote.texto)

    def test_todos_os_casos_ficticios_passam_pela_guarda(self):
        from .util import carregar_exemplo
        for pasta in CASOS:
            sol, docs = carregar_exemplo(pasta.name)
            caso_id = self.importar(sol, docs, pasta.name)
            pacote = preparar_envio_ia(self.repo, caso_id, "teste")
            nome = sol["paciente"]["nome"]
            for parte in nome.split():
                if len(parte) > 3:
                    self.assertNotIn(normalizar(parte), normalizar(pacote.texto), f"{pasta.name}: vazou {parte}")
            self.assertNotIn(so_digitos(sol["processo"]["numero"]), so_digitos(pacote.texto))


if __name__ == "__main__":
    unittest.main()
